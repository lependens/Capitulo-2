"""Estudio 03.4: HGB con AgERA5 en lugar de Open-Meteo (protocolo del 03.2) y confirmacion en 2026 (como el 03.5).

Fuente: AgERA5 v2.0, Copernicus Climate Change Service (C3S), CDS `sis-agrometeorological-indicators-timeseries`,
CC-BY 4.0, DOI 10.24381/f9c1f09d (data/processed/agera5.csv).

Uso (desde la raiz del repo):
    python studies/03_4_agera5/run.py fit [--workers N] [--models HGB,Ridge] [--scenarios S0_AG,S2_AG] [--list]
    python studies/03_4_agera5/run.py report

Criterios: config/thresholds_v3_4.json (congelado 2026-12-01, antes de descargar AgERA5).

`fit`: una celda por particion x escenario x modelo (results/cells/). Identico al 03.2: entrenamiento solo DESARROLLO
2004-2019 y estaciones de entrenamiento (folds.json del 03.2), rejilla y validacion interna agrupada por estacion de
loso_models.select_and_fit, recorte de negativos. El MISMO modelo ajustado con DESARROLLO predice en la misma llamada
la cohorte TEST 2020-2025 y las filas de 2026 (confirmacion sin reentrenar; filas de 2026: las del 03.5, core_2026).
Codigo importado sin copiar: loso_common y loso_models del 03.2; run.py del 03.5 (panel de 2026).
"""
from __future__ import annotations

import argparse
import gzip
import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


lc = _load("estudio03_2_loso_common", STUDIES / "03_2_loso_openmeteo_ml/loso_common.py")
lm = _load("estudio03_2_loso_models", STUDIES / "03_2_loso_openmeteo_ml/loso_models.py")

RES = Path(os.environ.get("E034_RES_DIR", HERE / "results"))            # E034_RES_DIR solo para pruebas
CELLS = Path(os.environ.get("E034_CELLS_DIR", RES / "cells"))
AG_CSV = lc.ROOT / "data/processed/agera5.csv"
THR = json.loads((lc.ROOT / "config/thresholds_v3_4.json").read_text(encoding="utf-8"))
MODELS = ["HGB", "Ridge"]
SCENARIOS = ["S0_AG", "S2_AG"]
CITE = "AgERA5 v2.0 (Copernicus C3S, CC-BY 4.0, DOI 10.24381/f9c1f09d)"

# thresholds_v3_4 -> features: ET0_AG, Tmax_24h, Tmin_24h, radiacion, viento medio 10 m, presion de vapor media
AG_COLS = ["et0_ag_mm", "tmax_ag_c", "tmin_ag_c", "rs_ag_mj_m2", "wind10_ag_ms", "vp_ag_hpa"]
CAL = ["doy_sin", "doy_cos", "Ra", "altitude_m"]


def feature_names(scen):
    if scen == "S0_AG":
        return AG_COLS + CAL
    if scen == "S2_AG":
        return AG_COLS + CAL + ["TempMax", "TempMin", "HumedadMedia"]
    raise KeyError(scen)


def features(scen, d):
    """Como run.py del 03.2: sin/cos del dia del anio (periodo 365,25) y altitud de lc.calendar_inputs."""
    cal = lc.calendar_inputs(d)
    cols = {"doy_sin": cal[:, 0], "doy_cos": cal[:, 1], "altitude_m": cal[:, 2]}
    return np.column_stack([cols[c] if c in cols else d[c].to_numpy(dtype=float) for c in feature_names(scen)])


def agera5():
    ag = pd.read_csv(AG_CSV)
    return ag[["station_code", "date"] + AG_COLS]


@lru_cache(maxsize=1)
def panel():
    """Panel 2004-2025 de loso_common.load_panel con las columnas de AgERA5 anadidas (mismas filas)."""
    df = lc.load_panel()
    out = df.merge(agera5(), on=["station_code", "date"], how="left", validate="one_to_one")
    assert len(out) == len(df)
    return out


@lru_cache(maxsize=1)
def panel26():
    """Filas de 2026 del 03.5 (panel26 y core_2026, criterios del 03.5) con AgERA5 anadido."""
    r35 = _load("estudio03_5_run", STUDIES / "03_5_confirmacion_2026/run.py")
    p = r35.panel26("archive")
    out = p.merge(agera5(), on=["station_code", "date"], how="left", validate="one_to_one")
    assert len(out) == len(p)
    return out


def train_test(fold, scen):
    df = panel()
    dev = df[(df.period == "DEV") & df.target_ok & df.station_code.isin(fold["train"])]
    X = features(scen, dev)
    ok = np.isfinite(X).all(1)
    dev, X = dev[ok], X[ok]
    test = lc.test_cohort(df)
    test = test[test.station_code.isin(fold["test"])]
    Xt = features(scen, test)
    assert np.isfinite(Xt).all(), f"inputs no finitos en la cohorte TEST ({scen})"
    assert not (set(dev.station_code) & set(fold["test"])), "estacion de prueba en el entrenamiento"
    assert dev.date.max() <= lc.DEV[1] and test.date.min() >= lc.TEST[0]
    p26 = panel26()
    r26 = p26[p26.core & p26.station_code.isin(fold["test"])].reset_index(drop=True)
    X26 = features(scen, r26)
    ok26 = np.isfinite(X26).all(1)
    return dev, X, test, Xt, r26[ok26].reset_index(drop=True), X26[ok26]


def cell_path(fold_id, scen, model):
    return CELLS / f"{fold_id}__{scen}__{model}.json.gz"


def env_info():
    import platform
    import sklearn
    return {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
            "scikit-learn": sklearn.__version__, "platform": platform.platform(), "cpus": os.cpu_count()}


def fit_cell(fold, scen, model):
    t0 = time.time()
    dev, X, test, Xt, r26, X26 = train_test(fold, scen)
    r = lm.select_and_fit(model, X, dev["ET0_PM_FAO56_V1"].to_numpy(), dev.station_code.to_numpy(),
                          dev.date.to_numpy(), np.vstack([Xt, X26]))
    pred, nneg = lm.clip_negative(r["pred"])
    n = len(Xt)
    out = {"study": "03.4", "source": CITE, "fold": fold["id"], "scenario": scen, "model": model,
           "features": feature_names(scen), "n_train": int(len(dev)), "train_stations": fold["train"],
           "params": r["params"], "cv": r["cv"], "negatives_clipped": nneg,
           "station_code": test.station_code.tolist(), "date": test.date.tolist(), "pred": pred[:n].tolist(),
           "pred_2026": {"station_code": r26.station_code.tolist(), "date": r26.date.tolist(),
                         "pred": pred[n:].tolist()},
           "seconds": round(time.time() - t0, 1), "env": env_info()}
    p = cell_path(fold["id"], scen, model)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(out, f, default=lambda o: list(o) if isinstance(o, tuple) else str(o))
    tmp.replace(p)
    return p.name, out["seconds"]


def select_cells(models, scenarios=None, fold_ids=None):
    folds = lc.build_folds()
    if fold_ids:
        folds = [f for f in folds if f["id"] in fold_ids or f["scheme"] in fold_ids]
    return [(f, s, m) for m in models for f in folds for s in (scenarios or SCENARIOS)]


def _split(v):
    return [x for x in (v or "").split(",") if x]


def cmd_fit(models, workers, scenarios, fold_ids, list_only):
    if not AG_CSV.exists():
        raise SystemExit(f"falta {AG_CSV}")
    allc = select_cells(models, scenarios, fold_ids)
    todo = [a for a in allc if not cell_path(a[0]["id"], a[1], a[2]).exists()]
    print(f"celdas: {len(allc)}; hechas: {len(allc) - len(todo)}; pendientes: {len(todo)}", flush=True)
    if list_only:
        return
    RES.mkdir(parents=True, exist_ok=True)
    lc.write_folds(RES / "folds.json", lc.build_folds())
    if workers <= 1:
        for a in todo:
            print(*fit_cell(*a), flush=True)
        return
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for fu in as_completed([ex.submit(fit_cell, *a) for a in todo]):
            print(*fu.result(), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["fit", "report"])
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--scenarios", default="")
    ap.add_argument("--folds", default="")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.stage == "fit":
        cmd_fit(_split(a.models), a.workers, _split(a.scenarios), _split(a.folds), a.list)
    else:
        _load("estudio03_4_report", HERE / "report.py").main()
