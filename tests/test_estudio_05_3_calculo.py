"""Calculo del estudio 05.3 con datos INVENTADOS, y control de Baleares. La CI minima no tiene pandas: alli se saltan."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

if not importlib.util.find_spec("pandas"):
    raise unittest.SkipTest("requiere numpy y pandas")
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name + "_prueba_053", ROOT / f"studies/05_3_lluvia_peninsula/{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


RUN, VER = _load("run"), _load("verificar")
C, D, inventado = RUN.C, RUN.D, RUN._load("inventado")
G = 6371.0 * np.pi / 180          # km por grado de latitud


def mundo(dias=14, inicio="2024-01-01"):
    """Una estacion evaluada (E) y pluviometros al norte, a distancias conocidas en km."""
    cal = pd.Index(pd.date_range(inicio, periods=dias).strftime("%Y-%m-%d"), name="date")
    pos = lambda km: (37.0 + km / G, -5.0)  # noqa: E731
    siar = pd.DataFrame({"E": 5.0, "S10": 10.0, "S1": 99.0, "S60": 99.0}, index=cal)
    aem = pd.DataFrame({"A20": 30.0, "A1": 99.0}, index=cal)
    return ({"E": pos(0)}, siar, {"E": pos(0), "S10": pos(10), "S1": pos(1), "S60": pos(60)},
            aem, {"A20": pos(20), "A1": pos(1)}, pd.DataFrame({"E": 7.0}, index=cal))


class Fuentes(unittest.TestCase):
    def test_idw_a_mano_con_radio_y_exclusion(self):
        d, km = C.fuentes(*mundo())
        self.assertTrue(np.allclose(d.R2, 10.0))                     # solo S10: S1 esta a < 2 km, S60 a > 50 km
        self.assertTrue(np.allclose(d.R4, (10 / 100 + 30 / 400) / (1 / 100 + 1 / 400)))    # = 14 mm
        self.assertAlmostEqual(km["E"], 10.0, places=6)

    def test_lunes(self):
        d, _ = C.fuentes(*mundo())                                   # el 2024-01-01 es lunes
        self.assertTrue(np.allclose(d.R4_lunes[:7], [14, 14, 14, 14, 10, 10, 10]))

    def test_sin_pluviometro_ese_dia_no_hay_valor(self):
        m = mundo()
        m[1].iloc[2, 1], m[3].iloc[2, 0] = np.nan, np.nan
        d, _ = C.fuentes(*m)
        self.assertTrue(np.isnan(d.R2[2]) and np.isnan(d.R4[2]) and d.R2.notna().sum() == 13)
        self.assertEqual(len(C.semanas(d)), 1)                       # la primera semana queda fuera

    def test_la_evaluada_no_se_ve_a_si_misma(self):
        m = mundo()
        a, _ = C.fuentes(*m)
        m[1]["E"] = 500.0
        b, _ = C.fuentes(*m)
        pd.testing.assert_frame_equal(a[C.FUENTES], b[C.FUENTES])


class Estadistica(unittest.TestCase):
    def semanal(self, err, anio=2020):
        """err: {estacion: {anio: [error de R4 por semana]}}; R0 falla siempre 10 mm y R2, 5 mm."""
        rows = [{"station_code": s, "year": y, "verdad": 20.0, "R0": 30.0, "R2": 25.0, "R4": 20.0 + e, "R4_lunes": 20.0 + e}
                for s, q in err.items() for y, es in q.items() for e in es]
        return pd.DataFrame(rows)

    def test_mismo_peso_por_estacion(self):
        w = self.semanal({"A": {2020: [1.0] * 9}, "B": {2020: [-4.0]}})
        t = C.tabla(w).set_index("fuente")
        self.assertAlmostEqual(t.mae.R4, 2.5)
        self.assertAlmostEqual(t.mae_sin_ponderar.R4, 1.3)
        self.assertAlmostEqual(t.sesgo.R4, -1.5)
        self.assertAlmostEqual(C.comparar(w, "R4", "R0")["delta"], 2.5 - 10)

    def test_jerarquico_como_el_bucle_lento(self):
        rng = np.random.default_rng(1)
        n = rng.integers(0, 50, (12, 6))
        n[:, 0] = 40
        suma = rng.normal(-1, 1, (12, 1)) * n + rng.normal(0, 8, (12, 6)) * (n > 0)
        r2, reps = np.random.default_rng(2), []
        for _ in range(4000):
            v = []
            for s in r2.integers(0, 12, 12):
                y = np.flatnonzero(n[s])
                y = r2.choice(y, len(y))
                v.append(suma[s, y].sum() / n[s, y].sum())
            reps.append(np.mean(v))
        lento = np.percentile(reps, [2.5, 97.5])
        self.assertTrue(np.allclose(C.boot_jerarquico(suma, n), lento, atol=0.08), (C.boot_jerarquico(suma, n), lento))

    def test_estaciones_iguales_dan_intervalo_nulo(self):
        w = self.semanal({s: {y: [2.0] * 5 for y in range(2020, 2026)} for s in "ABCDE"})
        c = C.comparar(w, "R4", "R0")
        self.assertTrue(np.allclose(c["ic95_estaciones"] + c["ic95_jerarquico"], -8.0))
        self.assertTrue(c["solido"])
        self.assertEqual(c["anios_con_el_mismo_signo"], 6)

    def test_la_mejora_minima_cuenta(self):
        w = self.semanal({s: {y: [9.5] * 5 for y in range(2020, 2026)} for s in "ABCDE"})
        h = C.hipotesis(w)
        self.assertFalse(h["H53_1"]["cumple"])                       # mejora 0,5 mm: solida, pero menos de 1 mm
        self.assertTrue(h["H53_1"]["solido"] and h["H53_2b"]["cumple"])

    def test_todas_las_ramas_de_la_regla(self):
        com = {"Andalucia": {"R0": 6, "R2": 5, "R4": 4}, "Extremadura": {"R0": 4, "R2": 5, "R4": 4.5}}
        esperado = {(1, 1, 1): (1, "R4"), (1, 1, 0): (1, "R4"), (1, 0, 1): (2, "R2"), (0, 0, 1): (2, "R2"),
                    (0, 1, 1): (3, "R0"), (0, 1, 0): (3, "R0"), (0, 0, 0): (3, "R0"), (1, 0, 0): (3, "R0")}
        for caso, (punto, f) in esperado.items():
            r = C.regla(dict(zip(("H53_1", "H53_2", "H53_2b"), ({"cumple": bool(x)} for x in caso))), com)
            self.assertEqual((r["punto"], r["fuente_elegida"]), (punto, f), caso)
            self.assertEqual(r["por_comunidad"], {"Andalucia": f, "Extremadura": "R0"}, caso)
            self.assertEqual(bool(r["avisos"]), caso == (1, 0, 0))


class Riego(unittest.TestCase):
    def test_misma_lluvia_mismo_riego_y_huecos(self):
        cal = D.calendario()
        rng = np.random.default_rng(3)
        p = pd.Series(rng.gamma(0.2, 10, len(cal)) * (rng.random(len(cal)) < 0.3), index=cal)
        siar = pd.DataFrame({"E": p, "V": p * 0.5}, index=cal)
        siar.loc["2021-01-01":"2021-02-20", "E"] = np.nan            # 51 dias sin verdad: 2021 no vale
        siar.loc["2022-05-01":"2022-05-10", "E"] = np.nan            # 10 dias: 2022 vale
        d = pd.DataFrame({"station_code": "E", "date": cal, "verdad": siar.E.to_numpy(), "R0": 0.0,
                          "R2": siar.E.fillna(77).to_numpy(), "R4": siar.E.fillna(77).to_numpy(), "R4_lunes": siar.E.fillna(77).to_numpy()})
        d.loc[d.date.between("2023-03-01", "2023-03-25"), "R4"] = np.nan        # 25 dias rellenos: R4 no vale en 2023
        u = C.riego(d, pd.DataFrame({"E": 4.0}, index=cal), siar, {"E": (37.0, -5.0), "V": (37.1, -5.0)})
        self.assertTrue((u[u.fuente.isin(["R2", "R4"])].e.abs() < 1e-12).all())   # los dias sin verdad no cuentan contra nadie
        self.assertTrue((u[(u.fuente == "R0") & (u.crop == "cesped")].e > 0).all())  # sin lluvia se riega de mas
        val = u.groupby(["fuente", "year"]).valida.all()
        self.assertFalse(val["R2", 2021])
        self.assertTrue(val["R2", 2022] and val["R2", 2023])
        self.assertFalse(val["R4", 2023])
        c = C.comparar_riego(u, "R4", "R0")
        self.assertEqual(set(c.n_unidades), {4})                      # 2020, 2022, 2024 y 2025
        self.assertTrue((c.mejora_puntos > 0).all())

    def test_h53_3(self):
        f = lambda v: C.h53_3(pd.DataFrame({"crop": list("abcdef"), "mejora_puntos": v, "ic_lo": 0.0, "ic_hi": 9.0}))["cumple"]  # noqa: E731
        self.assertTrue(f([2, 2, 2, 2, 0, 0]))
        self.assertFalse(f([2, 2, 2, 1.99, 1.9, -1]))


class MundosInventados(unittest.TestCase):
    """Cuatro mundos en los que se sabe que debe salir, de los ficheros a la decision, y la segunda cuenta."""

    def correr(self, escenario):
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()) as s:
            c = Path(t) / "x"
            atascado = inventado.escribir(c, escenario, n_est=16)
            out = RUN.ejecutar(RUN.Rutas.en(c), f"inventado: {escenario}")
            self.assertEqual(VER.main(["--dir", str(c)]), 0, s.getvalue())
            quitados = pd.read_csv(c / "results/meses_quitados.csv")
            self.assertIn("DATOS INVENTADOS", (c / "results/resumen.md").read_text(encoding="utf-8"))
            self.assertIn(atascado, set(zip(quitados.station_code, quitados.mes)))
        return out

    def test_gana_siar_mas_aemet(self):
        r = self.correr("gana_R4")["regla"]
        self.assertEqual((r["punto"], set(r["por_comunidad"].values())), (1, {"R4"}))

    def test_aemet_no_aporta(self):
        r = self.correr("gana_R2")["regla"]
        self.assertEqual((r["punto"], r["fuente_elegida"]), (2, "R2"))

    def test_gana_open_meteo(self):
        o = self.correr("gana_OM")
        self.assertEqual((o["regla"]["punto"], o["regla"]["fuente_elegida"]), (3, "R0"))
        self.assertFalse(o["hipotesis"]["H53_3"]["cumple"])

    def test_la_decision_es_por_comunidad(self):
        r = self.correr("OM_solo_en_Extremadura")["regla"]
        self.assertEqual(r["por_comunidad"], {"Andalucia": "R4", "Extremadura": "R0"})


class Controles(unittest.TestCase):
    def test_baleares(self):
        out = RUN.baleares()
        self.assertTrue(out["reproduce"], out)
        self.assertEqual(round(out["mae_R4"], 2), 3.62)

    def test_no_calcula_sin_todas_las_descargas(self):
        with mock.patch.object(RUN, "motivos_para_no_calcular", return_value=["faltan 3 trozos"]), \
                mock.patch.object(RUN, "ejecutar") as e, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(RUN.main(["real"]), 1)
            e.assert_not_called()

    def test_resultados_publicados(self):
        man = json.loads((D.RESULTS / "manifest.json").read_text(encoding="utf-8"))
        for f, h in man["resultados"].items():
            self.assertEqual(D.X05.sha256(D.RESULTS / f), h, f)
        for f, h in man["entradas"].items():
            self.assertEqual(D.X05.sha256(ROOT / f), h, f)
        with contextlib.redirect_stdout(io.StringIO()) as s:
            self.assertEqual(VER.main([]), 0, s.getvalue())          # la segunda cuenta, con los datos reales
        r = json.loads((D.RESULTS / "interpretation.json").read_text(encoding="utf-8"))
        self.assertEqual(r["regla"]["por_comunidad"], {"Andalucia": "R4", "Extremadura": "R4"})

    def test_et0_publicada(self):
        man = json.loads((D.DATA / "et0_pm.manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(man["output_sha256"], D.X05.sha256(D.ET0_CSV))
        self.assertEqual(set(D.leer_et0().columns), set(D.evaluadas()))


if __name__ == "__main__":
    unittest.main()
