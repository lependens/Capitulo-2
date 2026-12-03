"""Estudio 04, fase A: piezas de run.py (se omiten si faltan numpy/pandas/sklearn)."""
import importlib.util
import sys
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn"))
ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(HAVE, "faltan numpy/pandas/sklearn")
class Estudio04(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("estudio04_run", ROOT / "studies/04_prevision_et0/run.py")
        cls.r = importlib.util.module_from_spec(spec)
        sys.modules["estudio04_run"] = cls.r
        spec.loader.exec_module(cls.r)

    def test_periodo_antes_de_fase_b(self):
        self.assertLess(self.r.PERIOD[1], self.r.PHASE_B_START)
        self.assertEqual(self.r.LEADS, list(range(1, 8)))

    def test_idw_y_climatologia(self):
        import pandas as pd
        pmw = pd.DataFrame({"A": [1.0, 2.0], "B": [3.0, None]}, index=["2010-01-01", "2010-01-02"])
        dist = {("T", "A"): 1.0, ("T", "B"): 1.0}
        self.assertAlmostEqual(self.r.idw_value(pmw, "2010-01-01", "T", ["A", "B"], dist), 2.0)
        self.assertAlmostEqual(self.r.idw_value(pmw, "2010-01-02", "T", ["A", "B"], dist), 2.0)
        self.assertTrue(pd.isna(self.r.idw_value(pmw, "2011-01-01", "T", ["A"], dist)))
        clim = self.r.climatology(pmw, ["A", "B"])
        self.assertAlmostEqual(clim[1], 2.0)  # media de 1, 3 y 2 (dias 1 y 2 dentro de +-15)

    def test_semanal_solo_emisiones_completas(self):
        import pandas as pd
        rows = []
        for issue, n in (("2025-01-01", 7), ("2025-01-02", 6)):
            for L in range(1, n + 1):
                rows.append({"station_code": "IB01", "issue_date": issue, "date": f"2025-01-{L + 2:02d}",
                             "lead_days": L, "pm": 1.0, **{m: 1.1 for m in self.r.METHODS}})
        wk, w = self.r.weekly(pd.DataFrame(rows))
        self.assertEqual(len(w), 1)
        self.assertAlmostEqual(float(wk.iloc[0].mae_mm), 0.7)


if __name__ == "__main__":
    unittest.main()
