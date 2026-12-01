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


if __name__ == "__main__":
    unittest.main()
