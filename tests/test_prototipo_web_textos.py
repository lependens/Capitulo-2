"""Textos del 06_catalan y marcador de la prevision con AHC sin la estacion evaluada."""
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "prototipo_web"
sys.path.insert(0, str(WEB))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class AhcSinEstacion(unittest.TestCase):
    def test_prevision_con_ahc_de_las_otras(self):
        M = _load("prototipo_marcador_t", WEB / "marcador.py")
        # emision del miercoles 2026-12-09: lun-mar estimados, mie-dom previstos
        e = {"emision": "2026-12-09", "puntos": {"IB04": {
            "e": [1, 1, 1, 1, 1, 2.0, 2.5], "p": [9, 9, 9, 9, 9, 9, 9], "o": [2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0]}}}
        ahc = {"IB04": {12: 0.5}}
        v = M.ensamblar_sin(e, "IB04", date(2026, 12, 7), ahc)
        self.assertEqual(v, [2.0, 2.5, 1.0, 1.0, 1.0, 1.0, 1.0])
        # sin tabla: la prevision servida (p)
        self.assertEqual(M.ensamblar_sin(e, "IB04", date(2026, 12, 7), {}), [2.0, 2.5, 9, 9, 9, 9, 9])

    def test_tabla_cargada(self):
        M = _load("prototipo_marcador_t2", WEB / "marcador.py")
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.json"
            f.write_text(json.dumps({"ahc": {"IB01": {"1": 0.6}}}))
            self.assertEqual(M.cargar_ahc_sin(f), {"IB01": {1: 0.6}})
            self.assertEqual(M.cargar_ahc_sin(Path(d) / "no.json"), {})

    def test_tabla_publicada_excluye_la_estacion(self):
        t = json.loads((WEB / "datos" / "ahc_sin_estacion.json").read_text())["ahc"]
        self.assertEqual(len(t), 9)
        for s in t:
            self.assertEqual(sorted(t[s], key=int), [str(m) for m in range(1, 13)])


class Textos(unittest.TestCase):
    def setUp(self):
        self.app = (WEB / "site" / "app.js").read_text(encoding="utf-8")
        self.idx = (WEB / "site" / "index.html").read_text(encoding="utf-8")

    def test_cifras_exactas_y_sin_7_8(self):
        for txt in (self.app, self.idx, (WEB / "boletin.py").read_text(encoding="utf-8")):
            self.assertNotIn("7–8", txt)
        self.assertEqual(self.app.count("7,4 % (2020–2025) y 6,1 % (2026)") + self.app.count("7,4 % (2020–2025) i 6,1 % (2026)"), 2)

    def test_sin_datos_personales_fuera(self):
        self.assertNotIn("sin datos personales", self.app + self.idx)
        self.assertNotIn("sense dades personals", self.app)

    def test_claves_es_ca_iguales(self):
        bloque = re.search(r"  var T = (\{[\s\S]*?\n  \});", self.app).group(1)
        es = set(re.findall(r"^\s+(\w+):", bloque.split("    ca: {")[0], re.M)) - {"es"}
        ca = set(re.findall(r"^\s+(\w+):", bloque.split("    ca: {")[1], re.M))
        self.assertEqual(es, ca)

    def test_prevision_de_la_peninsula_es_la_del_contrato(self):
        # si falla porque el director ha cambiado regiones.json: copiar el texto nuevo en error_prev_pen y h2_pen
        r = next(r for r in json.loads((WEB / "contrato_v1/regiones.json").read_text(encoding="utf-8"))["regiones"] if r["id"] == "peninsula")
        t = next(e for e in r["errores"] if e["id"] == "prevision")["texto"]
        for idioma in ("es", "ca"):
            self.assertIn(f'error_prev_pen: "{t[idioma]}"', self.app)
            self.assertIn(f'h2_pen: "{t[idioma].rstrip(".")} (', self.app)
        # Murcia y Castilla-La Mancha, con texto propio: siguen sin error conocido
        self.assertIn('error_prev_zona: "previsión experimental, sin error conocido"', self.app)
        self.assertIn('error_prev_zona: "previsió experimental, sense error conegut"', self.app)
        self.assertEqual(self.app.count("error_hoy_zona:"), 2)

    def test_media_historica_de_la_peninsula(self):
        inf = (ROOT / "studies/06_4_prevision_peninsula/INFORME_FASE_A.md").read_text(encoding="utf-8")
        self.assertRegex(inf, r"«Media histórica» de la web.*\*\*13,5 %\*\*")
        self.assertIn("| Climatología de la propia estación (la prerregistrada) | 10,4 % |", inf)
        for txt in ("% de error medio semanal en una primera prueba", "% d'error mitjà setmanal en una primera prova"):
            self.assertIn(f'error_ref_pen: "13,5 {txt}"', self.app)
            self.assertIn(f'error_ref_est_pen: "10,4 {txt}"', self.app)
        self.assertEqual(self.app.count("error_ref_zona:"), 2)      # Murcia y Castilla-La Mancha: sin error medido

    def test_index_en_es_coincide_con_app(self):
        # la leyenda y los avisos estaticos del HTML son los de la version ES actual (con amarillo)
        self.assertIn("Amarillo: por encima de", self.idx)
        self.assertIn("6,1", self.idx)


if __name__ == "__main__":
    unittest.main()


class Auditoria10(unittest.TestCase):
    def test_suma_python_exige_siete(self):
        R = _load("prototipo_registro_t", WEB / "registro.py")
        self.assertIsNone(R.suma([1, 1, 1, 1, 1, 1]))
        self.assertIsNone(R.suma([1, 1, 1, 1, 1, 1, "1"]))
        self.assertIsNone(R.suma([1, 1, 1, 1, 1, 1, float("nan")]))
        self.assertEqual(R.suma([1, 1, 1, 1, 1, 1, 1]), 7)

    def test_prevision_por_fecha_aunque_falte_p(self):
        M = _load("prototipo_marcador_t3", WEB / "marcador.py")
        e = {"emision": "2026-12-09", "puntos": {"IB04": {
            "e": [1, 1, 1, 1, 1, 2.0, 2.5], "p": [None] * 7, "o": [2.0] * 7}}}
        self.assertEqual(M.ensamblar_sin(e, "IB04", date(2026, 12, 7), {"IB04": {12: 0.5}}),
                         [2.0, 2.5, 1.0, 1.0, 1.0, 1.0, 1.0])
        # falta el mes en la tabla: la semana no se puntua
        self.assertIsNone(M.ensamblar_sin(e, "IB04", date(2026, 12, 7), {"IB04": {1: 0.5}})[2])

    def test_ahc_peninsula_sin_estacion(self):
        t = json.loads((WEB / "datos" / "ahc_sin_estacion_peninsula.json").read_text())["ahc"]
        f = json.loads((WEB / "modelo_peninsula" / "ficha.json").read_text())
        self.assertEqual(sorted(t), sorted(f["estaciones"]))
        # la media de las 126 da el AHC de la ficha; cada tabla «sin» difiere un poco de ella
        self.assertTrue(all(len(v) == 12 for v in t.values()))
        self.assertNotEqual(t["AL01"]["7"], f["ahc_mensual"]["valores"]["7"])

    def test_politica_y_accesibilidad(self):
        pol = (WEB / "site" / "privacidad.html").read_text(encoding="utf-8")
        for txt in ("resultados semanales", "resultats setmanals", "Al darte de baja", "En donar-te de baixa"):
            self.assertIn(txt, pol)
        idx = (WEB / "site" / "index.html").read_text(encoding="utf-8")
        self.assertIn('aria-controls="marcador"', idx)
        self.assertIn('data-t="dist_plantas"', idx)
        self.assertNotIn("> m</label>", idx)
        app = (WEB / "site" / "app.js").read_text(encoding="utf-8")
        self.assertIn("ArrowRight", app)
        self.assertNotIn("x === null ? 0 : x", app)          # la lluvia SiAR que falta no pasa a cero
