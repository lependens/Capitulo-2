import importlib.util
import math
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
    def test_adenda4_bajo_plastico(self):
        body = json.dumps({"datos": json.loads(fake_catalog())["datos"] + [
            {"Estacion": "Almonte BAJO  PLÁSTICO", "Codigo": "H103", "Termino": "a", "Longitud": "063100000W",
             "Latitud": "371500000N", "Altitud": 30, "Fecha_Instalacion": "2004-01-01T00:00:00", "Fecha_Baja": None},
            {"Estacion": "Plasticos del Sur", "Codigo": "H200", "Termino": "a", "Longitud": "063100000W",
             "Latitud": "371500000N", "Altitud": 30, "Fecha_Instalacion": "2004-01-01T00:00:00", "Fecha_Baja": None}]}).encode()
        codes = [r["station_code"] for r in cat.build_rows(body)]
        self.assertNotIn("H103", codes)
        self.assertIn("H200", codes)                      # solo «bajo plastico», no cualquier «plastico»
        self.assertEqual(cat.excluded_codes(body), ["H103"])

    def test_adenda4_real_catalog(self):
        body, _ = cat.load_raw()
        self.assertEqual(cat.excluded_codes(body), ["H102", "H103", "H104", "H105", "H106", "H107"])
        for f in ("catalogo_estaciones.csv", "catalogo_descarga.csv"):
            rows = list(__import__("csv").DictReader(open(ROOT / "studies/06_andalucia_extremadura/data" / f)))
            self.assertFalse({"H102", "H103"} & {r["station_code"] for r in rows}, f)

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
        self.assertEqual((cat.FIRST_BAJA - date(2022, 1, 1)).days + 1, 300)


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


spec2 = importlib.util.spec_from_file_location("descarga06", ROOT / "studies/06_andalucia_extremadura/descarga.py")
des = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(des)


class DescargaTest(unittest.TestCase):
    def test_pending_and_package(self):
        import tarfile
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            csvp = td / "c.csv"
            cat.write_csv(csvp, [r for r in cat.build_rows(fake_catalog()) if r["prefiltro"] == 1])
            raw = td / "raw"
            exp = des.expected_chunks(csvp, "2004-01-01", "2005-12-31")
            self.assertEqual(exp, [("AL01", "2004-01-01_2004-12-31"), ("AL01", "2005-01-01_2005-12-31")])
            self.assertEqual(len(des.pending(raw, csvp, start="2004-01-01", end="2005-12-31")), 2)
            before = des.present_files(raw) if raw.exists() else []
            cli.run_backfill("archive", "2004-01-01", "2004-12-31", raw_dir=raw, stations_csv=csvp,
                             fetcher=lambda u: b'{"daily": {"time": []}}', sleep=lambda s: None)
            self.assertEqual(len(des.pending(raw, csvp, start="2004-01-01", end="2005-12-31")), 1)
            assets = td / "assets.csv"
            n = des.package(before, td / "a.tar", "a.tar", raw_dir=raw, assets_csv=assets)
            self.assertEqual(n, 1)
            with tarfile.open(td / "a.tar") as t:
                self.assertTrue(t.getnames()[0].startswith("archive/AL01/2004-01-01_2004-12-31__"))
            self.assertEqual(des.check_assets(td, assets), [])
            (td / "a.tar").write_bytes(b"x")
            self.assertEqual(len(des.check_assets(td, assets)), 1)
            self.assertEqual(des.package(des.present_files(raw), td / "b.tar", "b.tar", raw_dir=raw,
                                         assets_csv=assets), 0)

    def test_tramo_ampliacion_despues_del_principal(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            csvp = td / "c.csv"
            cat.write_csv(csvp, [r for r in cat.build_rows(fake_catalog()) if r["prefiltro"] == 1])  # AL01 desde 2000
            raw = td / "raw"
            s, e, n = des.tramo_a_descargar(raw, csvp)
            self.assertEqual((s, e, n), ("2004-01-01", "2026-10-31", 23))
            fetch = lambda u: b'{"daily": {"time": []}}'  # noqa: E731
            cli.run_backfill("archive", s, e, raw_dir=raw, stations_csv=csvp, fetcher=fetch, sleep=lambda x: None)
            self.assertEqual(des.tramo_a_descargar(raw, csvp), ("2000-01-01", "2003-12-31", 4))
            cli.run_backfill("archive", "2000-01-01", "2003-12-31", raw_dir=raw, stations_csv=csvp, fetcher=fetch,
                             sleep=lambda x: None)
            self.assertEqual(des.tramo_a_descargar(raw, csvp)[2], 0)

    def test_real_catalog_regions(self):
        rows = list(__import__("csv").DictReader(open(ROOT / "studies/06_andalucia_extremadura/data/catalogo_estaciones.csv")))
        self.assertFalse(any(r["station_code"].startswith("HU") for r in rows))  # Huesca
        self.assertTrue(all(r["region"] in ("Andalucia", "Extremadura") for r in rows))
        for r in rows:
            self.assertTrue(35.9 < float(r["latitude_deg"]) < 40.6 and -7.6 < float(r["longitude_deg_derived"]) < -1.5,
                            r["station_code"])


class Agera5Test(unittest.TestCase):
    """La herramienta es la del 03.4 (tools/fetch_agera5.py); aqui solo el envoltorio paralelo del 06."""

    def test_variables_exist_in_cds_process(self):
        proc = json.loads((ROOT / "studies/06_andalucia_extremadura/data/agera5_cds/process_timeseries.json")
                          .read_text())
        allowed = set(proc["inputs"]["variable"]["schema"]["items"]["enum"])
        self.assertTrue(set(des.fa.VARIABLES) <= allowed)

    def test_parallel_fetch_with_failures_and_resume(self):
        import io as _io
        import zipfile as _zip
        buf = _io.BytesIO()
        with _zip.ZipFile(buf, "w") as z:
            z.writestr("a.csv", "valid_time,x\n2004-01-01,1\n")
        body = buf.getvalue()
        with tempfile.TemporaryDirectory() as td:
            csvp = Path(td) / "c.csv"
            cat.write_csv(csvp, cat.build_rows(fake_catalog()))
            raw = Path(td) / "raw"

            def retr(req):
                if req["location"]["latitude"] > 38:      # BA05 falla
                    raise RuntimeError("cola")
                return body
            f = des.fetch_agera5_parallel(csvp, raw, workers=3, retriever=retr)
            self.assertEqual(len(f), 1)
            rows = __import__("openmeteo_et0").store.read_manifest(raw)
            self.assertEqual(sorted(r["station_code"] for r in rows), ["AL01", "SE20"])
            self.assertEqual(rows[0]["tag"], "2004-01-01_2026-10-31")
            self.assertEqual(des.pending_agera5(raw, csvp), ["BA05"])
            self.assertNotIn("key", rows[0]["url"].lower())
            calls = []
            des.fetch_agera5_parallel(csvp, raw, workers=2, retriever=lambda r: calls.append(r) or body)
            self.assertEqual(len(calls), 1)
            self.assertEqual(des.pending_agera5(raw, csvp), [])
            # sin tiempo: no envia ninguna
            self.assertEqual(des.fetch_agera5_parallel(csvp, Path(td) / "raw2", max_minutes=0,
                                                       retriever=lambda r: 1 / 0, clock=iter([0, 100, 100, 100]).__next__),
                             [])


spec4 = importlib.util.spec_from_file_location("referencia06", ROOT / "studies/06_andalucia_extremadura/referencia.py")
ref06 = importlib.util.module_from_spec(spec4)
spec4.loader.exec_module(ref06)


class ReferenciaTest(unittest.TestCase):
    def test_qa_automatico(self):
        import csv as _csv
        cols = ["Fecha", "TempMax", "Estacion"]
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td) / "raw"
            raw.mkdir()
            for code, rows in {"AL01": [["2010-01-01", "1", "AL01"], ["2010-01-02", "2", "AL01"]],
                               "SE01": [["2010-01-01", "1", "SE01"], ["2010-01-01", "1", "SE01"]]}.items():
                with open(raw / f"{code}_datos_completos.csv", "w", newline="") as f:
                    w = _csv.writer(f)
                    w.writerow(cols)
                    w.writerows(rows)
            qa = ref06.qa_automatico(td, "raw", ["AL01", "SE01", "CO01"], cols)
        self.assertEqual(qa["AL01"]["status"], "PASS")
        self.assertEqual(qa["SE01"]["status"], "FAIL")       # fecha duplicada
        self.assertEqual(qa["CO01"]["status"], "AUSENTE")

    @unittest.skipUnless(importlib.util.find_spec("pandas"), "sin pandas (CI minima)")
    def test_valid_counts_without_values(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "r.csv"
            p.write_text("station_code,date,ET0_PM_FAO56_V1,quality_status\nAL01,2010-01-01,1.0,PASS\n"
                         "AL01,2010-01-02,,PASS\nAL01,2010-01-03,-0.1,PASS\nAL01,2011-01-01,2.0,PASS\n")
            c = ref06.valid_counts(p)
        self.assertEqual(list(c.columns), ["station_code", "year", "dias_pm_validos"])
        self.assertEqual(c.dias_pm_validos.tolist(), [1, 1])

    def test_catalog_metadata_matches_baleares(self):
        m = ref06.catalog_metadata(["IB01", "IB02"])
        self.assertAlmostEqual(m["IB01"]["latitude_deg"], 39.01, places=4)
        self.assertEqual(m["IB02"]["altitude_m"], 78.0)
        self.assertEqual(m["IB01"]["wind_height_m"], 2.0)

    def test_calcular_refuses_output_inside_repo(self):
        with self.assertRaises(SystemExit):
            ref06.cmd_calcular("/nonexistent", "x", ROOT / "studies")


spec5 = importlib.util.spec_from_file_location("terreno06", ROOT / "studies/06_andalucia_extremadura/terreno.py")
ter = importlib.util.module_from_spec(spec5)
spec5.loader.exec_module(ter)


class TerrenoTest(unittest.TestCase):
    def test_tiles_and_names(self):
        self.assertEqual(ter.tile_name(37, -6), "Copernicus_DSM_COG_10_N37_00_W006_00_DEM")
        t = ter.tiles_for(37.5, -5.5)
        self.assertIn((37, -6), t)
        self.assertEqual(len(ter.tiles_for(37.02, -5.98)), 4)

    def test_coast_distance(self):
        lines = [[(-6.0, 36.0), (-5.0, 36.0)]]
        self.assertAlmostEqual(ter.coast_distance_km(37.0, -5.5, lines), 111.19, delta=0.5)
        self.assertAlmostEqual(ter.coast_distance_km(36.0, -5.5, lines), 0.0, places=6)
        gj = json.dumps({"features": [{"geometry": {"type": "LineString", "coordinates": [[-6, 36], [-5, 36]]}},
                                      {"geometry": {"type": "LineString", "coordinates": [[100, 0], [101, 0]]}}]})
        self.assertEqual(len(ter.coast_lines(gj.encode())), 1)

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "sin numpy")
    def test_descriptors_on_synthetic_dem(self):
        import numpy as np
        res = 1 / 3600
        n = 2 * 900 + 1                         # +-0,25 grados
        lat0, lon0 = 37.25, -5.75               # esquina NO
        lat, lon = 37.0 - res / 2, -5.5 + res / 2   # centro del pixel central
        cols = lon0 + (np.arange(n) + 0.5) * res
        rows = lat0 - (np.arange(n) + 0.5) * res
        # plano que sube hacia el este: baja hacia el oeste (rumbo 270)
        dx_km = (cols - lon) * math.pi / 180 * ter.R_EARTH_KM * math.cos(math.radians(lat))
        z = np.tile(100 + 10 * dx_km, (n, 1))   # 10 m por km
        d = ter.descriptors(z, lat0, lon0, res, res, lat, lon, altitude_m=150)
        self.assertAlmostEqual(d["pendiente_deg"], math.degrees(math.atan(0.01)), places=3)
        self.assertAlmostEqual(d["orient_sin"], -1.0, places=6)
        self.assertAlmostEqual(d["orient_cos"], 0.0, places=6)
        self.assertAlmostEqual(d["tpi_5km"], 0.0, delta=0.5)
        self.assertAlmostEqual(d["alt_rel_m"], 50.0, delta=0.5)
        # cono: cima en la estacion -> TPI > 0 y llano en la cima
        yy = (rows[:, None] - lat) * math.pi / 180 * ter.R_EARTH_KM
        xx = dx_km[None, :]
        cone = 1000 - 20 * np.hypot(yy, xx)
        d2 = ter.descriptors(cone, lat0, lon0, res, res, lat, lon, altitude_m=1000)
        self.assertGreater(d2["tpi_20km"], d2["tpi_5km"])
        self.assertGreater(d2["tpi_1km"], 0)
        self.assertAlmostEqual(d2["tpi_5km"], 20 * 5 * 2 / 3, delta=2)   # media de un cono en un disco: 2r/3


spec6 = importlib.util.spec_from_file_location("lista06", ROOT / "studies/06_andalucia_extremadura/lista.py")
lis = importlib.util.module_from_spec(spec6)
spec6.loader.exec_module(lis)


class ListaTest(unittest.TestCase):
    def counts(self, code, dev_years, test_years, days=300):
        return ([{"station_code": code, "year": str(y), "dias_pm_validos": str(days)} for y in range(2004, 2004 + dev_years)]
                + [{"station_code": code, "year": str(y), "dias_pm_validos": str(days)} for y in range(2020, 2020 + test_years)])

    def test_inclusion_rule(self):
        cat_ = [{"station_code": c, "region": "Andalucia"} for c in ("A1", "A2", "A3", "A4", "A5")]
        counts = (self.counts("A1", 8, 3) + self.counts("A2", 7, 6) + self.counts("A3", 16, 2)
                  + self.counts("A4", 8, 3, days=299) + self.counts("A5", 8, 3))
        qa = [{"station_code": c, "qa_status": "PASS"} for c in ("A1", "A2", "A3", "A4")] + \
             [{"station_code": "A5", "qa_status": "FAIL"}]
        self.assertEqual([r["station_code"] for r in lis.include(cat_, counts, qa)], ["A1"])

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "sin numpy")
    def test_subset_is_stratified_and_reproducible(self):
        inc = ([{"station_code": f"SE{i:02d}", "region": "Andalucia"} for i in range(75)]
               + [{"station_code": f"BA{i:02d}", "region": "Extremadura"} for i in range(25)])
        a, alloc = lis.radius_subset(inc)
        b, _ = lis.radius_subset(list(reversed(inc)))
        self.assertEqual(alloc, {"Andalucia": 30, "Extremadura": 10})
        self.assertEqual(a, b)                       # no depende del orden de entrada
        self.assertEqual(len({r["station_code"] for r in a}), 40)


spec7 = importlib.util.spec_from_file_location("riego06", ROOT / "studies/06_andalucia_extremadura/riego.py")
rie = importlib.util.module_from_spec(spec7)
spec7.loader.exec_module(rie)
spec8 = importlib.util.spec_from_file_location("era5_06", ROOT / "studies/06_andalucia_extremadura/era5.py")


class RiegoTest(unittest.TestCase):
    def test_pick_items(self):  # sin dependencias
        items = [{"id": f"a{i}", "epsg": 32630, "cloud": float(i), "year": 2018} for i in range(10)] + \
                [{"id": "b", "epsg": 32629, "cloud": 0.0, "year": 2018}, {"id": "c", "epsg": 32630, "cloud": 1.0, "year": 2019}]
        epsg, ch = rie.pick_items(items)
        self.assertEqual(epsg, 32630)
        self.assertEqual([c["id"] for c in ch], [f"a{i}" for i in range(8)] + ["c"])
        self.assertEqual(rie.pick_items([]), (None, []))

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "sin numpy")
    def test_ndvi_composite_and_circles(self):
        import numpy as np
        n = 2 * 520 + 1
        b04 = np.full((n, n), 1000, dtype="uint16")
        b08 = np.full((n, n), 2000, dtype="uint16")           # NDVI 1/3 (seco)
        yy, xx = np.indices((n, n))
        near = np.hypot(xx - 520, yy - 520) * 10 <= 1000
        b08[near] = 5000                                       # NDVI 2/3 (verde) en el primer km
        scl = np.full((n, n), 4, dtype="uint8")
        nubes = scl.copy()
        nubes[:100] = 9                                        # nube alta en una escena
        s1 = rie.ndvi(b04, b08, scl)
        s2 = rie.ndvi(b04, b08, nubes)
        self.assertTrue(np.isnan(s2[:100]).all())
        comp = rie.composite([s1, s2])
        st = rie.circle_stats(comp, 520, 520)
        self.assertAlmostEqual(st["ndvi_verano_1km"], 2 / 3, places=4)
        self.assertEqual(st["frac_verde_1km"], 1.0)
        self.assertAlmostEqual(st["frac_verde_5km"], (1 / 5) ** 2, delta=0.01)
        off = rie.ndvi(b04 + 1000, b08 + 1000, scl, offset=1000)
        self.assertAlmostEqual(float(np.nanmean(off - s1)), 0.0, places=6)


class Era5Test(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("pandas"), "sin pandas (CI minima)")
    def test_parallel_fetch_and_cells(self):
        import io as _io
        import zipfile as _zip
        e5 = importlib.util.module_from_spec(spec8)
        spec8.loader.exec_module(e5)
        buf = _io.BytesIO()
        with _zip.ZipFile(buf, "w") as z:
            z.writestr("a.csv", "valid_time,t2m,d2m,u10,v10,ssrd,tp,latitude,longitude\n"
                                "2004-01-01 00:00:00,280,275,1,1,0,0,37.0,-6.0\n")
        body = buf.getvalue()
        with tempfile.TemporaryDirectory() as td:
            csvp = Path(td) / "c.csv"
            cat.write_csv(csvp, cat.build_rows(fake_catalog()))
            raw = Path(td) / "raw"
            reqs = []
            f = e5.fetch(raw, csvp, workers=2, retriever=lambda r: reqs.append(r) or body)
            self.assertEqual(f, [])
            self.assertEqual(len(reqs), 3)
            self.assertEqual(reqs[0]["date"], ["2003-12-31/2026-10-31"])
            self.assertEqual(e5.pending(raw, csvp), [])
            self.assertEqual(e5.cells(raw)["AL01"], [37.0, -6.0])


class ReferenciaTandasTest(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("pandas"), "sin pandas")
    def test_batched_equals_single(self):
        """Por tandas sale lo mismo que de golpe (Baleares, 2020, con el Capitulo-1 local si esta)."""
        c1 = Path("/home/claude/Capitulo-1")
        if not (c1 / "datos_siar_v3/IB01_datos_completos.csv").exists():
            self.skipTest("sin Capitulo-1 local")
        codes = ["IB01", "IB02", "IB03", "IB04", "IB05"]
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            old = ref06.BATCH
            try:
                ref06.BATCH = 2
                ref06.build_batched(c1, "datos_siar_v3", "2020-01-01", "2020-12-31", codes, td, "ae", "_t")
                ref06.BATCH = 99
                (td / "uno").mkdir()
                ref06.build_batched(c1, "datos_siar_v3", "2020-01-01", "2020-12-31", codes, td / "uno", "ae", "_t")
            finally:
                ref06.BATCH = old
            for k in ("reference", "siar_inputs"):
                self.assertEqual((td / f"{k}_ae_t.csv").read_text(), (td / "uno" / f"{k}_ae_t.csv").read_text())
