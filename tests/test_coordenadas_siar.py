"""Las coordenadas de los catalogos de los estudios frente a las UTM del catalogo SIAR (correccion del 2026-12-29)."""
import csv
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import store, utm  # noqa: E402


def cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ROOT / ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CAT = cargar("coord_catalogo06", "studies/06_andalucia_extremadura/catalogo.py")
CAP = cargar("coord_captura", "studies/10_mas_regiones/captura_espana.py")
S10 = "studies/10_mas_regiones/data/"
CATALOGOS = ["config/stations.csv", "studies/06_andalucia_extremadura/data/catalogo_estaciones.csv",
             "studies/07_validacion_externa/data/catalogo_estaciones.csv",
             "studies/06_4_prevision_peninsula/data/estaciones_064.csv", S10 + "catalogo_estaciones.csv",
             S10 + "catalogo_candidatas.csv", S10 + "catalogo_descarga.csv", S10 + "catalogo_parte_C.csv",
             S10 + "estaciones_captura.csv"] + ["studies/11_aragon/data/" + n for n in (
                 "catalogo_estaciones.csv", "catalogo_candidatas.csv", "catalogo_descarga.csv")]
MALAS = {"CS12", "HU04", "HU06", "GC110", "V109"}


class Coordenadas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = {r["Codigo"].strip().upper(): r for r in CAT.records(CAT.load_raw()[0])}

    def utm(self, c):
        r = self.reg[c]
        return utm.a_grados(r["XUTM"], r["YUTM"], r["Huso"])

    def test_conversion(self):
        lat, lon = utm.a_grados(500000, 4427757.219, 30)          # meridiano central, 40 N
        self.assertAlmostEqual(lat, 40, places=6)
        self.assertAlmostEqual(lon, -3, places=9)

    def test_catalogo_siar_solo_falla_en_las_cinco_conocidas(self):
        malas = {c for c, r in self.reg.items() if utm.coordenadas(r, CAT.dms)[2]}
        self.assertEqual(malas, MALAS)
        self.assertGreater(utm.coordenadas(self.reg["CS12"], CAT.dms)[1], 0)       # Benicarlo esta al este

    def test_catalogos_de_los_estudios(self):
        """Ninguna estacion de ningun catalogo a mas de 1 km de sus UTM."""
        for f in CATALOGOS:
            with open(ROOT / f, newline="", encoding="utf-8") as fh:
                filas = list(csv.DictReader(fh))
            self.assertTrue(filas, f)
            lejos = {r["station_code"]: round(utm.distancia_km(
                float(r["latitude_deg"]), float(r["longitude_deg_derived"]), *self.utm(r["station_code"])), 1) for r in filas}
            self.assertEqual({c: k for c, k in lejos.items() if k > utm.UMBRAL_KM}, {}, f)


class Recaptura(unittest.TestCase):
    CSV = "station_code,name,latitude_deg,longitude_deg_derived,altitude_m\nA,a,40.0,{lon},1\nB,b,41.0,1.0,1\n"

    def doc(self, lon, b=2.0):
        val = {v: {str(s): {"A": [lon] * 4, "B": [b] * 4} for s in CAP.ce.STEPS} for v in CAP.ce.PARAMS}
        return {"vecinos": {"A": [{"lat": 40.0, "lon": lon, "distance_km": 1.0}] * 4,
                            "B": [{"lat": 41.0, "lon": 1.0, "distance_km": 1.0}] * 4}, "valores": val}

    def correr(self, t, nuevo, guardar=True):
        with mock.patch.object(CAP.ce, "_retrieve"), mock.patch.object(CAP, "extraer", return_value=nuevo):
            return CAP.cmd_recapturar("ecmwf", guardar, raw_dir=Path(t), estaciones_csv=Path(t) / "e.csv", cliente=object())

    def preparar(self, t):
        (Path(t) / "e.csv").write_text(self.CSV.format(lon=0.4), encoding="utf-8")
        from datetime import datetime, timezone
        d = {**self.doc(-0.4), "run": "2026-12-28_00z",
             "estaciones": {"A": {"latitude": 40.0, "longitude": -0.4}, "B": {"latitude": 41.0, "longitude": 1.0}}}
        store.save_raw(CAP.ce.PRODUCT, CAP.CODIGO, "2026-12-28_00z", "u", json.dumps(d).encode(), raw_dir=Path(t),
                       now=datetime(2026, 12, 28, 16, tzinfo=timezone.utc))

    def test_guarda_si_el_resto_es_identico(self):
        with tempfile.TemporaryDirectory() as t:
            self.preparar(t)
            self.assertEqual(self.correr(t, self.doc(0.4), guardar=False), 0)
            self.assertEqual(len(store.read_manifest(Path(t))), 1)                   # comprobar no guarda
            self.assertEqual(self.correr(t, self.doc(0.4)), 0)
            self.assertEqual(len(store.read_manifest(Path(t))), 2)                   # la original sigue
            u = CAP.ultimas(Path(t))["2026-12-28_00z"]
            self.assertEqual((u["estaciones"]["A"]["longitude"], u["recaptura"]["estaciones"]), (0.4, ["A"]))
            self.assertEqual(self.correr(t, self.doc(0.4)), 0)
            self.assertEqual(len(store.read_manifest(Path(t))), 2)                   # ya al dia: no repite

    def test_no_guarda_si_cambia_otra_estacion(self):
        with tempfile.TemporaryDirectory() as t:
            self.preparar(t)
            self.assertEqual(self.correr(t, self.doc(0.4, b=3.0)), 1)
            self.assertEqual(len(store.read_manifest(Path(t))), 1)


if __name__ == "__main__":
    unittest.main()
