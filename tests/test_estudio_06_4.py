"""Estudio 06.4: lista de estaciones y captura ECMWF en las 126 (sin red: cliente simulado)."""
import csv
import gzip
import importlib.util
import os
import subprocess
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


class VerificarNuevosTests(unittest.TestCase):
    def test_solo_mira_lo_nuevo_y_detecta_hash_distinto(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            viejo = store.save_raw("previous_runs", "AL01", "a", "x", b"{}", raw_dir=raw)
            viejo.unlink()  # de otro dia: solo en la release
            nuevo = store.save_raw("previous_runs", "AL02", "a", "x", b"{}", raw_dir=raw)
            self.assertEqual(dat.verificar_nuevos([], raw), [])
            with gzip.open(nuevo, "wb") as f:
                f.write(b"otro")
            self.assertEqual(len(dat.verificar_nuevos([], raw)), 1)


class SubirManifiestoTests(unittest.TestCase):
    """Dos workflows anaden una linea a la vez al mismo CSV (caso real del 18-12-2026)."""
    REL = "studies/06_4_prevision_peninsula/data/assets.csv"

    def _git(self, d, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                              cwd=d, check=True, capture_output=True, text=True).stdout

    def _escenario(self, tmp, attrs):
        tmp = Path(tmp)
        self._git(tmp, "init", "-q", "--bare", "-b", "main", "o.git")
        self._git(tmp, "clone", "-q", "o.git", "a")
        a = tmp / "a"
        self._git(a, "checkout", "-q", "-B", "main")
        (a / self.REL).parent.mkdir(parents=True)
        (a / self.REL).write_text("asset,sha256\nbase,0\n")
        (a / ".gitattributes").write_text(attrs)
        self._git(a, "add", "-A")
        self._git(a, "commit", "-qm", "base")
        self._git(a, "push", "-q", "origin", "main")
        self._git(tmp, "clone", "-q", "o.git", "b")
        for d, linea in ((a, "uno,1\n"), (tmp / "b", "dos,2\n")):
            with open(d / self.REL, "a") as f:
                f.write(linea)
            self._git(d, "commit", "-qam", linea)
        self._git(a, "push", "-q", "origin", "main")
        env = dict(os.environ, ESPERA="0", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        r = subprocess.run(["bash", str(D / "subir_manifiesto.sh"), "main", "x.tar"], cwd=tmp / "b", env=env,
                           capture_output=True, text=True)
        return r, self._git(tmp / "o.git", "show", f"main:{self.REL}"), tmp / "b"

    def test_conserva_las_dos_lineas(self):
        with tempfile.TemporaryDirectory() as tmp:
            r, csv_final, _ = self._escenario(tmp, (ROOT / ".gitattributes").read_text())
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(sorted(csv_final.split()), ["asset,sha256", "base,0", "dos,2", "uno,1"])

    def test_si_no_puede_subir_sale_con_error_y_sin_rebase_a_medias(self):
        with tempfile.TemporaryDirectory() as tmp:
            r, csv_final, b = self._escenario(tmp, "")
            self.assertEqual(r.returncode, 1)
            self.assertIn("x.tar", r.stdout)
            self.assertNotIn("dos,2", csv_final)
            self.assertFalse((b / ".git/rebase-merge").exists())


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
