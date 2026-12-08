"""Kernel de Kaggle del estudio 06 (lo genera y lanza .github/workflows/estudio06_kaggle.yml).

Clona Capitulo-2 en el commit exacto del workflow (fuera de /kaggle/working, para que la salida sea solo el
resultado) y ejecuta la prueba en seco o la sesion completa. Salida en /kaggle/working:
  prueba: prueba_seco_06.json (solo tiempos)        completa: celdas_06.zip
"""
import os
import subprocess
import sys

MODE = "__MODE__"
SHA = "__SHA__"
REPO = "/kaggle/tmp/Capitulo-2"


def sh(cmd, **kw):
    print("+", cmd, flush=True)
    subprocess.run(cmd, shell=True, check=True, **kw)


os.makedirs("/kaggle/tmp", exist_ok=True)
sh(f"git clone -q https://github.com/lependens/Capitulo-2 {REPO}")
sh(f"git -C {REPO} checkout -q {SHA}")
script = {"prueba": "prueba_seco.sh", "completa": "kaggle_session.sh"}[MODE]
sh(f"bash studies/06_andalucia_extremadura/{script}", cwd=REPO)
print("fin", MODE, file=sys.stderr)
