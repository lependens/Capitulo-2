"""Estudio 03.5: confirmacion en 2026 de la media modelo + IDW del dia, y comprobaciones O2 y O3 para el servicio.

Uso (desde la raiz del repo):
    python studies/03_5_confirmacion_2026/run.py fit [--workers N] [--folds F1_loso] [--list]
    python studies/03_5_confirmacion_2026/run.py report

Criterios: config/thresholds_v3_5.json (congelado). Nada se reajusta para 2026.

`fit`: una celda por particion x modelo (results/cells/). Cada celda REAJUSTA un HGB de un estudio previo con los
`params` guardados en su celda y los mismos datos de DESARROLLO 2004-2019, comprueba que reproduce sus predicciones
guardadas de 2020-2025 (max |diferencia| <= 1e-6 mm/dia) y SOLO si las reproduce predice 2026. Si no, la celda se
guarda como fallida, sin predicciones de 2026, y `report` se niega a seguir. Modelos:
- HGB-S0 y HGB-S2: celdas `{particion}__S0__HGB` y `__S2__HGB` del 03.2 (filas: run.py del 03.2, train_test).
- Valiantzas_S: celda `{particion}__VALIANTZAS__principal__HGB` del 03.1 (conjunto S de Valiantzas que reutiliza el
  03.1.2; filas e inputs: run.py del 03.1).
- HGB-S0 anidados de residuo_IDW: celdas `{particion}__anidado_{s}__HGB` del 03.3 (filas: run.py del 03.3,
  nested_rows); predicen las filas de 2026 de la estacion de entrenamiento s.
HGB-S0 predice ademas 2026 con las variables de Open-Meteo `historical_forecast` (O2).

Codigo importado sin copiar: loso_common, loso_models y run.py del 03.2; run.py del 03.1; run.py y report.py del
03.3; network.py del 03.1.2. Lo unico nuevo es leer los ficheros de 2026 (panel_2026, que repite los pasos de
loso_common.load_panel y se comprueba en los tests contra 2020-2025) y la cohorte de 2026.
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
S031, S032, S0312, S033 = (STUDIES / n for n in ("03_1_loso_inputs_siar", "03_2_loso_openmeteo_ml",
                                                 "03_1_2_loso_sensor_red", "03_3_om_red_residual"))


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


lc = _load("estudio03_2_loso_common", S032 / "loso_common.py")
lm = _load("estudio03_2_loso_models", S032 / "loso_models.py")
r32 = _load("estudio03_2_run", S032 / "run.py")
r33 = _load("estudio03_3_run", S033 / "run.py")
nw = r33.nw
r31 = _load("estudio03_1_run", S031 / "run.py")

RES = Path(os.environ.get("E035_RES_DIR", HERE / "results"))            # E035_RES_DIR solo para pruebas
CELLS = Path(os.environ.get("E035_CELLS_DIR", RES / "cells"))
THR = json.loads((lc.ROOT / "config/thresholds_v3_5.json").read_text(encoding="utf-8"))
PERIOD = tuple(THR["periods"]["confirmation"])                         # ("2026-01-01", "2026-10-31")
TOL = 1e-6
REF26 = lc.ROOT / "data/reference/reference_2026.csv"
INP26 = lc.ROOT / "data/reference/siar_inputs_2026.csv"
OM_ARCHIVE = lc.ROOT / "data/processed/openmeteo_archive.csv"
OM_HF = lc.ROOT / "data/processed/openmeteo_historical_forecast.csv"
MODELS = ["HGB-S0", "HGB-S2", "Valiantzas_S"]
NESTED = "anidado"
SENSOR_V2 = ["TempMax", "TempMin", "HumedadMedia", "Radiacion"]     # inputs de las tres familias de V2


# ---------------------------------------------------------------- datos 2026
def panel_from(ref_files, inp_files, om_csv, period=None):
    """Panel diario con las mismas columnas y pasos que loso_common.load_panel (sin common_core): PM, inputs SIAR,
    Open-Meteo, lat/lon/altitud, doy, mes, anio, Ra y target_ok. `period` filtra las fechas. Lo comprueban los tests:
    con los ficheros 2020-2025 da exactamente las filas de load_panel."""
    ref = pd.concat([pd.read_csv(p) for p in ref_files])
    inp = pd.concat([pd.read_csv(p) for p in inp_files]).drop(columns=["quality_status"])
    om = pd.read_csv(om_csv).drop(columns=["product", "fetched_at_utc"])
    if period:
        ref = ref[(ref.date >= period[0]) & (ref.date <= period[1])]
        om = om[(om.date >= period[0]) & (om.date <= period[1])]
    df = ref.merge(inp, on=["station_code", "date"], how="left", validate="one_to_one")
    df = df[df.station_code.isin(lc.STATIONS)]
    df = df.merge(om, on=["station_code", "date"], how="left", validate="one_to_one")
    st = lc.load_stations()
    df["lat"] = df.station_code.map(st.latitude_deg)
    df["lon"] = df.station_code.map(st.longitude_deg_derived)
    df["altitude_m"] = df.station_code.map(st.altitude_m).astype(float)
    dt = pd.to_datetime(df.date)
    df["doy"] = dt.dt.dayofyear
    df["month"] = dt.dt.month
    df["year"] = dt.dt.year
    df["Ra"] = lc.ra_fao56(df.lat.to_numpy(), df.doy.to_numpy())
    pm = df["ET0_PM_FAO56_V1"]
    df["target_ok"] = pm.notna() & np.isfinite(pm) & (pm >= 0)
    return df.sort_values(["date", "station_code"]).reset_index(drop=True)


def core_2026(df):
    """Equivalente de common_core (V2) para 2026: quality_status aceptado (el de la cohorte 2020-2025: WARN o PASS),
    PM valida y las entradas de las tres familias de V2 finitas. En 2020-2025 esta regla reproduce exactamente
    common_core == 1 (19.251 filas; test)."""
    ok = df.quality_status.isin(["PASS", "WARN"]) & df.target_ok
    return ok & np.isfinite(df[SENSOR_V2].to_numpy(dtype=float)).all(1)


@lru_cache(maxsize=2)
def panel26(product="archive"):
    om = OM_ARCHIVE if product == "archive" else OM_HF
    df = panel_from([REF26], [INP26], om, PERIOD)
    df["core"] = core_2026(df)
    return df


@lru_cache(maxsize=1)
def panel():
    return r33.panel()          # 2004-2025, loso_common.load_panel (cache del 03.3)


# ---------------------------------------------------------------- celdas
def cell_path(fold_id, model):
    return CELLS / f"{fold_id}__{model}.json.gz"


def read_cell(p):
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def source_cell(fold_id, model):
    if model in ("HGB-S0", "HGB-S2"):
        return S032 / "results/cells" / f"{fold_id}__{model[-2:]}__HGB.json.gz"
    if model == "Valiantzas_S":
        return S031 / "results/cells" / f"{fold_id}__VALIANTZAS__principal__HGB.json.gz"
    if model.startswith(NESTED + "_"):
        return S033 / "results/cells" / f"{fold_id}__{model}__HGB.json.gz"
    raise KeyError(model)


def features(model, d):
    if model == "HGB-S2":
        return r32.features("S2", d)
    if model == "Valiantzas_S":
        return r31.features("VALIANTZAS", "principal", d)
    return r32.features("S0", d)                       # HGB-S0 y anidados


def training(fold, model):
    """Filas y matrices de DESARROLLO EXACTAMENTE como las celdas de origen; y las filas 2020-2025 a reproducir."""
    df = panel()
    if model in ("HGB-S0", "HGB-S2"):
        dev, X, test, Xt = r32.train_test(fold, model[-2:], df)
        return dev, X, test, Xt
    if model == "Valiantzas_S":          # = run.py del 03.1, fit_cell
        dev = df[(df.period == "DEV") & df.target_ok & df.station_code.isin(fold["train"])]
        X = features(model, dev)
        ok = np.isfinite(X).all(1)
        dev, X = dev[ok], X[ok]
        test = lc.test_cohort(df)
        test = test[test.station_code.isin(fold["test"])]
        return dev, X, test, features(model, test)
    s = model[len(NESTED) + 1:]
    tr, X, pr, Xp, _ = r33.nested_rows(fold, s)
    return tr, X, pr, Xp


def rows_2026(fold, model, product="archive"):
    """Filas de 2026 que predice la celda: estaciones evaluadas (o la estacion s del anidado), inputs finitos."""
    p = panel26(product)
    who = [model[len(NESTED) + 1:]] if model.startswith(NESTED + "_") else fold["test"]
    r = p[p.station_code.isin(who)].reset_index(drop=True)
    X = features(model, r)
    ok = np.isfinite(X).all(1)
    return r[ok].reset_index(drop=True), X[ok]


def env_info():
    import platform
    import sklearn
    return {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
            "scikit-learn": sklearn.__version__, "platform": platform.platform()}


def _write(p, out):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(out, f)
    tmp.replace(p)


def fit_cell(fold, model):
    """Reajuste + control 2020-2025 + (solo si pasa) prediccion 2026."""
    t0 = time.time()
    src = read_cell(source_cell(fold["id"], model))
    params = src["params"]
    dev, X, test, Xt = training(fold, model)
    assert int(len(dev)) == int(src["n_train"]), (model, len(dev), src["n_train"])
    assert list(test.station_code) == list(src["station_code"]) and list(test.date) == list(src["date"]), \
        "filas 2020-2025 en otro orden que la celda de origen"
    y = dev["ET0_PM_FAO56_V1"].to_numpy()
    r26, X26 = rows_2026(fold, model)
    parts = [Xt, X26]
    if model == "HGB-S0":
        r26h, X26h = rows_2026(fold, model, "historical_forecast")
        parts.append(X26h)
    pred_all = lm._fit_predict_simple("HGB", params, X, y, np.vstack([p for p in parts if len(p)]))
    pred_all, nneg = lm.clip_negative(pred_all)
    n_t, n_26 = len(Xt), len(X26)
    diff = np.abs(pred_all[:n_t] - np.asarray(src["pred"], float))
    ok = bool(diff.max() <= TOL)
    out = {"study": "03.5", "fold": fold["id"], "model": model, "source_cell": str(source_cell(fold["id"], model)
                                                                                    .relative_to(lc.ROOT)),
           "params": params, "n_train": int(len(dev)), "n_check": int(n_t),
           "check_max_abs_diff": float(diff.max()), "check_passed": ok, "negatives_clipped": nneg,
           "seconds": round(time.time() - t0, 1), "env": env_info()}
    if ok:   # solo entonces se guardan las predicciones de 2026 (regla del estudio)
        out["pred_2026"] = {"station_code": r26.station_code.tolist(), "date": r26.date.tolist(),
                            "pred": pred_all[n_t:n_t + n_26].tolist()}
        if model == "HGB-S0":
            out["pred_2026_historical_forecast"] = {"station_code": r26h.station_code.tolist(),
                                                    "date": r26h.date.tolist(),
                                                    "pred": pred_all[n_t + n_26:].tolist()}
    _write(cell_path(fold["id"], model), out)
    return cell_path(fold["id"], model).name, ok, out["check_max_abs_diff"], out["seconds"]


def all_cells(fold_ids=None):
    folds = lc.build_folds()
    if fold_ids:
        folds = [f for f in folds if f["id"] in fold_ids or f["scheme"] in fold_ids]
    out = []
    for f in folds:
        out += [(f, m) for m in MODELS]
        out += [(f, f"{NESTED}_{s}") for s in f["train"]]
    return out


def _split(v):
    return [x for x in (v or "").split(",") if x]


def cmd_fit(fold_ids, workers, list_only):
    for p in (REF26, INP26, OM_ARCHIVE, OM_HF):
        if not p.exists():
            raise SystemExit(f"falta {p}")
    allc = all_cells(fold_ids)
    todo = [a for a in allc if not cell_path(a[0]["id"], a[1]).exists()]
    print(f"celdas: {len(allc)}; hechas: {len(allc) - len(todo)}; pendientes: {len(todo)}", flush=True)
    if list_only:
        return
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
    ap.add_argument("--folds", default="")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.stage == "fit":
        cmd_fit(_split(a.folds), a.workers, a.list)
    else:
        _load("estudio03_5_report", HERE / "report.py").main()
