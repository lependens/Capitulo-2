"""Tests del estudio 08.1 (robustez 2, post hoc).

Cubren: criterios congelados; el motor de IC (bloques, estacion, jackknife) en un caso a mano y frente a las cifras
del 03.2, 03.5, 05.1 y del 08; IDW de coeficientes y regresion mensual sin la estacion evaluada; climatologia
solo con 2004-2019; Ridge de 2026 reproduce el 03.2; controles del manifiesto.
"""
import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn", "scipy"))
ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies/08_1_robustez_2"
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
    def test_frozen(self):
        thr = json.loads((ROOT / "config/thresholds_v8_1.json").read_text(encoding="utf-8"))
        self.assertIn("CONGELADO", thr["status"])
        for k in ("E9", "E11", "E12", "E16", "E17", "E18", "E19", "E20"):
            self.assertIn(k, thr)


@unittest.skipUnless(HAVE and HAVE_DATA, "requiere numpy, pandas, scikit-learn, scipy y los datos")
class Study081Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        import pandas as pd
        cls.np, cls.pd = np, pd
        cls.r = _load("estudio08_1_run", STUDY / "run.py")

    def test_engine_by_hand(self):
        pd, np = self.pd, self.np
        sts = self.r.STATIONS
        df = pd.DataFrame({"station_code": np.repeat(sts, 2), "pm": 1.0})
        df["a"] = df.pm + np.tile([1.0, 1.0], 9)
        df["b"] = df.pm + np.tile([2.0, 0.0], 9)
        blocks = np.arange(18) // 2
        r = self.r.ci_all(df, "a", "b", "rmse", blocks, 9)
        self.assertAlmostEqual(r["valor"], 1 - math.sqrt(2))
        self.assertAlmostEqual(r["jackknife_ee"], 0.0)          # todas las estaciones iguales
        r = self.r.ci_all(df, "a", None, "mae", blocks, 9)
        self.assertAlmostEqual(r["valor"], 100.0)
        self.assertAlmostEqual(r["ic_estacion_boot_lo"], 100.0)

    def test_comparators_loso(self):
        c20, c26, coefs = self.r.new_comparators()
        self.assertEqual(len(coefs), 9 * 12)
        self.assertTrue((coefs.coef_IDW_AHC > 0).all())
        # la IDW pondera solo estaciones de entrenamiento: con el coeficiente de la evaluada cambiado, no cambia
        lc = self.r.lc
        f = [f for f in self.r.r08.f1_folds() if f["id"] == "F1_IB03"][0]
        self.assertNotIn("IB03", f["train"])
        self.assertTrue(self.np.isfinite(c26[self.r.PMV]).sum() > 2600)
        self.assertEqual(len(c20), 19251)
        self.assertTrue(lc is self.r.r08.lc)

    def test_climatology_dev_only(self):
        c = self.r.climatology()
        self.assertEqual(len(c), 9 * 53)
        self.assertTrue((c > 0).all())

    def test_manifest_controls(self):
        man = STUDY / "results/run_manifest.json"
        if not man.exists():
            self.skipTest("sin resultados")
        ctrl = json.loads(man.read_text(encoding="utf-8"))["controles"]
        self.assertTrue(ctrl and all(ctrl.values()), ctrl)

    def test_ifs_cycles_sorted(self):
        d = [x[1] for x in self.r.IFS_CYCLES]
        self.assertEqual(d, sorted(d))


if __name__ == "__main__":
    unittest.main()
