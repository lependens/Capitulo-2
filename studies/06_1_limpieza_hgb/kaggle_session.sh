#!/usr/bin/env bash
# Sesion de Kaggle (CPU) del estudio 06.1: LOSO r = 0 de los candidatos opcionales (B3, B4, B5) y del post hoc B8
# (B1 + ventana con 2017-2019). Informativo: no cambia M* ni la regla. Uso desde la raiz del repo:
#   bash studies/06_1_limpieza_hgb/kaggle_session.sh
# PM del 06 (assets publicos de la release datos-06), comprobada contra lista.manifest.json. Salida:
# /kaggle/working/celdas_061_opc.zip. Mismas versiones fijadas que el 03.2. No usa ningun token.
set -uo pipefail
D06=studies/06_andalucia_extremadura
D=studies/06_1_limpieza_hgb
D32=studies/03_2_loso_openmeteo_ml
OUT=${KAGGLE_OUT:-/kaggle/working}
mkdir -p "$OUT"
START=$(date +%s)
pip install -q -r "$D32/requirements.txt" || { echo "pip no pudo instalar las versiones fijadas"; exit 1; }
python "$D32/check_env.py" || exit 1
echo "nucleos: $(nproc)"
REL=https://github.com/lependens/Capitulo-2/releases/download/datos-06
for f in reference_ae.csv siar_inputs_ae.csv; do
  [ -f "$D06/data/$f.gz" ] || curl -sSfL -o "$D06/data/$f.gz" "$REL/$f.gz" || { echo "no se pudo bajar $f.gz"; exit 1; }
done
python - "$D06/data" <<'PY' || exit 1
import gzip, hashlib, json, sys
from pathlib import Path
d = Path(sys.argv[1])
man = json.load(open(d / "lista.manifest.json"))["pm_fuera_del_repo"]
bad = [f for f in ("reference_ae.csv", "siar_inputs_ae.csv")
       if hashlib.sha256(gzip.open(d / (f + ".gz")).read()).hexdigest() != man[f]]
print("PM:", "SHA256 iguales a la lista publicada" if not bad else f"SHA256 DISTINTOS {bad}")
sys.exit(1 if bad else 0)
PY
export OMP_NUM_THREADS=1 E06_DATA="$D06/data"
MODELS=${E061_MODELS:-B3_VENTANA,B4_TERRENO_VENTANA,B5_TV_2017,B8_VENTANA_2017}
python "$D/run061.py" fit --folds R0 --models "$MODELS" --list
python "$D/run061.py" fit --folds R0 --models "$MODELS" --workers "$(nproc)" --max-hours 10
python "$D/run061.py" fit --folds R0 --models "$MODELS" --list
python - "$OUT/celdas_061_opc.zip" "$D/results/cells" <<'PY'
import glob, os, sys, zipfile
out, cells = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(os.path.join(cells, "*.json.gz")))
with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
    for f in files:
        z.write(f, os.path.basename(f))
print(f"{len(files)} celdas empaquetadas en {out}")
PY
echo "duracion de la sesion: $(( ($(date +%s) - START) / 60 )) min"
