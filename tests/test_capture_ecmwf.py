import contextlib
import io
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import capture_ecmwf as c  # noqa: E402
from openmeteo_et0.stations import Station  # noqa: E402


class CaptureEcmwfTests(unittest.TestCase):
    def test_add_points_estructura(self):
        st = Station("IB01", "x", 39.01, 1.4397, 120)
        p = c.empty_payload(st)
        c.add_points(p, "2t", 6, [{"lat": 39.0, "lon": 1.5, "value": 290.1, "distance": 7.3}])
        self.assertEqual(p["fields"]["2t"]["6"][0]["value"], 290.1)
        self.assertEqual(p["fields"]["2t"]["6"][0]["distance_km"], 7.3)

    def test_pasos(self):
        self.assertEqual(c.STEPS[0], 0)
        self.assertEqual(c.STEPS[-1], 240)
        self.assertEqual(len(c.STEPS), len(set(c.STEPS)))
        self.assertIn(144, c.STEPS)
        self.assertNotIn(147, c.STEPS)

    def test_pendientes_sin_duplicar_y_hasta_24_h(self):
        latest, now = datetime(2026, 12, 14, 12), datetime(2026, 12, 14, 21)
        tags = lambda done: [c.tag_of(r) for r in c.emisiones_pendientes(latest, now, 24, done, ["A", "B"])]  # noqa: E731
        self.assertEqual(tags(set()), ["2026-12-14_00z", "2026-12-14_12z"])  # la 12z del 13 (33 h) no entra
        self.assertEqual(tags({("A", "2026-12-14_00z"), ("B", "2026-12-14_00z")}), ["2026-12-14_12z"])
        self.assertEqual(tags({("A", "2026-12-14_00z")}), ["2026-12-14_00z", "2026-12-14_12z"])  # a medias: se completa
        self.assertEqual(tags({(s, t) for s in "AB" for t in ("2026-12-14_00z", "2026-12-14_12z")}), [])

    def _main(self, args, latest, fallos=()):
        """Ejecuta main con un cliente falso. fallos: etiquetas cuya descarga se corta siempre."""
        pedidas = []

        class Client:
            def __init__(self, **_k):
                pass

            def latest(self, **_k):
                return latest

            def retrieve(self, date, time, target, **_k):
                tag = f"{date}_{time:02d}z"
                pedidas.append(tag)
                if tag in fallos:
                    raise ConnectionError("corte")

        fake = types.ModuleType("ecmwf.opendata")
        fake.Client = Client
        fields = lambda _p, sts: {s.code: {"fields": {"2t": {"0": []}}} for s in sts}  # noqa: E731
        with mock.patch.dict(sys.modules, {"ecmwf": types.ModuleType("ecmwf"), "ecmwf.opendata": fake}), \
                mock.patch.object(c, "_collect", fields), mock.patch.object(c.time, "sleep"), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return c.main(args), pedidas

    def test_main_recupera_la_anterior_y_no_repite(self):
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        latest = now - timedelta(hours=8)
        previa = c.tag_of(latest - timedelta(hours=12))
        with tempfile.TemporaryDirectory() as d:
            args = ["--raw-dir", d, "--max-edad-h", "24", "--reintentos", "1"]
            code, pedidas = self._main(args, latest, fallos={previa})
            self.assertEqual((code, pedidas), (1, [previa, previa, c.tag_of(latest)]))  # falla una, se guarda la otra
            self.assertEqual(self._main(args, latest), (0, [previa]))
            self.assertEqual(self._main(args, latest), (0, []))

    def test_main_sin_opciones_solo_la_ultima(self):
        latest = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=8)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self._main(["--raw-dir", d], latest), (0, [c.tag_of(latest)]))
            self.assertEqual(self._main(["--raw-dir", d], latest), (0, []))


if __name__ == "__main__":
    unittest.main()
