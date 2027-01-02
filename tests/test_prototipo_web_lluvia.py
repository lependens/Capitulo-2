"""Lluvia de la web de Baleares (SIAR + AEMET, R4 del 05.2): reglas, clave de AEMET y fallos. Sin red."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock
from urllib import error

ROOT = Path(__file__).resolve().parents[1]
PW = ROOT / "prototipo_web"
_spec = importlib.util.spec_from_file_location("prototipo_lluvia", PW / "lluvia.py")
L = importlib.util.module_from_spec(_spec)
sys.modules["prototipo_lluvia"] = L
_spec.loader.exec_module(L)

CLAVE = "eyJ.CLAVE-SECRETA.xyz"
F = date(2026, 12, 28)
PS = {"IB02": (39.68, 2.94), "IB08": (40.0, 4.1)}
PA = {"B1": (39.60, 2.90), "BM": (39.9, 4.2)}


def filas(ids, desde, hasta, prec="1,5"):
    return [{"fecha": (desde + timedelta(days=k)).isoformat(), "indicativo": i, "prec": prec}
            for i in ids for k in range((hasta - desde).days + 1)]


class Reglas(unittest.TestCase):
    def test_valores_aemet(self):
        for v, x in (("Ip", 0.0), ("Acum", None), ("", None), (None, None), ("12,4", 12.4), ("0,0", 0.0), ("x", None), ("nan", None)):
            self.assertEqual(L.valor_aemet(v), x, v)

    def test_44_estaciones_en_dos_peticiones(self):
        self.assertEqual(len(L.posiciones_aemet()), 44)
        self.assertLessEqual(L.MAX_IDS, 25)

    def test_idw_y_fuente(self):
        v, f = L.lluvia_dia(39.65, 2.92, {"IB02": 10.0, "IB08": None}, {"B1": 0.0}, PS, PA, 5.0)
        d1, d2 = L.I.km(39.65, 2.92, *PS["IB02"]), L.I.km(39.65, 2.92, *PA["B1"])
        self.assertAlmostEqual(v, (10 / d1 ** 2) / (1 / d1 ** 2 + 1 / d2 ** 2))
        self.assertEqual(f, "A")
        self.assertEqual(L.lluvia_dia(39.65, 2.92, {"IB02": 10.0}, {}, PS, PA, 5.0), (10.0, "S"))
        self.assertEqual(L.lluvia_dia(39.65, 2.92, {}, {"B1": 2.0}, PS, PA, 5.0), (2.0, "E"))
        self.assertEqual(L.lluvia_dia(39.65, 2.92, {}, {}, PS, PA, 5.0), (5.0, "O"))
        self.assertEqual(L.lluvia_dia(39.65, 2.92, {}, {}, PS, PA, None), (None, None))      # nunca cero

    def test_menorca(self):
        m = (39.95, 4.0)
        self.assertEqual(L.lluvia_dia(*m, {"IB02": 9.0}, {}, PS, PA, 3.0), (3.0, "O"))            # solo Mallorca
        self.assertEqual(L.lluvia_dia(*m, {"IB02": 9.0}, {"B1": 9.0}, PS, PA, 3.0), (3.0, "O"))   # AEMET, pero de Mallorca
        self.assertEqual(L.lluvia_dia(*m, {"IB02": 9.0, "IB08": 1.0}, {}, PS, PA, 3.0)[1], "S")
        self.assertEqual(L.lluvia_dia(*m, {"IB02": 9.0}, {"BM": 1.0}, PS, PA, 3.0)[1], "A")

    def test_serie_solo_dias_pasados(self):
        ll = L.Lluvia({"2026-12-26": {"IB02": 4.0}, "2026-12-28": {"IB02": 7.0}}, {}, PS, PA)
        dias = [date(2026, 12, 26), date(2026, 12, 27), date(2026, 12, 28)]
        self.assertEqual(ll.serie(39.68, 2.94, dias, [1.0, 2.0, 3.0], F), ([4.0, 2.0, None], ["S", "O", None]))


class Clave(unittest.TestCase):
    """La clave solo viaja en la cabecera de la primera peticion y no aparece en ningun fichero ni mensaje."""

    def correr(self, get, raw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            fallos = L.cmd_descargar(F, CLAVE, raw, get, sleep=lambda s: None)
        return fallos, out.getvalue()

    def sin_clave(self, raw, salida):
        self.assertNotIn(CLAVE, salida)
        import gzip
        for p in Path(raw).rglob("*"):
            if p.is_file():
                b = gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
                self.assertNotIn(CLAVE.encode(), b)

    def test_descarga_correcta(self):
        pet = []

        def get(url, headers):
            pet.append((url, headers))
            if "/sh/" in url:
                return json.dumps(filas(["B013X", "B893"], F - timedelta(days=14), F - timedelta(days=4))).encode()
            return json.dumps({"estado": 200, "datos": "https://opendata.aemet.es/opendata/sh/abc"}).encode()

        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            fallos, salida = self.correr(get, t)
            self.assertEqual(fallos, 0)
            self.assertEqual(len(pet), 4)
            self.assertTrue(all(CLAVE not in u for u, _ in pet))
            self.assertEqual([h.get("api_key") for _, h in pet], [CLAVE, None, CLAVE, None])
            self.sin_clave(t, salida)
            self.assertEqual(L.store.verify(t), [])                                  # SHA256 del manifiesto
            self.assertEqual(self.correr(get, t)[0], 0)
            self.assertEqual(len(pet), 4)                                            # una vez al dia
            a = L.leer_aemet(F - timedelta(days=14), t)
            self.assertEqual(a["2026-12-24"], {"B013X": 1.5, "B893": 1.5})
            self.assertNotIn("2026-12-25", a)

    def test_errores_sin_clave(self):
        def boom(url, headers):
            raise RuntimeError(f"fallo con {headers} en {url}")

        casos = [boom,
                 lambda u, h: json.dumps({"estado": 401, "descripcion": f"API key invalido {CLAVE}"}).encode(),
                 lambda u, h: f"<html>{CLAVE}</html>".encode(),
                 lambda u, h: json.dumps({"estado": 200, "datos": f"https://otro.example/{CLAVE}"}).encode(),
                 lambda u, h: json.dumps([CLAVE]).encode()]
        for get in casos:
            with tempfile.TemporaryDirectory() as t:
                fallos, salida = self.correr(get, Path(t))
                self.assertEqual(fallos, 2)
                self.sin_clave(t, salida)

    def test_pedir_no_repite_el_texto_del_error(self):
        class Abre:
            def open(self, req, timeout):
                raise error.HTTPError(req.full_url, 401, f"no {CLAVE}", {}, io.BytesIO(CLAVE.encode()))
        with mock.patch.object(L.request, "build_opener", return_value=Abre()):
            with self.assertRaises(L.AemetError) as cm:
                L.pedir("https://opendata.aemet.es/x", {"api_key": CLAVE}, sleep=lambda s: None)
        self.assertEqual(str(cm.exception), "HTTP 401")

    def test_sin_redirecciones(self):
        self.assertIsNone(L._SinRedireccion().redirect_request(None, None, 302, "", {}, "https://otro.example"))

    def test_sin_clave_configurada_termina_bien(self):
        with mock.patch.dict(L.os.environ, {}, clear=True), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(L.cmd_descargar(F), 1)


class Fallos(unittest.TestCase):
    EST = [{"punto_id": k, "lat": str(v[0]), "lon": str(v[1])} for k, v in PS.items()]

    def test_sin_aemet_solo_siar_y_sin_nada_open_meteo(self):
        ver = {("IB02", "2026-12-26"): {"et0": 1.0, "lluvia": 4.0}}
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            ll = L.cargar(ver, self.EST, F - timedelta(days=7), Path(t))
            self.assertEqual(ll.serie(39.68, 2.94, [date(2026, 12, 26)], [1.0], F), ([4.0], ["S"]))
            ll = L.cargar({}, self.EST, F - timedelta(days=7), Path(t), inventario=Path(t) / "no.json")
            self.assertEqual(ll.serie(39.68, 2.94, [date(2026, 12, 26)], [1.0], F), ([1.0], ["O"]))

    def test_descarga_estropeada_usa_la_anterior(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            from datetime import datetime, timezone
            for dia, prec in ((26, "1,0"), (27, "2,0"), (28, "3,0")):
                L.store.save_raw(L.PRODUCT, "grupo0", f"2026-12-{dia}", "u", json.dumps(
                    filas(["B893"], date(2026, 12, 20), date(2026, 12, 21), prec)).encode(), t, datetime(2026, 12, dia, tzinfo=timezone.utc))
            f28 = next(t.rglob("2026-12-28*"))
            f28.write_bytes(b"roto")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(L.leer_aemet(date(2026, 12, 14), t)["2026-12-20"], {"B893": 2.0})


class Peninsula(unittest.TestCase):
    """05.3: 50 km como maximo, 203 pluviometros AEMET y los SIAR de las capturas."""

    def test_red(self):
        pa, ps = L.posiciones_aemet_peninsula(), L.posiciones_siar_peninsula()
        self.assertEqual(len(pa), 203)
        self.assertEqual(-(-len(pa) // L.MAX_IDS), 9)                       # peticiones al dia
        self.assertIn("J01", ps)
        self.assertEqual({f"H{n}" for n in range(102, 108)} & set(ps), set())   # «bajo plastico»

    def test_limite_de_50_km(self):
        ps, pa = {"X1": (38.0, -5.0), "X2": (38.6, -5.0)}, {"Y": (38.0, -5.1)}      # X2 a 66,7 km de X1
        p = (38.0, -5.0)
        f = lambda s, a, **k: L.lluvia_dia(*p, s, a, ps, pa, 7.0, **k)  # noqa: E731
        self.assertEqual(f({"X2": 9.0}, {}, max_km=50), (7.0, "O"))
        self.assertEqual(f({"X2": 9.0}, {}), (9.0, "S"))                    # Baleares: sin limite
        self.assertEqual(f({"X2": 9.0}, {"Y": 1.0}, max_km=50), (1.0, "E"))
        ll = L.Lluvia({"2026-12-26": {"X2": 9.0}}, {}, ps, pa, 50)
        self.assertEqual(ll.serie(*p, [date(2026, 12, 26)], [7.0], F), ([7.0], ["O"]))

    def test_cargar_con_y_sin_aemet(self):
        ps = L.posiciones_siar_peninsula()
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            t = Path(t)
            for c, filas_ in (("a", [("J01", "4.0"), ("SE01", "999")]), ("b", [("MU02", "2.0")])):
                (t / c).mkdir()
                (t / c / "2026-12-27.csv").write_text("estacion,fecha_civil,EtPMon,Precipitacion,captura_utc\n" + "".join(
                    f"{e},2026-12-26,1.0,{v},2026-12-27T02:00:00Z\n" for e, v in filas_), encoding="utf-8")
            dia = [date(2026, 12, 26)]
            ll = L.cargar_peninsula(F - timedelta(days=7), (t / "a", t / "b", t / "no"), t / "aemet")
            self.assertEqual(ll.siar, {"2026-12-26": {"J01": 4.0, "MU02": 2.0}})            # J01 cuenta; 999 mm, no
            self.assertEqual(ll.serie(*ps["J01"], dia, [9.0], F), ([4.0], ["S"]))           # AEMET caida: solo SIAR
            cerca = next(iter(L.cercanos(*ps["J01"], L.posiciones_aemet_peninsula(), 50)))
            L.store.save_raw(L.PRODUCT, "grupo0", "2026-12-28", "u", json.dumps(filas([cerca], *dia * 2)).encode(), t / "aemet")
            ll = L.cargar_peninsula(F - timedelta(days=7), (t / "a",), t / "aemet")
            self.assertEqual(ll.serie(*ps["J01"], dia, [9.0], F)[1], ["A"])

    def test_aemet_caida_se_para_a_los_dos_grupos(self):
        pet = []

        def get(url, headers):
            pet.append(url)
            raise L.AemetError("TimeoutError")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            n = L.cmd_descargar(F, CLAVE, Path(t), get, sleep=lambda s: None, ids=L.posiciones_aemet_peninsula())
        self.assertEqual((n, len(pet)), (9, 2))

    def test_la_web_da_lo_mismo_que_el_estudio(self):
        try:
            import pandas  # noqa: F401
        except ImportError:
            self.skipTest("sin pandas")
        spec = importlib.util.spec_from_file_location("comprobar_lluvia_pen", PW / "comprobar_lluvia_peninsula.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        with contextlib.redirect_stdout(io.StringIO()):
            r = m.main("2025-11-01", "2025-11-30")                          # un mes lluvioso; el periodo entero, a mano
        self.assertLess(max(r["diferencia_diaria_maxima_R4"], r["diferencia_diaria_maxima_R2"]), 1e-6)


class Reproduce052(unittest.TestCase):
    def test_r4_sin_la_propia_estacion(self):
        try:
            import numpy  # noqa: F401
            import pandas  # noqa: F401
        except ImportError:
            self.skipTest("sin pandas")
        spec = importlib.util.spec_from_file_location("comprobar_lluvia", PW / "comprobar_lluvia.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        with contextlib.redirect_stdout(io.StringIO()):
            r = m.main()
        mae = r["MAE_semanal_2020_2025"]
        self.assertEqual((round(mae["R4"], 2), round(mae["R2"], 2), round(mae["web"], 2)), (3.62, 4.48, 3.62))
        self.assertLess(r["por_estacion"]["IB08"]["web_solo_siar"], r["por_estacion"]["IB08"]["R2"])   # regla de Menorca


class Textos(unittest.TestCase):
    def test_web_y_boletin(self):
        app = (PW / "site" / "app.js").read_text(encoding="utf-8")
        idx = (PW / "site" / "index.html").read_text(encoding="utf-8")
        bol = (PW / "boletin.py").read_text(encoding="utf-8")
        for t in (app, bol):
            for x in ("3,6 mm", "4,5 mm", "5,8 mm", "AEMET", "rovisional"):
                self.assertIn(x, t)
        for k in ("aviso_lluvia_pen:", "aviso_lluvia_siar:", "aviso_lluvia_siar_pen:", "aviso_lluvia_zona:"):
            self.assertEqual(app.count(k), 2, k)
        import re
        for k in ("aviso_lluvia_siar", "aviso_lluvia_siar_pen"):            # sin AEMET, el texto no dice que se use
            for x in re.findall(k + r': "(.*?)",', app):
                self.assertRegex(x, "^(Faltan los datos de AEMET|Falten les dades d'AEMET)")
                self.assertNotIn("SiAR + AEMET", x)
        for x in re.findall(r'aviso_lluvia_zona: "(.*?)",', app):           # Murcia y Castilla-La Mancha no cambian
            self.assertIn("Open-Meteo", x)
            self.assertNotIn("AEMET", x)
        self.assertIn("© AEMET", idx)
        self.assertIn("© AEMET", bol)

    def test_fuente_en_el_boletin(self):
        spec = importlib.util.spec_from_file_location("prototipo_boletin_ll", PW / "boletin.py")
        B = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(B)
        self.assertEqual(B.fuente_lluvia(list("AAAASSS")), "SiAR + AEMET 4 días, solo SiAR 3 días; provisional")
        self.assertEqual(B.fuente_lluvia(list("AAAAAAA")), "SiAR + AEMET")
        self.assertEqual(B.fuente_lluvia(list("AAAAAAO")), "SiAR + AEMET 6 días, Open-Meteo 1 día; provisional")
        self.assertEqual(B.fuente_lluvia(None), "Open-Meteo")


if __name__ == "__main__":
    unittest.main()
