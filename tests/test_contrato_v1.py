"""Datos estables v1 para apps externas (prototipo_web/CONTRATO_DATOS.md). Si uno falla, no cambies el test: el formato
publicado no se toca; se adapta publicar_v1.py o se crea una v2."""
import copy
import importlib.util
import json
import shutil
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "prototipo_web"
spec = importlib.util.spec_from_file_location("publicar_v1", WEB / "publicar_v1.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

# Copia escrita a mano, a proposito: no sale del programa que se comprueba.
CAMPOS_REGION = {"contrato", "region", "generado_utc", "fecha_calculo", "lunes", "dias_pasada", "dias_semana", "cultivos",
                 "suelos", "estaciones", "puntos"}
CAMPOS_PUNTO = {"id", "lat", "lon", "alt", "dominio", "et0_pasada", "lluvia_pasada", "semana_hoy", "semana_hoy_tipo",
                "lluvia_semana", "lluvia_pasada_fuente", "lluvia_semana_fuente", "siar_pasada"}
CAMPOS_INDICE = {"contrato", "generado_utc", "regiones", "avisos", "atribucion", "licencia", "documentacion"}
CAMPOS_INDICE_REGION = {"id", "nombre", "estado", "disponible", "fichero", "fecha_calculo", "lunes", "bbox", "max_km",
                        "dominios_con_error", "lluvia_pasada", "errores"}
CAMPOS_ERROR = {"id", "magnitud", "estado", "valor", "unidad", "metrica", "periodo", "estudio", "enlace", "texto"}


class ContratoV1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = Path(cls.tmp.name)
        origen = json.loads((WEB / "site/data/ultimo.json").read_text(encoding="utf-8"))
        (cls.d / "ultimo.json").write_text(json.dumps(origen), encoding="utf-8")
        # la peninsula no esta en el repo: misma forma, con puntos de mas y sin fuente de la lluvia
        pen = copy.deepcopy(origen)
        base = [p for p in pen["puntos"] if p["id"] not in pen["estaciones"]]
        for p in pen["puntos"]:
            p.pop("lluvia_pasada_fuente", None), p.pop("lluvia_semana_fuente", None)
        pen["puntos"] += [{**base[i % len(base)], "id": f"X{i}"} for i in range(1400)]
        (cls.d / "peninsula").mkdir()
        (cls.d / "peninsula/ultimo.json").write_text(json.dumps(pen), encoding="utf-8")
        for z in ("murcia", "castilla_la_mancha"):                 # tampoco estan en el repo: la misma forma
            (cls.d / z).mkdir()
            (cls.d / z / "ultimo.json").write_text(json.dumps(pen), encoding="utf-8")
        cls.ix = P.publicar(cls.d)
        cls.conf = {r["id"]: r for r in json.loads(P.REGIONES.read_text(encoding="utf-8"))["regiones"]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def leer(self, f):
        return json.loads((self.d / "v1" / f).read_text(encoding="utf-8"))

    def test_no_se_pierde_ningun_campo(self):
        ix = self.leer("indice.json")
        self.assertLessEqual(CAMPOS_INDICE, set(ix))
        self.assertEqual(ix["contrato"], 1)
        for r in ix["regiones"]:
            self.assertLessEqual(CAMPOS_INDICE_REGION, set(r))
            self.assertTrue(r["disponible"], r["id"])
            for e in r["errores"]:
                self.assertLessEqual(CAMPOS_ERROR, set(e))
            d = self.leer(r["fichero"])
            self.assertLessEqual(CAMPOS_REGION, set(d))
            for p in d["puntos"]:
                self.assertLessEqual(CAMPOS_PUNTO, set(p))

    def test_sin_aemet_el_indice_no_dice_aemet(self):
        d = {"puntos": [{"lluvia_pasada_fuente": list("SSSSSSO")}, {"lluvia_pasada_fuente": None}]}
        self.assertTrue(P.solo_siar(d))
        self.assertFalse(P.solo_siar({"puntos": [{"lluvia_pasada_fuente": list("AASSSSS")}]}))
        self.assertFalse(P.solo_siar({"puntos": [{"lluvia_pasada_fuente": None}]}))
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "peninsula").mkdir()
            for f in ("ultimo.json", "peninsula/ultimo.json"):
                o = json.loads((self.d / f).read_text(encoding="utf-8"))
                for p in o["puntos"]:
                    p["lluvia_pasada_fuente"] = ["S"] * 7
                (t / f).write_text(json.dumps(o), encoding="utf-8")
            for r in P.publicar(t)["regiones"]:
                if "AEMET" not in self.conf[r["id"]]["lluvia_pasada"]["es"]:      # Murcia y CLM: Open-Meteo, no cambia
                    self.assertEqual(r["lluvia_pasada"], self.conf[r["id"]]["lluvia_pasada"])
                    continue
                self.assertEqual(r["lluvia_pasada"], P.SIN_AEMET)
                self.assertIn("lluvia_solo_siar", [e["id"] for e in r["errores"]])

    def test_lluvia_de_la_peninsula_es_la_del_05_3(self):
        import csv
        with open(ROOT / "studies/05_3_lluvia_peninsula/results/error_lluvia.csv", encoding="utf-8") as f:
            mae = {r["fuente"]: round(float(r["mae"]), 1) for r in csv.DictReader(f) if (r["por"], r["grupo"]) == ("periodo", "2020-2025")}
        e = {x["id"]: x for x in self.conf["peninsula"]["errores"]}
        self.assertEqual((e["lluvia"]["valor"], e["lluvia_solo_siar"]["valor"]), (mae["R4"], mae["R2"]))
        self.assertIn(str(mae["R4_lunes"]).replace(".", ",") + " mm", e["lluvia"]["texto"]["es"])
        app = (WEB / "site/app.js").read_text(encoding="utf-8")
        for k in mae.values():
            self.assertIn(f"{k:.1f} mm".replace(".", ","), app)

    def test_error_solo_modelo_de_murcia_y_clm_es_el_del_07(self):
        import csv
        with open(ROOT / "studies/07_validacion_externa/results/metrics.csv", encoding="utf-8") as f:
            v = {r["region"]: round(float(r["mae_sem_pct"]), 1)
                 for r in csv.DictReader(f) if (r["periodo"], r["method"]) == ("TEST", "M_estrella")}
        for z, k in (("murcia", "MU"), ("castilla_la_mancha", "CLM")):
            e, = [x for x in self.conf[z]["errores"] if x["magnitud"] == "et0_solo_modelo"]
            self.assertEqual(e["valor"], v[k])
            for l in ("es", "ca"):
                self.assertIn(f"{v[k]:.1f} %".replace(".", ","), e["texto"][l])

    def test_regiones_y_ficheros_que_ya_se_publican(self):
        self.assertLessEqual({("baleares", "baleares.json"), ("peninsula", "peninsula.json")},
                             {(r["id"], r["fichero"]) for r in self.ix["regiones"]})

    def test_mismos_valores_que_la_pagina(self):
        a = {p["id"]: p for p in json.loads((self.d / "ultimo.json").read_text(encoding="utf-8"))["puntos"]}
        for p in self.leer("baleares.json")["puntos"]:
            for k in ("et0_pasada", "lluvia_pasada", "semana_hoy", "semana_hoy_tipo", "lluvia_semana"):
                self.assertEqual(p[k], a[p["id"]][k])

    def test_detecta_datos_malos(self):
        bueno, r = self.leer("baleares.json"), self.conf["baleares"]
        self.assertEqual(P.fallos(bueno, r), [])
        for cambio in (lambda d: d.pop("dias_semana"), lambda d: d["puntos"][0].pop("lluvia_semana"),
                       lambda d: d["puntos"][0].update(semana_hoy=[1, 2]), lambda d: d["puntos"][0].update(et0_pasada=[-1] * 7),
                       lambda d: d["puntos"][0].update(semana_hoy=["1"] * 7), lambda d: d["puntos"][0].update(semana_hoy_tipo=["x"] * 7),
                       lambda d: d.update(puntos=d["puntos"][:50]), lambda d: d.update(lunes="2026-12-22"),
                       lambda d: d["cultivos"].pop("olivo"), lambda d: d["suelos"].pop("franco_arenoso")):
            d = copy.deepcopy(bueno)
            cambio(d)
            self.assertNotEqual(P.fallos(d, r), [])

    def test_dias_despues_del_domingo(self):
        """Añadido el 2027-01-01: solo los dias que cubre la prevision, y sin ellos la region se publica igual."""
        r = self.conf["baleares"]
        origen = json.loads((self.d / "ultimo.json").read_text(encoding="utf-8"))
        lunes = date.fromisoformat(origen["lunes"])
        for n in range(7):                                      # de lunes a domingo
            o = copy.deepcopy(origen)
            o["fecha_calculo"] = (lunes + timedelta(days=n)).isoformat()
            o["dias_despues"] = [(lunes + timedelta(days=7 + i)).isoformat() for i in range(n)]
            for p in o["puntos"]:
                p["et0_despues"] = [1.5] * n
            d = P.region(o, r)
            self.assertEqual(P.fallos(d, r), [])
            self.assertEqual((d["dias_despues"], d["puntos"][0]["et0_despues"]), (o["dias_despues"], [1.5] * n))
        for cambio in (lambda d: d["dias_despues"].pop(), lambda d: d["puntos"][0]["et0_despues"].pop(),
                       lambda d: d["puntos"][0].update(et0_despues=[99] * 6), lambda d: d["dias_despues"].reverse()):
            malo = copy.deepcopy(d)
            cambio(malo)
            self.assertNotEqual(P.fallos(malo, r), [])
        d["puntos"][0]["et0_despues"][2] = None                 # un dia sin dato es null
        self.assertEqual(P.fallos(d, r), [])
        for k in [origen] + origen["puntos"]:                   # un ultimo.json anterior
            k.pop("dias_despues", None), k.pop("et0_despues", None)
        d = P.region(origen, r)
        self.assertEqual((P.fallos(d, r), d["dias_despues"], d["puntos"][0]["et0_despues"]), ([], [], []))

    def test_origen_de_la_et0(self):
        """Añadido el 2027-01-01: opcional y de toda la region; con valores fuera de la lista no se publica."""
        r = self.conf["baleares"]
        origen = json.loads((self.d / "ultimo.json").read_text(encoding="utf-8"))
        origen.pop("et0_pasada_origen", None), origen.pop("semana_hoy_origen", None)
        d = P.region(origen, r)                                 # un ultimo.json anterior
        self.assertEqual((P.fallos(d, r), d["et0_pasada_origen"], d["semana_hoy_origen"]), ([], None, None))
        origen.update(et0_pasada_origen=["E"] * 6 + ["M"], semana_hoy_origen=["E", "M", None, "P", "P", "P", "P"])
        d = P.region(origen, r)
        self.assertEqual((P.fallos(d, r), d["semana_hoy_origen"][1]), ([], "M"))
        for k, v in (("et0_pasada_origen", ["P"] * 7), ("et0_pasada_origen", ["E"] * 6), ("semana_hoy_origen", ["X"] * 7), ("semana_hoy_origen", 3)):
            self.assertNotEqual(P.fallos({**d, k: v}, r), [])

    def test_region_rota_no_se_publica_y_la_otra_si(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            shutil.copy(self.d / "ultimo.json", t / "ultimo.json")
            ix = {r["id"]: r for r in P.publicar(t)["regiones"]}
            self.assertTrue(ix["baleares"]["disponible"])
            self.assertFalse(ix["peninsula"]["disponible"])
            self.assertIsNone(ix["peninsula"]["lunes"])
            self.assertFalse((t / "v1/peninsula.json").exists())

    def test_comprobar_lo_publicado(self):
        leer = lambda u: self.leer(u.rsplit("/", 1)[1])                                        # noqa: E731
        f = date.fromisoformat(self.leer("baleares.json")["fecha_calculo"])
        self.assertEqual(P.comprobar("https://x/v1", f, leer), [])
        self.assertEqual(len(P.comprobar("https://x/v1", f + timedelta(days=5), leer)), len(self.conf))  # datos viejos

    def test_cada_error_sale_de_un_estudio_que_existe(self):
        base = "https://github.com/lependens/Capitulo-2/blob/main/"
        for r in self.conf.values():
            for e in r["errores"]:
                self.assertTrue(e["enlace"].startswith(base) and (ROOT / e["enlace"][len(base):]).exists(), e["id"])
                if e["valor"] is not None:                                      # la cifra del texto es la del campo
                    v = str(e["valor"]).replace(".", ",")
                    self.assertIn(v, e["texto"]["es"])
                    self.assertIn(v, e["texto"]["ca"])


if __name__ == "__main__":
    unittest.main()
