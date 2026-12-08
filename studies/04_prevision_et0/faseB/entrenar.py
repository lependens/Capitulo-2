"""Estudio 04, fase B: entrenamiento de los modelos (criterios config/thresholds_v4.json + adenda v4_1).

Un HGB por horizonte L = 0..7 (L = 0 para la semana a mitad de semana, adenda 4.1) y por producto de entrenamiento
(previous runs `best_match` y `ecmwf_ifs025`), con fechas objetivo desde el inicio de cada producto hasta 2026-10-31.
Entradas: las de S0 del 03.2 sobre la variable prevista para D+L (ET0, Tmax, Tmin, radiacion, viento medio y maximo,
HR media/max/min) + sin/cos del dia del anio, Ra y altitud. Rejilla y seleccion del 03.2 (LOSO interno, media simple
del RMSE por estacion retenida, empate a favor de la configuracion anterior de la rejilla).

Se guardan, con SHA256 en manifest.json:
- final: entrenado con las 9 estaciones (para el servicio y el seguimiento descriptivo);
- pliegue_IBxx: entrenado sin IBxx (para la evaluacion LOSO de la fase B), con su propia seleccion interna.
Los .joblib van comprimidos. Cargar solo con scikit-learn 1.9.1 (el pickle no es portable entre versiones).

Uso (raiz del repo): python studies/04_prevision_et0/faseB/entrenar.py [--workers 2] [--products ...] [--leads ...]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODELS = HERE / "modelos"
TRAIN_END = "2026-10-31"          # adenda 4.1, cambio 1
TEST_START = "2026-12-09"         # adenda 4.1, cambio 2 (aqui solo como salvaguarda)
PRODUCTS = ["previous_runs", "previous_runs_ifs025"]
LEADS = list(range(0, 8))


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


r4 = _load("estudio04_run", HERE.parent / "run.py")
lc, lm, r32 = r4.lc, r4.lm, r4.r32
FEATURES = r4.FC_COLS + ["doy_sin", "doy_cos", "Ra", "altitude_m"]


def load_pm():
    parts = [pd.read_csv(ROOT / f"data/reference/reference_{p}.csv") for p in ("2004_2019", "2020_2025", "2026")]
    ref = pd.concat(parts)
    ref = ref[ref.station_code.isin(lc.STATIONS)]
    pm = ref["ET0_PM_FAO56_V1"]
    ref = ref[pm.notna() & np.isfinite(pm) & (pm >= 0)]
    return ref.drop_duplicates(["station_code", "date"], keep="last").set_index(["station_code", "date"]).ET0_PM_FAO56_V1


def add_calendar(d):
    st = lc.load_stations()
    d = d.copy()
    d["altitude_m"] = d.station_code.map(st.altitude_m).astype(float)
    lat = d.station_code.map(st.latitude_deg).to_numpy()
    doy = pd.to_datetime(d.date).dt.dayofyear.to_numpy()
    ang = 2 * np.pi * doy / 365.25
    d["doy_sin"], d["doy_cos"] = np.sin(ang), np.cos(ang)
    d["Ra"] = lc.ra_fao56(lat, doy)
    return d


def matrix(d):
    return d[FEATURES].to_numpy(float)


def training_table(product, pm):
    fc = pd.read_csv(ROOT / f"data/processed/openmeteo_{product}.csv")
    fc = fc[(fc.date <= TRAIN_END) & fc.lead_days.between(0, 7)]
    assert fc.date.max() < TEST_START
    fc["pm"] = [pm.get((s, t), np.nan) for s, t in zip(fc.station_code, fc.date)]
    fc = add_calendar(fc[fc.pm.notna()])
    ok = np.isfinite(matrix(fc)).all(1)
    return fc[ok].reset_index(drop=True)


def fit(params, X, y):
    from sklearn.ensemble import HistGradientBoostingRegressor
    return HistGradientBoostingRegressor(max_iter=500, early_stopping=False, random_state=0, **params).fit(X, y)


def select(X, y, g):
    """Rejilla HGB del 03.2 con LOSO interno sobre las estaciones de g."""
    cv, best = [], None
    for p in lm.GRIDS["HGB"]:
        r = [float(np.sqrt(np.mean((fit(p, X[g != s], y[g != s]).predict(X[g == s]) - y[g == s]) ** 2)))
             for s in np.unique(g)]
        cv.append({"params": p, "mean_rmse": float(np.mean(r))})
        if best is None or np.mean(r) < best[1] - lm.TIE:
            best = (p, float(np.mean(r)))
    return best[0], cv


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def job(product, L, held, d):
    """Entrena un modelo (held = None para el final) y lo guarda. Devuelve su fila del manifiesto."""
    import joblib
    sub = d[d.lead_days == L]
    tr = sub if held is None else sub[sub.station_code != held]
    X, y, g = matrix(tr), tr.pm.to_numpy(), tr.station_code.to_numpy()
    params, cv = select(X, y, g)
    model = fit(params, X, y)
    name = "final" if held is None else f"pliegue_{held}"
    out = MODELS / product / f"L{L}" / f"{name}.joblib"
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out, compress=("xz", 3))
    return {"product": product, "lead": L, "model": name, "held_out": held, "file": str(out.relative_to(ROOT)),
            "sha256": sha256(out), "params": params, "cv": cv, "n_train": int(len(tr)),
            "stations": sorted(set(g)), "date_min": tr.date.min(), "date_max": tr.date.max()}


_TABLES = {}


def _job(t):
    product, L, held = t
    r = job(product, L, held, _TABLES[product])
    print(product, f"L{L}", r["model"], r["params"], flush=True)
    return r


def main(products, leads, workers):
    import multiprocessing as mp
    pm = load_pm()
    for product in products:
        _TABLES[product] = training_table(product, pm)
    tasks = [(product, L, held) for product in products for L in leads for held in [None] + lc.STATIONS]
    with mp.get_context("fork").Pool(workers) as pool:  # fork: los workers heredan las tablas y los modulos
        rows = pool.map(_job, tasks, chunksize=1)
    man = MODELS / "manifest.json"
    old = json.loads(man.read_text(encoding="utf-8"))["models"] if man.exists() else []
    keep = [r for r in old if (r["product"], r["lead"], r["model"]) not in {(x["product"], x["lead"], x["model"]) for x in rows}]
    allrows = sorted(keep + rows, key=lambda r: (r["product"], r["lead"], r["model"]))
    meta = {"estudio": "04, fase B", "criterios": ["config/thresholds_v4.json", "config/thresholds_v4_1.json"],
            "features": FEATURES, "train_end": TRAIN_END, "creado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "entorno": r32.env_info(), "models": allrows}
    man.write_text(json.dumps(meta, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    print(f"{len(rows)} modelos; manifiesto en {man.relative_to(ROOT)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--products", nargs="+", default=PRODUCTS)
    ap.add_argument("--leads", nargs="+", type=int, default=LEADS)
    a = ap.parse_args()
    main(a.products, a.leads, a.workers)
