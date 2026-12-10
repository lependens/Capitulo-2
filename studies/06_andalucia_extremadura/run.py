"""Estudio 06, fase 5: hiperparametros, LOSO r = 0, exclusion por radio y metodos de thresholds_v6.json (+ v6_1, v6_2).

    python studies/06_andalucia_extremadura/run.py select                    hiperparametros de HGB (una vez) y cortes
                                                                             de media_wd, en DESARROLLO
    python studies/06_andalucia_extremadura/run.py fit [--folds R0,R50] [--models HGB_S0] [--workers N]
                                                       [--max-hours H] [--list]
    python studies/06_andalucia_extremadura/run.py report                    metricas, IC, H6.1-H6.5 y decision

Codigo importado sin copiar: loso_common y loso_models (03.2: Ra, calendario, AHC, metricas, bootstrap, rejilla y
estimador HGB), network.py (03.1.2: IDW y d1 con exclusion de la propia estacion), feature_names del 03.2 (S0, S2) y
del 03.4 (S0_AG), paired_ci del 03.4 (IC 95 % y 90 % con los mismos remuestreos).

Datos (E06_DATA o studies/06_andalucia_extremadura/data):
  reference_ae.csv[.gz], siar_inputs_ae.csv[.gz]            (referencia.py calcular; 2004-01-01..2026-10-31)
  reference_ae_2000_2003.csv[.gz], siar_inputs_...          (opcional; adenda 2)
  openmeteo_archive.csv[.gz]                                (descarga.py; build-processed)
  agera5.csv[.gz]                                           (tools/fetch_agera5.py build)
  estaciones.csv  station_code, latitude_deg, longitude_deg_derived, altitude_m, region (si no existe,
                  catalogo_descarga.csv, que tiene esas columnas)
  terreno.csv     (terreno.py)
  estaciones_incluidas.csv, subconjunto_radio.csv          (lista.py)

Decisiones de implementacion fijadas ANTES de ver ninguna PM (README, "Decisiones de la fase 5"):
  D1 grupos espaciales: KMeans(5, n_init=10, random_state=20261201) sobre (lat, lon x cos(lat media)) de las incluidas.
  D2 seleccion: media simple del RMSE por estacion retenida (como loso_models.select_and_fit); empate: orden de la rejilla.
  D3 media_wd: HGB_S0 fuera de muestra por los 5 grupos (hiperparametros elegidos); IDW y d1 con el pool de r = 0
     (todas las incluidas menos la propia); misma metrica que D2.
  D4 cohorte r = 0: PM valida (PASS/WARN y >= 0), entradas SIAR de V2 finitas (S2), S0, S0_AG y TERRENO finitos, pool
     no vacio y todas las predicciones de r = 0 presentes. Cohorte de radio: filas de las 40 en la cohorte r = 0 con
     pool no vacio a r = 100 km (las mismas filas en todos los r).
  D5 en los pliegues de radio solo se ajusta HGB_S0 (H6.2 y H6.3 solo necesitan HGB_S0, IDW, media y media_wd).
  D6 S0_IDW_sin_d1: S0 + IDW_PM del dia (pool = estaciones de entrenamiento sin la propia), sin d1_km.
  D7 H6.2 y H6.3 "para r >= 50 km": se cumplen si se cumplen en r = 50, 75 y 100.
"""
from __future__ import annotations

import argparse
import gzip
import importlib.util
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent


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
nw = _load("estudio03_1_2_network", STUDIES / "03_1_2_loso_sensor_red/network.py")
r32 = _load("estudio03_2_run", STUDIES / "03_2_loso_openmeteo_ml/run.py")
r34 = _load("estudio03_4_run", STUDIES / "03_4_agera5/run.py")
rp34 = _load("estudio03_4_report", STUDIES / "03_4_agera5/report.py")
r342 = _load("estudio03_4_2_run", STUDIES / "03_4_2_fuentes_abiertas/run.py")
m08 = _load("estudio08_run", STUDIES / "08_robustez_comunicacion/run.py")  # E4.7 (PM_VIENTO) y jackknife

THR = json.loads((ROOT / "config/thresholds_v6.json").read_text(encoding="utf-8"))
DATA = Path(os.environ.get("E06_DATA", HERE / "data"))
RES = Path(os.environ.get("E06_RES", HERE / "results"))
CELLS = RES / "cells"
DEV = tuple(THR["periods"]["development"])
TEST = tuple(THR["periods"]["test"])
C26 = tuple(THR["periods"]["confirmation_2026"])
EXT = ("2000-01-01", "2003-12-31")
RADII = [25, 50, 75, 100]
SEED_GROUPS = 20261201
N_GROUPS = 5
D0_GRID, DMAX_GRID = [10, 25, 50], [50, 100, 150]
PRACT = THR["statistics"]["practical_threshold_mm_dia"]
HIGH_ALT = 400
SENSOR_V2 = ["TempMax", "TempMin", "HumedadMedia", "Radiacion"]
TERRAIN = ["alt_rel_m", "pendiente_deg", "orient_sin", "orient_cos", "tpi_1km", "tpi_5km", "tpi_20km",
           "log1p_costa_km"]
RIEGO = ["ndvi_verano_1km", "ndvi_verano_5km", "frac_verde_1km", "frac_verde_5km"]
# Adenda 3 (thresholds_v6_3.json): I1 HGB_S0_E5, I2 HGB_S0_2017, I3 HGB_S0_RIEGO y HGB_TERRENO_RIEGO
R0_MODELS = ["HGB_S0", "HGB_S0_AG", "HGB_TERRENO", "HGB_S2", "S0_IDW_sin_d1", "HGB_S0_2000",
             "HGB_S0_E5", "HGB_S0_2017", "HGB_S0_RIEGO", "HGB_TERRENO_RIEGO",
             "HGB_S0_SIN_ALT",  # post hoc declarado el 2026-12-08: S0 sin altitude_m
             "HGB_S0_SIN_J01"]  # post hoc declarado el 2026-12-10 (revision del director): S0 sin J01 en el entrenamiento
TRAIN_START = {"HGB_S0_2017": "2017-01-01"}
RADIUS_MODELS = ["HGB_S0"]
SIN = "J01"  # adenda 4: informativo sin esta estacion


# ---------------------------------------------------------------- features
def feature_names(model):
    if model in ("HGB_S0", "HGB_S0_2000", "HGB_S0_2017", "HGB_S0_SIN_J01"):
        return list(r32.feature_names("S0"))
    if model == "HGB_S0_SIN_ALT":
        return [c for c in r32.feature_names("S0") if c != "altitude_m"]
    if model == "HGB_S0_E5":
        return list(r342.feature_names("ERA5-S0H"))       # la version elegida en el 03.4.2
    if model == "HGB_S0_RIEGO":
        return list(r32.feature_names("S0")) + RIEGO
    if model == "HGB_TERRENO_RIEGO":
        return list(r32.feature_names("S0")) + TERRAIN + RIEGO
    if model == "HGB_S2":
        return list(r32.feature_names("S2"))
    if model == "HGB_S0_AG":
        return list(r34.feature_names("S0_AG"))
    if model == "HGB_TERRENO":
        return list(r32.feature_names("S0")) + TERRAIN
    if model == "S0_IDW_sin_d1":
        return list(r32.feature_names("S0")) + ["IDW_PM"]
    raise KeyError(model)


def features(model, d):
    """Como run.py del 03.2: sin/cos del dia del anio (365,25) y altitud de lc.calendar_inputs; resto, columnas."""
    cal = lc.calendar_inputs(d)
    cols = {"doy_sin": cal[:, 0], "doy_cos": cal[:, 1], "altitude_m": cal[:, 2]}
    return np.column_stack([cols[c] if c in cols else d[c].to_numpy(dtype=float)
                            for c in feature_names(model)]).astype(float)


def fit_predict(params, X, y, Xp):
    """HGB de loso_models (max_iter 500, sin parada temprana, random_state 0). Los tests lo sustituyen."""
    return lm._fit_predict_simple("HGB", params, X, y, Xp)


# ---------------------------------------------------------------- datos
def _read(name, required=True):
    for p in (DATA / name, DATA / (name + ".gz")):
        if p.exists():
            return pd.read_csv(p)
    if required:
        raise FileNotFoundError(DATA / name)
    return None


@lru_cache(maxsize=1)
def stations():
    st = _read("estaciones.csv", required=False)
    st = (st if st is not None else _read("catalogo_descarga.csv")).set_index("station_code")
    ter = _read("terreno.csv", required=False)
    if ter is not None:
        st = st.join(ter.set_index("station_code")[TERRAIN], how="left")
    else:
        for c in TERRAIN:
            st[c] = np.nan
    rg = _read("riego.csv", required=False)
    if rg is not None:
        st = st.join(rg.set_index("station_code")[RIEGO], how="left")
    else:
        for c in RIEGO:
            st[c] = np.nan
    return st


EXCLUDED_A4_FILE = HERE / "data/catalogo_estaciones.manifest.json"


def excluded_a4():
    """Adenda 4: estaciones bajo plastico, fuera del universo (entrenamiento, evaluacion, red, grupos)."""
    try:
        return set(json.loads(EXCLUDED_A4_FILE.read_text(encoding="utf-8"))["excluidas_adenda_4_bajo_plastico"])
    except (FileNotFoundError, KeyError):
        return set()


@lru_cache(maxsize=1)
def included():
    inc = sorted(_read("estaciones_incluidas.csv").station_code)
    bad = excluded_a4() & set(inc)
    if bad:
        raise ValueError(f"estaciones bajo plastico en la lista (adenda 4): {sorted(bad)}")
    return inc


@lru_cache(maxsize=1)
def radius_subset():
    return sorted(_read("subconjunto_radio.csv").station_code)


def _period(dates):
    return np.select([dates < DEV[0], dates <= DEV[1], dates <= TEST[1], dates <= C26[1]],
                     ["EXT", "DEV", "TEST", "C26"], "FUERA")


@lru_cache(maxsize=1)
def panel():
    ref = [_read("reference_ae.csv")]
    inp = [_read("siar_inputs_ae.csv")]
    r_ext, i_ext = _read("reference_ae_2000_2003.csv", False), _read("siar_inputs_ae_2000_2003.csv", False)
    if r_ext is not None and i_ext is not None:
        ref.append(r_ext)
        inp.append(i_ext)
    ref = pd.concat(ref, ignore_index=True)
    inp = pd.concat(inp, ignore_index=True).drop(columns=["quality_status"])
    df = ref.merge(inp, on=["station_code", "date"], how="left", validate="one_to_one")
    df = df[df.station_code.isin(included())]
    om = _read("openmeteo_archive.csv").drop(columns=["product", "fetched_at_utc"], errors="ignore")
    df = df.merge(om, on=["station_code", "date"], how="left", validate="one_to_one")
    ag = _read("agera5.csv", required=False)
    if ag is not None:
        df = df.merge(ag[["station_code", "date"] + r34.AG_COLS], on=["station_code", "date"], how="left",
                      validate="one_to_one")
    else:
        for c in r34.AG_COLS:
            df[c] = np.nan
    e5 = _read("era5_h_d.csv", required=False)
    e5_cols = [c for c in feature_names("HGB_S0_E5") if c.startswith("e5_")]
    if e5 is not None:
        e5 = e5.drop(columns=["grid_lat", "grid_lon", "fetched_at_utc", "n_hours", "cota_celda_m"], errors="ignore")
        e5 = e5.rename(columns={c: f"e5_{c}" for c in e5.columns if c not in ("station_code", "date")})
        df = df.merge(e5[["station_code", "date"] + e5_cols], on=["station_code", "date"], how="left",
                      validate="one_to_one")
    else:
        for c in e5_cols:
            df[c] = np.nan
    st = stations()
    df["lat"] = df.station_code.map(st.latitude_deg).astype(float)
    df["lon"] = df.station_code.map(st.longitude_deg_derived).astype(float)
    df["altitude_m"] = df.station_code.map(st.altitude_m).astype(float)
    df["region"] = df.station_code.map(st.region)
    for c in TERRAIN + RIEGO:
        df[c] = df.station_code.map(st[c]).astype(float)
    dt = pd.to_datetime(df.date)
    df["doy"], df["month"], df["year"] = dt.dt.dayofyear, dt.dt.month, dt.dt.year
    df["Ra"] = lc.ra_fao56(df.lat.to_numpy(), df.doy.to_numpy())
    pm = df["ET0_PM_FAO56_V1"]
    df["target_ok"] = (pm.notna() & np.isfinite(pm) & (pm >= 0) & df.quality_status.isin(["PASS", "WARN"]))
    df["period"] = _period(df.date.to_numpy())
    ok = df.target_ok.to_numpy().copy()
    ok &= np.isfinite(df[SENSOR_V2].to_numpy(dtype=float)).all(1)
    for m in core_models(df):
        ok &= np.isfinite(features(m, df)).all(1)
    df["core"] = ok
    return df.sort_values(["date", "station_code"]).reset_index(drop=True)


def has_terrain(df=None):
    st = stations()
    return bool(np.isfinite(st[TERRAIN].to_numpy(dtype=float)).all())


def core_models(df=None):
    """Modelos cuyas entradas definen la cohorte (D4). Sin terreno.csv (prueba con Baleares) se omite TERRENO."""
    return ["HGB_S0", "HGB_S0_AG"] + (["HGB_TERRENO"] if has_terrain() else [])


def _has(cols):
    st = stations()
    return bool(np.isfinite(st[cols].to_numpy(dtype=float)).any())


def r0_models():
    """Sin terreno.csv o riego.csv (prueba con Baleares) se omiten los brazos que los necesitan."""
    out = []
    for m in R0_MODELS:
        if "TERRENO" in m and not has_terrain():
            continue
        if "RIEGO" in m and not _has(RIEGO):
            continue
        out.append(m)
    return out


@lru_cache(maxsize=1)
def dist():
    st = stations()
    codes = list(st.index)
    lat, lon = st.latitude_deg.to_numpy(float), st.longitude_deg_derived.to_numpy(float)
    D = lc.haversine_km(lat[:, None], lon[:, None], lat[None, :], lon[None, :])
    return {(a, b): float(D[i, j]) for i, a in enumerate(codes) for j, b in enumerate(codes)}


@lru_cache(maxsize=1)
def pmw():
    return nw.pm_wide(panel())


# ---------------------------------------------------------------- particiones
def build_folds():
    inc, d = included(), dist()
    folds = [{"id": f"R0_{s}", "r": 0, "test": s, "train": [t for t in inc if t != s], "models": r0_models()}
             for s in inc]
    for r in RADII:
        for s in radius_subset():
            folds.append({"id": f"R{r}_{s}", "r": r, "test": s,
                          "train": [t for t in inc if t != s and d[(s, t)] >= r], "models": RADIUS_MODELS})
    return folds


def spatial_groups(codes=None):
    """D1: KMeans(5) sobre coordenadas planas aproximadas de las estaciones incluidas."""
    from sklearn.cluster import KMeans
    codes = list(codes or included())
    st = stations().loc[codes]
    lat = st.latitude_deg.to_numpy(float)
    xy = np.column_stack([lat, st.longitude_deg_derived.to_numpy(float) * math.cos(math.radians(lat.mean()))])
    lab = KMeans(N_GROUPS, n_init=10, random_state=SEED_GROUPS).fit_predict(xy)
    return dict(zip(codes, (int(x) for x in lab)))


# ---------------------------------------------------------------- filas
def net(rows, pool):
    return nw.network_features(rows.station_code.to_numpy(), rows.date.to_numpy(), pool, pmw(), dist())


def train_rows(model, train):
    """DESARROLLO (o 2000-2019 en HGB_S0_2000), PM valida, estaciones de entrenamiento, entradas finitas."""
    df = panel()
    periods = ["EXT", "DEV"] if model == "HGB_S0_2000" else ["DEV"]
    tr = df[df.period.isin(periods) & df.target_ok & df.station_code.isin(train)]
    if model in TRAIN_START:
        tr = tr[tr.date >= TRAIN_START[model]]
    if model == "HGB_S0_SIN_J01":
        tr = tr[tr.station_code != SIN]
    if model == "S0_IDW_sin_d1":
        tr = tr.assign(IDW_PM=net(tr, train)["IDW_PM"].to_numpy())
    X = features(model, tr)
    ok = np.isfinite(X).all(1)
    return tr[ok], X[ok]


def eval_rows(model, fold):
    """Filas de TEST y 2026 de la estacion evaluada con entradas finitas (la cohorte se aplica en el informe)."""
    df = panel()
    ev = df[df.period.isin(["TEST", "C26"]) & (df.station_code == fold["test"])]
    if model == "S0_IDW_sin_d1":
        ev = ev.assign(IDW_PM=net(ev, fold["train"])["IDW_PM"].to_numpy())
    X = features(model, ev)
    ok = np.isfinite(X).all(1)
    return ev[ok], X[ok]


# ---------------------------------------------------------------- seleccion (una vez)
def per_station_rmse(pred, y, stations_):
    e = pd.DataFrame({"s": stations_, "e2": (np.asarray(pred) - np.asarray(y)) ** 2})
    return e.groupby("s").e2.mean().pow(0.5)


def wd_weight(d1, d0, dmax):
    d1 = np.asarray(d1, float)
    if dmax <= d0:
        return np.where(d1 <= d0, 0.5, 1.0)
    return np.clip(0.5 + 0.5 * (d1 - d0) / (dmax - d0), 0.5, 1.0)


def media_wd(hgb, idw, d1, d0, dmax):
    w = wd_weight(d1, d0, dmax)
    return w * np.asarray(hgb) + (1 - w) * np.asarray(idw)


def cmd_select():
    RES.mkdir(parents=True, exist_ok=True)
    groups = spatial_groups()
    tr, X = train_rows("HGB_S0", included())
    y = tr["ET0_PM_FAO56_V1"].to_numpy()
    g = tr.station_code.map(groups).to_numpy()
    cv, oos = [], {}
    for i, p in enumerate(lm.GRIDS["HGB"]):
        pred = np.full(len(y), np.nan)
        for k in range(N_GROUPS):
            m = g == k
            pred[m] = fit_predict(p, X[~m], y[~m], X[m])
        rm = per_station_rmse(pred, y, tr.station_code.to_numpy())
        cv.append({"params": p, "mean_rmse": float(rm.mean()), "sd_rmse": float(rm.std(ddof=0))})
        oos[i] = pred
        print(f"HGB {p}: media RMSE por estacion {rm.mean():.4f}")
    best = min(c["mean_rmse"] for c in cv)
    ib = next(i for i, c in enumerate(cv) if c["mean_rmse"] - best <= lm.TIE)
    params = cv[ib]["params"]
    # D3: cortes de media_wd con HGB_S0 fuera de muestra y la red de r = 0
    nt = net(tr, included())
    ok = np.isfinite(nt.IDW_PM.to_numpy())
    grid = []
    for d0 in D0_GRID:
        for dmax in DMAX_GRID:
            pr = media_wd(oos[ib][ok], nt.IDW_PM.to_numpy()[ok], nt.d1_km.to_numpy()[ok], d0, dmax)
            rm = per_station_rmse(pr, y[ok], tr.station_code.to_numpy()[ok])
            grid.append({"d0_km": d0, "dmax_km": dmax, "mean_rmse": float(rm.mean())})
    bw = min(x["mean_rmse"] for x in grid)
    cut = next(x for x in grid if x["mean_rmse"] - bw <= lm.TIE)
    out = {"hgb_params": params, "cv": cv, "grupos": groups, "n_filas_dev": int(len(y)),
           "media_wd": {"d0_km": cut["d0_km"], "dmax_km": cut["dmax_km"], "grid": grid,
                        "n_filas_con_red": int(ok.sum())},
           "decisiones": "D1-D3 del docstring de run.py", "env": r32.env_info()}
    (RES / "seleccion.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"hgb_params": params, "media_wd": out["media_wd"]["d0_km"], "dmax": cut["dmax_km"]}))
    return out


@lru_cache(maxsize=1)
def selection():
    return json.loads((RES / "seleccion.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- ajuste por celda
def cell_path(fold_id, model):
    return CELLS / f"{fold_id}__{model}.json.gz"


def fit_cell(fold, model, deadline=None):
    if deadline is not None and time.time() > deadline:
        return "OMITIDA (limite de horas)", 0.0
    t0 = time.time()
    if model == "HGB_S0_2000":
        ext = panel()[(panel().period == "EXT") & panel().target_ok]
        if len(ext) == 0:
            return "OMITIDA (sin datos 2000-2003)", 0.0
        cov = float(np.isfinite(ext.et0_om_mm).mean())
        if cov < 0.9:  # Open-Meteo 2000-2003 aun incompleto: no se ajusta con un tramo a medias
            return f"OMITIDA (Open-Meteo 2000-2003 al {100 * cov:.0f} %)", 0.0
    if model == "HGB_S0_E5" and not np.isfinite(panel()["e5_et0_mm"]).any():
        return "OMITIDA (sin tabla de ERA5)", 0.0
    tr, X = train_rows(model, fold["train"])
    if len(tr) == 0:
        return "OMITIDA (sin estaciones de entrenamiento fuera del radio)", 0.0
    ev, Xe = eval_rows(model, fold)
    assert fold["test"] not in set(tr.station_code), "estacion evaluada en el entrenamiento"
    if fold["r"] > 0:
        d = dist()
        assert min(d[(fold["test"], s)] for s in set(tr.station_code)) >= fold["r"], "estacion dentro del radio"
    pred = fit_predict(selection()["hgb_params"], X, tr["ET0_PM_FAO56_V1"].to_numpy(), Xe)
    pred, nneg = lm.clip_negative(pred)
    out = {"study": "06", "fold": fold["id"], "r": fold["r"], "test": fold["test"], "model": model,
           "features": feature_names(model), "params": selection()["hgb_params"], "n_train": int(len(tr)),
           "n_train_stations": int(tr.station_code.nunique()), "negatives_clipped": nneg,
           "date": ev.date.tolist(), "pred": [round(float(v), 6) for v in pred],
           "seconds": round(time.time() - t0, 1), "env": r32.env_info()}
    p = cell_path(fold["id"], model)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(out, f)
    tmp.replace(p)
    return p.name, out["seconds"]


def all_cells(fold_prefixes=None, models=None):
    out = []
    for f in build_folds():
        if fold_prefixes and not any(f["id"].startswith(x + "_") for x in fold_prefixes):
            continue
        for m in f["models"]:
            if models and m not in models:
                continue
            out.append((f, m))
    return out


def _worker(args):
    fold, model, deadline = args
    return fit_cell(fold, model, deadline)


def cmd_fit(folds, models, workers, max_hours, list_only):
    todo = [(f, m) for f, m in all_cells(folds, models) if not cell_path(f["id"], m).exists()]
    total = len(all_cells(folds, models))
    print(f"celdas: {total}, hechas: {total - len(todo)}, pendientes: {len(todo)}")
    if list_only or not todo:
        return
    deadline = time.time() + max_hours * 3600 if max_hours else None
    if workers <= 1:
        for f, m in todo:
            print(f["id"], m, *fit_cell(f, m, deadline))
        return
    with ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(_worker, (f, m, deadline)): (f["id"], m) for f, m in todo}
        for fu in as_completed(futs):
            print(*futs[fu], *fu.result(), flush=True)


# ---------------------------------------------------------------- informe
def read_cell(fold_id, model):
    p = cell_path(fold_id, model)
    if not p.exists():
        return None
    with gzip.open(p, "rt", encoding="utf-8") as f:
        c = json.load(f)
    return pd.Series(c["pred"], index=c["date"], dtype=float)


def fold_predictions(fold):
    """Todas las predicciones de una particion sobre las filas TEST/2026 de la estacion evaluada."""
    df = panel()
    ev = df[df.period.isin(["TEST", "C26"]) & (df.station_code == fold["test"])].reset_index(drop=True)
    nt = net(ev, fold["train"])
    out = pd.DataFrame({"station_code": ev.station_code, "date": ev.date, "period": ev.period, "r": fold["r"],
                        "pm": ev.ET0_PM_FAO56_V1, "core": ev.core, "n_pool": nt.n_pool, "d1_km": nt.d1_km,
                        "IDW": nt.IDW_PM, "PM_vecina": nt.PM_1, "OM_crudo": ev.et0_om_mm,
                        "AG_crudo": ev.et0_ag_mm if "et0_ag_mm" in ev else np.nan,
                        "region": ev.region, "altitude_m": ev.altitude_m, "log1p_costa_km": ev.log1p_costa_km})
    dev = df[(df.period == "DEV") & df.target_ok & df.station_code.isin(fold["train"])
             & np.isfinite(df.et0_om_mm)]
    coefs = lc.mean_coefs(lc.ahc_by_station(dev, "et0_om_mm", "monthly"), sorted(set(dev.station_code)))
    out["OM_AHC"] = lc.apply_ahc(ev, "et0_om_mm", coefs, "monthly")
    for m in fold["models"]:
        s = read_cell(fold["id"], m)
        out[m] = out.date.map(s) if s is not None else np.nan
    cut = selection()["media_wd"]
    out["media"] = 0.5 * out.HGB_S0 + 0.5 * out.IDW
    out["media_wd"] = media_wd(out.HGB_S0, out.IDW, out.d1_km, cut["d0_km"], cut["dmax_km"])
    if "HGB_S2" in out:
        out["media_S2"] = 0.5 * out.HGB_S2 + 0.5 * out.IDW
    out["E5_crudo"] = ev["e5_et0_mm"].to_numpy() if "e5_et0_mm" in ev else np.nan
    if "HGB_S0_E5" in out:
        out["media_E5"] = 0.5 * out.HGB_S0_E5 + 0.5 * out.IDW
    return out


R0_METHODS = ["OM_crudo", "AG_crudo", "E5_crudo", "OM_AHC", "PM_vecina", "IDW", "HGB_S0", "HGB_S0_AG", "media",
              "media_wd", "HGB_TERRENO", "HGB_S2", "media_S2", "S0_IDW_sin_d1", "HGB_S0_2000", "HGB_S0_E5", "media_E5",
              "HGB_S0_2017", "HGB_S0_RIEGO", "HGB_TERRENO_RIEGO", "HGB_S0_SIN_ALT", "HGB_S0_SIN_J01"]
RADIUS_METHODS = ["OM_crudo", "OM_AHC", "PM_vecina", "IDW", "HGB_S0", "media", "media_wd"]
REQUIRED_R0 = ["HGB_S0", "HGB_S0_AG", "HGB_TERRENO", "HGB_S2", "S0_IDW_sin_d1", "IDW", "OM_crudo", "AG_crudo"]


def cohorts(preds):
    """D4. preds: concatenacion de fold_predictions. Devuelve (r0, radio) con las mismas filas por metodo."""
    p0 = preds[(preds.r == 0)]
    req = [c for c in REQUIRED_R0 if c != "HGB_TERRENO" or has_terrain()]
    m0 = p0.core & (p0.n_pool > 0) & np.isfinite(p0[req].to_numpy(dtype=float)).all(1)
    r0 = p0[m0]
    sub = set(radius_subset())
    rr = preds[preds.station_code.isin(sub)]
    keep = rr[(rr.r == 100) & (rr.n_pool > 0)][["station_code", "date"]]
    base = r0[r0.station_code.isin(sub)][["station_code", "date"]].merge(keep, on=["station_code", "date"])
    rad = rr.merge(base, on=["station_code", "date"])
    rad = rad[np.isfinite(rad[["HGB_S0", "IDW"]].to_numpy(dtype=float)).all(1)]
    n_by_r = rad.groupby("r").size()
    assert n_by_r.nunique() <= 1, f"la cohorte de radio no tiene las mismas filas en cada r: {n_by_r.to_dict()}"
    return r0, rad


def compare(d, a, b, period):
    if len(d) == 0 or a not in d or b not in d or not (np.isfinite(d[a]).all() and np.isfinite(d[b]).all()):
        return None
    bi = rp34.blocks(d, period)
    draws = lc.boot_draws(bi.max() + 1)
    d0, lo, hi, lo9, hi9 = rp34.paired_ci(d[a].to_numpy(), d[b].to_numpy(), d.pm.to_numpy(), bi, draws)
    return {"a": a, "b": b, "n": int(len(d)), "delta": d0, "ci95": [lo, hi], "ci90": [lo9, hi9],
            "mejor": hi < 0, "peor": lo > 0, "tost_equivalente": bool(lo9 > -PRACT and hi9 < PRACT)}


def metric_rows(d, methods, scope):
    rows = []
    for m in methods:
        if m in d and np.isfinite(d[m]).all() and len(d):
            rows.append({"scope": scope, "method": m, **lc.metrics(d[m].to_numpy(), d.pm.to_numpy())})
    return rows


def _ok(c, key="mejor"):
    return bool(c is not None and c[key])


def hypotheses(r0, rad):
    T = "2020-2025"
    t0, trad = r0[r0.period == "TEST"], rad[rad.period == "TEST"]
    h = {}
    a, b = compare(t0, "media", "HGB_S0", T), compare(t0, "media", "IDW", T)
    h["H6_1"] = {"media_vs_HGB_S0": a, "media_vs_IDW": b, "cumple": _ok(a) and _ok(b)}
    per_r = {r: compare(trad[trad.r == r], "HGB_S0", "IDW", T) for r in [0] + RADII}
    cross = None
    for r in [0] + RADII:
        c = compare(trad[trad.r == r], "IDW", "HGB_S0", T)
        if c is not None and c["delta"] >= PRACT:
            cross = {"r_km": r, "IDW_menos_HGB_S0": c["delta"], "ci95": c["ci95"]}
            break
    h["H6_2"] = {"HGB_S0_vs_IDW_por_r": {str(k): v for k, v in per_r.items()},
                 "cumple": all(_ok(per_r[r]) for r in (50, 75, 100)), "distancia_de_cruce": cross}
    wd = {r: compare(trad[trad.r == r], "media_wd", "media", T) for r in [0] + RADII}
    h["H6_3"] = {"media_wd_vs_media_por_r": {str(k): v for k, v in wd.items()},
                 "cumple": all(_ok(wd[r]) for r in (50, 75, 100)), "cortes": selection()["media_wd"]}
    allr = compare(t0, "HGB_TERRENO", "HGB_S0", T) if "HGB_TERRENO" in t0 else None
    hi = t0[t0.altitude_m > HIGH_ALT]
    high = compare(hi, "HGB_TERRENO", "HGB_S0", T) if len(hi) and allr is not None else None
    h["H6_4"] = {"conjunto": allr, "estaciones_mas_400m": high,
                 "n_estaciones_mas_400m": int(hi.station_code.nunique()),
                 "cumple": _ok(allr) and _ok(high)}
    a5 = compare(t0, "HGB_S0_AG", "HGB_S0", T)
    h["H6_5"] = {"HGB_S0_AG_vs_HGB_S0": a5, "cumple": _ok(a5, "tost_equivalente") or _ok(a5)}
    return h


def decision(h):
    """interpretation_rule de thresholds_v6.json, literal."""
    rows = []
    c = h["H6_2"]["distancia_de_cruce"]
    if h["H6_2"]["cumple"]:
        x = c["r_km"] if c else None
        rows.append({"regla": 1, "resultado": f"si tu estacion SIAR esta a menos de {x} km, usa la media (o la red); "
                                              "si no, el modelo" if x is not None else
                     "H6.2 se cumple pero no hay r con IDW - HGB_S0 >= +0,05: se publica sin distancia de cruce"})
    else:
        rows.append({"regla": 1, "resultado": "el modelo no gana a la red ni lejos: el servicio solo aporta donde no "
                                              "hay red"})
    rows.append({"regla": 2, "resultado": "la media se confirma fuera de Baleares" if h["H6_1"]["cumple"]
                 else "la media queda limitada a Baleares"})
    rows.append({"regla": 3, "resultado": "el servicio usa media_wd" if h["H6_3"]["cumple"]
                 else "el servicio mantiene la media fija"})
    hi = h["H6_4"]["estaciones_mas_400m"]
    ter = h["H6_4"]["cumple"] and hi is not None and hi["delta"] <= -PRACT
    rows.append({"regla": 4, "resultado": "el terreno entra en el modelo del servicio" if ter
                 else "el terreno no entra"})
    rows.append({"regla": 5, "resultado": "AgERA5 es la fuente del servicio (CC-BY)" if h["H6_5"]["cumple"]
                 else "Open-Meteo sigue siendo solo de investigacion"})
    return rows


def informative(r0, rad):
    T = "2020-2025"
    t0 = r0[r0.period == "TEST"]
    out = {}
    for name, (a, b) in {"S2_vs_S0": ("HGB_S2", "HGB_S0"), "media_S2_vs_media": ("media_S2", "media"),
                         "S0_IDW_sin_d1_vs_HGB_S0": ("S0_IDW_sin_d1", "HGB_S0"),
                         "S0_IDW_sin_d1_vs_media": ("S0_IDW_sin_d1", "media"),
                         "HGB_S0_2000_vs_HGB_S0": ("HGB_S0_2000", "HGB_S0"),
                         "AG_crudo_vs_OM_crudo": ("AG_crudo", "OM_crudo"),
                         # adenda 3
                         "I1_HGB_S0_E5_vs_HGB_S0": ("HGB_S0_E5", "HGB_S0"), "I1_media_E5_vs_media": ("media_E5", "media"),
                         "I1_E5_crudo_vs_OM_crudo": ("E5_crudo", "OM_crudo"),
                         "I2_HGB_S0_2017_vs_HGB_S0": ("HGB_S0_2017", "HGB_S0"),
                         "I3_HGB_S0_RIEGO_vs_HGB_S0": ("HGB_S0_RIEGO", "HGB_S0"),
                         "I3_HGB_TERRENO_RIEGO_vs_HGB_TERRENO": ("HGB_TERRENO_RIEGO", "HGB_TERRENO")}.items():
        sub = t0[np.isfinite(t0[a]) & np.isfinite(t0[b])] if a in t0 and b in t0 else t0.iloc[:0]
        out[name] = compare(sub, a, b, T) if len(sub) else None
    c26 = r0[r0.period == "C26"]
    out["confirmacion_2026"] = {k: compare(c26, a, b, "2026") if len(c26) else None
                                for k, (a, b) in {"media_vs_HGB_S0": ("media", "HGB_S0"),
                                                  "media_vs_IDW": ("media", "IDW"),
                                                  "HGB_S0_AG_vs_HGB_S0": ("HGB_S0_AG", "HGB_S0")}.items()}
    out["METREF"] = "no obtenido (comparador informativo opcional)"
    out["I1_por_region"] = {reg: compare(g[np.isfinite(g.HGB_S0_E5)], "HGB_S0_E5", "HGB_S0", T)
                            for reg, g in t0.groupby("region")} if "HGB_S0_E5" in t0 else {}
    out["I1_estaciones_donde_E5_pierde"] = _losses(t0, "HGB_S0_E5", "HGB_S0")
    out["I2_tramos_entrenamiento"] = {m: _train_rows_n(m) for m in ("HGB_S0_2017", "HGB_S0", "HGB_S0_2000")}
    out["I3_spearman_sesgo_HGB_S0_frac_verde_1km"] = _spearman_bias(t0)
    out["I4_sesgo_por_estacion"] = bias_summary(t0)
    return out


def _losses(t0, a, b):
    if a not in t0 or not np.isfinite(t0[a]).any():
        return None
    g = t0[np.isfinite(t0[a])].groupby("station_code")
    rm = g.apply(lambda d: pd.Series({"a": lc.metrics(d[a].to_numpy(), d.pm.to_numpy())["rmse"],
                                      "b": lc.metrics(d[b].to_numpy(), d.pm.to_numpy())["rmse"]}))
    return {"pierde": int((rm.a > rm.b).sum()), "de": int(len(rm))}


def _train_rows_n(model):
    """Filas de entrenamiento del modelo con todas las incluidas (orden de magnitud del tramo)."""
    tr, _ = train_rows(model, included())
    return {"filas": int(len(tr)), "desde": str(tr.date.min()) if len(tr) else None}


def _spearman_bias(t0):
    bias = (t0.HGB_S0 - t0.pm).groupby(t0.station_code).mean()
    fv = stations()["frac_verde_1km"].reindex(bias.index)
    ok = np.isfinite(fv.to_numpy(dtype=float))
    if ok.sum() < 5:
        return None
    rho = pd.Series(bias[ok]).rank().corr(pd.Series(fv[ok]).rank())
    return {"rho": float(rho), "n_estaciones": int(ok.sum())}


def bias_summary(t0):
    out = {}
    for m in R0_METHODS:
        if m in t0 and np.isfinite(t0[m]).any():
            d = t0[np.isfinite(t0[m])]
            b = (d[m] - d.pm).groupby(d.station_code).mean()
            out[m] = {"mediana": float(b.median()), "p10": float(b.quantile(0.1)), "p90": float(b.quantile(0.9)),
                      "n_mas_0_2": int((b.abs() > 0.2).sum()), "n_estaciones": int(len(b))}
    return out


SERVICIO_MODEL = ROOT / "prototipo_web/modelo/hgb_s0.joblib"
SERVICIO_FICHA = ROOT / "prototipo_web/modelo/ficha.json"
ALT_BINS = [0, 200, 400, 800, float("inf")]
ALT_LABELS = ["0-200 m", "200-400 m", "400-800 m", "mas de 800 m"]


def servicio_baleares(t0):
    """POST HOC, declarado el 2026-12-08 (peticion de Josep) antes de ver ningun resultado del 06; informativo, no
    decide nada. Modelo de servicio de Baleares (prototipo_web/modelo/hgb_s0.joblib, entrenado con las 9 estaciones
    de Baleares) aplicado SIN reentrenar a las filas de TEST 2020-2025 de la cohorte r = 0. Error diario y semanal
    (incluido el MAE de la suma semanal en %) y por clase de altitud (0-200, 200-400, 400-800, > 800 m), junto al
    HGB_S0 reentrenado en Andalucia y Extremadura (LOSO) sobre las mismas filas como contexto."""
    import sklearn
    ficha = json.loads(SERVICIO_FICHA.read_text(encoding="utf-8"))
    sha = hashlib_sha256(SERVICIO_MODEL)
    if sha != ficha["sha256"]:
        return {"omitido": f"SHA256 del modelo distinto de la ficha ({sha})"}, None
    if sklearn.__version__ != ficha["entorno"]["scikit-learn"]:
        return {"omitido": f"scikit-learn {sklearn.__version__} distinto del del modelo "
                           f"({ficha['entorno']['scikit-learn']})"}, None
    import joblib
    model = joblib.load(SERVICIO_MODEL)
    assert ficha["entradas"] == feature_names("HGB_S0"), "entradas del modelo distintas de S0"
    pan = panel()
    keys = t0[["station_code", "date"]].reset_index()
    rows_ = keys.merge(pan, on=["station_code", "date"], how="left", validate="one_to_one").set_index("index")
    X = features("HGB_S0", rows_.loc[t0.index])
    assert np.isfinite(X).all(), "entradas S0 no finitas en la cohorte"
    d = t0.assign(SERVICIO_BALEARES=np.clip(model.predict(X), 0, None))
    d["alt_clase"] = pd.cut(d.altitude_m, ALT_BINS, labels=ALT_LABELS, right=False).astype(str)
    methods = ["SERVICIO_BALEARES", "HGB_S0"]
    rows = []
    for scope, g in [("todas", d)] + [(f"altitud {k}", g) for k, g in d.groupby("alt_clase")]:
        for m in methods:
            w = weekly_error(g, [m])
            rows.append({"scope": scope, "method": m, "n_estaciones": int(g.station_code.nunique()),
                         **lc.metrics(g[m].to_numpy(), g.pm.to_numpy()),
                         **({f"semanal_{k}": v for k, v in w.iloc[0].items() if k != "method"} if len(w) else {})})
    tab = pd.DataFrame(rows)
    out = {"declaracion": "post hoc (2026-12-08), informativo, no decide nada; modelo sin reentrenar",
           "modelo_sha256": sha, "n": int(len(d)),
           "servicio_menos_HGB_S0": compare(d, "SERVICIO_BALEARES", "HGB_S0", "2020-2025")}
    return out, tab


def sin_altitud(t0):
    """POST HOC, declarado el 2026-12-08 (peticion de Josep) antes de ver ningun resultado del 06; informativo, no
    decide nada. HGB_S0_SIN_ALT = HGB-S0 sin la variable altitude_m (mismos hiperparametros, LOSO r = 0), frente a
    HGB_S0 en TEST 2020-2025: global y por clase de altitud (0-200, 200-400, 400-800, > 800 m), con el bootstrap
    pareado; error diario y MAE de la suma semanal en %."""
    if "HGB_S0_SIN_ALT" not in t0 or not np.isfinite(t0.HGB_S0_SIN_ALT).any():
        return {"omitido": "sin predicciones de HGB_S0_SIN_ALT"}
    d = t0[np.isfinite(t0.HGB_S0_SIN_ALT)]
    d = d.assign(alt_clase=pd.cut(d.altitude_m, ALT_BINS, labels=ALT_LABELS, right=False).astype(str))
    out = {"declaracion": "post hoc (2026-12-08), informativo, no decide nada",
           "global": compare(d, "HGB_S0_SIN_ALT", "HGB_S0", "2020-2025"), "por_altitud": {}}
    for k, g in d.groupby("alt_clase"):
        w = weekly_error(g, ["HGB_S0_SIN_ALT", "HGB_S0"]).set_index("method")
        out["por_altitud"][k] = {"n_estaciones": int(g.station_code.nunique()),
                                 "sin_alt_menos_S0": compare(g, "HGB_S0_SIN_ALT", "HGB_S0", "2020-2025"),
                                 "mae_semanal_pct": {m: float(w.loc[m, "mae_rel_pct"]) for m in w.index}}
    return out


# ============================================================ post hoc declarado el 2026-12-09 (sin metricas vistas)
PM_VIENTO = "PM_VIENTO"
SEED_SENS = 20261126
N_BOOT_SENS = 2000


def pm_viento_r0(t0):
    """Comparador fisico del E4.7 del 08 SIN cambios (m08.wind_ratios y m08.pm_viento importados): PM FAO-56 con las
    entradas de Open-Meteo y el viento multiplicado por el cociente medio mensual SIAR/Open-Meteo de las OTRAS
    estaciones incluidas (2004-2019, LOSO). Devuelve la serie alineada con t0 y los cocientes por estacion y mes."""
    import types
    pan = panel()
    m08.wind_ratios.cache_clear()
    with m08.patched(m08, r35=types.SimpleNamespace(panel=lambda: pan)):
        k = m08.wind_ratios()
    m08.wind_ratios.cache_clear()
    keys = t0[["station_code", "date"]].reset_index()
    rows_ = keys.merge(pan, on=["station_code", "date"], how="left", validate="one_to_one").set_index("index")
    rows_ = rows_.loc[t0.index]
    out = pd.Series(np.nan, index=t0.index)
    for st, g in rows_.groupby("station_code"):
        kk = k[k.station_code.isin(set(included()) - {st})].groupby("month").k.mean()   # LOSO: las otras
        pred, _ = m08.pm_viento(g, kk)
        out.loc[g.index] = np.clip(pred, 0, None)
    return out, k


def weekly_abs(d, methods):
    """Error absoluto de la suma semanal (lunes-domingo, 7 dias en la cohorte) por estacion-semana y metodo."""
    d = d.assign(semana=pd.to_datetime(d.date).dt.to_period("W-SUN"))
    g = d.groupby(["station_code", "semana"])
    w = g.agg(n=("pm", "size"), pm=("pm", "sum"), **{m: (m, "sum") for m in methods}).reset_index()
    w = w[w.n == 7]
    for m in methods:
        w[f"ae_{m}"] = (w[m] - w.pm).abs()
    w["year"] = w.semana.dt.start_time.dt.year
    return w


def weekly_mae_delta_ci(d, a, b, seed=SEED_SENS):
    """MAE de la suma semanal en % (MAE / media de la suma de PM): a, b, delta en puntos y IC95 por bloques
    estacion-anio de semanas."""
    w = weekly_abs(d, [a, b])
    blk = w.station_code + "_" + w.year.astype(str)
    codes, inv = np.unique(blk, return_inverse=True)
    ea, eb, pm = (np.bincount(inv, w[c].to_numpy()) for c in (f"ae_{a}", f"ae_{b}", "pm"))
    n = np.bincount(inv)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(codes), size=(N_BOOT_SENS, len(codes)))
    mean_pm = pm[idx].sum(1) / n[idx].sum(1)
    dd = 100 * (ea[idx].sum(1) - eb[idx].sum(1)) / n[idx].sum(1) / mean_pm
    m_pm = pm.sum() / n.sum()
    return {"mae_sem_pct_a": 100 * ea.sum() / n.sum() / m_pm, "mae_sem_pct_b": 100 * eb.sum() / n.sum() / m_pm,
            "delta_pts": 100 * (ea.sum() - eb.sum()) / n.sum() / m_pm,
            "ic95_pts": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))], "semanas": int(len(w))}


def pm_viento_report(t0):
    """POST HOC declarado el 2026-12-09 (peticion de Josep), antes de mirar ninguna metrica del 06; informativo, no
    cambia la regla. PM_VIENTO frente a HGB_S0 en TEST 2020-2025 (cohorte r = 0): RMSE diario con IC de bloques
    estacion-anio y jackknife por estacion (m08.jackknife), y MAE de la suma semanal en %."""
    pred, k = pm_viento_r0(t0)
    d = t0.assign(**{PM_VIENTO: pred})
    d = d[np.isfinite(d[PM_VIENTO])]
    ids = pd.factorize(d.station_code)[0]
    jd, jse, jlo, jhi, _ = m08.jackknife(d[PM_VIENTO].to_numpy(), d.HGB_S0.to_numpy(), d.pm.to_numpy(), ids)
    out = {"declaracion": "post hoc (2026-12-09), informativo, sin metricas vistas al declararlo; E4.7 del 08 sin "
                          "cambios con el cociente de las otras estaciones incluidas (LOSO)",
           "n": int(len(d)), "n_estaciones": int(d.station_code.nunique()),
           "metricas": {m: lc.metrics(d[m].to_numpy(), d.pm.to_numpy()) for m in (PM_VIENTO, "HGB_S0", "OM_crudo")},
           "rmse_HGB_S0_menos_PM_VIENTO_bloques": compare(d, "HGB_S0", PM_VIENTO, "2020-2025"),
           "rmse_HGB_S0_menos_PM_VIENTO_jackknife": {"delta": -jd, "ee": jse, "ic95": [-jhi, -jlo]},
           "semanal_HGB_S0_menos_PM_VIENTO": weekly_mae_delta_ci(d, "HGB_S0", PM_VIENTO),
           "cociente_viento_mensual_media_estaciones": k.groupby("month").k.mean().round(4).to_dict()}
    return out, d[["station_code", "date", PM_VIENTO]]


def hier_boot(d, a, b, seed=SEED_SENS, n_boot=N_BOOT_SENS):
    """Bootstrap jerarquico: estaciones con reemplazo y, dentro de cada una, anios con reemplazo. Delta de RMSE
    diario (a - b). Devuelve delta, IC95 e IC90."""
    se_a, se_b = (d[a] - d.pm) ** 2, (d[b] - d.pm) ** 2
    g = pd.DataFrame({"s": d.station_code.to_numpy(), "y": pd.to_datetime(d.date).dt.year.to_numpy(),
                      "a": se_a.to_numpy(), "b": se_b.to_numpy()}).groupby(["s", "y"]).agg(
        a=("a", "sum"), b=("b", "sum"), n=("a", "size")).reset_index()
    by_st = [grp[["a", "b", "n"]].to_numpy() for _, grp in g.groupby("s")]
    rng = np.random.default_rng(seed)
    deltas = np.empty(n_boot)
    for i in range(n_boot):
        tot = np.zeros(3)
        for j in rng.integers(0, len(by_st), size=len(by_st)):
            yy = by_st[j]
            tot += yy[rng.integers(0, len(yy), size=len(yy))].sum(0)
        deltas[i] = math.sqrt(tot[0] / tot[2]) - math.sqrt(tot[1] / tot[2])
    d0 = math.sqrt(g.a.sum() / g.n.sum()) - math.sqrt(g.b.sum() / g.n.sum())
    return {"delta": d0, "ic95": [float(np.percentile(deltas, 2.5)), float(np.percentile(deltas, 97.5))],
            "ic90": [float(np.percentile(deltas, 5)), float(np.percentile(deltas, 95))]}


def mixed_weekly(d, a, b):
    """Modelo lineal mixto (como la inferencia de sensibilidad del 07, thresholds_v7_2.json): error semanal absoluto
    por estacion-semana ~ metodo (efecto fijo) + intercepto aleatorio por estacion (statsmodels MixedLM, REML).
    Devuelve el efecto de a frente a b en mm/semana con IC95 e IC90."""
    try:
        import statsmodels.formula.api as smf
    except ImportError:
        return {"omitido": "statsmodels no instalado"}
    w = weekly_abs(d, [a, b])
    long = pd.concat([pd.DataFrame({"st": w.station_code, "ae": w[f"ae_{a}"], "a": 1.0}),
                      pd.DataFrame({"st": w.station_code, "ae": w[f"ae_{b}"], "a": 0.0})], ignore_index=True)
    fit = smf.mixedlm("ae ~ a", long, groups=long["st"]).fit(reml=True)
    c, se = float(fit.params["a"]), float(fit.bse["a"])
    return {"efecto_mm_semana": c, "ee": se, "ic95": [c - 1.959964 * se, c + 1.959964 * se],
            "ic90": [c - 1.644854 * se, c + 1.644854 * se], "p": float(fit.pvalues["a"]),
            "convergio": bool(fit.converged), "semanas_estacion": int(len(w))}


def sensitivity(r0, rad):
    """POST HOC declarado el 2026-12-09: sensibilidad de la inferencia de H6.1-H6.5 (bootstrap jerarquico y modelo
    mixto). La regla de interpretacion usa la inferencia principal (bloques estacion-anio); aqui solo se dice si el
    veredicto cambiaria."""
    T = "TEST"
    t0, trad = r0[r0.period == T], rad[rad.period == T]
    hi = t0[t0.altitude_m > HIGH_ALT]
    pairs = {"H6_1_media_vs_HGB_S0": (t0, "media", "HGB_S0", "mejor"),
             "H6_1_media_vs_IDW": (t0, "media", "IDW", "mejor"),
             **{f"H6_2_HGB_S0_vs_IDW_r{r}": (trad[trad.r == r], "HGB_S0", "IDW", "mejor") for r in (50, 75, 100)},
             **{f"H6_3_media_wd_vs_media_r{r}": (trad[trad.r == r], "media_wd", "media", "mejor") for r in (50, 75, 100)},
             "H6_4_TERRENO_vs_S0": (t0, "HGB_TERRENO", "HGB_S0", "mejor"),
             "H6_4_TERRENO_vs_S0_mas_400m": (hi, "HGB_TERRENO", "HGB_S0", "mejor"),
             "H6_5_S0_AG_vs_S0": (t0, "HGB_S0_AG", "HGB_S0", "tost")}
    out = {}
    for name, (d, a, b, kind) in pairs.items():
        if len(d) == 0 or a not in d or b not in d:
            out[name] = None
            continue
        main = compare(d, a, b, "2020-2025")
        hb = hier_boot(d, a, b)
        mm = mixed_weekly(d, a, b)
        if kind == "mejor":
            v_main, v_h = bool(main["mejor"]), hb["ic95"][1] < 0
            v_m = (mm["ic95"][1] < 0) if "ic95" in mm else None
        else:
            v_main = bool(main["tost_equivalente"] or main["mejor"])
            v_h = (-PRACT < hb["ic90"][0] and hb["ic90"][1] < PRACT) or hb["ic95"][1] < 0
            v_m = None  # el modelo mixto esta en mm/semana: no aplica el margen diario de +-0,05
        out[name] = {"principal_bloques": main, "jerarquico": hb, "mixto_semanal": mm,
                     "veredicto": {"principal": v_main, "jerarquico": v_h, "mixto": v_m,
                                   "cambia_con_jerarquico": v_h != v_main,
                                   "cambia_con_mixto": (v_m is not None and v_m != v_main)}}
    return {"declaracion": "post hoc (2026-12-09), sensibilidad; la regla usa la inferencia principal", **out}


DIAG_ST = ["AL12", "GR10", "J04", "J01"]


def diag_sin_j01(t0):
    """POST HOC, declarado el 2026-12-10 (revision del director), sin cambiar ninguna regla: HGB-S0 reentrenado en
    LOSO r = 0 sin J01 en el entrenamiento (mismos hiperparametros) frente a HGB-S0, con el bootstrap pareado de bloques:
    global, estaciones de mas de 400 m y AL12, GR10 y J04."""
    if "HGB_S0_SIN_J01" not in t0 or not np.isfinite(t0.HGB_S0_SIN_J01).any():
        return {"omitido": "sin predicciones de HGB_S0_SIN_J01"}
    d = t0[np.isfinite(t0.HGB_S0_SIN_J01)]
    T = "2020-2025"
    out = {"declaracion": "post hoc (2026-12-10, revision del director); no cambia ninguna regla",
           "global": compare(d, "HGB_S0_SIN_J01", "HGB_S0", T),
           "mas_400m": compare(d[d.altitude_m > HIGH_ALT], "HGB_S0_SIN_J01", "HGB_S0", T),
           "rmse": {}}
    for scope, g in [("global", d), ("mas_400m", d[d.altitude_m > HIGH_ALT])] + \
            [(s, d[d.station_code == s]) for s in DIAG_ST]:
        if len(g):
            out["rmse"][scope] = {m: lc.metrics(g[m].to_numpy(), g.pm.to_numpy()) for m in ("HGB_S0", "HGB_S0_SIN_J01")}
    for s in DIAG_ST[:3]:
        g = d[d.station_code == s]
        out[s] = compare(g, "HGB_S0_SIN_J01", "HGB_S0", T) if len(g) else None
    return out


def hashlib_sha256(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def weekly_error(t0, methods=None):
    """I4, como el 05.1: semanas lunes-domingo completas (7 dias en la cohorte) por estacion; RMSE de la suma de 7
    dias en mm y relativo a la ET0 semanal media de la PM (%). Ademas MAE de la suma semanal en % (MAE / media de la
    suma semanal de PM), la metrica de referencia del proyecto para comunicar errores."""
    rows = []
    d = t0.assign(semana=pd.to_datetime(t0.date).dt.to_period("W-SUN"))
    for m in methods or R0_METHODS:
        if m not in d or not np.isfinite(d[m]).any():
            continue
        x = d[np.isfinite(d[m])]
        g = x.groupby(["station_code", "semana"]).agg(n=("pm", "size"), pm=("pm", "sum"), p=(m, "sum"))
        g = g[g.n == 7]
        if len(g):
            rmse = float(np.sqrt(((g.p - g.pm) ** 2).mean()))
            mae = float((g.p - g.pm).abs().mean())
            rows.append({"method": m, "semanas_estacion": int(len(g)), "rmse_mm": rmse,
                         "rmse_rel_pct": 100 * rmse / float(g.pm.mean()), "sesgo_mm": float((g.p - g.pm).mean()),
                         # metrica de referencia del proyecto (Baleares, semana pasada con HGB-S0: 7,9 %)
                         "mae_mm": mae, "mae_rel_pct": 100 * mae / float(g.pm.mean())})
    return pd.DataFrame(rows)


def strata(t0):
    t0 = t0.assign(alt_clase=np.where(t0.altitude_m > HIGH_ALT, "mas_400m", "hasta_400m"),
                   costa=np.where(np.expm1(t0.log1p_costa_km) <= 20, "costa_20km", "interior"))
    rows = []
    for col in ("region", "alt_clase", "costa"):
        for v, g in t0.groupby(col):
            rows += metric_rows(g, R0_METHODS, f"{col}={v}")
    return rows


def cmd_report():
    folds = build_folds()
    preds = pd.concat([fold_predictions(f) for f in folds], ignore_index=True)
    r0, rad = cohorts(preds)
    t0 = r0[r0.period == "TEST"]
    trad = rad[rad.period == "TEST"]
    rows = metric_rows(t0, R0_METHODS, "r0_TEST") + metric_rows(r0[r0.period == "C26"], R0_METHODS, "r0_2026")
    for r in [0] + RADII:
        rows += metric_rows(trad[trad.r == r], RADIUS_METHODS, f"radio_r{r}_TEST")
    rows += strata(t0)
    # adenda 4: informativo con las metricas principales sin J01 (Huesa, 70 dias con EtPMon > 12; no se toca)
    rows += metric_rows(t0[t0.station_code != SIN], R0_METHODS, f"r0_TEST_sin_{SIN}")
    for r in [0] + RADII:
        rows += metric_rows(trad[(trad.r == r) & (trad.station_code != SIN)], RADIUS_METHODS,
                            f"radio_r{r}_TEST_sin_{SIN}")
    pd.DataFrame(rows).to_csv(RES / "metrics.csv", index=False, float_format="%.6f")
    by_st = []
    for s, g in t0.groupby("station_code"):
        by_st += [{"station_code": s, **r} for r in metric_rows(g, R0_METHODS, "r0_TEST")]
    pd.DataFrame(by_st).to_csv(RES / "metrics_by_station.csv", index=False, float_format="%.6f")
    weekly_error(t0).to_csv(RES / "error_semanal.csv", index=False, float_format="%.6f")
    weekly_error(t0[t0.station_code != SIN]).to_csv(RES / f"error_semanal_sin_{SIN}.csv", index=False,
                                                    float_format="%.6f")
    curve = pd.DataFrame([{"r_km": r, "method": m, **lc.metrics(g[m].to_numpy(), g.pm.to_numpy())}
                          for r, g in trad.groupby("r") for m in RADIUS_METHODS if np.isfinite(g[m]).all()])
    curve.to_csv(RES / "curva_radio.csv", index=False, float_format="%.6f")
    h = hypotheses(r0, rad)
    sin = r0.station_code != SIN
    t_sin = t0[t0.station_code != SIN]
    out = {"hipotesis": h, "decision_servicio": decision(h), "informativo": informative(r0, rad),
           f"informativo_sin_{SIN}": {"presente_en_cohorte": bool((~sin).any()),
                                      "media_vs_HGB_S0": compare(t_sin, "media", "HGB_S0", "2020-2025"),
                                      "media_vs_IDW": compare(t_sin, "media", "IDW", "2020-2025"),
                                      "HGB_TERRENO_vs_HGB_S0": compare(t_sin, "HGB_TERRENO", "HGB_S0", "2020-2025")
                                      if "HGB_TERRENO" in t_sin else None,
                                      "HGB_S0_AG_vs_HGB_S0": compare(t_sin, "HGB_S0_AG", "HGB_S0", "2020-2025")},
           "cohorte": {"r0_TEST": int(len(t0)), "r0_estaciones": int(t0.station_code.nunique()),
                       "r0_2026": int((r0.period == "C26").sum()), "radio_TEST_por_r": int(len(trad) // (len(RADII) + 1))
                       if len(trad) else 0, "radio_estaciones": int(trad.station_code.nunique())},
           "seleccion": {"hgb_params": selection()["hgb_params"], "media_wd": selection()["media_wd"]}}
    (RES / "interpretation.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=float) + "\n",
                                             encoding="utf-8")
    try:
        sb, sb_tab = servicio_baleares(t0)
    except Exception as e:  # noqa: BLE001  informativo: no puede romper el informe
        sb, sb_tab = {"omitido": f"{type(e).__name__}: {e}"}, None
    if sb_tab is not None:
        sb_tab.to_csv(RES / "post_hoc_servicio_baleares.csv", index=False, float_format="%.6f")
    out["post_hoc_servicio_baleares"] = sb
    out["post_hoc_HGB_S0_sin_altitud"] = sin_altitud(t0)
    try:
        pv, pv_rows = pm_viento_report(t0)
        pv_rows.to_csv(RES / "pm_viento_r0.csv.gz", index=False, float_format="%.5f")
    except Exception as e:  # noqa: BLE001
        pv = {"omitido": f"{type(e).__name__}: {e}"}
    out["post_hoc_PM_VIENTO"] = pv
    out["post_hoc_HGB_S0_sin_J01_entrenamiento"] = diag_sin_j01(t0)
    out["post_hoc_sensibilidad_H6"] = sensitivity(r0, rad)
    (RES / "interpretation.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=float) + "\n",
                                             encoding="utf-8")
    preds.to_csv(RES / "predictions.csv.gz", index=False, float_format="%.5f")
    print(json.dumps({k: v["cumple"] for k, v in h.items()}, indent=2))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("select")
    f = sub.add_parser("fit")
    f.add_argument("--folds", default="", help="prefijos R0,R25,R50,R75,R100 (vacio = todos)")
    f.add_argument("--models", default="")
    f.add_argument("--workers", type=int, default=1)
    f.add_argument("--max-hours", type=float)
    f.add_argument("--list", action="store_true")
    sub.add_parser("report")
    a = ap.parse_args(argv)
    if a.cmd == "select":
        cmd_select()
    elif a.cmd == "fit":
        sp = lambda v: [x for x in v.split(",") if x]  # noqa: E731
        cmd_fit(sp(a.folds), sp(a.models), a.workers, a.max_hours, a.list)
    else:
        cmd_report()


if __name__ == "__main__":
    main()
