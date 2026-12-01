import importlib.util
import sys
import unittest
from datetime import date, timedelta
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
class PmVectorizadaTests(unittest.TestCase):
    def test_coincide_con_pm_del_paquete(self):
        import numpy as np
        from openmeteo_et0.pm import et0_pm
        inf = _load("estudio03_4_informativo", "studies/03_4_agera5/informativo.py")
        rng = np.random.default_rng(1)
        for _ in range(200):
            tmin = rng.uniform(-3, 25)
            tmax = tmin + rng.uniform(1, 18)
            rhmax, rhmin = rng.uniform(60, 100), rng.uniform(10, 60)
            u2, rs, lat, alt = rng.uniform(0.2, 6), rng.uniform(1, 30), rng.uniform(36, 41), rng.uniform(0, 400)
            d = date(2021, 1, 1) + timedelta(days=int(rng.integers(0, 365)))
            ref = et0_pm(tmax, tmin, rhmax, rhmin, u2, rs, lat, alt, d.isoformat())
            got = inf.et0_pm_ea(np.array(tmax), np.array(tmin), inf.ea_from_rh(tmax, tmin, rhmax, rhmin),
                                np.array(u2), np.array(rs), np.array(lat), np.array(alt),
                                np.array(d.timetuple().tm_yday))
            self.assertAlmostEqual(float(got), ref, places=9)


@unittest.skipUnless(HAVE, "numpy/pandas no instalados")
class ModelosAgTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = _load("estudio03_4_run", "studies/03_4_agera5/run.py")
        cls.rep = _load("estudio03_4_report", "studies/03_4_agera5/report.py")

    def test_variables_del_json(self):
        f = self.R.feature_names("S0_AG")
        self.assertEqual(f[:6], ["et0_ag_mm", "tmax_ag_c", "tmin_ag_c", "rs_ag_mj_m2", "wind10_ag_ms", "vp_ag_hpa"])
        self.assertEqual(f[6:], ["doy_sin", "doy_cos", "Ra", "altitude_m"])
        self.assertEqual(self.R.feature_names("S2_AG")[-3:], ["TempMax", "TempMin", "HumedadMedia"])

    def test_ic_pareado_igual_que_loso_common(self):
        import numpy as np
        lc = self.R.lc
        rng = np.random.default_rng(3)
        ref = rng.uniform(0, 7, 500)
        a, b = ref + rng.normal(0, 0.4, 500), ref + rng.normal(0, 0.5, 500)
        bi = np.repeat(np.arange(25), 20)
        draws = lc.boot_draws(25)
        d0, lo, hi = lc.paired_delta_ci(a, b, ref, bi, draws)
        e0, elo, ehi, lo9, hi9 = self.rep.paired_ci(a, b, ref, bi, draws)
        self.assertAlmostEqual(d0, e0, places=12)
        self.assertAlmostEqual(lo, elo, places=12)
        self.assertAlmostEqual(hi, ehi, places=12)
        self.assertTrue(lo <= lo9 <= hi9 <= hi)


if __name__ == "__main__":
    unittest.main()
