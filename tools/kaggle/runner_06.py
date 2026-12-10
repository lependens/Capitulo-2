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
script = {"prueba": "prueba_seco.sh", "completa": "kaggle_session.sh", "solo2000": "kaggle_session.sh",
          "sinj01": "kaggle_session.sh"}[MODE]
if MODE == "completa":  # todo menos HGB_S0_2000 (va en "solo2000" cuando Open-Meteo 2000-2003 este completo)
    os.environ["E06_MODELS"] = ",".join(["HGB_S0", "HGB_S0_AG", "HGB_TERRENO", "HGB_S2", "S0_IDW_sin_d1", "HGB_S0_E5",
                                         "HGB_S0_2017", "HGB_S0_RIEGO", "HGB_TERRENO_RIEGO", "HGB_S0_SIN_ALT"])
elif MODE == "sinj01":  # post hoc 2026-12-10 (revision del director)
    os.environ["E06_MODELS"], os.environ["E06_ZIP"] = "HGB_S0_SIN_J01", "celdas_06_sinj01.zip"
elif MODE == "solo2000":
    os.environ["E06_MODELS"], os.environ["E06_ZIP"] = "HGB_S0_2000", "celdas_06_2000.zip"
sh(f"bash studies/06_andalucia_extremadura/{script}", cwd=REPO)
print("fin", MODE, file=sys.stderr)
