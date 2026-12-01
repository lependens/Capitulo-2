import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from openmeteo_et0 import cli, client
from openmeteo_et0.stations import load_stations

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("catalogo06", ROOT / "studies/06_andalucia_extremadura/catalogo.py")
cat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cat)


def fake_catalog():
    return json.dumps({"datos": [
        {"Estacion": "Santa Eulalia", "Codigo": "IB01", "Termino": "x", "Longitud": "012623000E",
         "Latitud": "390036000N", "Altitud": 120, "Fecha_Instalacion": "2004-03-30T00:00:00", "Fecha_Baja": None},
        {"Estacion": "Huercal", "Codigo": "AL01", "Termino": "y", "Longitud": "022412500W",
         "Latitud": "365007000N", "Altitud": 20, "Fecha_Instalacion": "1999-12-31T23:00:00", "Fecha_Baja": None},
        {"Estacion": "Nueva", "Codigo": "SE20", "Termino": "z", "Longitud": "055900000W",
         "Latitud": "372300000N", "Altitud": 30, "Fecha_Instalacion": "2015-05-01T00:00:00", "Fecha_Baja": None},
        {"Estacion": "Cerrada", "Codigo": "BA05", "Termino": "w", "Longitud": "065800000W",
         "Latitud": "385300000N", "Altitud": 190, "Fecha_Instalacion": "2001-01-01T00:00:00",
         "Fecha_Baja": "2021-06-30T22:00:00"},
    ]}).encode()


class CatalogoTest(unittest.TestCase):
    def test_dms(self):
        self.assertAlmostEqual(cat.dms("390036000N"), 39.01, places=4)
        self.assertAlmostEqual(cat.dms("012623000E"), 1 + 26 / 60 + 23 / 3600, places=6)
        self.assertAlmostEqual(cat.dms("022412500W"), -(2 + 24 / 60 + 12.5 / 3600), places=6)
        with self.assertRaises(ValueError):
            cat.dms("39.01N")

    def test_build_rows_filters_regions_and_prefilter(self):
        rows = {r["station_code"]: r for r in cat.build_rows(fake_catalog())}
        self.assertEqual(sorted(rows), ["AL01", "BA05", "SE20"])  # IB01 fuera
        self.assertEqual(rows["AL01"]["region"], "Andalucia")
        self.assertEqual(rows["BA05"]["region"], "Extremadura")
        self.assertEqual(rows["AL01"]["fecha_instalacion"], "2000-01-01")  # 23:00 UTC = medianoche local
        self.assertEqual(rows["BA05"]["fecha_baja"], "2021-07-01")
        self.assertEqual(rows["AL01"]["prefiltro"], 1)
        self.assertEqual(rows["SE20"]["prefiltro"], 0)  # alta en 2015
        self.assertEqual(rows["BA05"]["prefiltro"], 0)  # baja en 2021

    def test_csv_loads_as_station_catalog(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.csv"
            cat.write_csv(p, cat.build_rows(fake_catalog()))
            st = {s.code: s for s in load_stations(p)}
            self.assertLess(st["AL01"].longitude, 0)
            self.assertEqual(st["BA05"].active_to, "2021-07-01")

    def test_prefilter_limits_are_the_inclusion_rule_bounds(self):
        from datetime import date
        # 8 anios completos de 300 dias caben justo: 2012 desde el 7 de marzo tiene 300 dias
        self.assertEqual((date(2012, 12, 31) - cat.LAST_INSTALL).days + 1, 300)
        self.assertEqual((cat.FIRST_BAJA - date(2022, 1, 1)).days + 1, 301)


class BackfillBudgetTest(unittest.TestCase):
    def test_weight_of_a_year(self):
        st = load_stations(codes=["IB02"])[0]
        p = client.build_params("archive", st, start="2024-01-01", end="2024-12-31")
        self.assertAlmostEqual(client.call_weight(p), 366 / 14)  # 7 variables < 10: factor 1 (cota conservadora)

    def test_budget_stops_without_failure_and_resumes(self):
        calls = []

        def fetcher(url):
            calls.append(url)
            return json.dumps({"daily": {"time": []}}).encode()

        with tempfile.TemporaryDirectory() as td:
            raw = Path(td)
            f = cli.run_backfill("archive", "2020-01-01", "2023-12-31", ["IB02"], raw_dir=raw, fetcher=fetcher,
                                 sleep=lambda s: None, max_weight=60)
            self.assertEqual(f, [])
            self.assertEqual(len(calls), 2)  # 2 x ~26,1 <= 60 < 3 x 26,1
            cli.run_backfill("archive", "2020-01-01", "2023-12-31", ["IB02"], raw_dir=raw, fetcher=fetcher,
                             sleep=lambda s: None, max_weight=60)
            self.assertEqual(len(calls), 4)

    def test_hourly_limit_waits(self):
        waits = []
        with tempfile.TemporaryDirectory() as td:
            cli.run_backfill("archive", "2020-01-01", "2022-12-31", ["IB02"], raw_dir=Path(td),
                             fetcher=lambda u: b'{"daily": {"time": []}}', sleep=waits.append,
                             hourly_weight=60, clock=lambda: 0.0)
        self.assertEqual(len([w for w in waits if w > 1000]), 1)

    def test_skips_years_outside_activity(self):
        calls = []
        with tempfile.TemporaryDirectory() as td:
            csvp = Path(td) / "c.csv"
            cat.write_csv(csvp, cat.build_rows(fake_catalog()))
            cli.run_backfill("archive", "2019-01-01", "2023-12-31", ["BA05"], raw_dir=Path(td) / "raw",
                             fetcher=lambda u: calls.append(u) or b'{"daily": {"time": []}}',
                             sleep=lambda s: None, stations_csv=csvp)
        self.assertEqual(len(calls), 3)  # 2019, 2020, 2021 (baja el 2021-07-01)


if __name__ == "__main__":
    unittest.main()
