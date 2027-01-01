"""Estudio 12, fase 0: el recolector no deja pasar valores y se para cuando debe. Sin red."""
import datetime as dt
import importlib.util
import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def carga(nombre):
    s = importlib.util.spec_from_file_location("e12_" + nombre, ROOT / "studies/12_galicia" / (nombre + ".py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


R = carga("recoger")
S = carga("situar")
B = carga("boletines")
P = carga("publicacion")
PI = carga("publicacion_id")


def respuesta(medidas, fecha="2017-01-15T00:00:00"):
    return {"listDatosDiarios": [{"data": fecha, "listaEstacions": [
        {"idEstacion": 1, "estacion": "X", "concello": "Y", "provincia": "Z", "utmx": "1", "utmy": "2",
         "listaMedidas": medidas}]}]}


def medida(p, c, v):
    return {"codigoParametro": p, "lnCodigoValidacion": c, "valor": v, "unidade": "u", "nomeParametro": p}


class Recoger(unittest.TestCase):
    def cliente(self, abrir):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.pausas = []
        return R.Cliente(abrir=abrir, dormir=self.pausas.append, parada=Path(d.name) / "parada.json")

    def test_sin_valores(self):
        f = R.filas(respuesta([medida("TA_MAX_1.5m", 1, 777.25), medida("VV_AVG_10m", 9, -9999),
                               medida("ET0_SUM_1.5m", 1, 777.25)]))[0]
        self.assertEqual((f["TA_MAX_1.5m"], f["VV_AVG_10m"]), ("1", "9n"))
        self.assertNotIn("ET0_SUM_1.5m", f)
        self.assertNotIn("777", json.dumps(f))

    def test_no_pide_et0(self):
        self.assertFalse([p for p in R.PARAMETROS if p.startswith(("ET0", "BH"))])
        self.assertEqual(len(R.FECHAS), 40)

    def test_para_al_primer_bloqueo(self):
        for c in (401, 403, 429):
            def abrir(req, timeout, c=c):
                raise urllib.error.HTTPError(req.full_url, c, "", {}, None)
            cl = self.cliente(abrir)
            with self.assertRaises(R.Parada):
                cl.pedir("a", "b")
            with self.assertRaises(R.Parada):  # y no vuelve a pedir
                cl.pedir("a", "b")
            self.assertEqual(cl.peticiones, 1)

    def test_para_a_los_cinco_fallos(self):
        def abrir(req, timeout):
            return io.BytesIO(b"<html>")
        cl = self.cliente(abrir)
        for _ in range(4):
            self.assertIsNone(cl.pedir("a", "b"))
        with self.assertRaises(R.Parada):
            cl.pedir("a", "b")
        self.assertEqual(self.pausas, [5] * 4)

    def test_recuento(self):
        ps = ["TA_MAX_1.5m", "TA_MIN_1.5m", "HR_MAX_1.5m", "HR_MIN_1.5m", "IRD_SUM_1.5m", "VV_AVG_10m"]
        n = R.recuento(R.filas(respuesta([medida(p, 1, 3) for p in ps])), dt.date(2017, 1, 15))
        self.assertEqual((n["n_estaciones"], n["n_completas"], n["codigos"]), (1, 1, "1:1"))
        n = R.recuento(R.filas(respuesta([medida(p, 1, 3) for p in ps[1:]])), dt.date(2017, 1, 15))
        self.assertEqual(n["n_completas"], 0)

    def test_no_vale_otra_fecha(self):
        r = respuesta([medida("TA_MAX_1.5m", 1, 3)], "2026-12-29T00:00:00")
        self.assertEqual(R.del_dia(r, dt.date(2017, 1, 15)), [])
        self.assertEqual(len(R.del_dia(r, dt.date(2026, 12, 29))), 1)

    def test_elige_la_forma_que_funciona(self):
        def abrir(req, timeout):
            bien = "idEst" not in req.full_url
            return io.BytesIO(json.dumps(respuesta([medida("TA_MAX_1.5m", 1, 3)],
                                                   "2017-01-15T00:00:00" if bien else "2026-12-29T00:00:00")).encode())
        forma, detalle = R.elegir_forma(self.cliente(abrir), [1, 2], dt.date(2017, 1, 15))
        self.assertEqual(forma, "fecha")
        self.assertEqual(detalle["fecha"]["parametros"], {"TA_MAX_1.5m": 1})


class Boletines(unittest.TestCase):
    def test_tapa_los_numeros(self):
        t = B.tapar(["Vento", "a", "10", "m", "(2m)", "10", "17,5", "-3.2", "23/01", "1450*", "-9999", "2", "-"])
        self.assertEqual(t, ["Vento", "a", "10", "m", "(2m)", "N", "N", "N", "N", "N*", "SIN_DATO", "N", "-"])

    def test_lee_la_fila(self):
        n, bajo, v = B.leer_fila("*San Fiz " + " ".join(["N"] * 14 + ["-", "--", "N", "**", "N", "N", "-", "N", "N"]))
        self.assertEqual((n, bajo), ("San Fiz", True))
        self.assertEqual((v["tmax"], v["radiacion"], v["viento"]), ("si", "si", "no mide"))
        self.assertIsNone(B.leer_fila("San Fiz N N N"))
        n, bajo, v = B.leer_fila("Coruña-Torre de HérculesN " + "N " * 8 + "N** N N N ** ** -- N N N ** N N")
        self.assertEqual((n, bajo, v["radiacion"], v["viento"]), ("Coruña-Torre de Hércules", False, "sin datos", "si"))

    def test_regla_orientativa(self):
        self.assertTrue(B.cumple(799, {2017, 2018, 2020, 2021, 2022}))
        self.assertFalse(B.cumple(800, {2017, 2018, 2020, 2021, 2022}))
        self.assertFalse(B.cumple(10, {2017, 2020, 2021, 2022, 2026}))


class Publicacion(unittest.TestCase):
    PS = ["TA_MAX_1.5m", "TA_MIN_1.5m", "HR_MAX_1.5m", "HR_MIN_1.5m", "IRD_SUM_1.5m", "VV_AVG_2m"]

    def resp(self, *dias):
        return {"listDatosDiarios": [respuesta([medida(p, 1, 777) for p in self.PS], d + "T00:00:00")
                                     ["listDatosDiarios"][0] for d in dias]}

    def test_clasifica(self):
        ayer = dt.date(2027, 1, 2)
        e = lambda r: P.clasificar(r, ayer)["estado"]
        self.assertEqual(e(self.resp("2027-01-01", "2027-01-02")), "ayer disponible")
        self.assertEqual(e(self.resp("2027-01-01")), "ayer no publicado")
        self.assertEqual(e(self.resp("2027-01-03")), "fallo: otra fecha")
        self.assertEqual(e({"listDatosDiarios": []}), "fallo: vacia")
        self.assertEqual(e(None), "fallo: sin respuesta")
        self.assertNotIn("777", json.dumps(P.clasificar(self.resp("2027-01-02"), ayer)))

    def test_vigila_a_su_hora_y_repite_solo_si_falla(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        ruta, P.RUTA = P.RUTA, Path(d.name) / "p.csv"
        self.addCleanup(lambda: setattr(P, "RUTA", ruta))
        t = [dt.datetime(2026, 12, 31, 23, 0, tzinfo=dt.timezone.utc)]
        def dormir(s):
            t[0] += dt.timedelta(seconds=s)
        res = [{"listDatosDiarios": []}, self.resp("2026-12-30"), self.resp("2026-12-30", "2026-12-31")]
        urls = []
        def abrir(req, timeout):
            urls.append(req.full_url)
            return io.BytesIO(json.dumps(res[len(urls) - 1]).encode())
        c = R.Cliente(abrir=abrir, dormir=dormir, parada=Path(d.name) / "x.json")
        P.vigilar(reloj=lambda: t[0], dormir=dormir, cliente=c)
        f = P.leer()
        self.assertEqual([(x["prevista_utc"][11:16], x["intento"], x["estado"]) for x in f], [
            ("00:30", "1", "fallo: vacia"), ("00:30", "2", "ayer no publicado"), ("02:30", "1", "ayer disponible")])
        self.assertIn("dataIni=30%2F12%2F2026&dataFin=31%2F12%2F2026", urls[0])
        self.assertEqual(Path("/tmp/queda").read_text(), "si")
        dias, n = P.resumen(f)
        self.assertEqual((n["consultas_hechas"], n["fallos_al_primer_intento"], n["fallos_tambien_al_segundo"]), (2, 1, 0))
        self.assertTrue(dias[0]["primera_publicado"])

    def test_segunda_consulta_aparte(self):
        self.assertEqual((P.RUTA.name, P.HORAS[0], len(P.previstas())), ("publicacion.csv", "00:30", 56))  # no cambia
        self.assertEqual((PI.P.RUTA.name, PI.P.HORAS[0], PI.P.HORAS[-1], len(PI.P.previstas())),
                         ("publicacion_id.csv", "00:38", "16:38", 48))
        urls = []
        def abrir(req, timeout):
            urls.append(req.full_url)
            return io.BytesIO(b'{"listDatosDiarios": []}')
        c = R.Cliente(abrir=abrir, dormir=lambda s: None, parada=Path("/nada/parada.json"))
        PI.P.pedir(c, dt.date(2027, 1, 1), dt.date(2027, 1, 2))
        P.pedir(c, dt.date(2027, 1, 1), dt.date(2027, 1, 2))
        self.assertEqual(len(PI.IDS), 6)
        self.assertIn("idEst=" + "%2C".join(PI.IDS), urls[0])
        self.assertNotIn("idEst", urls[1])

    def test_calendario(self):
        self.assertEqual(len(P.previstas()), 56)
        self.assertIsNone(P.siguiente(dt.datetime(2027, 1, 8, tzinfo=dt.timezone.utc), set()))


class Situar(unittest.TestCase):
    def filas(self, dias, cod="1", viento="VV_AVG_10m"):
        return [{"fecha": d, **{p: cod for p in S.OTRAS}, viento: cod} for d in dias]

    def test_util(self):
        dias = [f"{a}-01-15" for a in (2017, 2018, 2020, 2021, 2022)]
        con = S.anos(self.filas(dias), ("1", "5"), 1)
        self.assertTrue(S.util(799, con))
        self.assertFalse(S.util(800, con))           # por debajo de 800 m
        self.assertFalse(S.util(100, con - {2017}))  # 2 anos de 2017-2019
        self.assertFalse(S.util(100, con - {2022}))  # 3 anos de 2020-2025
        self.assertEqual(S.anos(self.filas(dias), ("1", "5"), 3), set())
        self.assertEqual(S.anos(self.filas(dias, cod="0"), ("1", "5"), 1), set())
        self.assertEqual(S.anos(self.filas(dias, cod="1n"), ("1", "5"), 1), set())  # sin valor no cuenta

    def test_hacen_falta_las_cuatro_variables(self):
        f = self.filas(["2017-01-15"])[0]
        self.assertTrue(S.dia_completo(f, ("1", "5")))
        for p in (*S.OTRAS, "VV_AVG_10m"):
            self.assertFalse(S.dia_completo({**f, p: ""}, ("1", "5")))

    def test_concello(self):
        cuadrado = {"15001": ("Coruña, A", [[(-9, 43), (-8, 43), (-8, 44), (-9, 44), (-9, 43)]])}
        self.assertEqual(S.comprobar_concello(43.5, -8.5, "A CORUÑA", cuadrado)[0], "dentro")
        self.assertEqual(S.comprobar_concello(43.5, -7.995, "A Coruña", cuadrado)[0], "limite")
        self.assertTrue(S.comprobar_concello(43.5, 8.5, "A Coruña", cuadrado)[0].startswith("fuera"))


if __name__ == "__main__":
    unittest.main()
