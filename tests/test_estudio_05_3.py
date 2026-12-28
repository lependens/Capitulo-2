"""Descarga AEMET del estudio 05.3: clave, limites, repeticion y recuentos. Sin red."""
import contextlib
import datetime as dt
import importlib.util
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("download_053", ROOT / "tools/download_053.py")
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)
CLAVE = "eyJ.CLAVE-SECRETA.xyz"


def nada(_s):
    return None


class FalsoAemet:
    """Los dos pasos de OpenData; las peticiones cuyo numero esta en fallan dan error una vez."""

    def __init__(self, inv, fallan=(), prec="1,5"):
        self.inv, self.fallan, self.prec, self.n, self.urls, self.datos = inv, set(fallan), prec, 0, [], {}

    def __call__(self, url, headers):
        self.urls.append(url)
        assert CLAVE not in url
        if url in self.datos:
            assert "api_key" not in headers
            return json.dumps(self.datos[url]).encode("latin-1")
        assert headers["api_key"] == CLAVE
        self.n += 1
        if self.n in self.fallan:
            raise D.W.AemetError("HTTP 500")
        if "inventario" in url:
            filas = self.inv
        else:
            a, b = (dt.date.fromisoformat(x) for x in re.findall(r"fecha(?:ini|fin)/(\d{4}-\d\d-\d\d)", url))
            m = re.search(r"/estacion/(.*)$", url)
            ids = m.group(1).split(",") if m else [e["indicativo"] for e in self.inv]
            if len(ids) > 25 and m:
                return json.dumps({"estado": 404, "descripcion": f"maximo 25 {CLAVE}"}).encode()
            filas = [{"indicativo": i, "fecha": str(a + dt.timedelta(days=k)), "prec": self.prec}
                     for i in ids for k in range((b - a).days + 1)]
        u = f"https://{D.W.HOST}/opendata/sh/{self.n}"
        self.datos[u] = filas
        return json.dumps({"estado": 200, "descripcion": "exito", "datos": u}).encode()


def inventario(n=30):
    prov = D.DENTRO + D.LIMITROFES
    inv = [{"indicativo": f"X{k:03d}", "nombre": f"E{k}", "provincia": prov[k % 16], "latitud": "370000N",
            "longitud": "050000W"} for k in range(n)]
    inv[0]["provincia"] = "ALMERÍA"
    return inv + [{"indicativo": "B001", "provincia": "ILLES BALEARS", "latitud": "390000N", "longitud": "030000E"}]


class Descarga(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.out = Path(self.t.name)
        self.salida = io.StringIO()
        cm = contextlib.redirect_stdout(self.salida)
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)

    def sin_clave(self):
        self.assertNotIn(CLAVE, self.salida.getvalue())
        for p in self.out.rglob("*"):
            if p.is_file():
                b = p.read_bytes()
                self.assertNotIn(CLAVE.encode(), D.gzip.decompress(b) if p.suffix == ".gz" else b)

    def test_ventanas_cubren_el_periodo_sin_solape(self):
        dias = [a + dt.timedelta(days=k) for a, b in D.ventanas() for k in range((b - a).days + 1)]
        self.assertEqual(len(dias), 2496)
        self.assertEqual((dias[0], dias[-1], len(set(dias))), (D.START, D.END, 2496))

    def test_fase0(self):
        D.fase0(CLAVE, self.out, FalsoAemet(inventario()), nada)
        self.assertEqual(len(json.loads((self.out / "inventario.json").read_text())), 30)  # sin Baleares
        p = json.loads((self.out / "fase0.json").read_text())["pruebas_de_limite"]
        self.assertEqual([x["estado"] for x in p if x["estaciones"] == 26], [404])
        self.sin_clave()

    def test_descarga_repesca_y_no_repite(self):
        inv = inventario()
        D.fase0(CLAVE, self.out, FalsoAemet(inv), nada)
        f = FalsoAemet(inv, fallan=(2, 5))
        self.assertEqual(D.diarios(CLAVE, self.out, self.out / "crudos", f, nada), 0)
        man = D.resumen(self.out)
        self.assertTrue(all(s["con_dato"] == 2496 for s in man["pluviometros"]))
        self.assertEqual(man["peticiones"], 14 * 2)
        antes = {p.name: p.read_bytes() for p in self.out.glob("prec_*")}
        g = FalsoAemet(inv)
        self.assertEqual(D.diarios(CLAVE, self.out, None, g, nada), 0)
        self.assertEqual(g.n, 0)
        self.assertEqual(antes, {p.name: p.read_bytes() for p in self.out.glob("prec_*")})
        self.sin_clave()

    def test_lo_que_no_se_baja_se_cuenta(self):
        inv = inventario()
        D.fase0(CLAVE, self.out, FalsoAemet(inv), nada)
        with mock.patch.object(D, "RONDAS", 1):
            self.assertEqual(D.diarios(CLAVE, self.out, None, FalsoAemet(inv, fallan=(3,)), nada), 1)

    def test_filas_ajenas_o_contradictorias(self):
        a, b = dt.date(2024, 1, 1), dt.date(2024, 1, 2)
        ok = {"indicativo": "X", "fecha": "2024-01-01", "prec": "Ip"}
        self.assertEqual(D.comprobar([ok, ok], {"X"}, a, b), {("X", "2024-01-01"): "Ip"})
        for mal in ({**ok, "indicativo": "Y"}, {**ok, "fecha": "2024-01-03"}, {**ok, "prec": "1,0"}):
            with self.assertRaises(D.W.AemetError):
                D.comprobar([ok, mal], {"X"}, a, b)

    def test_recuento_de_valores(self):
        inv = inventario()
        D.fase0(CLAVE, self.out, FalsoAemet(inv), nada)
        filas = [{"indicativo": "X000", "fecha": f"2024-01-0{k + 1}", "prec": v}
                 for k, v in enumerate(("Ip", "Acum", "", "3,2", "raro"))]
        D.escribir_csv(self.out / "prec_2024.csv.gz", D.CAMPOS, filas)
        s = D.resumen(self.out)
        x = s["pluviometros"][0]
        self.assertEqual((x["filas"], x["con_dato"], x["ip"], x["acum"], x["vacio"]), (5, 2, 1, 1, 1))
        self.assertEqual(s["valores_no_reconocidos"], {"raro": 1})

    def test_error_inesperado_no_ensena_la_clave(self):
        with mock.patch.dict("os.environ", {"AEMET_API_KEY": CLAVE}), \
                mock.patch.object(D, "fase0", side_effect=ValueError(f"cabecera {CLAVE}")):
            with self.assertRaises(SystemExit) as e:
                D.main(["fase0"])
        self.assertNotIn(CLAVE, str(e.exception))


if __name__ == "__main__":
    unittest.main()
