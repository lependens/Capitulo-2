#!/usr/bin/env python3
"""Lanza la sonda de latencia SIAR (O1) desde el servidor de Josep y sube los datos al repo.

Existe porque el cron de GitHub Actions se salta ejecuciones (01-12-2026: una sola ejecucion
programada en todo el dia). El cron del servidor es fiable.

- Credenciales: las mismas de SIAR Sync, leidas del .env con `docker compose config --environment`,
  igual que hace SIAR Sync. Solo se toman SIAR_NIF y SIAR_PASSWORD (nunca GITHUB_TOKEN) y no se imprimen.
- Cliente SIAR: el `siar_worker.py` de SIAR Sync V3, que debe ser byte a byte el del commit fijado
  de Capitulo-1 (se comprueba el md5); si no, no se consulta.
- Subida: `git push` por SSH con una deploy key propia de Capitulo-2 (ver O1_DISENO.md).

Uso (cron, minuto 41):  python3 tools/siar_latency_server.py
"""
import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import siar_latency_probe as probe  # noqa: E402

REPO = HERE.parent
ENV_FILE = "/home/josep/siar-sync-v3/siar-sync/.env"
CAPITULO1 = "/home/josep/siar-sync-v3"   # contiene siar-sync/siar_worker.py
WORKER_MD5 = "8be29510889f527c435b6c62b8c2f347"   # siar_worker.py de Capitulo-1 en cfb43bf6
WANTED = ("SIAR_NIF", "SIAR_PASSWORD")


def parse_compose_env(text):
    """Salida de `docker compose config --environment` -> solo las variables SIAR necesarias."""
    out = {}
    for line in text.splitlines():
        name, sep, value = line.partition("=")
        if sep and name in WANTED:
            out[name] = value
    return out


def load_credentials(env_file=ENV_FILE, run=subprocess.run):
    env = {k: v for k, v in os.environ.items() if k not in WANTED + ("GITHUB_TOKEN",)}
    try:
        res = run(["docker", "compose", "--env-file", env_file, "config", "--environment"],
                  capture_output=True, text=True, timeout=30, check=True, env=env,
                  cwd=str(Path(env_file).parent))   # compose busca docker-compose.yml en el directorio actual
    except subprocess.CalledProcessError as exc:
        # Sin stderr: podria incluir valores del .env.
        raise RuntimeError(f"No se pudieron leer las credenciales SIAR (docker compose, codigo {exc.returncode})") from None
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError("No se pudieron leer las credenciales SIAR") from None
    creds = parse_compose_env(res.stdout)
    if len(creds) != len(WANTED) or not all(creds.values()):
        raise RuntimeError("Faltan SIAR_NIF / SIAR_PASSWORD en el .env")
    return creds


def check_worker(capitulo1, expected=WORKER_MD5):
    path = Path(capitulo1) / "siar-sync" / "siar_worker.py"
    got = hashlib.md5(path.read_bytes()).hexdigest()
    if got != expected:
        raise RuntimeError(f"siar_worker.py ha cambiado ({got}); no coincide con el commit fijado")


def git(repo, *args, check=True):
    cmd = ["git", "-C", str(repo), "-c", "user.name=siar-latencia-servidor",
           "-c", "user.email=siar-latencia@localhost", *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def publish(repo, raw_rel="data/raw/siar_latencia", stamp=None, attempts=3):
    """Commit de los datos nuevos y push. Devuelve True si no hay nada que subir o se subio."""
    if not (Path(repo) / raw_rel).exists():
        return True
    git(repo, "add", "-A", raw_rel)
    if git(repo, "diff", "--cached", "--quiet", check=False).returncode == 0:
        return True
    git(repo, "commit", "-q", "-m", f"data: latencia SIAR {stamp or probe.utc_now().strftime('%Y-%m-%d-%H%M')} (servidor)")
    for _ in range(attempts):
        if git(repo, "pull", "--rebase", "--autostash", "-q", check=False).returncode == 0 \
                and git(repo, "push", "-q", check=False).returncode == 0:
            return True
        git(repo, "rebase", "--abort", check=False)
    return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=str(REPO))
    ap.add_argument("--env-file", default=ENV_FILE)
    ap.add_argument("--capitulo1", default=CAPITULO1)
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args(argv)

    check_worker(a.capitulo1)
    os.environ.update(load_credentials(a.env_file))
    if not a.no_push:
        # --autostash: un fichero a medio guardar por el otro captador no puede parar esta sonda (28-12-2026)
        git(a.repo, "pull", "--rebase", "--autostash", "-q")
    status, error = None, None
    try:
        status = probe.capture(probe.load_worker(a.capitulo1), raw=Path(a.repo) / "data" / "raw" / "siar_latencia")
        print(status)
    except Exception as exc:   # la sonda ya ha anotado el error en estado.csv
        error = exc
    pushed = True if a.no_push else publish(a.repo)
    if error is not None:
        raise error
    return 0 if pushed else 1


if __name__ == "__main__":
    sys.exit(main())
