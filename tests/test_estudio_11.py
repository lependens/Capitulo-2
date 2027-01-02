"""Estudio 11: catalogo, coordenadas, lista, turno y presupuesto de Open-Meteo, regla y cuentas con datos inventados.
No lee PM ni entradas SIAR de Aragon."""
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S11 = ROOT / "studies/11_aragon"
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import client, store, utm  # noqa: E402


def cargar(nombre):
    key = f"e11_{nombre}"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, S11 / f"{nombre}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


datos, lista, ref = cargar("datos"), cargar("lista"), cargar("referencia")
om = cargar("openmeteo")
HAY_CALCULO = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn", "joblib"))


class Catalogo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = datos.cat06.load_raw()[0]
        cls.filas = datos.d10.filas(cls.body, datos.REGIONS, datos.d10.FECHAS_A)

    def test_el_publicado_sale_del_catalogo_guardado(self):
        self.assertEqual([{k: str(v) for k, v in r.items()} for r in self.filas], datos.leer(datos.CATALOGO_ALL))
        cand = [r for r in self.filas if r["prefiltro"]]
        self.assertEqual(len(cand), datos.N_CANDIDATAS)
        self.assertIn("HU11", {r["station_code"] for r in cand})
        self.assertEqual({r["station_code"].rstrip("0123456789") for r in self.filas}, {"HU", "TE", "Z"})

    def test_grados_frente_a_utm_en_todas(self):
        reg = {r["Codigo"].strip().upper(): r for r in datos.cat06.records(self.body)}
        lejos = set()
        for r in datos.leer(datos.CATALOGO_ALL):
            c = r["station_code"]
            u = utm.a_grados(float(reg[c]["XUTM"]), float(reg[c]["YUTM"]), int(reg[c]["Huso"]))
            grados = datos.cat06.dms(reg[c]["Latitud"]), datos.cat06.dms(reg[c]["Longitud"])
            if utm.distancia_km(*grados, *u) > utm.UMBRAL_KM:
                lejos.add(c)
            usado = float(r["latitude_deg"]), float(r["longitude_deg_derived"])
            self.assertLessEqual(utm.distancia_km(*usado, *u), utm.UMBRAL_KM, c)
        self.assertEqual(lejos, {"HU04", "HU06"})


class Lista(unittest.TestCase):
    CAT = [{"station_code": c, "region": "ARA", "name": n} for c, n in
           (("A", "a"), ("B", "b"), ("C", "c"), ("D", "d bajo plástico"), ("E", "e"))]
    QA = [{"station_code": c, "qa_status": q} for c, q in
          (("A", "PASS"), ("B", "PASS"), ("C", "FAIL"), ("D", "PASS"))]
    CONTEOS = [{"station_code": c, "year": y, "dias_pm_validos": n} for c, y, n in
               [(c, y, 300) for c in "ACD" for y in (2020, 2021, 2022)]
               + [("B", 2020, 300), ("B", 2021, 300), ("B", 2022, 299), ("B", 2019, 365), ("B", 2026, 304)]]

    def test_regla_y_motivos(self):
        self.assertEqual([r["station_code"] for r in lista.incluidas(self.CAT, self.CONTEOS, self.QA)], ["A"])
        m = lista.motivos(self.CAT, self.CONTEOS, self.QA)
        self.assertEqual(m, {"B": "2 anios con >= 300 dias en 2020-2025", "C": "QA FAIL", "D": "bajo plastico",
                             "E": "QA AUSENTE"})

    def test_la_lista_publicada_cuadra_con_su_manifiesto(self):
        man = json.loads((S11 / "data/lista.manifest.json").read_text(encoding="utf-8"))
        for n, h in man["sha256"].items():
            self.assertEqual(lista.l06.sha256(S11 / "data" / n), h, n)
        inc = lista.incluidas(datos.leer(datos.CANDIDATAS), datos.leer(S11 / "data/conteos_pm_validos.csv"),
                              datos.leer(S11 / "data/qa_automatico.csv"))
        self.assertEqual([{k: str(v) for k, v in r.items()} for r in inc],
                         datos.leer(S11 / "data/estaciones_incluidas.csv"))
        self.assertEqual(man["n_incluidas"], len(inc))


class Horas(unittest.TestCase):
    def test_cuenta_dias_con_horas_vacias(self):
        vacio = dict.fromkeys(ref.HORAS, "1200")
        filas = [{**vacio, "Estacion": "A", "Fecha": "2020-01-01", "HorMinHumMax": ""},
                 {**vacio, "Estacion": "A", "Fecha": "2020-01-02"},
                 {**vacio, "Estacion": "A", "Fecha": "2019-01-01", "HorMinHumMax": ""}]
        r = ref.contar_horas(filas, {("A", "2020-01-01")})
        self.assertEqual((r["con_hora_vacia"]["dias_estacion"], r["con_hora_vacia"]["sin_pm_valida"]), (1, 0))
        self.assertEqual((r["sin_hora_vacia"]["dias_estacion"], r["sin_hora_vacia"]["sin_pm_valida"]), (1, 1))



class Descarga11(unittest.TestCase):
    def llenar(self, raw, producto, trozos):
        for st, a, b in trozos:
            p = client.build_params(producto, st, start=a, end=b)
            store.save_raw(producto, st.code, f"{a}_{b}", client.build_url(producto, p), b"{}", raw)

    def test_solo_baja_cuando_no_queda_nada_delante(self):
        o10, o53, d4 = om.O10, om.O10.O53, om.D4
        d53 = o53.D4                                  # copia del 05.3, con sus propios periodos
        with tempfile.TemporaryDirectory() as t:
            r, r10, r4, r53 = (Path(t) / x for x in ("r", "r10", "r4", "r53"))
            for x in (r, r10, r4, r53):
                x.mkdir()
            delante = {"raw10": r10, "raw064": r4, "raw053": r53}
            self.assertEqual(om.turno(r, **delante)[0], "")
            for p in o53.DEL_064:
                self.llenar(r4, p, d53.trozos(p))
            self.llenar(r53, o53.PRODUCTO, d53.trozos(o53.PRODUCTO))
            self.llenar(r10, "archive", d4.trozos("archive", o10.CATALOGOS["archive"]))
            prev = d4.trozos("previous_runs", o10.CATALOGOS["previous_runs"])
            self.llenar(r10, "previous_runs", prev[:-1])
            producto, porque = om.turno(r, **delante)                    # le falta un trozo a la parte C del 10
            self.assertEqual((producto, "1 trozos" in porque), ("", True))
            self.llenar(r10, "previous_runs", prev[-1:])
            self.assertEqual(om.turno(r, **delante)[0], "archive")
            mios = om.pendientes(r)
            self.assertEqual({s.code[:1] for s, _, _ in mios}, {"H", "T", "Z"})
            self.assertEqual(len({s.code for s, _, _ in mios}), 48)
            self.assertEqual(om.delante_del_ifs(r, autorizada=Path(t), **delante), len(mios))   # el ifs espera al 11
            self.llenar(r, om.PRODUCTO, mios)
            self.assertEqual(om.turno(r, **delante), ("", "todo descargado"))
            self.assertEqual(om.delante_del_ifs(r, autorizada=Path(t), **delante), 0)

    def test_presupuesto_descuenta_lo_de_todos(self):
        now = datetime.now(timezone.utc).replace(hour=23, minute=0, second=0, microsecond=0)
        with tempfile.TemporaryDirectory() as t:
            r, r10, r4, r53, r15 = (Path(t) / x for x in ("r", "r10", "r4", "r53", "r15"))
            for x in (r, r10, r4, r53, r15):
                x.mkdir()
            kw = {"now": now, "raw": r, "raw10": r10, "raw064": r4, "raw053": r53, "raw15": r15}
            antes = om.presupuesto(6500, 1e9, **kw)
            self.assertEqual(antes, 6500)
            for raw, producto, trozos in ((r, om.PRODUCTO, om.pendientes(r)), (r10, "archive", om.D4.trozos("archive", om.O10.CATALOGOS["archive"])),
                                          (r53, om.O10.O53.PRODUCTO, om.O10.O53.D4.trozos(om.O10.O53.PRODUCTO))):
                self.llenar(raw, producto, trozos[:1])
                despues = om.presupuesto(6500, 1e9, **kw)
                self.assertLess(despues, antes)
                antes = despues

    def test_el_tope_es_el_vigente_del_10(self):
        texto = om.WORKFLOW_10.read_text(encoding="utf-8")
        for n in ("TOPE", "POR_HORA"):
            self.assertIn(f'{n}: "{om.vigente(n):g}"', texto)
        with self.assertRaises(SystemExit):
            om.vigente("NO_EXISTE")


@unittest.skipUnless(HAY_CALCULO, "numpy, pandas, scikit-learn o joblib no instalados")
class Calculo11(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy
        import pandas
        cls.np, cls.pd, cls.e11 = numpy, pandas, cargar("run")

    def inventado(self, n=24, dias=364 * 2):
        """MSTAR mejora a OM en todas; MEDIA e IDW empatan salvo en dos estaciones que tiran de MEDIA."""
        np, pd = self.np, self.pd
        rng = np.random.default_rng(3)
        fechas = pd.date_range("2020-01-06", periods=dias).strftime("%Y-%m-%d")
        filas = []
        for i in range(n):
            pm = 3 + rng.normal(0, .3, dias)
            s = 1 if i % 2 else -1
            idw = pm * (1 + s * .08)
            media = pm * (1 + s * (.02 if i < 2 else .0801))
            d = pd.DataFrame({"station_code": f"X{i:02d}", "date": fechas, "pm": pm, "OM": pm * 1.14,
                              "MSTAR": pm * 1.09, "IDW": idw, "MEDIA": media,
                              "altitude_m": 100 if i < 4 else 300, "tercio": self.e11.TERCIOS[i % 3]})
            for m in self.e11.METHODS:
                if m not in d:
                    d[m] = d.MSTAR
            filas.append(d)
        return pd.concat(filas, ignore_index=True)

    def test_regla_y_franjas(self):
        x = self.e11.analizar(self.inventado())
        self.assertTrue(x["H11_1"]["cumple"] and x["H11_2"]["cumple"])
        self.assertAlmostEqual(x["mae_semanal_pct"]["MSTAR"], 9.0)
        self.assertEqual(x["regla"]["estado"], "comprobada")
        self.assertIn("menos de 5 estaciones", x["A5_altitud"]["0-200 m"]["motivos"])
        self.assertFalse(x["A5_altitud"]["200-500 m"]["sin_error_conocido"])
        self.assertEqual(x["A5_altitud"][">= 800 m"]["n_estaciones"], 0)
        self.assertTrue(x["A5_altitud"][">= 800 m"]["sin_error_conocido"])

    def test_franja_sin_mejora_o_por_encima_del_15(self):
        d = self.inventado()
        d["f"] = "a"
        d.loc[d.station_code < "X06", "f"] = "b"
        d.loc[d.f == "b", "MSTAR"] = d.pm * 1.2
        f = self.e11.franjas(d, "f", ["a", "b"], "MSTAR")
        self.assertFalse(f["a"]["sin_error_conocido"])
        self.assertEqual(f["b"]["motivos"], ["M* no mejora a Open-Meteo", "error por encima del 15 %"])

    def test_a6_solo_si_el_tercio_tiene_error_conocido_y_supera_en_2(self):
        k = self.e11.TERCIOS[-1]
        caso = lambda e, sin=False: self.e11.a6({k: {"sin_error_conocido": sin, "MEDIA": e}}, 9.0,  # noqa: E731
                                                "MEDIA")["anunciar_el_tercio_mas_ventoso"]
        self.assertEqual([caso(11.01), caso(11.0), caso(12.0, sin=True)], [True, False, False])

    def test_influencia_encuentra_la_pareja_que_sostiene_un_veredicto(self):
        d = self.inventado()
        self.assertTrue(self.e11.analizar(d)["H11_3"]["cumple"] is False)
        d.loc[d.station_code.isin(["X00", "X01"]), "MEDIA"] = d.pm
        inf = self.e11.influencia(d)
        self.assertEqual(inf["pareja_mas_influyente"]["H11_3"]["estaciones"], ["X00", "X01"])
        self.assertEqual(inf["cambian"]["H11_1"], {"solas": {"n": 0, "ejemplos": []},
                                                   "parejas": {"n": 0, "ejemplos": []}})

    def test_quitar_cada_anio(self):
        q = self.e11.quitando_cada_anio(self.inventado())
        self.assertEqual(sorted(q), ["2020", "2021"])
        self.assertTrue(all(v["H11_1"] for v in q.values()))

    def test_tercios_de_viento_sin_mirar_pm(self):
        np, pd = self.np, self.pd
        fechas = pd.date_range("2020-01-01", "2025-12-31").strftime("%Y-%m-%d")
        x = pd.concat([pd.DataFrame({"station_code": f"X{i}", "date": fechas, "wind10_mean_ms": float(i)})
                       for i in range(1, 7)], ignore_index=True)
        c = self.e11.cortes_de_viento(x, [f"X{i}" for i in range(1, 7)])
        np.testing.assert_allclose(c["cortes_ms"], [8 / 3, 13 / 3])
        self.assertEqual(c["n_por_tercio"], {"1": 2, "2": 2, "3": 2})
        with self.assertRaises(SystemExit):
            self.e11.cortes_de_viento(x.iloc[1:], [f"X{i}" for i in range(1, 7)])

    def test_la_pm_tiene_que_ser_la_de_la_lista(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "a.csv").write_bytes(b"1\n")
            man = Path(t) / "m.json"
            man.write_text(json.dumps({"pm_fuera_del_repo": {"a.csv": hashlib.sha256(b"1\n").hexdigest()}}))
            self.e11.comprobar_pm(t, man)
            (Path(t) / "a.csv").write_bytes(b"2\n")
            with self.assertRaises(SystemExit):
                self.e11.comprobar_pm(t, man)


if __name__ == "__main__":
    unittest.main()
