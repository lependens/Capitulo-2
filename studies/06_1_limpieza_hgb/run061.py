"""Estudio 06.1, fase 2: seleccion de M* (DESARROLLO) y LOSO r = 0 / radio (TEST) con el pool limpio.

    E06_DATA=DIR python studies/06_1_limpieza_hgb/run061.py select     7 candidatos x 5 grupos, solo 2004-2019
    E06_DATA=DIR python studies/06_1_limpieza_hgb/run061.py fit [--folds R0,R50,R100] [--models B1] [--workers N]
                                                                [--max-hours H] [--list]
    E06_DATA=DIR python studies/06_1_limpieza_hgb/run061.py report     (informe.py)

Criterios: config/thresholds_estudio_06_1.json (fase_2_modelos). Codigo importado sin copiar: run.py del 06 (panel,
red, distancias, grupos KMeans, HGB con los hiperparametros fijos) y, a traves de el, loso_common/loso_models del 03.2.

Decisiones de implementacion (el JSON no las fija; fijadas antes de ajustar ningun modelo):
  W1 Ventana: media de D-2..D (m3) y D-6..D (m7) sobre el calendario completo de la serie de Open-Meteo de la estacion
     (incluido 2000-2003, solo dias <= D); si falta algun dia de la ventana, NaN. HGB trata los NaN de forma nativa:
     las filas con ventana incompleta NO se descartan (el resto de columnas si debe ser finito).
  W2 Cohorte de seleccion: filas de la estacion retenida en 2017-2019 con PM valida y S0 finito (las mismas para los
     7 candidatos). Error semanal: semanas lunes-domingo con los 7 dias en la cohorte (como weekly_error del 06).
  W3 Desempate: entre los candidatos a menos de 0,2 puntos del mejor gana el de menos columnas; a igualdad de
     columnas, el de menor puntuacion.
  W4 Pool limpio = incluidas del 06 menos data/excluidas.csv. Grupos: KMeans del 06 (spatial_groups) sobre el pool
     limpio. LOSO: se evaluan las 127 (J01 tambien, para el ambito secundario), siempre entrenando con el pool limpio
     sin la estacion evaluada; radio: ademas, sin las estaciones a menos de r km.
  W5 Predicciones negativas a 0 (lm.clip_negative), como el 06.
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

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent
THR = json.loads((ROOT / "config/thresholds_estudio_06_1.json").read_text(encoding="utf-8"))
RES = Path(os.environ.get("E061_RES", HERE / "results"))
CELLS = RES / "cells"


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


r06 = _load("estudio06_run", STUDIES / "06_andalucia_extremadura/run.py")
lim = _load("estudio06_1_limpieza", HERE / "limpieza.py")
lc, lm, r32 = r06.lc, r06.lm, r06.r32

PARAMS = {"learning_rate": 0.03, "max_leaf_nodes": 15}         # los del 06, fijos para todo
SEL_WINDOW = ("2017-01-01", "2019-12-31")
TIE_PTS = 0.2
WIN_VARS = ["et0_om_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms", "rh_mean_pct"]
WIN = [f"{v}_m{k}" for k in (3, 7) for v in WIN_VARS]
TERRAIN = list(r06.TERRAIN)                                    # sin altitude_m
S0 = list(r32.feature_names("S0"))
B1 = [c for c in S0 if c != "altitude_m"]
CANDIDATES = {"B0_S0_LIMPIO": S0, "B1_SIN_ALT": B1, "B2_TERRENO_REL": B1 + TERRAIN, "B3_VENTANA": B1 + WIN,
              "B4_TERRENO_VENTANA": B1 + TERRAIN + WIN, "B5_TV_2017": B1 + TERRAIN + WIN,
              "B6_SIN_ALT_2017": B1}
SELECTION = list(CANDIDATES)                                   # los 7 de la seleccion (fase 2a)
# Post hoc declarado el 2026-12-11 (peticion de Josep, tras el cierre; informativo, no cambia M* ni la regla):
# B1 + ventana entrenado con 2017-2019 (la combinacion que faltaba entre B3 y B6)
CANDIDATES["B8_VENTANA_2017"] = B1 + WIN
OPTIONAL = ["B3_VENTANA", "B4_TERRENO_VENTANA", "B5_TV_2017", "B8_VENTANA_2017"]
TRAIN_START = {"B5_TV_2017": "2017-01-01", "B6_SIN_ALT_2017": "2017-01-01", "B8_VENTANA_2017": "2017-01-01"}
RADII = [50, 100]


# ---------------------------------------------------------------- datos
def windows(om):
    """W1: medias de 3 y 7 dias (D-2..D y D-6..D) por estacion sobre el calendario completo; NaN si falta un dia."""
    out = []
    for s, g in om.groupby("station_code"):
        g = g.set_index(pd.to_datetime(g.date)).sort_index()
        g = g.reindex(pd.date_range(g.index.min(), g.index.max()))
        w = pd.DataFrame({"station_code": s, "date": g.index.strftime("%Y-%m-%d")})
        for k in (3, 7):
            for v in WIN_VARS:
                w[f"{v}_m{k}"] = g[v].rolling(k, min_periods=k).mean().to_numpy()
        out.append(w)
    return pd.concat(out, ignore_index=True)


@lru_cache(maxsize=1)
def panel():
    df = r06.panel()
    om = r06._read("openmeteo_archive.csv")
    return df.merge(windows(om), on=["station_code", "date"], how="left", validate="one_to_one")


@lru_cache(maxsize=1)
def clean_pool():
    exc = set(lim.excluded())
    return [s for s in r06.included() if s not in exc]


def features(model, d):
    cal = lc.calendar_inputs(d)
    cols = {"doy_sin": cal[:, 0], "doy_cos": cal[:, 1], "altitude_m": cal[:, 2]}
    return np.column_stack([cols[c] if c in cols else d[c].to_numpy(dtype=float)
                            for c in CANDIDATES[model]]).astype(float)


def finite_rows(model, X):
    """Todas las columnas finitas salvo las de ventana (W1)."""
    req = [i for i, c in enumerate(CANDIDATES[model]) if c not in WIN]
    return np.isfinite(X[:, req]).all(1)


def train_rows(model, train):
    df = panel()
    tr = df[(df.period == "DEV") & df.target_ok & df.station_code.isin(train)]
    if model in TRAIN_START:
        tr = tr[tr.date >= TRAIN_START[model]]
    X = features(model, tr)
    ok = finite_rows(model, X)
    return tr[ok], X[ok]


def fit_predict(X, y, Xp):
    pred = r06.fit_predict(PARAMS, X, y, Xp)
    return lm.clip_negative(pred)


# ---------------------------------------------------------------- seleccion (fase 2a, solo DESARROLLO)
def selection_cohort(df, stations_):
    """W2."""
    ev = df[(df.date >= SEL_WINDOW[0]) & (df.date <= SEL_WINDOW[1]) & df.target_ok & df.station_code.isin(stations_)]
    return ev[np.isfinite(features("B0_S0_LIMPIO", ev)).all(1)]


def weekly_mae_pct_by_station(d, col):
    """MAE de la suma semanal en % por estacion (semanas lunes-domingo con 7 dias)."""
    d = d.assign(semana=pd.to_datetime(d.date).dt.to_period("W-SUN"))
    w = d.groupby(["station_code", "semana"]).agg(n=("pm", "size"), pm=("pm", "sum"), p=(col, "sum")).reset_index()
    w = w[w.n == 7]
    g = w.assign(ae=(w.p - w.pm).abs()).groupby("station_code")
    return 100 * g.ae.mean() / g.pm.mean()


def choose(scores, ncols):
    """W3. scores, ncols: {candidato: valor}."""
    best = min(scores.values())
    near = [c for c in scores if scores[c] - best < TIE_PTS]
    return min(near, key=lambda c: (ncols[c], scores[c]))


def cmd_select():
    df = panel()
    if df.date.max() > "2019-12-31":
        raise SystemExit("la seleccion solo usa 2004-2019 y los datos llegan mas alla: se para.")
    pool = clean_pool()
    groups = r06.spatial_groups(pool)
    ev_all = selection_cohort(df, pool)
    preds = pd.DataFrame({"station_code": ev_all.station_code.to_numpy(), "date": ev_all.date.to_numpy(),
                          "pm": ev_all.ET0_PM_FAO56_V1.to_numpy(float)})
    g_ev = ev_all.station_code.map(groups).to_numpy()
    fits = []
    for m in SELECTION:
        preds[m] = np.nan
        Xe_all = features(m, ev_all)
        for k in range(r06.N_GROUPS):
            t0 = time.time()
            train = [s for s in pool if groups[s] != k]
            tr, X = train_rows(m, train)
            sel = g_ev == k
            p, nneg = fit_predict(X, tr.ET0_PM_FAO56_V1.to_numpy(), Xe_all[sel])
            preds.loc[sel, m] = p
            fits.append({"candidato": m, "grupo": k, "n_train": int(len(tr)), "estaciones_train": len(set(train)),
                         "n_eval": int(sel.sum()), "negativas": nneg, "segundos": round(time.time() - t0, 1)})
            print(m, k, fits[-1], flush=True)
    scores = {m: float(weekly_mae_pct_by_station(preds, m).mean()) for m in SELECTION}
    ncols = {m: len(CANDIDATES[m]) for m in SELECTION}
    star = choose(scores, ncols)
    by_st = pd.DataFrame({m: weekly_mae_pct_by_station(preds, m) for m in SELECTION})
    out = {"estudio": "06.1, fase 2a (seleccion)", "periodo_datos": [str(df.date.min()), str(df.date.max())],
           "ventana_prediccion": SEL_WINDOW, "pool_limpio": len(pool), "excluidas": lim.excluded(),
           "grupos": groups, "hiperparametros": PARAMS,
           "puntuacion_mae_semanal_pct": scores, "columnas": ncols,
           "rmse_diario": {m: lc.metrics(preds[m].to_numpy(), preds.pm.to_numpy())["rmse"] for m in SELECTION},
           "M_estrella": star, "M_estrella_columnas": CANDIDATES[star],
           "regla": "menor media por estacion del MAE de la suma semanal en %; a menos de 0,2 puntos gana el de menos "
                    "columnas (W3)", "filas_cohorte": int(len(preds)), "estaciones_cohorte": int(preds.station_code.nunique()),
           "ajustes": fits, "env": r32.env_info()}
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "seleccion_061.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    by_st.to_csv(RES / "seleccion_061_por_estacion.csv", float_format="%.4f")
    print(json.dumps({"puntuacion": scores, "M*": star}, indent=2))
    return out


@lru_cache(maxsize=1)
def selection():
    return json.loads((RES / "seleccion_061.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- LOSO (fase 2b)
def eval_models():
    star = selection()["M_estrella"]
    return list(dict.fromkeys([star, "B0_S0_LIMPIO", "B1_SIN_ALT", "B2_TERRENO_REL"]))


def build_folds(models=None):
    """R0: las 127 con eval_models() (o `models`, p. ej. los candidatos opcionales); R50 y R100: M* en las 40."""
    pool, d = clean_pool(), r06.dist()
    models = models or eval_models()
    star = selection()["M_estrella"]
    folds = [{"id": f"R0_{s}", "r": 0, "test": s, "train": [t for t in pool if t != s], "models": models}
             for s in r06.included()]
    for r in RADII:
        for s in r06.radius_subset():
            folds.append({"id": f"R{r}_{s}", "r": r, "test": s,
                          "train": [t for t in pool if t != s and d[(s, t)] >= r], "models": [star]})
    return folds


def cell_path(fold_id, model):
    return CELLS / f"{fold_id}__{model}.json.gz"


def fit_cell(fold, model, deadline=None):
    if deadline is not None and time.time() > deadline:
        return "OMITIDA (limite de horas)", 0.0
    t0 = time.time()
    tr, X = train_rows(model, fold["train"])
    df = panel()
    ev = df[df.period.isin(["TEST", "C26"]) & (df.station_code == fold["test"])]
    Xe = features(model, ev)
    ok = finite_rows(model, Xe)
    ev, Xe = ev[ok], Xe[ok]
    assert fold["test"] not in set(tr.station_code), "estacion evaluada en el entrenamiento"
    assert not set(tr.station_code) & set(lim.excluded()), "estacion excluida en el entrenamiento"
    if fold["r"] > 0:
        d = r06.dist()
        assert min(d[(fold["test"], s)] for s in set(tr.station_code)) >= fold["r"], "estacion dentro del radio"
    pred, nneg = fit_predict(X, tr.ET0_PM_FAO56_V1.to_numpy(), Xe)
    out = {"study": "06.1", "fold": fold["id"], "r": fold["r"], "test": fold["test"], "model": model,
           "features": CANDIDATES[model], "params": PARAMS, "n_train": int(len(tr)),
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
    for f in build_folds(models):
        if fold_prefixes and not any(f["id"].startswith(x + "_") for x in fold_prefixes):
            continue
        out += [(f, m) for m in f["models"] if not models or m in models]
    return out


def _worker(args):
    return fit_cell(*args)


def cmd_fit(folds, models, workers, max_hours, list_only):
    cells = all_cells(folds, models)
    todo = [(f, m) for f, m in cells if not cell_path(f["id"], m).exists()]
    print(f"celdas: {len(cells)}, hechas: {len(cells) - len(todo)}, pendientes: {len(todo)}", flush=True)
    if list_only or not todo:
        return
    deadline = time.time() + max_hours * 3600 if max_hours else None
    panel()                                     # una vez, antes de los procesos (se comparte al bifurcar)
    if workers <= 1:
        for f, m in todo:
            print(f["id"], m, *fit_cell(f, m, deadline), flush=True)
        return
    with ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(_worker, (f, m, deadline)): (f["id"], m) for f, m in todo}
        for fu in as_completed(futs):
            print(*futs[fu], *fu.result(), flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("select")
    f = sub.add_parser("fit")
    f.add_argument("--folds", default="")
    f.add_argument("--models", default="")
    f.add_argument("--workers", type=int, default=1)
    f.add_argument("--max-hours", type=float)
    f.add_argument("--list", action="store_true")
    sub.add_parser("report")
    a = ap.parse_args(argv)
    sp = lambda v: [x for x in v.split(",") if x]  # noqa: E731
    if a.cmd == "select":
        cmd_select()
    elif a.cmd == "fit":
        cmd_fit(sp(a.folds), sp(a.models) or None, a.workers, a.max_hours, a.list)
    else:
        _load("estudio06_1_informe", HERE / "informe.py").main()


if __name__ == "__main__":
    main()
