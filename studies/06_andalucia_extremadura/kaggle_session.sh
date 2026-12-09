#!/usr/bin/env bash
# Una sesion de Kaggle (CPU, 4 nucleos, tope 12 h) del estudio 06, fase 5. Uso (desde la raiz del repo, en la rama
# que tenga la lista publicada y los datos de data/):
#   bash studies/06_andalucia_extremadura/kaggle_session.sh
# 1) seleccion de hiperparametros y cortes de media_wd (si no existe results/seleccion.json); 2) todas las celdas
# (R0 con 6 modelos por estacion incluida; R25..R100 con HGB_S0 en las 40 del subconjunto), 4 procesos de 1 hilo;
# no empieza celdas nuevas pasadas 10 h; 3) empaqueta celdas y seleccion en /kaggle/working/celdas_06.zip.
# Reanudable: las celdas de salidas anteriores montadas como entrada (celdas_06*.zip) se recuperan y se saltan.
# Mismas versiones fijadas que el 03.2 (requirements.txt y check_env.py). No usa ningun token ni secreto.
set -uo pipefail
D=studies/06_andalucia_extremadura
D32=studies/03_2_loso_openmeteo_ml
OUT=/kaggle/working
mkdir -p "$OUT" "$D/results/cells"
START=$(date +%s)
pip install -q -r "$D32/requirements.txt" || { echo "pip no pudo instalar las versiones fijadas"; exit 1; }
python "$D32/check_env.py" || exit 1
echo "nucleos: $(nproc)"
python - "${KAGGLE_INPUT_DIR:-/kaggle/input}" "$D/results" <<'PY'
import glob, os, re, shutil, sys, zipfile
src, res = sys.argv[1], sys.argv[2]
pat = re.compile(r"^R(0|25|50|75|100)_[A-Z]+\d+__[A-Za-z0-9_]+\.json\.gz$")
n = 0
for z in glob.glob(os.path.join(src, "**", "celdas_06*.zip"), recursive=True):
    with zipfile.ZipFile(z) as zf:
        for name in zf.namelist():
            base = os.path.basename(name)
            dst = os.path.join(res, "cells", base) if pat.match(base) else (
                os.path.join(res, base) if base == "seleccion.json" else None)
            if dst and not os.path.exists(dst):
                with zf.open(name) as a, open(dst, "wb") as b:
                    shutil.copyfileobj(a, b)
                n += 1
print(f"ficheros recuperados de sesiones anteriores: {n}")
PY
# PM (fuera de git, assets de la release datos-06; publica): se descarga y se comprueba contra lista.manifest.json
REL=https://github.com/lependens/Capitulo-2/releases/download/datos-06
for f in reference_ae.csv siar_inputs_ae.csv reference_ae_2000_2003.csv siar_inputs_ae_2000_2003.csv; do
  [ -f "$D/data/$f.gz" ] || curl -sSfL -o "$D/data/$f.gz" "$REL/$f.gz" || { echo "no se pudo bajar $f.gz (activa Internet en el cuaderno)"; exit 1; }
done
python - "$D/data" <<'PY' || exit 1
import gzip, hashlib, json, sys
from pathlib import Path
d = Path(sys.argv[1])
man = json.load(open(d / "lista.manifest.json"))["pm_fuera_del_repo"]
bad = [f for f, h in man.items() if hashlib.sha256(gzip.open(d / (f + ".gz")).read()).hexdigest() != h]
print("PM:", "SHA256 iguales a la lista publicada" if not bad else f"SHA256 DISTINTOS {bad}")
sys.exit(1 if bad else 0)
PY
[ -f "$D/data/openmeteo_archive.csv.gz" ] || { echo "falta la tabla de Open-Meteo: la descarga no ha terminado"; exit 1; }
export OMP_NUM_THREADS=1
[ -f "$D/results/seleccion.json" ] || OMP_NUM_THREADS=$(nproc) python "$D/run.py" select || exit 1
python "$D/run.py" fit --list
# E06_MODELS (opcional): lista de modelos separada por comas; E06_ZIP: nombre del zip de salida
python "$D/run.py" fit --workers "$(nproc)" --max-hours 10 --models "${E06_MODELS:-}"
python "$D/run.py" fit --list
python - "$OUT/${E06_ZIP:-celdas_06.zip}" "$D/results" <<'PY'
import glob, os, sys, zipfile
out, res = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(os.path.join(res, "cells", "*.json.gz"))) + [os.path.join(res, "seleccion.json")]
with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
    for f in files:
        if os.path.exists(f):
            z.write(f, os.path.basename(f))
print(f"{len(files)} ficheros empaquetados en {out}")
PY
echo "duracion de la sesion: $(( ($(date +%s) - START) / 60 )) min"
