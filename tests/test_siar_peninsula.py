"""Tests del SIAR diario de la peninsula (tools/siar_peninsula.py) con un cliente SIAR simulado, sin red."""
import csv
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import siar_peninsula as P  # noqa: E402


class FakeWorker:
    SIAR_NIF, SIAR_PASSWORD = "x", "y"
    CANONICAL_COLUMNS = ["Fecha", "Estacion", "EtPMon", "Precipitacion"]
    FIELD_ALIASES = {}

    class SiarDailyLimitError(Exception):
        pass

    def __init__(self):
        self.llamadas = []

    @staticmethod
    def _siar_timestamp_to_civil_date(raw):
        return date.fromisoformat(raw[:10])

    API_BASE, TIPO_DATOS = "https://x", "Diarios"

    def esperar_cuota(self, token, n):
        return {}

    def _siar_get(self, url, params, timeout):
        self.llamadas.append((url.rsplit("/", 1)[1], params["Id"], params["FechaInicial"], params["FechaFinal"]))
        datos = [{"Fecha": params["FechaInicial"] + "T00:00:00", "Estacion": e, "EtPMon": 1.5, "Precipitacion": 0.0}
                 for e in ("AL01", "AL99", "BA01")]                 # AL99 no es de M*: no se guarda

        class R:
            status_code = 200

            def json(self):
                return {"datos": datos}
        return R()

    def obtener_token_siar(self, a, b):
        return "t"


class Peninsula(unittest.TestCase):
    def test_estaciones_y_plan(self):
        e = P.estaciones()
        self.assertEqual(len(e), 126)
        self.assertNotIn("J01", e)
        self.assertEqual([x[0] for x in P.plan(date(2026, 12, 14), False)], ["diaria"])          # lunes
        self.assertEqual([x[0] for x in P.plan(date(2026, 12, 13), False)], ["diaria", "barrido"])  # domingo
        self.assertEqual([x[0] for x in P.plan(date(2026, 12, 13), True)], ["diaria"])
        self.assertEqual(P.necesidad(P.plan(date(2026, 12, 14), False), e), (12, 378))     # 10 provincias
        self.assertEqual(sorted(P.provincias(e)), ["AL", "BA", "CA", "CC", "CO", "GR", "H", "J", "MA", "SE"])

    def test_tramos_bajo_100_registros(self):
        tr = P.tramos(date(2026, 11, 9), date(2026, 12, 10), 19)       # Sevilla, 32 dias: 4 dias por tramo (76)
        self.assertEqual(len(tr), 8)
        self.assertTrue(all(19 * ((b - a).days + 1) <= 90 for a, b in tr))
        self.assertEqual((tr[0][0], tr[-1][1]), (date(2026, 11, 9), date(2026, 12, 10)))

    def test_margen(self):
        info = {"MaxAccesosDia": 7200, "NumAccesosDiaActual": 0, "MaxRegistrosDia": 10000, "RegistrosAcumuladosDia": 8622}
        e = P.estaciones()
        self.assertEqual(P.cabe(P.plan(date(2026, 12, 14), False), e, info), "")              # 8622 + 378 + 1000 = 10000
        info["RegistrosAcumuladosDia"] = 8623
        self.assertIn("registros", P.cabe(P.plan(date(2026, 12, 14), False), e, info))

    def test_captura_y_reserva(self):
        w = FakeWorker()
        info = {"MaxAccesosDia": 7200, "NumAccesosDiaActual": 0, "MaxRegistrosDia": 10000, "RegistrosAcumuladosDia": 0}
        now = lambda: datetime(2026, 12, 14, 1, 30, tzinfo=timezone.utc)  # noqa: E731
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P.probe, "authenticate", return_value=("t", info)):
            raw = Path(tmp)
            self.assertEqual(P.capturar(w, raw, now=now, ests=["AL01", "BA01"]), "ok")
            self.assertEqual(w.llamadas, [("PROVINCIA", "AL", "2026-12-11", "2026-12-13"),
                                          ("PROVINCIA", "BA", "2026-12-11", "2026-12-13")])
            with open(raw / "capturas" / "2026-12-14.csv", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual((rows[0]["estacion"], rows[0]["fecha_civil"], rows[0]["EtPMon"]), ("AL01", "2026-12-11", "1.5"))
            self.assertEqual(sorted(r["estacion"] for r in rows), ["AL01", "BA01"])
            info["RegistrosAcumuladosDia"] = 9500                    # sin margen: no se pide nada
            self.assertEqual(P.capturar(w, raw, now=now, ests=["AL01"]), "cuota_reservada")
            self.assertEqual(len(w.llamadas), 2)


if __name__ == "__main__":
    unittest.main()
