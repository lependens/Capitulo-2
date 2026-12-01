import csv
import io
import json
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import fetch_agera5 as fa  # noqa: E402
from openmeteo_et0 import store  # noqa: E402


def wide_csv(days=("2004-01-01", "2004-01-02")):
    cols = ["time", "latitude", "longitude", *fa.VARIABLES]
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(cols)
    for d in days:
        w.writerow([d, 39.0, 1.4, 1.5, 290.15, 280.15, 12.0, 3.0, 10_000_000, 0.2])
    return out.getvalue().encode()


def zip_per_variable(days=("2004-01-01",)):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for api in fa.VARIABLES:
            s = io.StringIO()
            w = csv.writer(s)
            w.writerow(["valid_time", "latitude", "longitude", "value_" if api == "precipitation_flux" else api])
            for d in days:
                w.writerow([f"{d} 00:00:00", 39.0, 1.4, 290.15 if "temperature" in api else 2.0])
            z.writestr(f"{api}_0.csv", s.getvalue())
    return buf.getvalue()


class PeticionTests(unittest.TestCase):
    def test_peticion_por_punto(self):
        r = fa.build_request(39.01, 1.4397, "2004-01-01", "2026-10-31")
        self.assertEqual(r["data_format"], "csv")
        self.assertEqual(r["date"], ["2004-01-01/2026-10-31"])
        self.assertEqual(r["location"], {"latitude": 39.01, "longitude": 1.4397})
        self.assertEqual(len(r["variable"]), 7)
        self.assertIn("reference_evapotranspiration", r["variable"])

    def test_tramos(self):
        self.assertEqual(fa.chunks("2004-01-01", "2026-10-31"), [("2004-01-01", "2026-10-31")])
        c = fa.chunks("2004-03-01", "2026-10-31", 10)
        self.assertEqual(c[0], ("2004-03-01", "2013-12-31"))
        self.assertEqual(c[-1], ("2024-01-01", "2026-10-31"))
        with self.assertRaises(ValueError):
            fa.chunks("2005-01-01", "2004-01-01")

    def test_descripcion_sin_secretos(self):
        d = fa.describe(fa.build_request(39, 1, "2004-01-01", "2004-01-02"))
        self.assertTrue(d.startswith("cds:sis-agrometeorological-indicators-timeseries?"))
        self.assertNotIn("key", d.lower())


class LecturaTests(unittest.TestCase):
    def test_csv_ancho_y_unidades(self):
        rows, grid = fa.parse_response(wide_csv())
        v = rows["2004-01-01"]
        self.assertAlmostEqual(v["tmax_ag_c"], 17.0)
        self.assertAlmostEqual(v["tmin_ag_c"], 7.0)
        self.assertAlmostEqual(v["rs_ag_mj_m2"], 10.0)
        self.assertAlmostEqual(v["et0_ag_mm"], 1.5)
        self.assertEqual(grid, {"grid_lat": 39.0, "grid_lon": 1.4})

    def test_zip_un_csv_por_variable(self):
        rows, _ = fa.parse_response(zip_per_variable())
        v = rows["2004-01-01"]
        self.assertEqual(set(v), set(fa.OUT_COLS))
        self.assertAlmostEqual(v["tmax_ag_c"], 17.0)
        self.assertAlmostEqual(v["precip_ag_mm"], 2.0)

    def test_alias_de_ficheros_agera5(self):
        self.assertEqual(fa._match_variable("Temperature_Air_2m_Max_24h"), "2m_temperature_24_hour_maximum")
        self.assertEqual(fa._match_variable("Vapour-Pressure-Mean"), "vapour_pressure_24_hour_mean")
        self.assertIsNone(fa._match_variable("precipitation_duration_fraction"))

    def test_csv_real_del_cds(self):
        # cabecera y dos filas tal como las devuelve el CDS (2026-12-01, punto 36.7872, -2.7042)
        body = (b"valid_time,Wind_Speed_10m_Mean_24h,Temperature_Air_2m_Max_24h,Temperature_Air_2m_Min_24h,"
                b"Precipitation_Flux,ReferenceET_PenmanMonteith_FAO56,Solar_Radiation_Flux,Vapour_Pressure_Mean_24h,"
                b"latitude,longitude\n"
                b"2004-01-01,1.7594107,288.7338,282.67184,0.0,1.2602475,1.0603258e+07,9.513488,"
                b"36.800000000003024,-2.7000000000100783\n"
                b"2004-01-03,1.6830616,286.29086,279.80252,3.94,1.2199458,8.889163e+06,7.8472853,"
                b"36.800000000003024,-2.7000000000100783\n")
        rows, grid = fa.parse_response(body)
        v = rows["2004-01-01"]
        self.assertEqual(set(v), set(fa.OUT_COLS))
        self.assertAlmostEqual(v["et0_ag_mm"], 1.2602475)
        self.assertAlmostEqual(v["tmax_ag_c"], 15.5838, places=4)
        self.assertAlmostEqual(v["rs_ag_mj_m2"], 10.603258)
        self.assertAlmostEqual(v["vp_ag_hpa"], 9.513488)
        self.assertAlmostEqual(rows["2004-01-03"]["precip_ag_mm"], 3.94)
        self.assertAlmostEqual(grid["grid_lat"], 36.8)

    def test_columna_desconocida_falla(self):
        with self.assertRaises(ValueError):
            fa.parse_response(b"time,foo\n2004-01-01,1\n")


class DescargaTests(unittest.TestCase):
    def test_fetch_guarda_y_es_idempotente(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            calls, log = [], []
            ret = lambda req: calls.append(req) or wide_csv()  # noqa: E731
            f = fa.run_fetch("2004-01-01", "2004-01-02", ["IB01", "IB02"], raw_dir=raw, retriever=ret,
                             sleep=lambda s: None, out=log.append)
            self.assertEqual(f, [])
            self.assertEqual(len(calls), 2)
            man = store.read_manifest(raw)
            self.assertEqual({r["station_code"] for r in man}, {"IB01", "IB02"})
            self.assertTrue(all(r["product"] == "agera5" for r in man))
            self.assertTrue(man[0]["file"].startswith("agera5/IB0"))
            self.assertEqual(store.verify(raw), [])
            fa.run_fetch("2004-01-01", "2004-01-02", ["IB01"], raw_dir=raw, retriever=ret,
                         sleep=lambda s: None, out=log.append)
            self.assertEqual(len(calls), 2)
            p, n = fa.build_table(raw, raw / "agera5.csv")
            self.assertEqual(n, 4)
            with open(p, newline="") as fh:
                r = list(csv.DictReader(fh))
            self.assertEqual(r[0]["station_code"], "IB01")
            self.assertEqual(float(r[0]["tmax_ag_c"]), 17.0)

    def test_dry_run_no_descarga(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = []
            fa.run_fetch("2004-01-01", "2004-01-02", ["IB01"], raw_dir=Path(tmp), dry_run=True,
                         retriever=lambda r: self.fail("no debe descargar"), out=log.append)
            self.assertTrue(log[0].startswith("? IB01"))
            self.assertEqual(store.read_manifest(Path(tmp)), [])

    def test_fallo_no_para_el_resto(self):
        with tempfile.TemporaryDirectory() as tmp:
            def ret(req):
                if req["location"]["latitude"] == 39.01:
                    raise RuntimeError("403 licence not accepted")
                return wide_csv()
            f = fa.run_fetch("2004-01-01", "2004-01-02", ["IB01", "IB02"], raw_dir=Path(tmp), retriever=ret,
                             sleep=lambda s: None, out=lambda s: None)
            self.assertEqual(len(f), 1)
            self.assertEqual(len(store.read_manifest(Path(tmp))), 1)

    def test_retraso(self):
        with tempfile.TemporaryDirectory() as tmp:
            body = wide_csv(("2026-11-05", "2026-11-06"))
            res = fa.run_latency(today=date(2026, 12, 1), raw_dir=Path(tmp), retriever=lambda r: body,
                                 max_end_fn=lambda: "2026-11-06", out=lambda s: None)
            self.assertEqual(res["lag_days_form"], 25)
            self.assertEqual(res["lag_days_data"], 25)
            self.assertTrue((Path(tmp) / "agera5_latency/summary_2026-12-01.json").exists())
            self.assertIn("10.24381/f9c1f09d", json.loads(
                (Path(tmp) / "agera5_latency/summary_2026-12-01.json").read_text())["source"])

    def test_producto_hr_nombres_cds_previstos(self):
        body = ("valid_time,Relative_Humidity_2m_Max_24h,Relative_Humidity_2m_Min_24h,Temperature_Air_2m_Mean_24h,"
                "Dew_Point_Temperature_2m_Mean,Vapour_Pressure_Deficit_at_Maximum_Temperature,latitude,longitude\n"
                "2004-01-01,95.0,60.0,288.15,281.15,7.5,39.0,1.4\n").encode()
        rows, _ = fa.parse_response(body, "agera5_hr")
        v = rows["2004-01-01"]
        self.assertEqual(v["rhmax_ag_pct"], 95.0)
        self.assertEqual(v["rhmin_ag_pct"], 60.0)
        self.assertAlmostEqual(v["tmean_ag_c"], 15.0)
        self.assertAlmostEqual(v["tdew_ag_c"], 8.0)
        self.assertEqual(v["vpd_tmax_ag_hpa"], 7.5)

    def test_producto_hr_no_confunde_con_agera5(self):
        # el deficit de presion de vapor no debe leerse como presion de vapor, ni la T media como Tmax
        self.assertEqual(fa._match_variable("Vapour_Pressure_Deficit_at_Maximum_Temperature", fa.VARIABLES_HR),
                         "vapour_pressure_deficit_at_maximum_temperature")
        self.assertEqual(fa._match_variable("Temperature_Air_2m_Mean_24h", fa.VARIABLES_HR),
                         "2m_temperature_24_hour_mean")
        self.assertIsNone(fa._match_variable("Temperature_Air_2m_Mean_24h", fa.VARIABLES))

    def test_producto_hr_fetch_y_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            seen = []
            body = ("valid_time,Relative_Humidity_2m_Max_24h,Relative_Humidity_2m_Min_24h,Temperature_Air_2m_Mean_24h,"
                    "Dew_Point_Temperature_2m_Mean,Vapour_Pressure_Deficit_at_Maximum_Temperature,latitude,longitude\n"
                    "2004-01-01,95.0,60.0,288.15,281.15,7.5,39.0,1.4\n").encode()
            fa.run_fetch("2004-01-01", "2004-01-01", ["IB01"], raw_dir=Path(tmp), product="agera5_hr",
                         retriever=lambda r: seen.append(r) or body, sleep=lambda s: None, out=lambda s: None)
            self.assertEqual(seen[0]["variable"], list(fa.VARIABLES_HR))
            self.assertEqual(store.read_manifest(Path(tmp))[0]["product"], "agera5_hr")
            out, n = fa.build_table(Path(tmp), Path(tmp) / "hr.csv", "agera5_hr")
            self.assertEqual(n, 1)
            hdr = out.read_text().splitlines()[0].split(",")
            self.assertIn("rhmax_ag_pct", hdr)
            self.assertNotIn("et0_ag_mm", hdr)


if __name__ == "__main__":
    unittest.main()
