"""Estudio 06.4: lista de estaciones y captura ECMWF en las 126 (sin red: cliente simulado)."""
import csv
import importlib.util
import sys
import tempfile
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import capture_ecmwf as c  # noqa: E402
from openmeteo_et0 import store  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

D = ROOT / "studies/06_4_prevision_peninsula"


def _load(key, path):
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dat = _load("estudio064_datos", D / "datos064.py")


class Estaciones064Tests(unittest.TestCase):
    def test_126_sin_j01_solo_andalucia_extremadura(self):
        with open(dat.ESTACIONES, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        codes = [r["station_code"] for r in rows]
        self.assertEqual(len(codes), 126)
        self.assertEqual(len(set(codes)), 126)
        self.assertNotIn("J01", codes)
        self.assertEqual({r["region"] for r in rows}, {"Andalucia", "Extremadura"})
        self.assertEqual(codes, dat.lista_limpia())
        self.assertEqual(len(load_stations(dat.ESTACIONES)), 126)

    def test_regenerar_da_lo_mismo(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "e.csv"
            self.assertEqual(dat.build_estaciones(out=out), 126)
            self.assertEqual(out.read_bytes(), dat.ESTACIONES.read_bytes())


class PresupuestoOpenMeteoTests(unittest.TestCase):
    def test_trozos_y_peso(self):
        with tempfile.TemporaryDirectory() as tmp:
            for prod, peso_min, peso_max in (("previous_runs", 43000, 44500), ("previous_runs_ifs025", 41000, 42500)):
                pend = dat.pendientes(prod, raw_dir=Path(tmp))
                self.assertEqual(len(pend), 126 * 3 - 1)  # CC106 de baja desde 2025-01-23: sin 2026
                self.assertTrue(all(b <= "2026-10-31" for _, _, b in pend))
                self.assertEqual(min(a for _, a, _ in pend), dat.PERIODOS[prod][0])
                self.assertTrue(peso_min < dat.peso(pend, prod) < peso_max)


class TopeDiarioTests(unittest.TestCase):
    def test_descuenta_lo_gastado_y_no_pasa_de_medianoche(self):
        from datetime import datetime, timezone
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            st, a, b = dat.trozos("previous_runs")[0]
            from openmeteo_et0 import client
            params = client.build_params("previous_runs", st, start=a, end=b)
            from urllib.parse import urlencode
            url = "https://x/v1/forecast?" + urlencode(params)
            store.save_raw("previous_runs", st.code, f"{a}_{b}", url, b"{}", raw_dir=raw)
            hoy = store.read_manifest(raw)[0]["fetched_at_utc"]
            w = client.call_weight(params)
            now = datetime.fromisoformat(hoy.replace("Z", "+00:00")).replace(hour=8, minute=0, tzinfo=timezone.utc)
            self.assertEqual(dat.presupuesto(7000, 3000, now=now, raw_dir=raw), int(7000 - w))
            tarde = now.replace(hour=23, minute=0)
            self.assertLess(dat.presupuesto(7000, 3000, now=tarde, raw_dir=raw), 2100)


class CapturaPeninsulaTests(unittest.TestCase):
    def _run(self, raw, csv_path):
        fake_client = mock.MagicMock()
        fake_client.latest.return_value = datetime(2026, 12, 12, 0)
        mod = types.ModuleType("ecmwf.opendata")
        mod.Client = mock.MagicMock(return_value=fake_client)
        pkg = types.ModuleType("ecmwf")
        pkg.opendata = mod

        def collect(path, stations):
            out = {}
            for s in stations:
                p = c.empty_payload(s)
                c.add_points(p, "2t", 0, [{"lat": s.latitude, "lon": s.longitude, "value": 285.0, "distance": 1.0}])
                out[s.code] = p
            return out

        with mock.patch.dict(sys.modules, {"ecmwf": pkg, "ecmwf.opendata": mod}), \
                mock.patch.object(c, "_collect", side_effect=collect):
            rc = c.main(["--stations-csv", str(csv_path), "--raw-dir", str(raw)])
        return rc, fake_client

    def test_guarda_en_raw_dir_y_no_repite(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw_ecmwf"
            rc, cl = self._run(raw, dat.ESTACIONES)
            self.assertEqual(rc, 0)
            man = store.read_manifest(raw)
            self.assertEqual(len(man), 126)
            self.assertEqual({r["tag"] for r in man}, {"2026-12-12_00z"})
            self.assertEqual({r["product"] for r in man}, {"ecmwf_ifs"})
            self.assertEqual(store.verify(raw), [])
            # el manifiesto de Baleares no se toca
            self.assertTrue(all(r["station_code"] != "AL01" for r in store.read_manifest()))
            rc2, cl2 = self._run(raw, dat.ESTACIONES)
            self.assertEqual(rc2, 0)
            cl2.retrieve.assert_not_called()
            self.assertEqual(len(store.read_manifest(raw)), 126)

    def test_reanuda_solo_las_que_faltan(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw_ecmwf"
            st = load_stations(dat.ESTACIONES)[0]
            store.save_raw("ecmwf_ifs", st.code, "2026-12-12_00z", "x", b"{}", raw_dir=raw)
            self._run(raw, dat.ESTACIONES)
            man = store.read_manifest(raw)
            self.assertEqual(len(man), 126)
            self.assertEqual(sum(r["station_code"] == st.code for r in man), 1)


if __name__ == "__main__":
    unittest.main()
