#!/usr/bin/env bash
# Alternativa a Actions: una sesion de Kaggle (CPU, 4 nucleos) del estudio 03.4.2. Desde la raiz del repo:
#   !git clone https://github.com/lependens/Capitulo-2.git && cd Capitulo-2 && bash studies/03_4_2_fuentes_abiertas/kaggle_session.sh
# Ajusta todas las celdas pendientes y deja /kaggle/working/celdas_03_4_2.zip (descomprimir en results/cells/).
set -uo pipefail
D=studies/03_4_2_fuentes_abiertas
D32=studies/03_2_loso_openmeteo_ml
OUT=${KAGGLE_OUT:-/kaggle/working}
mkdir -p "$OUT"
pip install -q -r "$D32/requirements.txt" && python "$D32/check_env.py" || exit 1
export PYTHONPATH=src OMP_NUM_THREADS=1
python "$D/run.py" fit --list
python "$D/run.py" fit --workers "$(nproc)"
python "$D/run.py" fit --list
(cd "$D/results/cells" && zip -q -0 "$OUT/celdas_03_4_2.zip" *.json.gz) && echo "celdas en $OUT/celdas_03_4_2.zip"
