"""Estudio 03.4.1: AgERA5 frente a Open-Meteo con los MISMOS inputs (paridad), protocolo del 03.2 y confirmacion en
2026 (como el 03.4).

Fuente: AgERA5 v2.0, Copernicus Climate Change Service (C3S), CDS `sis-agrometeorological-indicators-timeseries`,
CC-BY 4.0, DOI 10.24381/f9c1f09d (data/processed/agera5.csv y data/processed/agera5_hr.csv).

Uso (desde la raiz del repo):
    python studies/03_4_1_agera5_paridad/run.py fit [--workers N] [--models HGB,Ridge] [--scenarios S0P_AG,...] [--list]
    python studies/03_4_1_agera5_paridad/run.py report

Criterios: config/thresholds_v3_4_1.json (congelado 2026-12-01, antes de descargar las variables nuevas).

Paridad (parity.pairs): 8 variables por fuente; el viento maximo sale de los dos lados porque AgERA5 no lo publica.
HR media de AgERA5 (decision de Josep, 2026-12-01): 100 x e_a / e0(T media), e0 de FAO-56 ec. 11, sin recortar a 100.
`fit` es identico al del 03.4 (mismas particiones, rejilla, validacion interna, recorte de negativos; el mismo ajuste
de DESARROLLO predice TEST 2020-2025 y 2026). HGB-S0 (9 variables) no se reajusta: se toma del 03.2 y el 03.5.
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

RES = Path(os.environ.get("E0341_RES_DIR", HERE / "results"))            # E0341_RES_DIR solo para pruebas
CELLS = Path(os.environ.get("E0341_CELLS_DIR", RES / "cells"))
AG_CSV = lc.ROOT / "data/processed/agera5.csv"
AG_HR_CSV = lc.ROOT / "data/processed/agera5_hr.csv"
THR = json.loads((lc.ROOT / "config/thresholds_v3_4_1.json").read_text(encoding="utf-8"))
MODELS = ["HGB", "Ridge"]
SCENARIOS = ["S0P_OM", "S0P_AG", "S2P_OM", "S2P_AG", "S0X_AG"]
CITE = "AgERA5 v2.0 (Copernicus C3S, CC-BY 4.0, DOI 10.24381/f9c1f09d)"

# thresholds_v3_4_1 -> parity.pairs, en el mismo orden en las dos fuentes
# (ET0, Tmax, Tmin, radiacion, viento medio 10 m, HR maxima, HR minima, HR media)
OM_P = ["et0_om_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms", "rh_max_pct", "rh_min_pct",
        "rh_mean_pct"]
AG_P = ["et0_ag_mm", "tmax_ag_c", "tmin_ag_c", "rs_ag_mj_m2", "wind10_ag_ms", "rhmax_ag_pct", "rhmin_ag_pct",
        "rhmean_ag_pct"]
AG_X = ["vp_ag_hpa", "tdew_ag_c", "vpd_tmax_ag_hpa"]    # S0X_AG (informativo)
SIAR = ["TempMax", "TempMin", "HumedadMedia"]
CAL = ["doy_sin", "doy_cos", "Ra", "altitude_m"]
AG_ALL = AG_P + AG_X


def feature_names(scen):
    return {"S0P_OM": OM_P + CAL, "S0P_AG": AG_P + CAL, "S2P_OM": OM_P + CAL + SIAR, "S2P_AG": AG_P + CAL + SIAR,
            "S0X_AG": AG_P + AG_X + CAL}[scen]


def e0_kpa(t_c):
    """FAO-56 ec. 11."""
    t = np.asarray(t_c, dtype=float)
    return 0.6108 * np.exp(17.27 * t / (t + 237.3))


def rh_mean_ag(vp_hpa, tmean_c):
    """HR media de 24 h de AgERA5 (decision de Josep, 2026-12-01): 100 x e_a / e0(T media); sin recortar."""
    return 100.0 * (np.asarray(vp_hpa, dtype=float) / 10.0) / e0_kpa(tmean_c)


def features(scen, d):
    """Como run.py del 03.2: sin/cos del dia del anio (periodo 365,25) y altitud de lc.calendar_inputs."""
    cal = lc.calendar_inputs(d)
    cols = {"doy_sin": cal[:, 0], "doy_cos": cal[:, 1], "altitude_m": cal[:, 2]}
    return np.column_stack([cols[c] if c in cols else d[c].to_numpy(dtype=float) for c in feature_names(scen)])


def agera5():
    ag = pd.read_csv(AG_CSV)
    hr = pd.read_csv(AG_HR_CSV)
    out = ag.merge(hr, on=["station_code", "date"], how="inner", validate="one_to_one", suffixes=("", "_hr"))
    assert len(out) == len(ag) == len(hr), "agera5 y agera5_hr deben cubrir los mismos dias"
    out["rhmean_ag_pct"] = rh_mean_ag(out.vp_ag_hpa, out.tmean_ag_c)
    return out[["station_code", "date"] + AG_ALL]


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
    out = {"study": "03.4.1", "source": CITE, "fold": fold["id"], "scenario": scen, "model": model,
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
    for p in (AG_CSV, AG_HR_CSV):
        if not p.exists():
            raise SystemExit(f"falta {p}")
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
        _load("estudio03_4_1_report", HERE / "report.py").main()
