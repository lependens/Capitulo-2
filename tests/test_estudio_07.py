import csv
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("datos07", ROOT / "studies" / "07_validacion_externa" / "datos.py")
d = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(d)


def _body(codes):
    recs = [{"Codigo": c, "Estacion": c, "Latitud": "400000000N", "Longitud": "030000000W", "Altitud": 500,
             "Termino": "", "Fecha_Instalacion": "2005-01-01T00:00:00", "Fecha_Baja": None} for c in codes]
    return json.dumps({"datos": recs}).encode()


class Estudio07Catalogo(unittest.TestCase):
    def test_c_de_galicia_solo_con_digitos(self):
        rows = d.build_catalog(_body(["C01", "CA01", "CC02", "CR03", "CS01", "CU04", "CO01", "LU02", "MU10"]))
        reg = {r["station_code"]: r["region"] for r in rows}
        self.assertEqual(reg, {"C01": "GAL", "CR03": "CLM", "CU04": "CLM", "LU02": "GAL", "MU10": "MU"})

    def test_no_toca_el_modulo_del_06(self):
        before = dict(d.cat06.REGIONS)
        d.build_catalog(_body(["C01"]))
        self.assertEqual(d.cat06.REGIONS, before)

    def test_catalogo_guardado_reproduce_el_json(self):
        thr = json.loads((ROOT / "config" / "thresholds_v7.json").read_text(encoding="utf-8"))
        with open(d.CATALOGO, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        n = {reg: sum(r["region"] == reg for r in rows) for reg in d.REGIONS}
        self.assertEqual(n, {k: v["prefilter_n"] for k, v in thr["stations"]["regions"].items()})
        self.assertEqual({r["station_code"] for r in rows if r["region"] == "GAL"}, {"C01", "C02", "LU01", "LU02"})
        man = json.loads(d.MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(man["sha256_csv_descarga"], d.des06.sha256_file(d.CATALOGO))


if __name__ == "__main__":
    unittest.main()
