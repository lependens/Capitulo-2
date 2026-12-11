"""Kernel de Kaggle del estudio 06.1 (lo genera y lanza .github/workflows/estudio061_kaggle.yml).

Clona Capitulo-2 en el commit exacto del workflow (fuera de /kaggle/working) y ejecuta
studies/06_1_limpieza_hgb/kaggle_session.sh. Salida en /kaggle/working: celdas_061_opc.zip.
"""
import subprocess
import sys

SHA = "__SHA__"
REPO = "/kaggle/tmp/Capitulo-2"


def sh(cmd, **kw):
    print("+", cmd, flush=True)
    subprocess.run(cmd, shell=True, check=True, **kw)


sh("mkdir -p /kaggle/tmp")
sh(f"git clone -q https://github.com/lependens/Capitulo-2 {REPO}")
sh(f"git -C {REPO} checkout -q {SHA}")
sh("bash studies/06_1_limpieza_hgb/kaggle_session.sh", cwd=REPO)
print("fin 06.1", file=sys.stderr)
