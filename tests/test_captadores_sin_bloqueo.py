"""Un captador que falla no deja el repositorio sin publicar ni bloquea al otro (paso el 28-12-2026)."""
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import siar_latency_server as srv  # noqa: E402
import siar_peninsula as pen  # noqa: E402


def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True, check=True).stdout


class TestSinBloqueo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.repo = t / "a"
        sh("git init -q --bare -b main o.git && git clone -q o.git a 2>/dev/null", t)
        for rel in ("data/raw/siar_latencia", str(pen.RAW_REL)):
            (self.repo / rel).mkdir(parents=True)
            (self.repo / rel / "estado.csv").write_text("x\n")
        sh("git checkout -q -B main && git add -A && git -c user.name=x -c user.email=x@x commit -qm 1 && "
           "git push -q -u origin main", self.repo)

    def tearDown(self):
        self.tmp.cleanup()

    def comunes(self, mod):
        return [mock.patch.object(srv, "check_worker"), mock.patch.object(srv, "load_credentials", return_value={}),
                mock.patch.object(mod.probe, "load_worker", return_value=types.SimpleNamespace())]

    def test_peninsula_publica_el_error_y_falla(self):
        def falla(worker, raw):
            with open(Path(raw) / "estado.csv", "a") as fh:
                fh.write("error\n")
            raise RuntimeError("503")
        with self.comunes(pen)[0], self.comunes(pen)[1], self.comunes(pen)[2], \
                mock.patch.object(pen, "capturar", falla), self.assertRaises(RuntimeError):
            pen.main(["--repo", str(self.repo)])
        self.assertEqual(sh("git status --porcelain", self.repo), "")
        self.assertIn("error", sh(f"git show origin/main:{pen.RAW_REL}/estado.csv", self.repo))

    def test_sonda_arranca_con_un_fichero_ajeno_modificado(self):
        with open(self.repo / pen.RAW_REL / "estado.csv", "a") as fh:
            fh.write("a medias\n")
        visto = []
        with self.comunes(srv)[0], self.comunes(srv)[1], self.comunes(srv)[2], \
                mock.patch.object(srv.probe, "capture", lambda w, raw: visto.append(1) or "ok"):
            self.assertEqual(srv.main(["--repo", str(self.repo)]), 0)
        self.assertEqual(visto, [1])


if __name__ == "__main__":
    unittest.main()
