"""Estudio 06: prueba en seco en Kaggle (pedida por Josep el 2026-12-08). Solo comprueba que el pipeline corre y
cuanto tarda; NO imprime ni guarda ninguna metrica.

Datos: 5 estaciones incluidas (las 5 primeras en orden alfabetico con Open-Meteo de 2019 y 2020 ya descargado),
DESARROLLO = 2019 y TEST = 2020. PM de la release datos-06 (comprobada contra lista.manifest.json); Open-Meteo
construido en el momento con los crudos de la release (comprobados contra assets.csv). Ejecuta run.py select (salida
descartada) y fit con todas las celdas de esas 5 estaciones; despues mide un ajuste de HGB de tamano real (datos
sinteticos, 650.000 filas x 13 variables, 1 hilo) para estimar la duracion de la sesion completa. Al acabar borra
resultados, celdas y seleccion: solo queda /kaggle/working/prueba_seco_06.json con tiempos y recuentos.

    bash studies/06_andalucia_extremadura/prueba_seco.sh
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
REL = "https://github.com/lependens/Capitulo-2/releases/download/datos-06"
OUT = Path(os.environ.get("E06_PRUEBA_OUT", "/kaggle/working")) / "prueba_seco_06.json"
N_ST, DEV_Y, TEST_Y = 5, "2019", "2020"
PM_FILES = ["reference_ae.csv", "siar_inputs_ae.csv"]
COPY = ["agera5.csv.gz", "era5_h_d.csv.gz", "terreno.csv", "riego.csv", "catalogo_descarga.csv"]


def get(url, path):
    if not path.exists():
        urllib.request.urlretrieve(url, path)
    return path


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    t_all = time.time()
    work = Path(tempfile.mkdtemp(prefix="e06_seco_"))
    dl, raw, data, res = work / "dl", work / "raw", work / "data", work / "res"
    for d in (dl, raw, data):
        d.mkdir()
    out = {"descripcion": __doc__.split("\n\n")[0], "estaciones": None, "dev": DEV_Y, "test": TEST_Y}
    t = time.time()
    man = json.loads((DATA / "lista.manifest.json").read_text())["pm_fuera_del_repo"]
    for f in PM_FILES:
        b = gzip.open(get(f"{REL}/{f}.gz", dl / f"{f}.gz")).read()
        assert sha(b) == man[f], f"SHA256 distinto: {f}"
    assets = [r for r in csv.DictReader(open(DATA / "assets.csv")) if r["asset"].startswith("openmeteo_")]
    for r in assets:
        p = get(f"{REL}/{r['asset']}", dl / r["asset"])
        assert sha(p.read_bytes()) == r["sha256"], f"SHA256 distinto: {r['asset']}"
        with tarfile.open(p) as tf:
            tf.extractall(raw, filter="data")
    shutil.copy(DATA / "raw_om/manifest.csv", raw / "manifest.csv")
    out["descarga_s"] = round(time.time() - t, 1)

    import pandas as pd
    have = pd.read_csv(raw / "manifest.csv")
    have = have[have.file.map(lambda f: (raw / f).exists())]
    yrs = have.assign(y=have.tag.str[:4]).groupby("station_code").y.agg(set)
    inc = sorted(pd.read_csv(DATA / "estaciones_incluidas.csv").station_code)
    st = [c for c in inc if {DEV_Y, TEST_Y} <= yrs.get(c, set())][:N_ST]
    out["estaciones"] = st
    sub = have[have.station_code.isin(st) & have.tag.str[:4].isin([DEV_Y, TEST_Y])]
    sub.to_csv(raw / "manifest.csv", index=False)
    t = time.time()
    sys.path.insert(0, str(ROOT / "src"))
    from openmeteo_et0 import normalize
    normalize.build_processed("archive", raw_dir=raw, out_dir=data)
    out["openmeteo_s"] = round(time.time() - t, 1)

    lo, hi = f"{DEV_Y}-01-01", f"{TEST_Y}-12-31"
    for f in PM_FILES:
        df = pd.read_csv(dl / f"{f}.gz")
        df[df.station_code.isin(st) & (df.date >= lo) & (df.date <= hi)].to_csv(data / f, index=False)
    for f in COPY:
        shutil.copy(DATA / f, data / f)
    pd.DataFrame({"station_code": st}).to_csv(data / "estaciones_incluidas.csv", index=False)
    pd.DataFrame({"station_code": st}).to_csv(data / "subconjunto_radio.csv", index=False)

    env = {**os.environ, "E06_DATA": str(data), "E06_RES": str(res), "OMP_NUM_THREADS": "1"}
    run = [sys.executable, str(HERE / "run.py")]
    t = time.time()
    subprocess.run(run + ["select"], env={**env, "OMP_NUM_THREADS": str(os.cpu_count())}, check=True,
                   stdout=subprocess.DEVNULL)  # sin imprimir el RMSE de la validacion
    out["select_s"] = round(time.time() - t, 1)
    t = time.time()
    r = subprocess.run(run + ["fit", "--workers", str(os.cpu_count())], env=env, check=True,
                       capture_output=True, text=True)
    out["fit_s"] = round(time.time() - t, 1)
    out["celdas_hechas"] = len(list((res / "cells").glob("*.json.gz")))
    out["celdas_omitidas"] = r.stdout.count("OMITIDA")
    shutil.rmtree(res)  # nada de predicciones ni seleccion

    # ajuste de tamano real con datos sinteticos (sin PM) para estimar la sesion completa
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingRegressor
    rng = np.random.default_rng(0)
    X = rng.normal(size=(650_000, 13))
    y = X[:, 0] + np.sin(X[:, 1]) + 0.1 * rng.normal(size=len(X))
    t = time.time()
    HistGradientBoostingRegressor(learning_rate=0.1, max_leaf_nodes=31, max_iter=500, early_stopping=False,
                                  random_state=0).fit(X, y)
    t_cell = time.time() - t
    n_cells = 127 * 10 + 40 * 4  # r = 0 con 10 modelos + radios 25-100 con HGB_S0
    workers = os.cpu_count()
    out.update({"nucleos": workers, "ajuste_real_1hilo_s": round(t_cell, 1), "celdas_sesion_completa": n_cells,
                "estimacion_sesion_completa_h": round(n_cells * t_cell * 1.3 / workers / 3600, 1),
                "nota_estimacion": "celdas x ajuste sintetico de 650.000 filas x 1,3 (lectura, prediccion) / "
                                   "nucleos; HGB_S0_2000 tiene ~25 % mas filas",
                "total_s": round(time.time() - t_all, 1)})
    shutil.rmtree(work)
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
