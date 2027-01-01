"""Estudio 12, fase 1. Todo con datos inventados: ni red ni valores de MeteoGalicia o de SIAR.

Los tests del calculo necesitan pandas y un clon de Capitulo-1 (variable CAPITULO1); sin ellos se saltan.
"""
import contextlib
import csv
import datetime as dt
import importlib.util
import io
import json
import math
import os
import random
import tempfile
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E12 = ROOT / "studies/12_galicia"
C1 = Path(os.environ.get("CAPITULO1", ROOT.parent / "lependens/capitulo-1"))
HAY = importlib.util.find_spec("pandas") is not None and (C1 / "scientific_pipeline/src/siar_science").exists()
DESPUES = dt.datetime(2027, 1, 9, tzinfo=dt.timezone.utc)


def carga(nombre):
    s = importlib.util.spec_from_file_location("e12_" + nombre, E12 / (nombre + ".py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


B = carga("fase1_bajar")
U = {"T": "ºC", "H": "%", "I": "10kJ/(m2.día)", "V": "m/s"}


def tiempo(fecha, semilla=0):
    """Un dia inventado, igual siempre para la misma fecha: tmax, tmin, hrmax, hrmin, rs (MJ), u2."""
    r = random.Random(f"{fecha}-{semilla}")
    j = dt.date.fromisoformat(fecha).timetuple().tm_yday
    s = math.sin(2 * math.pi * (j - 105) / 365)
    tx = 19 + 8 * s + r.uniform(-4, 4)
    return [round(tx, 2), round(tx - r.uniform(5, 13), 2), round(r.uniform(85, 99), 1), round(r.uniform(35, 65), 1),
            round((13 + 8 * s) * r.uniform(.5, 1), 2), round(r.uniform(.5, 2.5), 2)]


class Servidor:
    """Imita al servicio: devuelve los dias y estaciones pedidos y, ademas, una estacion ajena y la ET0."""
    def __init__(self, mg, trocear=False):
        self.mg, self.urls, self.trocear = mg, [], trocear

    def __call__(self, req, timeout):
        self.urls.append(req.full_url)
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(req.full_url).query))
        ini, fin = (dt.datetime.strptime(q[k], "%d/%m/%Y").date() for k in ("dataIni", "dataFin"))
        if self.trocear and len(self.urls) % 3 == 1:
            return io.BytesIO(b'{"listDatosDiarios": []}')
        out = []
        while ini <= fin:
            f = str(ini)
            es = [{"idEstacion": int(i), "listaMedidas": self.mg(i, f) + [
                {"codigoParametro": "ET0_SUM_1.5m", "lnCodigoValidacion": 1, "valor": 777.0, "unidade": "L/m2"}]}
                for i in q["idEst"].split(",")]
            es.append({"idEstacion": 10056, "listaMedidas": [
                {"codigoParametro": "TA_MAX_1.5m", "lnCodigoValidacion": 1, "valor": 777.0, "unidade": "ºC"}]})
            out.append({"data": f + "T00:00:00", "listaEstacions": es})
            ini += dt.timedelta(days=1)
        return io.BytesIO(json.dumps({"listDatosDiarios": out}).encode())


def medidas(v, viento="VV_AVG_2m", cod=1, cod_t=None):
    ps = ["TA_MAX_1.5m", "TA_MIN_1.5m", "HR_MAX_1.5m", "HR_MIN_1.5m", "IRD_SUM_1.5m", viento]
    v = [*v[:4], v[4] * 100, v[5]]
    return [{"codigoParametro": p, "lnCodigoValidacion": cod_t if cod_t and p[0] == "T" else cod,
             "valor": x, "unidade": U[p[0]]}
            for p, x in zip(ps, v) if p]


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        self.data, self.res = self.d / "data", self.d / "res"
        self.res.mkdir()

    def bajar(self, grupo, servidor, ahora=DESPUES):
        c = B.recoger.Cliente(abrir=servidor, dormir=lambda s: None, parada=self.d / "parada.json")
        with contextlib.redirect_stdout(io.StringIO()):
            return B.bajar(grupo, c, self.data, self.res, ahora)


class Bajar(Base):
    def test_las_siete_y_ninguna_util(self):
        self.assertEqual(B.permitidas(), set(B.SIETE))
        falso = self.d / "e.csv"
        falso.write_text("idEstacion,util_3de4\n10171,1\n", encoding="utf-8")
        with self.assertRaises(B.Prohibido):
            B.permitidas(estaciones=falso)
        with self.assertRaises(B.Prohibido):
            B.permitidas({"stations_allowed": {**B.config()["stations_allowed"], "10056": {}}})

    def test_no_pide_otra_estacion(self):
        s = Servidor(None)
        c = B.recoger.Cliente(abrir=s, dormir=lambda x: None, parada=self.d / "p.json")
        for ids in (["10056"], ["10171", "10056"], []):
            with self.assertRaises(B.Prohibido):
                B.pedir_mes(c, 2020, 1, ids, ["TA_MAX_1.5m"], DESPUES)
        self.assertEqual(s.urls, [])

    def test_no_pide_antes_del_8_de_enero(self):
        s = Servidor(lambda i, f: medidas(tiempo(f)))
        with self.assertRaises(B.Prohibido):
            self.bajar("prueba", s, dt.datetime(2027, 1, 7, 23, 59, tzinfo=dt.timezone.utc))
        self.assertEqual(s.urls, [])

    def test_descarta_ajenas_et0_y_otras_fechas(self):
        r = {"listDatosDiarios": [{"data": f + "T00:00:00", "listaEstacions": [
            {"idEstacion": i, "listaMedidas": medidas(tiempo(f)) + [{"codigoParametro": "ET0_SUM_1.5m",
             "lnCodigoValidacion": 1, "valor": 777.0, "unidade": "L/m2"}]} for i in (19061, 10056)]}
            for f in ("2020-01-05", "2026-12-29")]}
        f, ajenas = B.filtrar(r, {"19061"}, B.dias(2020, 1), set(B.config()["data"]["variables"]))
        self.assertEqual(({x["idEstacion"] for x in f}, {x["fecha"] for x in f}, len(f), ajenas),
                         ({"19061"}, {"2020-01-05"}, 6, 1))

    def test_resto_exige_c1_y_referencia(self):
        s = Servidor(lambda i, f: medidas(tiempo(f)))
        for c1 in (None, {"cumple": False}, {"cumple": True}):
            if c1:
                (self.res / "control_C1.json").write_text(json.dumps(c1))
            with self.assertRaises(B.Prohibido):
                self.bajar("resto", s)
        self.assertEqual(s.urls, [])

    def test_repite_los_meses_vacios(self):
        s = Servidor(lambda i, f: medidas(tiempo(f)), trocear=True)
        f = self.bajar("control", s)
        self.assertEqual(len({k[0] for k in f}), 2192)
        self.assertEqual({k[1] for k in f}, {"19061", "19062", "19063", "19064"})
        self.assertGreater(len(s.urls), 72)
        with B.gzip.open(self.data / "valores_control.csv.gz", "rt") as fh:
            filas = list(csv.DictReader(fh))
        self.assertNotIn("777.0", {x["valor"] for x in filas})
        self.assertEqual({x["parametro"] for x in filas} - set(B.config()["data"]["variables"]), set())

    def test_tareas(self):
        cfg = B.config()
        t = B.tareas("resto", cfg)
        self.assertEqual((len(B.tareas("control", cfg)), len(t), len(B.tareas("prueba", cfg))), (72, 108, 1))
        self.assertEqual({tuple(x[2]) for x in t if x[0] == 2018}, {("10505",)})
        self.assertEqual({tuple(sorted(x[2])) for x in t if x[0] == 2021}, {("10146", "10171")})


@unittest.skipUnless(HAY, "hace falta pandas y Capitulo-1")
class Calculo(Base):
    @classmethod
    def setUpClass(cls):
        cls.F, cls.G = carga("fase1"), carga("fase1_segunda")

    def capitulo1_falso(self):
        """Clon falso: el codigo de Capitulo-1 y ficheros SIAR inventados."""
        c = self.d / "c1"
        (c / "datos_siar_v3").mkdir(parents=True)
        (c / "scientific_pipeline").symlink_to(C1 / "scientific_pipeline")
        with open(C1 / "datos_siar_v3/LU02_datos_completos.csv", encoding="utf-8-sig") as fh:
            col = next(csv.reader(fh))  # solo la cabecera
        for n, s in enumerate(("C01", "C02", "LU01", "LU02")):
            with open(c / f"datos_siar_v3/{s}_datos_completos.csv", "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, col, restval="")
                w.writeheader()
                d = dt.date(2017, 1, 1)
                while d <= dt.date(2025, 12, 31):
                    v = tiempo(str(d), n)
                    w.writerow({"Fecha": str(d), "Estacion": s, **dict(zip(
                        ("TempMax", "TempMin", "HumedadMax", "HumedadMin", "Radiacion", "VelViento"), v))})
                    d += dt.timedelta(days=1)
        return c

    def todo(self, control=lambda v, f: v, monforte=lambda v, f: v, castro=lambda v, f: v, interpoladas=None):
        n = {"19061": 0, "19062": 1, "19063": 2, "19064": 3, "10171": 3, "10146": 2, "10505": 2}
        k = self.F.WIND_10M_TO_2M
        def mg(i, f):
            v = tiempo(f, n[i])
            if i == "19062" and interpoladas and f < interpoladas:  # Boimorto: temperaturas con codigo 5
                return medidas([v[0] + 2, v[1] - 2, *v[2:]], cod_t=5)
            if i.startswith("19"):
                return medidas(control(v, f))
            v = (monforte if i == "10171" else castro)(v, f)
            if i == "10146":
                return medidas(v)[:5]
            return medidas([*v[:5], v[5] / k], "VV_AVG_10m", 5 if f.endswith("-15") else 1)
        c, s = self.capitulo1_falso(), Servidor(mg)
        F = self.F
        for a, b in (("DATA", self.data), ("RESULTS", self.res),
                     ("parejas", lambda: [{"lista": "x", "a": "C01", "b": "C02", "km": 1.0, "desnivel_m": 0.0}])):
            self.addCleanup(setattr, F, a, getattr(F, a))
            setattr(F, a, b)
        with contextlib.redirect_stdout(io.StringIO()):
            self.bajar("control", s)
            F.main(["control", "--capitulo1", str(c)])
            F.main(["referencia", "--capitulo1", str(c)])
            self.bajar("resto", s)
            F.main(["veredicto", "--capitulo1", str(c)])
        r = json.loads((self.res / "veredicto.json").read_text())
        otra = self.G.cuenta(self.G.monforte(self.data / "valores_resto.csv.gz"),
                             self.G.siar(c / "datos_siar_v3/LU02_datos_completos.csv"))
        return r, otra

    def lee(self, n):
        with open(self.res / n, encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    def test_iguales_sigue(self):
        r, otra = self.todo()
        # solo quedan los metadatos distintos (45 m de altitud)
        self.assertEqual(r["veredicto"], "SIGUE")
        self.assertLess(r["monforte"]["mae_pct"], 0.5)
        self.assertEqual(r["monforte"]["anios_que_cuentan"], [2020, 2021, 2022, 2023, 2024, 2025])
        self.assertAlmostEqual(r["monforte"]["sesgo_pct"], otra["sesgo_pct"], delta=0.002)
        self.assertEqual(r["monforte"]["semanas"], otra["semanas"])
        self.assertLess(r["monforte_solo_codigo_1"]["semanas"], r["monforte"]["semanas"])
        self.assertEqual((r["veredicto_codigos_1_y_5"], r["veredicto_solo_codigo_1"]), ("SIGUE", "SIGUE"))
        self.assertAlmostEqual(float(self.lee("viento_cociente.csv")[0]["siar_entre_mg10"]), 0.748, delta=0.001)
        self.assertEqual(r["rozas_informativa"]["anios_que_cuentan"], [2017, 2018, 2019, 2020])

    def test_radiacion_alta_la_encuentra(self):
        r, otra = self.todo(monforte=lambda v, f: [*v[:4], v[4] * 1.2, v[5]])
        self.assertEqual(r["veredicto"], "SIGUE_CON_AVISO")
        self.assertGreater(r["monforte"]["sesgo_pct"], 5)
        for k in ("sesgo_pct", "mae_pct"):
            self.assertAlmostEqual(r["monforte"][k], otra[k], delta=0.002)
        u = {x["cambia"]: abs(float(x["sesgo_pct"])) for x in self.lee("monforte_una_variable.csv")}
        self.assertEqual(max((k for k in u if k != "todas"), key=u.get), "radiacion")
        self.assertEqual([u[k] for k in ("temperatura", "humedad", "viento")], [0, 0, 0])

    def test_error_solo_en_verano(self):
        r, _ = self.todo(monforte=lambda v, f: [*v[:4], v[4] * (1.3 if "04" <= f[5:7] <= "09" else 1), v[5]])
        p = {x["valor"]: float(x["sesgo_pct"]) for x in self.lee("monforte_por_periodo.csv")}
        self.assertGreater(p["abril-septiembre"], 10)
        self.assertLess(abs(p["octubre-marzo"]), 1)
        self.assertEqual(r["veredicto"], "PARA")

    def test_castro_malo_no_deja_seguir(self):
        r, _ = self.todo(castro=lambda v, f: [v[0] + 0.6, *v[1:]])
        self.assertEqual(r["castro_r_de_lea_solo_codigo_1"]["cumple"], False)
        self.assertAlmostEqual(r["castro_r_de_lea"]["tmax"], 0.6, delta=0.001)
        self.assertEqual(r["veredicto"], "SIGUE_CON_AVISO")

    def test_adenda_boimorto_interpolado(self):
        self.todo(interpoladas="2023-01-16")
        c = json.loads((self.res / "control_C1.json").read_text())
        b, o = c["estaciones"]["19062"], c["regla_original_sin_decidir"]
        self.assertTrue(c["cumple"])
        self.assertEqual((b["pct_cumplen"], b["dias_comunes"]), (100, 1081))  # 2192 dias menos 1111 interpolados
        self.assertFalse(o["cumple"])
        self.assertEqual([k for k, v in o["estaciones"].items() if not v["cumple"]], ["19062"])

    def test_adenda_pocos_dias_medidos_no_es_evaluable(self):
        for desde, cumple in (("2025-03-07", True), ("2025-03-08", False)):  # 300 y 299 dias con codigo 1
            self.setUp()
            with contextlib.suppress(SystemExit):
                self.todo(interpoladas=desde)
            c = json.loads((self.res / "control_C1.json").read_text())
            self.assertEqual((c["cumple"], c["estaciones"]["19062"]["evaluable"]), (cumple, cumple))

    def test_adenda_vale_el_peor(self):
        P = self.F.peor
        self.assertEqual([P("SIGUE", "SIGUE_CON_AVISO"), P("PARA", "SIGUE"), P("DESCRIPTIVA", "SIGUE"),
                          P("DESCRIPTIVA", "PARA"), P("SIGUE", "SIGUE")],
                         ["SIGUE_CON_AVISO", "PARA", "DESCRIPTIVA", "PARA", "SIGUE"])

    def test_c1_para_si_no_coincide(self):
        ayer = lambda v, f: tiempo(str(dt.date.fromisoformat(f) - dt.timedelta(days=1)), 0)
        for malo in (lambda v, f: [*v[:4], v[4] * 1.2, v[5]], ayer):
            self.setUp()
            with self.assertRaises(SystemExit):
                self.todo(control=malo)
            self.assertFalse(json.loads((self.res / "control_C1.json").read_text())["cumple"])
            self.assertFalse((self.data / "valores_resto.csv.gz").exists())

    def test_c1_ve_el_dia_corrido(self):
        c, F = self.capitulo1_falso(), self.F
        t, _ = F.leer_siar(c, "C01", "2020-01-01", "2025-12-31")
        r = F.control_c1({str(i): F.desplazar(t, 1) for i in range(4)}, {str(i): t for i in range(4)})
        e = r["estaciones"]["0"]
        self.assertFalse(r["cumple"])
        self.assertEqual((e["pct_un_dia_antes"], e["mismo_dia_es_el_mejor"]), (100, False))

    def test_limites_literales(self):
        m = lambda s, a, e=True: {"evaluable": e, "sesgo_pct": s, "mae_pct": a}
        si, no = {"cumple": True}, {"cumple": False}
        V = self.F.veredicto
        self.assertEqual([V(m(-5, 8), si), V(m(5.001, 8), si), V(m(5, 8.001), si), V(m(1, 1), no), V(m(10, 12), si),
                          V(m(-10.001, 5), si), V(m(1, 12.001), si), V(m(1, 1, False), si)],
                         ["SIGUE", "SIGUE_CON_AVISO", "SIGUE_CON_AVISO", "SIGUE_CON_AVISO", "SIGUE_CON_AVISO", "PARA",
                          "PARA", "DESCRIPTIVA"])

    def test_unidad_desconocida_para(self):
        self.assertEqual(self.F.factor("IRD_SUM_1.5m", "10kJ/(m2.día)"), 0.01)
        for p, u in (("VV_AVG_10m", "km/h"), ("IRD_SUM_1.5m", "MJ/m2"), ("TA_MAX_1.5m", "")):
            with self.assertRaises(SystemExit):
                self.F.factor(p, u)

    def test_semanas_completas_y_anios(self):
        pd = self.F.pd
        f = [str(dt.date(2020, 1, 6) + dt.timedelta(days=i)) for i in range(20)]
        x = pd.Series(1.0, index=f)
        self.assertEqual(len(self.F.semanas(x, x)), 2)
        self.assertEqual(len(self.F.semanas(x.drop(f[3]), x.drop(f[3]))), 1)
        self.assertEqual(self.F.anios_que_cuentan([f"2020-{i}" for i in range(299)] + [f"2021-{i}" for i in range(300)]), [2021])

    def test_parejas(self):
        n = {}
        for p in self.F.parejas():
            n[p["lista"]] = n.get(p["lista"], 0) + 1
            self.assertNotIn("J01", (p["a"], p["b"]))
        self.assertEqual(n["06.1"], 13)  # las que dice el JSON


if __name__ == "__main__":
    unittest.main()
