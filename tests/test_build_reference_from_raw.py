"""Estudio 03.5: comprobaciones estructurales de tools/build_reference_from_raw.py (sin Capitulo-1)."""
import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_reference_from_raw", ROOT / "tools/build_reference_from_raw.py")
br = importlib.util.module_from_spec(spec)
spec.loader.exec_module(br)

COLS = ["Fecha", "TempMax", "Estacion"]


def write(d, st, rows):
    p = Path(d) / "raw" / f"{st}_datos_completos.csv"
    p.parent.mkdir(exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        w.writerows(rows)


class RawRows(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.status = {s: "WARN" for s in br.STATIONS}

    def tearDown(self):
        self.tmp.cleanup()

    def fill(self, extra=None):
        for s in br.STATIONS:
            rows = [["2025-12-31", "10", s], ["2026-01-01", "", s], ["2026-01-02", "nan", s]]
            write(self.tmp.name, s, rows + (extra.get(s, []) if extra else []))

    def test_periodo_conversiones_y_estado(self):
        self.fill()
        rows, hashes, problems = br.raw_rows(self.tmp.name, "raw", "2026-01-01", "2026-12-31", COLS, self.status)
        self.assertEqual(problems, [])
        self.assertEqual(len(rows), 2 * len(br.STATIONS))           # 2025 queda fuera del periodo
        self.assertTrue(all(r["values"]["TempMax"] is None for r in rows))   # vacio y no finito -> None
        self.assertTrue(all(r["quality_status"] == "WARN" and r["observation_status"] == "OBSERVED" for r in rows))
        self.assertEqual(len(hashes), len(br.STATIONS))

    def test_duplicados_y_estacion_distinta_paran(self):
        self.fill({"IB01": [["2026-01-01", "1", "IB01"]], "IB02": [["2026-01-03", "1", "IB03"]]})
        _, _, problems = br.raw_rows(self.tmp.name, "raw", "2026-01-01", "2026-12-31", COLS, self.status)
        kinds = {p[2] for p in problems}
        self.assertEqual(kinds, {"fecha duplicada", "Estacion distinta"})

    def test_esquema_distinto_para(self):
        self.fill()
        write(self.tmp.name, "IB05", [["2026-01-01", "IB05"]])
        p = Path(self.tmp.name) / "raw/IB05_datos_completos.csv"
        p.write_text("Fecha,Estacion\n2026-01-01,IB05\n", encoding="utf-8")
        _, _, problems = br.raw_rows(self.tmp.name, "raw", "2026-01-01", "2026-12-31", COLS, self.status)
        self.assertEqual(problems[0][1], "esquema distinto de las 23 columnas")


if __name__ == "__main__":
    unittest.main()
