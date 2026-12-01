import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    import numpy as np  # noqa: F401
    import pandas  # noqa: F401
    HAVE = True
except ImportError:  # el workflow de tests no instala numpy/pandas
    HAVE = False


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@unittest.skipUnless(HAVE, "numpy/pandas no instalados")
class ParidadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = _load("estudio03_4_1_run", "studies/03_4_1_agera5_paridad/run.py")
        cls.thr = json.loads((ROOT / "config/thresholds_v3_4_1.json").read_text(encoding="utf-8"))

    def test_criterios_congelados_con_decisiones(self):
        self.assertTrue(self.thr["status"].startswith("CONGELADO"))
        self.assertIn("HR_media_AgERA5", self.thr["decisions"])

    def test_paridad_ocho_y_ocho_sin_viento_maximo(self):
        om, ag = self.R.feature_names("S0P_OM"), self.R.feature_names("S0P_AG")
        self.assertEqual(len(om), len(ag))
        self.assertEqual(om[8:], ag[8:])
        self.assertEqual([p[0] for p in self.thr["parity"]["pairs"].values()], om[:8])
        self.assertNotIn("wind10_max_ms", om)
        self.assertEqual(self.R.feature_names("S2P_AG")[-3:], ["TempMax", "TempMin", "HumedadMedia"])

    def test_hr_media_fao56(self):
        import numpy as np
        # T = 20 C -> e0 = 2,338 kPa (FAO-56, tabla 2.3); e_a = 1,169 kPa -> HR 50 %
        self.assertAlmostEqual(float(self.R.e0_kpa(20.0)), 2.338, places=3)
        self.assertAlmostEqual(float(self.R.rh_mean_ag(11.69, 20.0)), 50.0, delta=0.05)
        self.assertTrue(np.isfinite(self.R.rh_mean_ag(np.array([5.0, 20.0]), np.array([0.0, 25.0]))).all())


if __name__ == "__main__":
    unittest.main()
