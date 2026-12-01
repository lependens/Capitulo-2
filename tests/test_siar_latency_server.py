"""Tests del lanzador de la sonda O1 en el servidor. Sin red ni docker: todo se simula."""
import importlib.util
import subprocess
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("srv", ROOT / "tools" / "siar_latency_server.py")
srv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(srv)


def sh(*cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True).stdout


class TestCredentials(unittest.TestCase):
    def test_parse_keeps_only_siar_values_and_equals_signs(self):
        text = "GITHUB_TOKEN=ghp_x\nSIAR_NIF=12345678Z\nSIAR_PASSWORD=ab=cd==\nOTRA=1\nsin igual\n"
        self.assertEqual(srv.parse_compose_env(text), {"SIAR_NIF": "12345678Z", "SIAR_PASSWORD": "ab=cd=="})

    def test_load_uses_compose_and_never_passes_secrets_in_env(self):
        seen = {}

        def run(cmd, **kw):
            seen["cmd"], seen["env"], seen["cwd"] = cmd, kw["env"], kw["cwd"]
            return types.SimpleNamespace(stdout="SIAR_NIF=a\nSIAR_PASSWORD=b\nGITHUB_TOKEN=t\n")
        creds = srv.load_credentials("/x/.env", run=run)
        self.assertEqual(creds, {"SIAR_NIF": "a", "SIAR_PASSWORD": "b"})
        self.assertEqual(seen["cmd"][:3], ["docker", "compose", "--env-file"])
        self.assertNotIn("GITHUB_TOKEN", seen["env"])
        self.assertEqual(seen["cwd"], "/x")   # compose necesita el docker-compose.yml de esa carpeta

    def test_missing_credentials_raise_without_values(self):
        run = lambda cmd, **kw: types.SimpleNamespace(stdout="SIAR_NIF=a\n")  # noqa: E731
        with self.assertRaises(RuntimeError) as cm:
            srv.load_credentials("/x/.env", run=run)
        self.assertNotIn("a", str(cm.exception).replace("Faltan SIAR_NIF / SIAR_PASSWORD en el .env", ""))

    def test_docker_failure_gives_generic_message(self):
        def run(cmd, **kw):
            raise subprocess.CalledProcessError(1, cmd, stderr="SIAR_PASSWORD=secreto")
        with self.assertRaises(RuntimeError) as cm:
            srv.load_credentials("/x/.env", run=run)
        self.assertNotIn("secreto", str(cm.exception))
        self.assertIn("codigo 1", str(cm.exception))


class TestWorkerCheck(unittest.TestCase):
    def test_md5_must_match(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "siar-sync"
            d.mkdir()
            (d / "siar_worker.py").write_bytes(b"x = 1\n")
            srv.check_worker(t, expected=__import__("hashlib").md5(b"x = 1\n").hexdigest())
            with self.assertRaises(RuntimeError):
                srv.check_worker(t, expected="0" * 32)


class TestPublish(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        sh("git", "init", "-q", "--bare", "-b", "main", str(t / "remote.git"))
        for name in ("a", "b"):
            sh("git", "clone", "-q", str(t / "remote.git"), str(t / name))
            sh("git", "-C", str(t / name), "checkout", "-q", "-B", "main")
        (t / "a" / "README").write_text("x")
        sh("git", "-C", str(t / "a"), "add", "-A")
        sh("git", "-C", str(t / "a"), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "init")
        sh("git", "-C", str(t / "a"), "push", "-q", "-u", "origin", "main")
        sh("git", "-C", str(t / "b"), "pull", "-q", "origin", "main")
        sh("git", "-C", str(t / "b"), "branch", "-q", "--set-upstream-to=origin/main", "main")
        self.a, self.b, self.remote = t / "a", t / "b", t / "remote.git"

    def tearDown(self):
        self.tmp.cleanup()

    def test_nothing_new_is_ok_and_makes_no_commit(self):
        self.assertTrue(srv.publish(self.a))
        self.assertEqual(sh("git", "-C", str(self.remote), "rev-list", "--count", "main").strip(), "1")

    def test_new_data_is_pushed_only_from_the_data_folder(self):
        d = self.a / "data" / "raw" / "siar_latencia"
        d.mkdir(parents=True)
        (d / "estado.csv").write_text("a\n1\n")
        (self.a / "otro.txt").write_text("no")
        self.assertTrue(srv.publish(self.a, stamp="t"))
        files = sh("git", "-C", str(self.remote), "ls-tree", "-r", "--name-only", "main").split()
        self.assertIn("data/raw/siar_latencia/estado.csv", files)
        self.assertNotIn("otro.txt", files)

    def test_rebases_over_a_concurrent_push(self):
        for clone, name in ((self.b, "b.txt"), (self.a, "estado.csv")):
            d = clone / "data" / "raw" / "siar_latencia"
            d.mkdir(parents=True, exist_ok=True)
            (d / name).write_text(name)
        self.assertTrue(srv.publish(self.b, stamp="b"))
        self.assertTrue(srv.publish(self.a, stamp="a"))
        files = sh("git", "-C", str(self.remote), "ls-tree", "-r", "--name-only", "main").split()
        self.assertEqual(sum(f.startswith("data/raw/siar_latencia/") for f in files), 2)


if __name__ == "__main__":
    unittest.main()
