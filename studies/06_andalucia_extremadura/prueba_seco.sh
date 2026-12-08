#!/usr/bin/env bash
# Estudio 06: prueba en seco en Kaggle (CPU, Internet activado). Uso desde la raiz del repo:
#   bash studies/06_andalucia_extremadura/prueba_seco.sh
# Mismas versiones fijadas que la sesion real. Solo deja /kaggle/working/prueba_seco_06.json (tiempos, sin metricas).
set -euo pipefail
D32=studies/03_2_loso_openmeteo_ml
pip install -q -r "$D32/requirements.txt"
python "$D32/check_env.py"
python studies/06_andalucia_extremadura/prueba_seco.py
