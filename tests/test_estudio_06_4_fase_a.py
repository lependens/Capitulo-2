"""Estudio 06.4, fase A: codigo del analisis con datos inventados (nunca con la PM ni las previsiones reales)."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn", "joblib"))

if HAVE:
    import numpy as np
    import pandas as pd
    from sklearn.ensemble import HistGradientBoostingRegressor
    spec = importlib.util.spec_from_file_location("estudio064_fase_a", ROOT / "studies/06_4_prevision_peninsula/fase_a.py")
    A = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(A)
    E = A.est


def rapido(X, y, Xp):
    m = HistGradientBoostingRegressor(max_iter=80, early_stopping=False, random_state=0, max_leaf_nodes=15)
    return A.lm.clip_negative(m.fit(X, y).predict(Xp))


def pocas():
    """Dos estaciones por grupo."""
    return sorted(A.estaciones().sort_index().groupby("grupo").head(2).index)


@unittest.skipUnless(HAVE, "requiere numpy, pandas y scikit-learn")
class EstadisticaTests(unittest.TestCase):
    def _w(self, ea, eb, n_est=8, dias=400, ruido=0.0, seed=0):
        rng = np.random.default_rng(seed)
        d1 = pd.date_range("2025-01-01", periods=dias).strftime("%Y-%m-%d")
        w = pd.DataFrame({"station_code": np.repeat([f"S{i}" for i in range(n_est)], dias), "d1": np.tile(d1, n_est)})
        w["pm"] = 20.0
        for m, e in (("HGB_PL", ea), ("RAW_AHC", eb), ("CLIMA", 4.0)):
            w[f"ae_{m}"] = np.abs(e + ruido * rng.normal(size=len(w)))
        w["mes"], w["semana"] = w.d1.str[:7], pd.to_datetime(w.d1).dt.strftime("%G-%V")
        return w

    def test_semana_exige_los_siete_horizontes_y_suma_bien(self):
        p = pd.DataFrame({"station_code": "S", "issue_date": ["2025-01-01"] * 7 + ["2025-01-02"] * 6,
                          "date": [f"2025-01-{i:02d}" for i in list(range(2, 9)) + list(range(3, 9))],
                          "lead_days": list(range(1, 8)) + list(range(1, 7)), "pm": 2.0, "M": 3.0})
        w = E.semanas(p, ["M"])
        self.assertEqual(len(w), 1)
        self.assertEqual((w.d1[0], w.pm[0], w.M[0], w.ae_M[0]), ("2025-01-02", 14.0, 21.0, 7.0))

    def test_delta_a_mano_y_reproducible(self):
        w = self._w(1.0, 3.0)
        c = E.comparar(w, "HGB_PL", "RAW_AHC", reps=200)
        self.assertAlmostEqual(c["delta_pts"], -10.0)
        self.assertAlmostEqual(c["delta_mm"], -2.0)
        for e in E.ESQUEMAS:                       # sin variacion, el IC es el propio delta
            np.testing.assert_allclose(c[e]["ic95"], [-10, -10])
        w = self._w(1.0, 3.0, ruido=1.0)
        self.assertEqual(E.comparar(w, "HGB_PL", "RAW_AHC", reps=200), E.comparar(w, "HGB_PL", "RAW_AHC", reps=200))

    def test_semana_de_red_ensancha_si_el_error_es_comun(self):
        w = self._w(2.0, 2.0)
        comun = pd.factorize(w.semana)[0]
        w["ae_HGB_PL"] = 2 + np.random.default_rng(3).normal(size=comun.max() + 1)[comun]
        c = E.comparar(w, "HGB_PL", "RAW_AHC", reps=500)
        ancho = {e: c[e]["ic95"][1] - c[e]["ic95"][0] for e in E.ESQUEMAS}
        self.assertGreater(ancho["semana_red"], 1.3 * ancho["estacion_mes"])

    def test_regla_literal_todas_las_ramas(self):
        def h(s1, s2, eq, delta=-1.0, ic=(-2, -.5)):
            return {"H64_1": {"solida": s1}, "H64_2": {"solida": s2},
                    "H64_3": {"cumple": eq, "comparacion": {"delta_pts": delta, "estacion_mes": {"ic95": list(ic)}}}}
        casos = [((False, False, True), 3, "CLIMA", 0), ((True, True, True), 2, "RAW_AHC", 0),
                 ((True, True, False), 1, "HGB_PL", 0), ((True, True, False, 6.0, (5, 7)), 1, "RAW_AHC", 0),
                 ((True, False, True), 2, "RAW_AHC", 1), ((True, True, False, -4.0, (-9, 1)), 1, "HGB_PL", 1)]
        for a, parte, sirve, avisos in casos:
            r = E.regla(h(*a))
            self.assertEqual((r["parte"], r["sirve"], len(r["avisos"])), (parte, sirve, avisos), a)

    def test_regla_de_servicio_adenda_1(self):
        def h(s1, s2, delta, red_hi=-.1):
            c = {"delta_pts": delta, **{e: {"ic95": [delta - 1, -.1], "ic90": [delta - 1, -.1]} for e in E.ESQUEMAS}}
            c["semana_red"] = {"ic95": [delta - 1, red_hi], "ic90": [delta - 1, red_hi]}
            return {"H64_1": {"solida": s1}, "H64_2": {"solida": s2}, "H64_3": {"cumple": True, "comparacion": c}}
        casos = [((True, True, -1.5), 1, "HGB_PL", 1.5),            # el umbral justo cuenta
                 ((True, True, -1.49), 2, "RAW_AHC", -1.49),        # gana, pero por poco
                 ((True, True, -4.0, .1), 2, "RAW_AHC", -4.0),      # diferencia grande sin solidez
                 ((True, True, 2.0, 3.0), 2, "RAW_AHC", 2.0),
                 ((True, False, -1.0), 3, "HGB_PL", 1.0),           # la sencilla no gana a la climatologia
                 ((False, True, -4.0), 3, "RAW_AHC", -4.0),
                 ((False, False, -4.0), 4, "CLIMA", None)]
        for a, punto, sirve, gana in casos:
            r = E.regla_servicio(h(*a))
            self.assertEqual((r["punto"], r["sirve"], r.get("puntos_ganados_frente_al_otro")), (punto, sirve, gana), a)
        self.assertEqual(E.regla_servicio(h(True, True, -4.0))["texto"],
                         "Se sirve HGB_PL con su error medido; gana 4,0 puntos de error frente a RAW_AHC.")
        self.assertEqual(E.regla(h(True, True, -4.0))["sirve"], "RAW_AHC")   # la original habria dicho lo contrario
        self.assertEqual(A.ADENDA1["umbral_practico_puntos"], 1.5)

    def test_solida_exige_los_tres_esquemas(self):
        c = {e: {"ic95": [-2, -1], "ic90": [-2, -1]} for e in E.ESQUEMAS}
        self.assertTrue(E.mejor(c)["solida"])
        c["semana_red"]["ic95"] = [-2, .1]
        self.assertTrue(E.mejor(c)["cumple"])
        self.assertFalse(E.mejor(c)["solida"])
        c["estacion_mes"]["ic90"] = [-5.1, -1]
        self.assertFalse(E.equivalente(c)["cumple"])


@unittest.skipUnless(HAVE, "requiere numpy, pandas y scikit-learn")
class CadenaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.t = Path(cls.tmp.name)
        cls.parche = mock.patch.object(A.R, "fit_predict", rapido)
        cls.parche.start()
        cls.pred, cls.res = {}, {}
        for caso in ("bueno", "inutil", "no_lineal"):
            A.simular(cls.t / caso, caso, pocas())
            cls.pred[caso] = A.predicciones(cls.t / caso, log=lambda *_: None)
            cls.res[caso], cls.tab = A.analizar(*cls.pred[caso], reps=300)

    @classmethod
    def tearDownClass(cls):
        cls.parche.stop()
        cls.tmp.cleanup()

    def test_recupera_la_verdad_de_cada_caso(self):
        for regla in ("regla_servicio", "regla_original"):
            self.assertEqual(self.res["bueno"][regla]["sirve"], "RAW_AHC")
            self.assertEqual(self.res["inutil"][regla]["sirve"], "CLIMA")
            self.assertFalse(self.res["inutil"][regla]["quitar_sin_error_conocido"])
            self.assertEqual(self.res["no_lineal"][regla]["sirve"], "HGB_PL")
        self.assertFalse(self.res["no_lineal"]["hipotesis"]["H64_3"]["cumple"])

    def test_cohorte_solo_test_y_misma_para_todos(self):
        te, _ = self.pred["bueno"]
        self.assertGreaterEqual(te.date.min(), "2025-01-01")
        self.assertLessEqual(te.date.max(), "2026-10-31")
        self.assertFalse(te[A.METODOS + ["pm"]].isna().any().any())
        self.assertFalse(te.duplicated(["station_code", "date", "lead_days"]).any())

    def _con_pm_cambiada(self, cambia):
        """Repite el caso `bueno` con la PM multiplicada por 3 donde diga `cambia`."""
        d = self.t / "fuga"
        d.mkdir(exist_ok=True)
        for f in (self.t / "bueno").glob("*.csv.gz"):
            if not f.name.startswith("reference"):
                (d / f.name).write_bytes(f.read_bytes())
        ref = pd.read_csv(self.t / "bueno/reference_ae.csv.gz")
        ref.loc[cambia(ref), "ET0_PM_FAO56_V1"] *= 3
        ref.to_csv(d / "reference_ae.csv.gz", index=False)
        return A.predicciones(d, log=lambda *_: None)[0]

    def test_sin_fuga_del_periodo_de_test(self):
        o, n = self.pred["bueno"][0], self._con_pm_cambiada(lambda r: r.date >= "2025-01-01")
        for m in ("CLIMA", "RAW", "RAW_AHC", "HGB_PL", "MSTAR_PREV"):
            np.testing.assert_array_equal(o[m], n[m], m)

    def test_sin_fuga_del_grupo_de_la_estacion(self):
        g = A.estaciones().grupo
        n = self._con_pm_cambiada(lambda r: (r.station_code.map(g) == 3) & (r.date >= "2017-01-01"))
        o = self.pred["bueno"][0]
        mio = (o.station_code.map(g) == 3).to_numpy()
        for m in ("HGB_PL", "RAW_AHC"):
            np.testing.assert_array_equal(o[m][mio], n[m][mio], m)
            self.assertFalse(np.array_equal(o[m][~mio], n[m][~mio]), m)   # el cambio si llega a los demas

    def test_persistencia_no_usa_la_propia_estacion_ni_el_dia_de_emision(self):
        o = self.pred["bueno"][0]
        s = o.station_code.iloc[0]
        n = self._con_pm_cambiada(lambda r: (r.station_code == s) & (r.date >= "2025-01-01"))
        np.testing.assert_array_equal(o.PERS_Dm1[o.station_code == s], n.PERS_Dm1[n.station_code == s])
        n = self._con_pm_cambiada(lambda r: r.date == "2025-06-10")
        cambia = o.date[~np.isclose(o.PERS_Dm1, n.PERS_Dm1)], o.issue_date[~np.isclose(o.PERS_Dm1, n.PERS_Dm1)]
        self.assertEqual(set(cambia[1]), {"2025-06-11"})

    def test_salida_marcada_y_no_dentro_del_estudio(self):
        with self.assertRaises(SystemExit):
            A.cmd_calcular(self.t / "bueno", A.HERE / "results/fase_a")
        A.cmd_calcular(self.t / "bueno", self.t / "out", reps=50)
        self.assertIn("SIMULADOS", (self.t / "out/tablas.md").read_text(encoding="utf-8"))
        self.assertTrue(json.loads((self.t / "out/interpretation.json").read_text())["procedencia"]["simulado"])

    def test_no_calcula_con_datos_reales_si_falta_descarga(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(A.dat, "pendientes", return_value=[1]):
            with self.assertRaisesRegex(SystemExit, "best_match: 1"):
                A.cmd_calcular(d, Path(d) / "out")

    def test_con_best_match_completo_no_espera_a_ifs(self):
        class Pasa(Exception):
            pass
        falta = {"previous_runs": [], "previous_runs_ifs025": [1]}
        limpio = mock.Mock(stdout="")
        with tempfile.TemporaryDirectory() as d, mock.patch.object(A.dat, "pendientes", side_effect=falta.get), \
                mock.patch.object(A.subprocess, "run", return_value=limpio), \
                mock.patch.object(A, "control", side_effect=Pasa):
            with self.assertRaises(Pasa):                      # pasa el bloqueo y llega al control de datos
                A.cmd_calcular(d, Path(d) / "out")

    def test_ifs_llega_despues_y_no_cambia_nada_mas(self):
        d, out = self.t / "sin_ifs", self.t / "out_ifs"
        d.mkdir()
        for f in (self.t / "bueno").iterdir():
            if "ifs025" not in f.name:
                (d / f.name).write_bytes(f.read_bytes())
        antes = A.cmd_calcular(d, out, reps=50)                # se calcula sin que exista la tabla de IFS
        self.assertEqual(antes["informativos"]["HGB_PL_IFS_vs_HGB_PL"], A.PENDIENTE_IFS)
        nombre = "openmeteo_previous_runs_ifs025.csv.gz"
        (d / nombre).write_bytes((self.t / "bueno" / nombre).read_bytes())
        A.cmd_anadir_ifs(d, out, reps=50)
        despues = json.loads((out / "interpretation.json").read_text(encoding="utf-8"))
        self.assertEqual(despues["informativos"].pop("HGB_PL_IFS_vs_HGB_PL")["b"], "HGB_PL")
        despues["procedencia"].pop("ifs")
        antes["informativos"].pop("HGB_PL_IFS_vs_HGB_PL")
        self.assertEqual(json.loads(json.dumps(antes)), despues)
        self.assertIn("HGB_PL_IFS", (out / "tablas.md").read_text(encoding="utf-8"))

    def test_de_crudo_a_tabla_y_gana_la_consulta_mas_reciente(self):
        from datetime import datetime
        from openmeteo_et0 import store
        V = ("et0_fao_evapotranspiration", "temperature_2m", "relative_humidity_2m", "wind_speed_10m",
             "shortwave_radiation", "precipitation")
        with tempfile.TemporaryDirectory() as d:
            for h, x in ((1, .1), (2, .2)):
                c = {"hourly": {"time": [f"2025-01-01T{i:02d}:00" for i in range(24)],
                                **{v + s: [x] * 24 for v in V for s in ["", "_previous_day1"]}}}
                store.save_raw("previous_runs", "AL01", f"t{h}", "u", json.dumps(c).encode(), raw_dir=Path(d),
                               now=datetime(2026, 1, 1, h))
            t = A.tabla_diaria("previous_runs", Path(d))
        self.assertEqual(t.lead_days.tolist(), [0, 1])
        self.assertTrue(np.allclose(t.et0_om_mm, 4.8))


if __name__ == "__main__":
    unittest.main()
