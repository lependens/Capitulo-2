"""Estudio 11, fase 1: catalogo, coordenadas y lista de Aragon. Datos inventados y metadatos del catalogo; sin PM."""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S11 = ROOT / "studies/11_aragon"
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import utm  # noqa: E402


def cargar(nombre):
    key = f"e11_{nombre}"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, S11 / f"{nombre}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


datos, lista, ref = cargar("datos"), cargar("lista"), cargar("referencia")


class Catalogo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = datos.cat06.load_raw()[0]
        cls.filas = datos.d10.filas(cls.body, datos.REGIONS, datos.d10.FECHAS_A)

    def test_el_publicado_sale_del_catalogo_guardado(self):
        self.assertEqual([{k: str(v) for k, v in r.items()} for r in self.filas], datos.leer(datos.CATALOGO_ALL))
        cand = [r for r in self.filas if r["prefiltro"]]
        self.assertEqual(len(cand), datos.N_CANDIDATAS)
        self.assertIn("HU11", {r["station_code"] for r in cand})
        self.assertEqual({r["station_code"].rstrip("0123456789") for r in self.filas}, {"HU", "TE", "Z"})

    def test_grados_frente_a_utm_en_todas(self):
        reg = {r["Codigo"].strip().upper(): r for r in datos.cat06.records(self.body)}
        lejos = set()
        for r in datos.leer(datos.CATALOGO_ALL):
            c = r["station_code"]
            u = utm.a_grados(float(reg[c]["XUTM"]), float(reg[c]["YUTM"]), int(reg[c]["Huso"]))
            grados = datos.cat06.dms(reg[c]["Latitud"]), datos.cat06.dms(reg[c]["Longitud"])
            if utm.distancia_km(*grados, *u) > utm.UMBRAL_KM:
                lejos.add(c)
            usado = float(r["latitude_deg"]), float(r["longitude_deg_derived"])
            self.assertLessEqual(utm.distancia_km(*usado, *u), utm.UMBRAL_KM, c)
        self.assertEqual(lejos, {"HU04", "HU06"})


class Lista(unittest.TestCase):
    CAT = [{"station_code": c, "region": "ARA", "name": n} for c, n in
           (("A", "a"), ("B", "b"), ("C", "c"), ("D", "d bajo plástico"), ("E", "e"))]
    QA = [{"station_code": c, "qa_status": q} for c, q in
          (("A", "PASS"), ("B", "PASS"), ("C", "FAIL"), ("D", "PASS"))]
    CONTEOS = [{"station_code": c, "year": y, "dias_pm_validos": n} for c, y, n in
               [(c, y, 300) for c in "ACD" for y in (2020, 2021, 2022)]
               + [("B", 2020, 300), ("B", 2021, 300), ("B", 2022, 299), ("B", 2019, 365), ("B", 2026, 304)]]

    def test_regla_y_motivos(self):
        self.assertEqual([r["station_code"] for r in lista.incluidas(self.CAT, self.CONTEOS, self.QA)], ["A"])
        m = lista.motivos(self.CAT, self.CONTEOS, self.QA)
        self.assertEqual(m, {"B": "2 anios con >= 300 dias en 2020-2025", "C": "QA FAIL", "D": "bajo plastico",
                             "E": "QA AUSENTE"})

    def test_la_lista_publicada_cuadra_con_su_manifiesto(self):
        man = json.loads((S11 / "data/lista.manifest.json").read_text(encoding="utf-8"))
        for n, h in man["sha256"].items():
            self.assertEqual(lista.l06.sha256(S11 / "data" / n), h, n)
        inc = lista.incluidas(datos.leer(datos.CANDIDATAS), datos.leer(S11 / "data/conteos_pm_validos.csv"),
                              datos.leer(S11 / "data/qa_automatico.csv"))
        self.assertEqual([{k: str(v) for k, v in r.items()} for r in inc],
                         datos.leer(S11 / "data/estaciones_incluidas.csv"))
        self.assertEqual(man["n_incluidas"], len(inc))


class Horas(unittest.TestCase):
    def test_cuenta_dias_con_horas_vacias(self):
        vacio = dict.fromkeys(ref.HORAS, "1200")
        filas = [{**vacio, "Estacion": "A", "Fecha": "2020-01-01", "HorMinHumMax": ""},
                 {**vacio, "Estacion": "A", "Fecha": "2020-01-02"},
                 {**vacio, "Estacion": "A", "Fecha": "2019-01-01", "HorMinHumMax": ""}]
        r = ref.contar_horas(filas, {("A", "2020-01-01")})
        self.assertEqual((r["con_hora_vacia"]["dias_estacion"], r["con_hora_vacia"]["sin_pm_valida"]), (1, 0))
        self.assertEqual((r["sin_hora_vacia"]["dias_estacion"], r["sin_hora_vacia"]["sin_pm_valida"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
