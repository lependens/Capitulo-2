import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "src")]
import guardar_prevision_126 as g  # noqa: E402
from openmeteo_et0 import store  # noqa: E402


class TestGuardar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.o, self.d = Path(self.tmp.name) / "o", Path(self.tmp.name) / "d"
        t = datetime(2026, 12, 22, 1, tzinfo=timezone.utc)
        for code in ("lote00", "estaciones0", "estaciones1"):
            store.save_raw("p", code, "2026-12-22", "u", code.encode(), self.o, now=t)

    def tearDown(self):
        self.tmp.cleanup()

    def test_solo_estaciones_y_sin_repetir(self):
        self.assertEqual(g.guardar(self.o, self.d), 2)
        self.assertEqual(g.guardar(self.o, self.d), 0)
        self.assertEqual({r["station_code"] for r in store.read_manifest(self.d)}, {"estaciones0", "estaciones1"})
        self.assertFalse(store.verify(self.d))

    def test_fichero_alterado_falla(self):
        r = [r for r in store.read_manifest(self.o) if r["station_code"] == "estaciones0"][0]
        import gzip
        with gzip.open(self.o / r["file"], "wb") as fh:
            fh.write(b"otra cosa")
        with self.assertRaises(SystemExit):
            g.guardar(self.o, self.d)


if __name__ == "__main__":
    unittest.main()
