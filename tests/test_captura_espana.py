"""Captura ECMWF del resto de Espana (estudio 10)."""
import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("captura_espana", ROOT / "studies/10_mas_regiones/captura_espana.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
try:
    import eccodes
except Exception:  # noqa: BLE001
    eccodes = None


class Estaciones(unittest.TestCase):
    def test_lista_sin_repetir_lo_que_ya_se_captura(self):
        leer = lambda p: [r["station_code"] for r in csv.DictReader(p.read_text(encoding="utf-8").splitlines())]  # noqa: E731
        e = leer(C.ESTACIONES)
        self.assertEqual(len(e), len(set(e)))
        self.assertFalse(set(e) & set(leer(C.YA_CAPTURADAS)))
        self.assertFalse([c for c in e if C.prefijo(c) == "IB"])
        self.assertTrue({"V", "A", "CS", "AB", "MU", "Z", "HU", "NA", "VA"} <= {C.prefijo(c) for c in e})
        with tempfile.TemporaryDirectory() as t:
            C.cmd_estaciones(Path(t) / "x.csv")
            self.assertEqual((Path(t) / "x.csv").read_bytes(), C.ESTACIONES.read_bytes())


class Formato(unittest.TestCase):
    def test_expandir_y_campos(self):
        vec = [{"lat": 40.0, "lon": float(i), "distance_km": 1.0 + i} for i in range(4)]
        d = {"vecinos": {"V01": vec}, "valores": {v: {str(s): {"V01": [1.0, 2.0, 3.0, 4.0]} for s in C.ce.STEPS} for v in C.ce.PARAMS}}
        self.assertEqual(C.faltan_campos(d), [])
        doc = {**d, "run": "r", "license": "l", "grid": "g", "params": C.ce.PARAMS, "estaciones": {"V01": {"latitude": 40.0, "longitude": 0.5}}}
        p = C.expandir(doc, "V01")
        self.assertEqual(p["fields"]["2t"]["6"][2], {"lat": 40.0, "lon": 2.0, "distance_km": 3.0, "value": 3.0})
        del d["valores"]["tp"]["0"], d["valores"]["2t"]["6"]
        self.assertEqual(C.faltan_campos(d), ["2t 6"])


@unittest.skipUnless(eccodes, "sin eccodes")
class Grib(unittest.TestCase):
    def test_mismos_valores_que_la_captura_de_siempre(self):
        with tempfile.TemporaryDirectory() as t:
            g = Path(t) / "x.grib2"
            with open(g, "wb") as f:
                for k, (name, step) in enumerate([("2t", 0), ("2t", 3), ("2d", 3)]):
                    h = eccodes.codes_grib_new_from_samples("regular_ll_sfc_grib2")
                    for a, b in (("Ni", 1440), ("Nj", 721), ("latitudeOfFirstGridPointInDegrees", 90), ("longitudeOfFirstGridPointInDegrees", 180),
                                 ("latitudeOfLastGridPointInDegrees", -90), ("longitudeOfLastGridPointInDegrees", 179.75),
                                 ("iDirectionIncrementInDegrees", .25), ("jDirectionIncrementInDegrees", .25), ("bitsPerValue", 24)):
                        eccodes.codes_set(h, a, b)
                    eccodes.codes_set(h, "shortName", name)
                    eccodes.codes_set(h, "step", step)
                    eccodes.codes_set_values(h, [((i * 7919 + k) % 100003) / 100 for i in range(1440 * 721)])
                    eccodes.codes_write(h, f)
                    eccodes.codes_release(h)
            est = C.load_stations(C.ESTACIONES)[::40]
            nuevo, viejo = C.extraer(g, est), C.ce._collect(g, est)
            doc = {**nuevo, "run": "", "license": "", "grid": "", "params": [], "estaciones": {s.code: {"latitude": s.latitude, "longitude": s.longitude} for s in est}}
            for s in est:
                self.assertEqual(C.expandir(doc, s.code)["fields"], viejo[s.code]["fields"])


if __name__ == "__main__":
    unittest.main()
