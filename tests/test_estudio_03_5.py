"""Tests del estudio 03.5 (confirmacion en 2026).

Cubren: (a) el panel de 2026 se construye con los mismos pasos que loso_common.load_panel (comprobado con 2020-2025);
(b) la cohorte core_2026 reproduce common_core == 1 de V2 en 2020-2025; (c) el reajuste con los params guardados
reproduce las predicciones de 2020-2025 (<= 1e-6) para HGB-S0, HGB-S2, Valiantzas_S y un HGB-S0 anidado;
(d) la IDW de 2026 nunca usa la estacion evaluada (F1 y F2) y coincide con la de loso_common;
(e) bloques estacion-mes; (f) regla de interpretacion literal; (g) si ya hay celdas, todas pasaron el control.
"""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn"))
ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies/03_5_confirmacion_2026"
HAVE_DATA = (ROOT / "data/reference/reference_2004_2019.csv").exists()


def _load(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@unittest.skipUnless(HAVE and HAVE_DATA, "requiere numpy, pandas, scikit-learn y los datos")
class Study035Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = _load("estudio03_5_run", STUDY / "run.py")
        cls.lc, cls.nw = cls.r.lc, cls.r.nw
        cls.folds = {f["id"]: f for f in cls.lc.build_folds()}

    def test_thresholds_frozen(self):
        thr = json.loads((ROOT / "config/thresholds_v3_5.json").read_text(encoding="utf-8"))
        self.assertEqual(thr["status"], "CONGELADO")
        self.assertEqual(tuple(thr["periods"]["confirmation"]), ("2026-01-01", "2026-10-31"))
        self.assertEqual(self.r.TOL, 1e-6)

    def test_panel_builder_matches_load_panel_2020_2025(self):
        import numpy as np
        ref = [ROOT / "data/reference/reference_2020_2025.csv"]
        inp = [ROOT / "data/reference/siar_inputs_2020_2025.csv"]
        p = self.r.panel_from(ref, inp, self.r.OM_ARCHIVE, ("2020-01-01", "2025-12-31"))
        q = self.r.panel()
        q = q[q.date >= "2020-01-01"].reset_index(drop=True)
        self.assertEqual(len(p), len(q))
        cols = ["station_code", "date", "ET0_PM_FAO56_V1", "TempMax", "TempMin", "HumedadMedia", "Radiacion",
                "et0_om_mm", "rh_mean_pct", "wind10_mean_ms", "altitude_m", "doy", "Ra", "target_ok"]
        for c in cols:
            a, b = p[c].to_numpy(), q[c].to_numpy()
            if a.dtype.kind == "f":
                self.assertTrue(np.array_equal(a, b, equal_nan=True), c)
            else:
                self.assertTrue((a == b).all(), c)
        for scen in ("S0", "S2"):
            self.assertTrue(np.array_equal(self.r.r32.features(scen, p), self.r.r32.features(scen, q), equal_nan=True))

    def test_core_2026_reproduces_common_core(self):
        q = self.r.panel()
        q = q[q.period == "TEST"]
        self.assertTrue((self.r.core_2026(q).to_numpy() == (q.common_core == 1).to_numpy()).all())
        self.assertEqual(int(self.r.core_2026(q).sum()), 19251)

    def test_refit_reproduces_saved_predictions(self):
        import numpy as np
        f = self.folds["F1_IB03"]
        for model in ("HGB-S0", "HGB-S2", "Valiantzas_S", "anidado_IB05"):
            src = self.r.read_cell(self.r.source_cell(f["id"], model))
            dev, X, test, Xt = self.r.training(f, model)
            self.assertEqual(len(dev), src["n_train"], model)
            self.assertEqual(list(test.date), src["date"], model)
            p, _ = self.r.lm.clip_negative(self.r.lm._fit_predict_simple(
                "HGB", src["params"], X, dev.ET0_PM_FAO56_V1.to_numpy(), Xt))
            self.assertLessEqual(float(np.abs(p - np.array(src["pred"])).max()), self.r.TOL, model)

    def test_nested_training_excludes_station_and_test(self):
        f = self.folds["F2_Ibiza"]
        for s in f["train"][:2]:
            tr, _, pr, _ = self.r.training(f, f"anidado_{s}")
            self.assertNotIn(s, set(tr.station_code))
            self.assertFalse(set(tr.station_code) & set(f["test"]))
            self.assertEqual(set(pr.station_code), {s})

    def test_idw_2026_never_uses_evaluated_station(self):
        import numpy as np
        import pandas as pd
        dist = self.lc.distances()
        dates = ["2026-03-01", "2026-03-02"]
        for fid in ("F1_IB05", "F2_Ibiza", "F2_Mallorca_informativo"):
            f = self.folds[fid]
            pm = pd.DataFrame(1.0, index=dates, columns=self.lc.STATIONS)
            pm[f["test"]] = 1000.0                           # si la estacion evaluada entrara, se notaria
            rows = pd.DataFrame({"station_code": [s for s in f["test"] for _ in dates],
                                 "date": dates * len(f["test"])})
            net = self.r.nw.network_features(rows.station_code.to_numpy(), rows.date.to_numpy(), f["train"], pm, dist)
            self.assertTrue(np.allclose(net.IDW_PM.to_numpy(), 1.0), fid)
            self.assertTrue((net.n_pool.to_numpy() == len(f["train"])).all(), fid)
            # dia anterior: tambien sin la evaluada
            rep = _load("estudio03_5_report", STUDY / "report.py")
            pm.loc["2026-02-28"] = 1.0
            pm.loc["2026-02-28", f["test"]] = 1000.0
            nety = rep.network_2026(rows, f["train"], pm.sort_index(), days_back=1)
            self.assertTrue(np.allclose(nety.IDW_PM.to_numpy(), 1.0), fid)

    def test_idw_network_equals_loso_common_on_2025(self):
        import numpy as np
        q = self.r.panel()
        q = q[(q.date >= "2025-06-01") & (q.date <= "2025-06-30") & q.target_ok]
        f = self.folds["F1_IB08"]
        te = q[q.station_code.isin(f["test"])].reset_index(drop=True)
        _, idw, _ = self.lc.pm_nearest_and_idw(q, te, f["train"], self.lc.distances())
        net = self.nw.network_features(te.station_code.to_numpy(), te.date.to_numpy(), f["train"],
                                       self.nw.pm_wide(q), self.lc.distances())
        self.assertTrue(np.allclose(net.IDW_PM.to_numpy(), idw, atol=1e-12))

    def test_month_blocks(self):
        import pandas as pd
        rep = _load("estudio03_5_report", STUDY / "report.py")
        st = [s for s in self.lc.STATIONS for _ in range(10)]
        dates = [f"2026-{m:02d}-15" for _ in self.lc.STATIONS for m in range(1, 11)]
        bi, uniq = rep.block_index_month(pd.Series(st), pd.Series(dates))
        self.assertEqual(len(uniq), 90)

    def test_interpretation_rule_literal(self):
        import pandas as pd
        rep = _load("estudio03_5_report", STUDY / "report.py")

        def pc(d1, hi1, d2, hi2, d3=-0.01, hi3=-0.001):
            rows = []
            for (a, b), (d, hi) in {(rep.MS0, rep.HGB_S0): (d1, hi1), (rep.MS0, rep.IDW): (d2, hi2),
                                    (rep.MS2, rep.HGB_S2): (d3, hi3), (rep.S0_HF, rep.HGB_S0): (0.02, 0.03),
                                    (rep.MS0_AYER, rep.MS0): (0.01, 0.02),
                                    (rep.MS0_AYER, rep.HGB_S0): (0.0, 0.01)}.items():
                rows.append({"scope": "F1", "A": a, "B": b, "n": 100, "rmse_A": 0.4, "rmse_B": 0.4,
                             "delta_rmse": d, "ci95_lo": d - 0.02, "ci95_hi": hi, "ci90_lo": d - 0.01,
                             "ci90_hi": hi})
            return pd.DataFrame(rows)

        glob = pd.DataFrame({"scope": "F1", "method": [rep.HGB_S0, rep.IDW], "rmse": [0.45, 0.56]})
        out = rep.interpretation(pc(-0.06, -0.03, -0.07, -0.02), glob)
        self.assertEqual(out["media_S0"]["caso"], 1)
        self.assertIn("interes practico", out["media_S0"]["decision"])
        self.assertTrue(out["C4_estabilidad"]["cambio_de_regimen"])            # IDW 0,56 frente a 0,434
        out = rep.interpretation(pc(-0.03, -0.01, -0.02, -0.005), glob)
        self.assertEqual(out["media_S0"]["caso"], 1)
        self.assertNotIn("interes practico", out["media_S0"]["decision"])
        self.assertEqual(rep.interpretation(pc(-0.03, -0.01, -0.02, 0.01), glob)["media_S0"]["caso"], 2)
        self.assertEqual(rep.interpretation(pc(-0.03, 0.01, 0.02, 0.04), glob)["media_S0"]["caso"], 3)
        self.assertFalse(rep.interpretation(pc(-0.03, 0.01, 0.02, 0.04, -0.01, 0.002), glob)
                         ["media_S2_termohigrometro"]["C3"])
        self.assertEqual(out["O2"]["resultado"], "se puede usar el modelo de archive con datos recientes")

    def test_saved_cells_passed_the_check(self):
        cells = sorted(self.r.CELLS.glob("*.json.gz")) if self.r.CELLS.exists() else []
        if not cells:
            self.skipTest("aun no hay celdas")
        self.assertEqual(len(cells), len(self.r.all_cells()))
        for p in cells:
            c = self.r.read_cell(p)
            self.assertTrue(c["check_passed"], p.name)
            self.assertLessEqual(c["check_max_abs_diff"], self.r.TOL, p.name)


if __name__ == "__main__":
    unittest.main()
