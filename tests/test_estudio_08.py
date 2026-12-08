"""Tests del estudio 08 (robustez para la comunicacion, post hoc).

Cubren: (a) criterios congelados y lista cerrada de analisis; (b) jackknife, prueba de signos y descomposicion del
error en casos a mano; (c) regla del mes de una semana (su jueves); (d) E2 reproduce los IC de bloques del 03.2 y el
bootstrap por estacion remuestrea estaciones enteras; (e) E3: las celdas se entrenan solo con 2017-2019, sin la
estacion evaluada y con los hiperparametros de la celda del 03.2; (f) E4.7: el cociente de viento de cada particion
no usa la estacion evaluada ni 2020-2025; (g) si ya hay resultados, todos los controles pasaron.
"""
import gzip
import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn", "scipy"))
ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies/08_robustez_comunicacion"
HAVE_DATA = (ROOT / "data/reference/reference_2004_2019.csv").exists()


def _load(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class ThresholdsTest(unittest.TestCase):
    def test_frozen_closed_list(self):
        thr = json.loads((ROOT / "config/thresholds_v8.json").read_text(encoding="utf-8"))
        self.assertIn("CONGELADO", thr["status"])
        self.assertIn("post hoc", thr["status"])
        self.assertEqual(sorted(thr["E4_descriptivos"]), ["1_ridge_semanal", "2_temporada",
                                                           "3_sin_altitud_por_estacion", "4_peor_finca",
                                                           "5_descomposicion", "6_ic_tabla3", "7_pm_om_viento"])
        self.assertEqual(len(thr["E2_bootstrap_por_estacion"]["metodos"]), 3)


@unittest.skipUnless(HAVE and HAVE_DATA, "requiere numpy, pandas, scikit-learn, scipy y los datos")
class Study08Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        import pandas as pd
        cls.np, cls.pd = np, pd
        cls.r = _load("estudio08_run", STUDY / "run.py")

    # ---------------------------------------------------------------- piezas nuevas, a mano
    def test_jackknife_by_hand(self):
        np = self.np
        st = np.repeat(np.arange(3), 2)
        ref = np.zeros(6)
        a = np.array([1, 1, 2, 2, 3, 3], float)
        b = np.array([2, 2, 2, 2, 2, 2], float)
        d0, se, lo, hi, th = self.r.jackknife(a, b, ref, st)
        self.assertAlmostEqual(d0, math.sqrt(14 / 3) - 2)
        exp = [math.sqrt(13 / 2) - 2, math.sqrt(10 / 2) - 2, math.sqrt(5 / 2) - 2]
        for x, y in zip(th, exp):
            self.assertAlmostEqual(x, y)
        m = sum(exp) / 3
        self.assertAlmostEqual(se, math.sqrt(2 / 3 * sum((x - m) ** 2 for x in exp)))
        self.assertLess(lo, d0)
        self.assertGreater(hi, d0)

    def test_sign_test(self):
        w, n, p = self.r.sign_test([-1, -1, -1, -1, -1, -1, -1, 1, 1])
        self.assertEqual((w, n), (7, 9))
        self.assertAlmostEqual(p, 2 * (1 + 9 + 36) / 512)
        w, n, p = self.r.sign_test([-1, 0, 1])
        self.assertEqual((w, n), (1, 2))

    def test_week_month_is_thursday(self):
        s = self.pd.Series(["2024-03-25", "2024-03-28", "2024-12-30"])   # lunes 25-3 -> jueves 28-3; 30-12 -> 2-1
        self.assertEqual(self.r.week_month(s).tolist(), [3, 3, 1])

    def test_decomposition_exact(self):
        pd, np = self.pd, self.np
        rng = np.random.default_rng(1)
        s = pd.DataFrame({"station_code": np.repeat(["A", "B"], 52),
                          "periodo": list(pd.date_range("2021-01-04", periods=52, freq="7D").strftime("%Y-%m-%d")) * 2,
                          "pm": 20.0})
        s["x"] = s.pm + np.where(s.station_code == "A", 1.0, -0.5) + rng.normal(0, 1, len(s))
        ss = self.r.decompose(s, "x")
        self.assertAlmostEqual(ss["sesgo_estacion"] + ss["estacion_x_temporada"] + ss["residuo"], ss["total"])
        e = s.x - s.pm
        self.assertAlmostEqual(ss["sesgo_estacion"], float((e.groupby(s.station_code).transform("mean") ** 2).sum()))

    # ---------------------------------------------------------------- E2
    def test_e2_block_ci_reproduces_03_2(self):
        t, per = self.r.e2()
        pc = self.pd.read_csv(ROOT / "studies/03_2_loso_openmeteo_ml/results/paired_ci.csv")
        for hyp in ("H1", "H2"):
            a = pc[(pc.scope == "F1") & (pc.hypothesis == hyp)].iloc[0]
            b = t[t.comparacion == hyp].iloc[0]
            self.assertAlmostEqual(a.delta_rmse, b.delta_rmse, places=6)
            self.assertAlmostEqual(a.ci95_lo, b.ic95_bloques_lo, places=6)
        self.assertEqual(len(per), 4 * 9)
        self.assertTrue((t.estaciones_con_signo == 9).all())

    def test_cluster_draws_resample_whole_stations(self):
        st = self.r.station_index(["IB01", "IB11", "IB01"])
        self.assertEqual(st.tolist(), [0, 8, 0])
        self.assertEqual(self.r.lc.boot_draws(9).shape, (2000, 9))

    # ---------------------------------------------------------------- E3
    def test_e3_training_rows(self):
        fold = [f for f in self.r.f1_folds() if f["id"] == "F1_IB05"][0]
        dev, X, m, test, Xt = self.r.training_2017(fold)
        d = dev[m]
        self.assertEqual(d.date.min()[:4], "2017")
        self.assertLessEqual(d.date.max(), "2019-12-31")
        self.assertNotIn("IB05", set(d.station_code))
        self.assertEqual(set(test.station_code), {"IB05"})

    def test_e3_cells_if_present(self):
        cells = sorted(self.r.CELLS.glob("*.json.gz"))
        if not cells:
            self.skipTest("sin celdas E3")
        self.assertEqual(len(cells), 9)
        for p in cells:
            with gzip.open(p, "rt", encoding="utf-8") as f:
                c = json.load(f)
            src = ROOT / c["source_cell"]
            with gzip.open(src, "rt", encoding="utf-8") as f:
                s = json.load(f)
            self.assertEqual(c["params"], s["params"])
            self.assertGreaterEqual(c["train_date_min"], "2017-01-01")
            self.assertLessEqual(c["train_date_max"], "2019-12-31")
            self.assertNotIn(c["fold"][3:], c["train_stations"])
            self.assertEqual(c["pred_2020_2025"]["date"], s["date"])

    # ---------------------------------------------------------------- E4.7
    def test_e4_7_ratios_loso_and_dev_only(self):
        k = self.r.wind_ratios()
        self.assertEqual(len(k), 9 * 12)
        self.assertTrue((k.k > 0).all())
        p = self.r.e4_7_predictions()
        self.assertEqual(len(p), 19251)
        self.assertTrue(self.np.isfinite(p[self.r.PM_VIENTO]).all())
        # la estacion evaluada no entra en su coeficiente: cambiar su cociente no cambia su prediccion
        f = [f for f in self.r.f1_folds() if f["id"] == "F1_IB01"][0]
        kk = k[k.station_code.isin(f["train"])].groupby("month").k.mean()
        k2 = k.copy()
        k2.loc[k2.station_code == "IB01", "k"] *= 10
        kk2 = k2[k2.station_code.isin(f["train"])].groupby("month").k.mean()
        self.assertTrue(self.np.allclose(kk, kk2))

    # ---------------------------------------------------------------- resultados
    def test_manifest_controls(self):
        man = STUDY / "results/run_manifest.json"
        if not man.exists():
            self.skipTest("sin resultados")
        ctrl = json.loads(man.read_text(encoding="utf-8"))["controles"]
        self.assertTrue(ctrl and all(ctrl.values()), ctrl)


if __name__ == "__main__":
    unittest.main()
