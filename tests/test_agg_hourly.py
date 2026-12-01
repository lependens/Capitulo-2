import io
import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

try:
    import numpy as np  # noqa: F401
    import pandas as pd  # noqa: F401
    HAVE = True
except ImportError:
    HAVE = False


@unittest.skipUnless(HAVE, "numpy/pandas no instalados")
class FaoHorariaTests(unittest.TestCase):
    """FAO-56, ejemplo 19 (N'Diaye, Senegal: 16 grados 13' N, 16 grados 15' O, 8 m, 1 de octubre)."""

    @classmethod
    def setUpClass(cls):
        import agg_hourly
        cls.A = agg_hourly

    def test_ra_horaria(self):
        import pandas as pd
        # el ejemplo toma Lz = 15 grados: hora solar = 14,5 + (15 - 16,25)/15 + Sc. Desde UTC equivale a una longitud
        # de -1,25 grados con la hora de reloj como UTC.
        ra = self.A.ra_hourly(pd.DatetimeIndex(["2025-10-01 15:00"]), 16 + 13 / 60, -1.25)
        self.assertAlmostEqual(float(ra[0]), 3.543, delta=0.01)
        night = self.A.ra_hourly(pd.DatetimeIndex(["2025-10-01 03:00"]), 16.2, -16.25)
        self.assertEqual(float(night[0]), 0.0)

    def test_et0_horaria_de_dia_y_de_noche(self):
        import numpy as np
        e = self.A.e0
        # dia: T 38 C, HR 52 %, u2 3,3 m/s, Rs 2,450 MJ m-2 h-1, Ra 3,543 -> ET0 0,63 mm/h
        ea = 0.52 * float(e(38.0))
        td = 237.3 * np.log(ea / 0.6108) / (17.27 - np.log(ea / 0.6108))
        u10 = 3.3 / (4.87 / np.log(67.8 * 10 - 5.42))
        d = self.A.et0_hourly([38.0], [td], [u10], [2.450], [3.543], 8)
        self.assertAlmostEqual(float(d[0]), 0.63, delta=0.02)
        # noche: T 28 C, HR 90 %, u2 1,9, Rs 0 -> ET0 0,0 (Rs/Rso de la hora anterior con sol: 0,92)
        ea_n = 0.90 * float(e(28.0))
        tdn = 237.3 * np.log(ea_n / 0.6108) / (17.27 - np.log(ea_n / 0.6108))
        n = self.A.et0_hourly([38.0, 28.0], [td, tdn], [u10, 1.9 / 0.748], [2.450, 0.0], [3.543, 0.0], 8)
        self.assertAlmostEqual(float(n[1]), 0.0, delta=0.01)

    def test_dia_local_y_hr_a_hora_fija(self):
        import pandas as pd
        idx = pd.date_range("2024-07-01 00:00", "2024-07-03 23:00", freq="h")
        h = pd.DataFrame({"t2m": 293.15, "d2m": 283.15, "u10": 3.0, "v10": 4.0, "ssrd": 1e6, "tp": 0.001}, index=idx)
        d = self.A.daily_from_hourly(h, 39.5, 2.7, 10)
        full = d[d.n_hours == 24]
        self.assertIn("2024-07-02", full.index)
        r = full.loc["2024-07-02"]
        self.assertAlmostEqual(r.wind10_mean_ms, 5.0)
        self.assertAlmostEqual(r.shortwave_sum_mj_m2, 24.0)
        self.assertAlmostEqual(r.precip_mm, 24.0)
        self.assertAlmostEqual(r.rh12_pct, 100 * float(self.A.e0(10) / self.A.e0(20)), places=6)
        # dia de Open-Meteo = UTC+1 fijo: el 1 de julio empieza a las 23 UTC del 30 de junio, que no esta
        self.assertEqual(int(d.loc["2024-07-01"].n_hours), 23)

    def test_horas_esperadas_en_cambio_de_hora(self):
        self.assertEqual(list(self.A.expected_hours(["2024-03-31", "2024-07-01", "2024-10-27"])), [24, 24, 24])


@unittest.skipUnless(HAVE, "numpy/pandas no instalados")
class AltitudTests(unittest.TestCase):
    def test_correccion_de_altitud(self):
        import agg_hourly as A
        import pandas as pd
        h = pd.DataFrame({"t2m": [290.0], "d2m": [280.0]})
        c = A.altitude_correction(h, z_cell=0.0, z_station=100.0)
        self.assertAlmostEqual(float(c.t2m[0]), 290.0 - 0.65)
        self.assertAlmostEqual(float(c.d2m[0]), 280.0 - 0.65)


class ParseHorarioTests(unittest.TestCase):
    def test_zip_de_varios_csv(self):
        import fetch_era5_hourly as fe
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("wind.csv", "valid_time,u10,v10,latitude,longitude\n2024-07-01 00:00:00,1,2,39.0,1.4\n")
            z.writestr("t.csv", "valid_time,d2m,t2m,latitude,longitude\n2024-07-01 00:00:00,290,295,39.0,1.4\n")
        rows, grid = fe.parse_hourly(buf.getvalue())
        self.assertEqual(rows["2024-07-01 00:00:00"], {"u10": 1.0, "v10": 2.0, "d2m": 290.0, "t2m": 295.0})
        self.assertEqual(grid, {"grid_lat": 39.0, "grid_lon": 1.4})

    def test_columna_no_prevista_para(self):
        import fetch_era5_hourly as fe
        with self.assertRaises(ValueError):
            fe.parse_hourly(b"valid_time,i10fg,latitude,longitude\n2024-07-01 00:00:00,5,39,1.4\n")


if __name__ == "__main__":
    unittest.main()
