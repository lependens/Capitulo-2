"""Estudio 04, fase A: producto previous_runs (peticion y agregacion diaria por horizonte)."""
import json
import unittest

from openmeteo_et0 import client, normalize
from openmeteo_et0.stations import Station

ST = Station("IB01", "x", 39.01, 1.4397, 120)


def body(days=2, missing=None):
    times = [f"2025-07-0{d + 1}T{h:02d}:00" for d in range(days) for h in range(24)]
    h = {"time": times}
    for lead in range(8):
        suf = "" if lead == 0 else f"_previous_day{lead}"
        h["et0_fao_evapotranspiration" + suf] = [0.25 + 0.01 * lead] * len(times)
        h["temperature_2m" + suf] = [20 + (i % 24) / 2 for i in range(len(times))]
        h["relative_humidity_2m" + suf] = [50 + (i % 24) for i in range(len(times))]
        h["wind_speed_10m" + suf] = [3.0] * len(times)
        h["shortwave_radiation" + suf] = [250.0] * len(times)
        h["precipitation" + suf] = [0.1] * len(times)
    if missing:
        h[missing][5] = None
    return json.dumps({"elevation": 120.0, "hourly": h}).encode()


class PreviousRuns(unittest.TestCase):
    def test_parametros(self):
        p = client.build_params("previous_runs_ifs025", ST, start="2024-01-01", end="2024-12-31")
        self.assertNotIn("daily", p)
        self.assertEqual(p["models"], "ecmwf_ifs025")
        hv = p["hourly"].split(",")
        self.assertIn("temperature_2m_previous_day7", hv)
        self.assertIn("et0_fao_evapotranspiration", hv)
        self.assertEqual(len(hv), 6 * 8)
        self.assertIn("previous-runs-api", client.build_url("previous_runs", p))
        # los productos existentes conservan su peticion
        self.assertIn("daily", client.build_params("archive", ST, start="2024-01-01", end="2024-01-02"))

    def test_agregacion(self):
        rows, elev = normalize.parse_previous_runs(body())
        self.assertEqual(elev, 120.0)
        self.assertEqual(len(rows), 2 * 8)
        r = rows[("2025-07-01", 3)]
        self.assertAlmostEqual(r["et0_om_mm"], 24 * 0.28)
        self.assertEqual((r["tmax_c"], r["tmin_c"]), (31.5, 20.0))
        self.assertAlmostEqual(r["shortwave_sum_mj_m2"], 24 * 250 * 0.0036)
        self.assertEqual((r["rh_max_pct"], r["rh_min_pct"]), (73, 50))
        self.assertAlmostEqual(r["precip_mm"], 2.4)

    def test_dia_incompleto_fuera(self):
        rows, _ = normalize.parse_previous_runs(body(missing="temperature_2m_previous_day2"))
        self.assertNotIn(("2025-07-01", 2), rows)
        self.assertIn(("2025-07-01", 1), rows)
        self.assertIn(("2025-07-02", 2), rows)


if __name__ == "__main__":
    unittest.main()
