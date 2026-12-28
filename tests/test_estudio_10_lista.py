"""Estudio 10, fase 1: catalogo y listas de estaciones. Solo recuentos y metadatos, sin PM."""
import hashlib
import importlib.util
import json
import sys
import unittest
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "studies/10_mas_regiones"
_spec = importlib.util.spec_from_file_location("e10_lista", D / "lista.py")
L = importlib.util.module_from_spec(_spec)
sys.modules["e10_lista"] = L
_spec.loader.exec_module(L)
datos = L.datos


class Lista10(unittest.TestCase):
    def conteos(self, code, anios, n=300):
        return [{"station_code": code, "year": str(y), "dias_pm_validos": str(n)} for y in anios]

    def test_regla_parte_a(self):
        cat = [{"station_code": c, "region": "CV", "name": m} for c, m in
               (("A01", "x"), ("A02", "x"), ("A03", "Bajo Plástico"), ("A04", "x"))]
        con = (self.conteos("A01", (2020, 2021, 2025)) + self.conteos("A02", (2020, 2021)) +
               self.conteos("A02", (2022,), 299) + self.conteos("A03", range(2020, 2026)) +
               self.conteos("A04", range(2020, 2026)))
        qa = [{"station_code": c, "qa_status": s} for c, s in
              (("A01", "PASS"), ("A02", "PASS"), ("A03", "PASS"), ("A04", "FAIL"))]
        self.assertEqual([r["station_code"] for r in L.parte_a(cat, con, qa)], ["A01"])

    def test_catalogo_se_regenera_igual(self):
        body, _ = datos.cat06.load_raw()
        cv = datos.filas(body, datos.REGION_A, datos.FECHAS_A)
        self.assertEqual(len(cv), 81)
        self.assertEqual([r["station_code"] for r in cv if r["prefiltro"]],
                         [r["station_code"] for r in datos.leer(datos.CANDIDATAS)])
        self.assertEqual(datos.cat06.REGIONS["Extremadura"], ["BA", "CC"])      # el del 06 queda como estaba

    def test_listas_publicadas(self):
        """Las listas salen de los recuentos publicados y coinciden con su SHA256."""
        man = json.loads((D / "data/lista.manifest.json").read_text(encoding="utf-8"))
        for f, h in man["sha256"].items():
            self.assertEqual(hashlib.sha256((D / "data" / f).read_bytes()).hexdigest(), h, f)
        cat = datos.leer(datos.CANDIDATAS)
        con, qa = datos.leer(D / "data/conteos_pm_validos.csv"), datos.leer(D / "data/qa_automatico.csv")
        inc = L.parte_a(cat, con, qa)
        self.assertEqual([r["station_code"] for r in inc],
                         [r["station_code"] for r in datos.leer(D / "data/estaciones_incluidas.csv")])
        self.assertEqual(len(inc), man["n_incluidas_CV"])
        c = L.parte_c(inc, datos.leer(L.D07 / "estaciones_incluidas.csv"))
        self.assertEqual(sum(r["region"] == "MU" for r in c), 29)
        self.assertEqual(sum(r["region"] == "CLM" for r in c), 40)


if __name__ == "__main__":
    unittest.main()
