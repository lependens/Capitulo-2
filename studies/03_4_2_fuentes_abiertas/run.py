"""Estudio 03.4.2: ¿hay una fuente abierta con la que HGB iguale a Open-Meteo? (config/thresholds_v3_4_2.json)

Fuentes: Open-Meteo best_match (OM_BM, referencia) y era5_seamless (OM_ERA5, diagnostico); ERA5-Land y ERA5 horarios
del CDS (ERA5L_CDS, ERA5_CDS; Copernicus C3S / ECMWF, CC-BY 4.0) agregados con tools/agg_hourly.py; AgERA5 v2.0
(Copernicus C3S, CC-BY 4.0, DOI 10.24381/f9c1f09d).

Uso (desde la raiz del repo):
    python studies/03_4_2_fuentes_abiertas/run.py fit [--workers N] [--models HGB,Ridge] [--scenarios ...] [--list]
    python studies/03_4_2_fuentes_abiertas/run.py report

`fit` es identico al del 03.4 / 03.4.1: particiones del 03.2, rejilla y validacion interna agrupada por estacion de
loso_models.select_and_fit, recorte de negativos; el mismo ajuste de DESARROLLO predice TEST 2020-2025 y 2026.
No se reajustan: HGB-S0 / HGB-S2 de OM_BM (03.2 y 03.5) ni HGB-S0P_AG / HGB-S2P_AG de AgERA5 (03.4.1).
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
r341 = _load("estudio03_4_1_run", STUDIES / "03_4_1_agera5_paridad/run.py")

RES = Path(os.environ.get("E0342_RES_DIR", HERE / "results"))
CELLS = Path(os.environ.get("E0342_CELLS_DIR", RES / "cells"))
THR = json.loads((lc.ROOT / "config/thresholds_v3_4_2.json").read_text(encoding="utf-8"))
PROC = lc.ROOT / "data/processed"
MODELS = ["HGB", "Ridge"]
HOURS = (6, 9, 12, 15, 18)
CAL = ["doy_sin", "doy_cos", "Ra", "altitude_m"]
SIAR = ["TempMax", "TempMin", "HumedadMedia"]
CITE = ("Open-Meteo (CC BY 4.0); ERA5 y ERA5-Land (Copernicus C3S / ECMWF, CC-BY 4.0); AgERA5 v2.0 (Copernicus C3S, "
        "CC-BY 4.0, DOI 10.24381/f9c1f09d)")

# S0 por fuente, en el orden: ET0, Tmax, Tmin, radiacion, viento medio, viento maximo, HR max, HR min, HR media
S0_COLS = {
    "OMBM": ["et0_om_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms", "wind10_max_ms", "rh_max_pct",
             "rh_min_pct", "rh_mean_pct"],
    "OMERA5": [f"es_{c}" for c in ("et0_om_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms",
                                   "wind10_max_ms", "rh_max_pct", "rh_min_pct", "rh_mean_pct")],
    "ERA5L": [f"el_{c}" for c in ("et0_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms",
                                  "wind10_max_ms", "rh_max_pct", "rh_min_pct", "rh_mean_pct")],
    "ERA5": [f"e5_{c}" for c in ("et0_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms",
                                 "wind10_max_ms", "rh_max_pct", "rh_min_pct", "rh_mean_pct")],
    "AG": list(r341.AG_P),          # 8 variables (AgERA5 no publica viento maximo)
}
H_COLS = {"OMBM": [f"bm_rh{h:02d}" for h in HOURS], "OMERA5": [f"es_rh{h:02d}" for h in HOURS],
          "ERA5L": [f"el_rh{h:02d}_pct" for h in HOURS], "ERA5": [f"e5_rh{h:02d}_pct" for h in HOURS],
          "AG": [f"rh{h:02d}_ag_pct" for h in HOURS]}
SOURCES = list(S0_COLS)
# celdas nuevas; OMBM-S0/S2 y AG-S0/S2 se toman de estudios anteriores
SCENARIOS = (["OMBM-S0H", "OMBM-S2H"] + [f"{s}-{v}" for s in ("OMERA5", "ERA5L", "ERA5") for v in
                                          ("S0", "S0H", "S2", "S2H")] + ["AG-S0H", "AG-S2H"])


def feature_names(scen):
    src, v = scen.split("-")
    cols = S0_COLS[src] + (H_COLS[src] if v.endswith("H") else []) + CAL
    return cols + (SIAR if v.startswith("S2") else [])


def features(scen, d):
    cal = lc.calendar_inputs(d)
    cc = {"doy_sin": cal[:, 0], "doy_cos": cal[:, 1], "altitude_m": cal[:, 2]}
    return np.column_stack([cc[c] if c in cc else d[c].to_numpy(dtype=float) for c in feature_names(scen)])


# ---------------------------------------------------------------- tablas de cada fuente
def om_fixed_rh(product, prefix):
    """HR horaria de Open-Meteo a las 06, 09, 12, 15 y 18 h locales, desde el crudo (hora local Europe/Madrid)."""
    from openmeteo_et0 import store
    rows = {}
    man = sorted((r for r in store.read_manifest() if r["product"] == product), key=lambda r: r["fetched_at_utc"])
    for r in man:
        d = json.loads(store.load_raw(r["file"]))
        h = d.get("hourly") or {}
        for t, v in zip(h.get("time", []), h.get("relative_humidity_2m", [])):
            hh = int(t[11:13])
            if hh in HOURS:
                rows.setdefault((r["station_code"], t[:10]), {})[f"{prefix}_rh{hh:02d}"] = v
    df = pd.DataFrame.from_dict(rows, orient="index")
    df.index = pd.MultiIndex.from_tuples(df.index, names=["station_code", "date"])
    return df.reset_index()


@lru_cache(maxsize=1)
def sources_table():
    sys.path.insert(0, str(lc.ROOT / "src"))
    t = om_fixed_rh("archive", "bm")
    es = pd.read_csv(PROC / "openmeteo_archive_era5s.csv").drop(columns=["product", "fetched_at_utc", "rh_hours",
                                                                          "api_elevation_m"])
    es = es.rename(columns={c: f"es_{c}" for c in es.columns if c not in ("station_code", "date")})
    t = t.merge(es, on=["station_code", "date"], how="outer", validate="one_to_one")
    t = t.merge(om_fixed_rh("archive_era5s", "es"), on=["station_code", "date"], how="outer", validate="one_to_one")
    for prod, pre in (("era5land_h", "el"), ("era5_h", "e5")):
        x = pd.read_csv(PROC / f"{prod}_d.csv.gz").drop(columns=["grid_lat", "grid_lon", "fetched_at_utc", "n_hours"])
        x = x.rename(columns={c: f"{pre}_{c}" for c in x.columns if c not in ("station_code", "date")})
        t = t.merge(x, on=["station_code", "date"], how="outer", validate="one_to_one")
    # IB11: su celda de ERA5-Land es mar y no hay celda de tierra a menos de 16 km (celdas_om.json); como hace
    # Open-Meteo (era5_seamless), se completa con ERA5 (aclaracion C)
    miss = t["el_tmax_c"].isna() & (t.station_code == "IB11")
    for c in [c for c in t.columns if c.startswith("el_")]:
        e5 = "e5_" + c[3:]
        if e5 in t:
            t.loc[miss, c] = t.loc[miss, e5]
    ag = r341.agera5()
    rh = pd.read_csv(PROC / "agera5_rh.csv")[["station_code", "date"] + H_COLS["AG"]]
    t = t.merge(ag, on=["station_code", "date"], how="outer", validate="one_to_one")
    t = t.merge(rh, on=["station_code", "date"], how="outer", validate="one_to_one")
    return t


@lru_cache(maxsize=1)
def panel():
    df = lc.load_panel()
    out = df.merge(sources_table(), on=["station_code", "date"], how="left", validate="one_to_one")
    assert len(out) == len(df)
    return out


@lru_cache(maxsize=1)
def panel26():
    r35 = _load("estudio03_5_run", STUDIES / "03_5_confirmacion_2026/run.py")
    p = r35.panel26("archive")
    out = p.merge(sources_table(), on=["station_code", "date"], how="left", validate="one_to_one")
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
    assert np.isfinite(Xt).all(), f"inputs no finitos en la cohorte TEST ({scen}: {int((~np.isfinite(Xt)).sum())})"
    assert not (set(dev.station_code) & set(fold["test"])), "estacion de prueba en el entrenamiento"
    assert dev.date.max() <= lc.DEV[1] and test.date.min() >= lc.TEST[0]
    p26 = panel26()
    r26 = p26[p26.core & p26.station_code.isin(fold["test"])].reset_index(drop=True)
    X26 = features(scen, r26)
    ok26 = np.isfinite(X26).all(1)
    return dev, X, test, Xt, r26[ok26].reset_index(drop=True), X26[ok26]


def cell_path(fold_id, scen, model):
    return CELLS / f"{fold_id}__{scen}__{model}.json.gz"


def fit_cell(fold, scen, model):
    t0 = time.time()
    dev, X, test, Xt, r26, X26 = train_test(fold, scen)
    r = lm.select_and_fit(model, X, dev["ET0_PM_FAO56_V1"].to_numpy(), dev.station_code.to_numpy(),
                          dev.date.to_numpy(), np.vstack([Xt, X26]))
    pred, nneg = lm.clip_negative(r["pred"])
    n = len(Xt)
    out = {"study": "03.4.2", "source": CITE, "fold": fold["id"], "scenario": scen, "model": model,
           "features": feature_names(scen), "n_train": int(len(dev)), "train_stations": fold["train"],
           "params": r["params"], "cv": r["cv"], "negatives_clipped": nneg,
           "station_code": test.station_code.tolist(), "date": test.date.tolist(), "pred": pred[:n].tolist(),
           "pred_2026": {"station_code": r26.station_code.tolist(), "date": r26.date.tolist(),
                         "pred": pred[n:].tolist()},
           "seconds": round(time.time() - t0, 1), "env": r341.env_info()}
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
    return [(f, s, m) for m in models for s in (scenarios or SCENARIOS) for f in folds]


def _split(v):
    return [x for x in (v or "").split(",") if x]


def cmd_fit(models, workers, scenarios, fold_ids, list_only):
    allc = select_cells(models, scenarios, fold_ids)
    todo = [a for a in allc if not cell_path(a[0]["id"], a[1], a[2]).exists()]
    print(f"celdas: {len(allc)}; hechas: {len(allc) - len(todo)}; pendientes: {len(todo)}", flush=True)
    if list_only:
        return
    panel(), panel26()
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
        _load("estudio03_4_2_report", HERE / "report.py").main()
