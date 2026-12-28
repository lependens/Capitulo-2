"""Region peninsula de la captura oficial: va aparte de Baleares y no falla por la comarca pendiente."""
import csv
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import capture_oficial as c  # noqa: E402

MUNIS = [{"id": "id04064", "nombre": "Mojonera (La)", "latitud_dec": "36.78", "longitud_dec": "-2.70"},
         {"id": "id04013", "nombre": "Almería", "latitud_dec": "36.84", "longitud_dec": "-2.46"}]


class PeninsulaTests(unittest.TestCase):
    def tearDown(self):
        c.use_region("baleares")

    def test_regiones_separadas(self):
        c.use_region("peninsula")
        pen = (c.CONFIG, c.OUT_DIR, c.RAW_DIR, c.STATUS_FILE)
        c.use_region("baleares")
        bal = (c.CONFIG, c.OUT_DIR, c.RAW_DIR, c.STATUS_FILE)
        self.assertTrue(all(a != b for a, b in zip(pen, bal)))
        self.assertEqual(bal[2], c.store.RAW_DIR)

    def test_configuracion_y_nombres(self):
        c.use_region("peninsula")
        cfg = c.load_config()
        self.assertEqual(len(cfg), 20)
        self.assertEqual(len({r["provincia_ine"] for r in cfg}), 10)
        names = c.station_names()
        self.assertTrue(all(r["station_code"] in names for r in cfg))
        self.assertTrue(all(r["siar_station_form_id"].endswith("_" + r["provincia_ine"]) for r in cfg))

    def test_formulario_con_su_provincia(self):
        f = c.siar_form({"station_code": "AL01", "siar_station_form_id": "1_4", "siar_id_comarca": "401",
                         "siar_comarca_nombre": "x"}, "La Mojonera")
        self.assertEqual((f["provinciaEstHidden"], f["idProvinciaEstacion"], f["idEstacion"]), ("4", "4", "1_4"))
        ib = c.siar_form({"station_code": "IB04", "siar_station_form_id": "4_7", "siar_id_comarca": "702",
                          "siar_comarca_nombre": "Mallorca"}, "Palma")
        self.assertEqual(ib["idProvinciaEstacion"], "7")  # Baleares, como antes

    def test_cultivo_de_la_fila(self):
        f = c.siar_form({"station_code": "BA205", "siar_station_form_id": "205_6", "siar_id_comarca": "605",
                         "siar_comarca_nombre": "x", "siar_id_cultivo": "31"}, "La Orden")
        self.assertEqual(f["idCultivo"], "31")
        self.assertEqual(c._cultivos([{"idCultivo": 31, "nombreCultivo": "Maiz"}, {"x": 1}]), [("31", "Maiz")])

    def test_municipio_por_nombre_y_cercano(self):
        p = c.propose_municipio("Mojonera, La", 36.79, -2.70, MUNIS)
        self.assertEqual((p["id"], p["metodo"]), ("04064", "nombre"))
        p = c.propose_municipio("Otro", 36.83, -2.45, MUNIS)
        self.assertEqual(p["id"], "04013")
        self.assertTrue(p["metodo"].startswith("cercano"))
        self.assertEqual(c.propose_municipio("Otro", 38.0, -5.0, MUNIS)["id"], "")

    def test_una_al_dia(self):
        with tempfile.TemporaryDirectory() as tmp:
            c.STATUS_FILE = Path(tmp) / "estado.csv"
            now = datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc)
            self.assertFalse(c.day_done(now, 2))
            with open(c.STATUS_FILE, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=c.STATUS_FIELDS)
                w.writeheader()
                for code in ("AL01", "AL04"):
                    w.writerow({"captured_at_utc": "2026-12-29T08:47:00Z", "run_tag": "a", "source": "aemet",
                                "station_code": code, "status": "ok", "detail": ""})
            self.assertTrue(c.day_done(now, 2))
            self.assertFalse(c.day_done(now, 3))
            self.assertFalse(c.day_done(datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc), 2))

    def test_comarca_pendiente_no_falla(self):
        c.use_region("peninsula")
        saved = {k: getattr(c, k) for k in ("OUT_DIR", "STATUS_FILE", "save", "siar_capture", "load_config", "time",
                                            "station_names")}
        try:
            with tempfile.TemporaryDirectory() as tmp:
                c.OUT_DIR = Path(tmp)
                c.STATUS_FILE = Path(tmp) / "estado.csv"
                c.load_config = lambda: [{"station_code": "AL01", "siar_station_form_id": "1_4", "siar_id_comarca": "",
                                          "siar_comarca_nombre": "", "aemet_municipio_id": "", "aemet_municipio_nombre": ""}]
                c.station_names = lambda: {"AL01": "La Mojonera"}
                c.siar_capture = lambda *a: self.fail("sin comarca no se llama a SIAR")
                c.time = type("T", (), {"sleep": staticmethod(lambda _s: None)})
                os.environ["AEMET_API_KEY"] = "x"
                self.assertEqual(c.run("completo"), 0)
                st = {(r["source"], r["status"]) for r in csv.DictReader(open(c.STATUS_FILE, encoding="utf-8"))}
                self.assertEqual(st, {("siar", "pendiente_config"), ("aemet", "pendiente_config")})
        finally:
            for k, v in saved.items():
                setattr(c, k, v)
            os.environ.pop("AEMET_API_KEY", None)


if __name__ == "__main__":
    unittest.main()
