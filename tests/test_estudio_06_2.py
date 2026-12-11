"""Estudio 06.2: interpoladores, seleccion, calibracion e intervalos con datos sinteticos."""
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn"))


def _load(name, rel):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@unittest.skipUnless(HAVE, "requiere numpy, pandas y scikit-learn")
class Estudio062Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.G = _load("estudio06_2_run", "studies/06_2_sesgo_sitio/run062.py")
        cls.I = _load("estudio06_2_informe", "studies/06_2_sesgo_sitio/informe062.py")

    def test_idw_exacto_y_media(self):
        import numpy as np
        xy = np.array([[0.0, 0.0], [10.0, 0.0]])
        v = np.array([1.0, 2.0])
        self.assertAlmostEqual(self.G.idw(xy, v, np.array([[5.0, 0.0]]))[0], 1.5)
        self.assertAlmostEqual(self.G.idw(xy, v, np.array([[0.0, 0.0]]))[0], 1.0, places=5)

    def test_kriging_recupera_campo_suave(self):
        import numpy as np
        rng = np.random.default_rng(0)
        xy = rng.uniform(0, 400, (80, 2))
        f = lambda p: 0.9 + 0.1 * np.sin(p[:, 0] / 120) + 0.05 * np.cos(p[:, 1] / 90)  # noqa: E731
        v = f(xy) + 0.005 * rng.normal(size=80)
        p = rng.uniform(50, 350, (20, 2))
        pred, _ = self.G.kriging(xy, v, p)
        self.assertLess(np.abs(pred - f(p)).mean(), 0.02)
        z = xy[:, :1] / 400
        pr = self.G.reg_kriging(xy, z, v + 0.3 * z[:, 0], p, p[:, :1] / 400)
        self.assertLess(np.abs(pr - (f(p) + 0.3 * p[:, 0] / 400)).mean(), 0.03)

    def test_eleccion_sencillo(self):
        self.assertEqual(self.G.choose({"K1_IDW": 9.1, "K2_KRIGING": 9.0, "K3_REGRESION_KRIGING": 8.7,
                                        "K4_MSTAR_RESIDUO": 8.95}), "K3_REGRESION_KRIGING")
        self.assertEqual(self.G.choose({"K1_IDW": 8.85, "K2_KRIGING": 8.7, "K3_REGRESION_KRIGING": 8.9,
                                        "K4_MSTAR_RESIDUO": 9.5}), "K1_IDW")

    def test_columnas_niveles(self):
        n1 = self.G.level_cols("N1_T")
        self.assertIn("TempMax", n1)
        self.assertNotIn("tmax_c", n1)
        self.assertIn("TempMedia", n1)
        self.assertIn("rh_mean_pct", n1)
        n3 = self.G.level_cols("N3_T_HR_RS")
        self.assertIn("Radiacion", n3)
        self.assertNotIn("shortwave_sum_mj_m2", n3)
        self.assertIn("et0_om_mm", n3)
        self.assertEqual(len(n3), len(self.G.M_COLS) + 1)

    def test_aplicar_superficie(self):
        import pandas as pd
        surf = pd.DataFrame({m: [1.0 + m / 100] for m in range(1, 13)}, index=["A"])
        d = pd.DataFrame({"station_code": ["A", "A"], "date": ["2020-01-15", "2020-07-01"],
                          "OM_crudo": [2.0, 5.0], "M": [1.0, 4.0]})
        self.assertAlmostEqual(self.G.apply_surface(d, "K1_IDW", surf)[1], 5.0 * 1.07)
        self.assertAlmostEqual(self.G.apply_surface(d, "K4_MSTAR_RESIDUO", surf)[0], 1.0 * 2.01)

    def test_calibracion(self):
        import numpy as np
        import pandas as pd
        self.assertEqual(str(self.I.first_monday_april(2024).date()), "2024-04-01")
        self.assertEqual(str(self.I.first_monday_april(2025).date()), "2025-04-07")
        dates = pd.date_range("2025-01-01", "2025-12-31")
        t = pd.DataFrame({"station_code": "A", "date": dates.strftime("%Y-%m-%d"), "M_estrella": 4.0,
                          "pm": 4.0 * 1.1})
        js, f = self.I.calibrated(t, 4)
        self.assertAlmostEqual(f.f.iloc[0], 1.1)
        self.assertTrue(np.allclose(js.M_cal_4, js.pm))
        self.assertTrue(pd.to_datetime(js.date).dt.month.between(6, 9).all())
        t2 = t.assign(pm=4.0 * 2.0)                     # recorte a 1,3
        self.assertAlmostEqual(self.I.calibration_factors(t2, 2).f.iloc[0], 1.3)
        t3 = t[t.date != "2025-04-10"]                  # semana incompleta: no entra
        self.assertTrue(np.isnan(self.I.calibration_factors(t3, 2).f.iloc[0]))

    def test_semana_mes_jueves_y_cobertura(self):
        import numpy as np
        import pandas as pd
        s = pd.Series(pd.PeriodIndex(["2025-06-30/2025-07-06"], freq="W-SUN"))
        self.assertEqual(int(self.I.week_month(s).iloc[0]), 7)     # jueves 3 de julio
        dates = pd.date_range("2025-01-06", "2025-12-28")
        rng = np.random.default_rng(1)
        t = pd.DataFrame({"station_code": "A", "date": dates.strftime("%Y-%m-%d"), "M_estrella": 4.0})
        t["pm"] = 4.0 * (1 + 0.05 * rng.normal(size=len(t)))
        q = pd.Series(1.0, index=range(1, 13))
        w = self.I.coverage(t, q)
        self.assertEqual(w.dentro.mean(), 1.0)
        w0 = self.I.coverage(t, pd.Series(0.0, index=range(1, 13)))
        self.assertEqual(w0.dentro.mean(), 0.0)


if __name__ == "__main__":
    unittest.main()
