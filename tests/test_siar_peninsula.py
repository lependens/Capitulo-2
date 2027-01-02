"""Tests del SIAR diario de la peninsula (tools/siar_peninsula.py) con un cliente SIAR simulado, sin red."""
import csv
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import siar_peninsula as P  # noqa: E402


class Reloj:
    """Hora simulada: sleep la adelanta."""
    def __init__(self, *a):
        self.t = datetime(*a, tzinfo=timezone.utc)

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += timedelta(seconds=s)


class FakeWorker:
    SIAR_NIF, SIAR_PASSWORD = "x", "y"
    CANONICAL_COLUMNS = ["Fecha", "Estacion", "EtPMon", "Precipitacion"]
    FIELD_ALIASES = {}
    API_BASE, TIPO_DATOS = "https://x", "Diarios"

    def __init__(self, reloj, fallan=lambda prov, n: False):
        self.reloj, self.fallan, self.llamadas, self.horas = reloj, fallan, [], []

    @staticmethod
    def _siar_timestamp_to_civil_date(raw):
        return date.fromisoformat(raw[:10])

    def _siar_get(self, url, params, timeout):
        prov, a, b = params["Id"], date.fromisoformat(params["FechaInicial"]), date.fromisoformat(params["FechaFinal"])
        n = sum(1 for x in self.llamadas if x == (prov, a, b))
        self.llamadas.append((prov, a, b))
        self.horas.append(self.reloj.t)
        mal = self.fallan(prov, n)
        datos = [{"Fecha": (a + timedelta(days=k)).isoformat() + "T00:00:00", "Estacion": e, "EtPMon": 1.5,
                  "Precipitacion": 0.0} for k in range((b - a).days + 1) for e in (prov + "01", prov + "99")]

        class R:
            status_code = 403 if mal else 200
            text = "limite superado token=SECRETO" if mal else ""

            def json(self):
                return {"datos": datos}
        return R()


INFO = {"MaxAccesosDia": 7200, "NumAccesosDiaActual": 0, "MaxRegistrosDia": 10000, "RegistrosAcumuladosDia": 0}


def leer(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Peninsula(unittest.TestCase):
    def correr(self, raw, w, reloj, ests=("AL02", "AL01", "BA01"), info=INFO):
        with mock.patch.object(P.probe, "authenticate", return_value=("SECRETO", dict(info))):
            return P.capturar(w, Path(raw), now=reloj.now, ests=list(ests), sleep=reloj.sleep)

    def test_estaciones(self):
        e = P.estaciones()
        self.assertEqual(len(e), 126 + 15)                       # las de M* y las que solo cuentan para la lluvia (05.3)
        self.assertEqual(len(set(e)), len(e))
        self.assertIn("J01", P.SOLO_LLUVIA)
        with open(P.CATALOGO, encoding="utf-8") as f:            # toda la red activa: la respuesta de SIAR ya las trae
            act = {r["station_code"] for r in csv.DictReader(f) if not r["fecha_baja"].strip()}
        self.assertEqual(act - set(e), set())
        self.assertLessEqual(set(P.SOLO_LLUVIA), act)
        provs = P.provincias(e)
        self.assertEqual(sorted(provs), ["AL", "BA", "CA", "CC", "CO", "GR", "H", "J", "MA", "SE"])
        self.assertEqual(sorted(p for d in P.BARRIDO_DIA.values() for p in d), sorted(provs))   # todas, una vez por semana

    def test_noche_normal_cabe_antes_de_o1_y_bajo_100_registros(self):
        act = P.activas()
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P, "huecos", return_value=[]):
            for k in range(7):
                hoy = date(2026, 12, 21) + timedelta(days=k)
                pet = P.peticiones(Path(tmp), hoy, P.estaciones())
                self.assertEqual(sum(x[0] == "diaria" for x in pet), 10)
                self.assertLessEqual(len(pet), 24)
                self.assertTrue(all(act[p] * ((b - a).days + 1) <= 70 for _c, p, a, b, _e in pet))

    def test_huecos(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "capturas").mkdir()
            hoy = date(2026, 12, 22)
            with open(Path(tmp) / "capturas" / "x.csv", "w") as f:
                f.write("estacion,fecha_civil\n")
                for k in range(4, 13):
                    if k not in (4, 5, 8):
                        f.write(f"BA01,{hoy - timedelta(days=k)}\n")
            self.assertEqual(P.huecos(Path(tmp), hoy, ["BA"]),
                             [("BA", date(2026, 12, 14), date(2026, 12, 14)), ("BA", date(2026, 12, 17), date(2026, 12, 18))])

    def test_margen(self):
        pet = [("diaria", "CO", date(2026, 12, 11), date(2026, 12, 13), ["CO01"])]
        n = P.necesidad(pet)[1]
        self.assertEqual(n, P.activas()["CO"] * 3)
        self.assertEqual(P.cabe(pet, dict(INFO, RegistrosAcumuladosDia=9000 - n)), "")
        self.assertIn("registros", P.cabe(pet, dict(INFO, RegistrosAcumuladosDia=9001 - n)))

    def test_una_por_minuto_reintento_y_codigo_http(self):
        reloj = Reloj(2026, 12, 16, 1, 5, 4)                     # miercoles: barrido de CC, que aqui no esta
        w = FakeWorker(reloj, fallan=lambda prov, n: prov == "BA" and n == 0)      # BA falla la primera vez
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P, "huecos", return_value=[]):
            self.assertEqual(self.correr(tmp, w, reloj), "ok")
            self.assertEqual([x[0] for x in w.llamadas], ["AL", "BA", "BA"])
            minutos = [h.replace(second=0, microsecond=0) for h in w.horas]
            self.assertEqual(len(set(minutos)), 3)
            c = leer(Path(tmp) / "consultas.csv")
            self.assertEqual([(r["http"], r["intento"]) for r in c], [("200", "1"), ("403", "1"), ("200", "2")])
            self.assertNotIn("SECRETO", (Path(tmp) / "consultas.csv").read_text())
            rows = leer(Path(tmp) / "capturas" / "2026-12-16.csv")
            self.assertEqual(sorted({r["estacion"] for r in rows}), ["AL01", "BA01"])       # las 99 no son de M*
            self.assertEqual(len(rows), 6)

    def test_fallo_persistente_y_tope(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P, "huecos", return_value=[]):
            reloj = Reloj(2026, 12, 16, 1, 5)
            w = FakeWorker(reloj, fallan=lambda prov, n: prov == "BA")
            self.assertEqual(self.correr(tmp, w, reloj), "parcial")
            self.assertIn("diaria BA", leer(Path(tmp) / "estado.csv")[-1]["detalle"])
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P, "MAX_MINUTOS", 5):
            reloj = Reloj(2026, 12, 15, 1, 5)
            w = FakeWorker(reloj)
            self.assertEqual(self.correr(tmp, w, reloj, ests=P.estaciones()), "parcial")
            self.assertLessEqual(len(w.llamadas), 7)
            self.assertIn("tope de duracion", leer(Path(tmp) / "estado.csv")[-1]["detalle"])

    def test_sin_margen_no_pide(self):
        with tempfile.TemporaryDirectory() as tmp:
            reloj = Reloj(2026, 12, 16, 1, 5)
            w = FakeWorker(reloj)
            self.assertEqual(self.correr(tmp, w, reloj, info=dict(INFO, RegistrosAcumuladosDia=9500)), "cuota_reservada")
            self.assertEqual(w.llamadas, [])


if __name__ == "__main__":
    unittest.main()
