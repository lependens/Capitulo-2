"""Estudio 07, fase 3: calculo (thresholds_v7.json y adendas 7.1, 7.2 y 7.3). Sin ANN.

    python studies/07_validacion_externa/run.py preparar --pm07 DIR --pm06 DIR --work W
    python studies/07_validacion_externa/run.py fit --work W [--workers N]
    python studies/07_validacion_externa/run.py report --work W

Todo se importa del run.py del 06 (panel, red IDW/vecina, AHC, HGB con los hiperparametros de su seleccion.json,
PM_VIENTO del E4.7 del 08, IC pareado de bloques, bootstrap jerarquico, modelo mixto, error semanal). Este fichero
solo define que se entrena con que estaciones y como se resume por region.

preparar: junta en W/data (FUERA del repo) la PM del 06 (assets de datos-06, SHA256 de su lista.manifest.json) y la
del 07 (referencia.py calcular), Open-Meteo, ERA5 y terreno de los dos estudios, y la union de las dos listas.

Decisiones de implementacion (fijadas antes de ver ningun resultado):
  E1 cohorte por region (JSON 'cohort'): TEST 2020-2025, PM valida (PASS/WARN y >= 0), entradas S0 finitas, pool de
     red no vacio y todos los metodos PRINCIPALES presentes (OM_crudo, HGB_S0_T, HGB_S0_L, IDW, media_T, PM_VIENTO_T).
     Los informativos se comparan en esas mismas filas cuando existen (si les falta alguna fila se dice).
  E2 pool de la IDW y de la vecina: incluidas del 06 y del 07 salvo la evaluada (JSON 'methods.IDW').
  E3 error semanal: semanas lunes-domingo con los 7 dias en la cohorte. IC pareado: rp34.paired_ci del 06 aplicado
     a las sumas semanales con bloques estacion-anio (anio del lunes), 2.000 replicas, semilla 20261126. Delta en
     mm/semana; el margen (5 % de la ET0 semanal media de la cohorte de la region) queda fijo.
  E4 H7.4 (adenda 7.2): se cumple si delta(HGB_S0_T - PM_VIENTO_T) <= -margen y el IC95 < 0; equivalentes si el IC90
     cae dentro de +-margen; 'peor por encima del margen' si delta >= +margen y el IC95 > 0.
  E5 H7.1 repetida con HGB_TERRENO_T (el 06 adopto el terreno, regla 4) como informativo.
  E6 AHC vecina: coeficientes mensuales de la estacion mas cercana del pool con coeficientes en 2004-2019.
  E7 control de dominio: una fila esta fuera si alguna entrada S0 de Open-Meteo cae fuera del p1-p99 del
     entrenamiento de HGB_S0_T.
  E8 M* del 06.1 (modelo/m_estrella.joblib, SHA256 de su ficha) y su media, sin reentrenar (adenda 7.3). El 06.3 no
     existe (en reserva): no entra.
  E9 Murcia por red: codigo de 3 cifras (MU1xx) = red regional; de 2 cifras = Ministerio.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util
import json
import math
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent
S06 = STUDIES / "06_andalucia_extremadura"
S061 = STUDIES / "06_1_limpieza_hgb"
RES = HERE / "results"
THR = json.loads((ROOT / "config/thresholds_v7.json").read_text(encoding="utf-8"))
REGIONS = ("CLM", "MU", "GAL")
CONFIRM = ("CLM", "MU")
MARGIN = 0.05
SIN = "J01"
ALT_BANDS = [0, 400, 800, float("inf")]
ALT_LABELS = ["< 400 m", "400-800 m", "> 800 m"]
PRINCIPAL = ["OM_crudo", "HGB_S0_T", "HGB_S0_L", "IDW", "media_T", "PM_VIENTO_T"]
T_MODELS = {  # nombre en el 07 -> (modelo del 06 para features/filas, sin J01 en el entrenamiento)
    "HGB_S0_T": ("HGB_S0", False),
    "HGB_S0_T_sin_altitud": ("HGB_S0_SIN_ALT", False),               # adenda 7.1
    "HGB_S0_E5_T": ("HGB_S0_E5", False),
    "HGB_TERRENO_T": ("HGB_TERRENO", False),                         # condicional adoptado por el 06
    "HGB_S0_T_sin_J01": ("HGB_S0", True),                            # adenda 7.3
    "HGB_S0_T_sin_altitud_sin_J01": ("HGB_S0_SIN_ALT", True),        # adenda 7.3
}
# 06 (thresholds_v7.json: el del I4 del 06, r = 0, sin ajustar)
E06_RMSE_SEM_REL = 15.203469
E06_PCT_SESGO = 55.905512


def r06(work=None):
    """run.py del 06 con E06_DATA/E06_RES apuntando a W (se carga una vez por proceso)."""
    if "e07_r06" in sys.modules:
        return sys.modules["e07_r06"]
    if work is not None:
        os.environ["E06_DATA"] = str(Path(work) / "data")
        os.environ["E06_RES"] = str(Path(work) / "res06")
    spec = importlib.util.spec_from_file_location("e07_r06", S06 / "run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["e07_r06"] = mod
    spec.loader.exec_module(mod)
    mod.core_models = lambda df=None: ["HGB_S0"]   # E1: la cohorte del 07 no exige AgERA5 ni terreno
    return mod


def lists(work):
    d = Path(work) / "data"
    inc06 = sorted(pd.read_csv(d / "incluidas_06.csv").station_code)
    inc07 = pd.read_csv(d / "incluidas_07.csv")
    return inc06, {reg: sorted(inc07[inc07.region == reg].station_code) for reg in REGIONS}


# ------------------------------------------------------------------------------------------------ preparar
def _sha_gz(p):
    op = gzip.open if str(p).endswith(".gz") else open
    h = hashlib.sha256()
    with op(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cmd_preparar(pm07, pm06, work):
    work = Path(work).resolve()
    if work == ROOT or ROOT in work.parents:
        raise SystemExit("--work debe estar fuera del repo")
    d = work / "data"
    d.mkdir(parents=True, exist_ok=True)
    man06 = json.loads((S06 / "data/lista.manifest.json").read_text(encoding="utf-8"))["pm_fuera_del_repo"]
    for n in ("reference_ae.csv", "siar_inputs_ae.csv"):
        got = _sha_gz(Path(pm06) / (n + ".gz"))
        if got != man06[n]:
            raise SystemExit(f"{n}: SHA256 distinto del de la lista del 06")
    read = lambda p: pd.read_csv(p)  # noqa: E731
    for kind in ("reference", "siar_inputs"):
        pd.concat([read(Path(pm06) / f"{kind}_ae.csv.gz"), read(Path(pm07) / f"{kind}_07.csv")],
                  ignore_index=True).to_csv(d / f"{kind}_ae.csv.gz", index=False)
    for name in ("openmeteo_archive.csv.gz", "era5_h_d.csv.gz"):
        pd.concat([read(S06 / "data" / name), read(HERE / "data" / name)], ignore_index=True) \
            .to_csv(d / name, index=False)
    shutil.copyfile(S06 / "data/agera5.csv.gz", d / "agera5.csv.gz")
    shutil.copyfile(S06 / "data/riego.csv", d / "riego.csv")
    cols = ["station_code", "latitude_deg", "longitude_deg_derived", "altitude_m", "region"]
    pd.concat([read(S06 / "data/catalogo_descarga.csv")[cols], read(HERE / "data/catalogo_descarga.csv")[cols]],
              ignore_index=True).to_csv(d / "estaciones.csv", index=False)
    pd.concat([read(S06 / "data/terreno.csv"), read(HERE / "data/terreno.csv")], ignore_index=True) \
        .to_csv(d / "terreno.csv", index=False)
    i06 = read(S06 / "data/estaciones_incluidas.csv")[["station_code", "region"]]
    i07 = read(HERE / "data/estaciones_incluidas.csv")[["station_code", "region"]]
    i06.to_csv(d / "incluidas_06.csv", index=False)
    i07.to_csv(d / "incluidas_07.csv", index=False)
    pd.concat([i06, i07]).to_csv(d / "estaciones_incluidas.csv", index=False)
    i06.head(0).to_csv(d / "subconjunto_radio.csv", index=False)
    (work / "res06").mkdir(exist_ok=True)
    shutil.copyfile(S06 / "results/seleccion.json", work / "res06/seleccion.json")
    print(f"datos en {d}: 06 {len(i06)} incluidas, 07 {len(i07)}")


# ------------------------------------------------------------------------------------------------ ajuste
def jobs(work):
    inc06, inc07 = lists(work)
    out = [("T", m, None) for m in T_MODELS]
    for reg, sts in inc07.items():
        for s in sts:
            out += [("L", reg, s), ("TL", reg, s)]
    return out


def job_path(work, kind, a, s):
    return Path(work) / "cells" / f"{kind}__{a}__{s or 'all'}.csv.gz"


def eval_frame(r, codes):
    df = r.panel()
    return df[df.period.isin(["TEST", "C26"]) & df.station_code.isin(codes)]


def fit_job(work, kind, a, s):
    r = r06(work)
    p = job_path(work, kind, a, s)
    if p.exists():
        return p.name
    inc06, inc07 = lists(work)
    params = r.selection()["hgb_params"]
    if kind == "T":
        model, sin_j01 = T_MODELS[a]
        train = [x for x in inc06 if not (sin_j01 and x == SIN)]
        ev_codes = sorted(sum(inc07.values(), []))
    else:
        model = "HGB_S0"
        train = [x for x in inc07[a] if x != s] + (inc06 if kind == "TL" else [])
        ev_codes = [s]
    tr, X = r.train_rows(model, train)
    assert not set(ev_codes) & set(tr.station_code), "estacion evaluada en el entrenamiento"
    ev = eval_frame(r, ev_codes)
    Xe = r.features(model, ev)
    ok = np.isfinite(Xe).all(1)
    pred = np.full(len(ev), np.nan)
    pred[ok], nneg = r.lm.clip_negative(r.fit_predict(params, X, tr["ET0_PM_FAO56_V1"].to_numpy(), Xe[ok]))
    out = pd.DataFrame({"station_code": ev.station_code.to_numpy(), "date": ev.date.to_numpy(), "pred": pred})
    p.parent.mkdir(parents=True, exist_ok=True)
    if kind == "T" and a == "HGB_S0_T":  # E7: rango p1-p99 de las entradas S0 de Open-Meteo del entrenamiento
        cols = [c for c in r.feature_names("HGB_S0") if c in r.r32.OM_COLS]
        q = tr[cols].quantile([0.01, 0.99])
        q.to_csv(Path(work) / "cells/dominio_p1_p99.csv")
    p.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(p, index=False, float_format="%.6f")
    meta = {"kind": kind, "arm": a, "station": s, "model06": model, "n_train": int(len(tr)),
            "n_train_stations": int(tr.station_code.nunique()), "negatives_clipped": int(nneg), "params": params}
    p.with_suffix("").with_suffix(".json").write_text(json.dumps(meta), encoding="utf-8")
    return p.name


def _worker(args):
    return fit_job(*args)


def cmd_fit(work, workers):
    todo = [(work, *j) for j in jobs(work) if not job_path(work, *j).exists()]
    print(f"trabajos: {len(jobs(work))}, pendientes: {len(todo)}", flush=True)
    if workers <= 1:
        for t in todo:
            print(fit_job(*t), flush=True)
        return
    r06(work).panel()
    with ProcessPoolExecutor(workers) as ex:
        for name in ex.map(_worker, todo):
            print(name, flush=True)


# ------------------------------------------------------------------------------------------------ predicciones
def m_star(r, ev):
    """E8: M* del 06.1 sin reentrenar (entradas de su ficha, recorte a >= 0)."""
    import joblib
    ficha = json.loads((S061 / "modelo/ficha.json").read_text(encoding="utf-8"))
    path = S061 / "modelo/m_estrella.joblib"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == ficha["sha256"], "M*: SHA256 distinto de la ficha"
    model = joblib.load(path)
    ang = 2 * np.pi * ev.doy.to_numpy() / 365.25
    cols = {"doy_sin": np.sin(ang), "doy_cos": np.cos(ang)}
    X = np.column_stack([cols[c] if c in cols else ev[c].to_numpy(float) for c in ficha["entradas"]])
    ok = np.isfinite(X).all(1)
    out = np.full(len(ev), np.nan)
    out[ok] = np.clip(model.predict(X[ok]), 0, None)
    return out


def ahc_nearest(r, ev, pool, coefs_by_station):
    """E6: AHC mensual de la estacion mas cercana del pool con coeficientes."""
    dist = r.dist()
    out = np.full(len(ev), np.nan)
    have = set(coefs_by_station)
    for s, g in ev.groupby("station_code"):
        cand = sorted((t for t in pool if t != s and t in have), key=lambda t: (dist[(s, t)], t))
        if not cand:
            continue
        c = r.lc.mean_coefs(coefs_by_station, [cand[0]])
        out[ev.index.get_indexer(g.index)] = r.lc.apply_ahc(g, "et0_om_mm", c, "monthly")
    return out


def pm_viento(r, ev, stations_k):
    """PM_VIENTO (E4.7 del 08 sin cambios): cociente mensual SIAR/Open-Meteo medio de stations_k (2004-2019)."""
    import types
    pan = r.panel()
    r.m08.wind_ratios.cache_clear()
    with r.m08.patched(r.m08, r35=types.SimpleNamespace(panel=lambda: pan)):
        k = r.m08.wind_ratios()
    r.m08.wind_ratios.cache_clear()
    return k


def predictions(work):
    r = r06(work)
    inc06, inc07 = lists(work)
    allinc = inc06 + sum(inc07.values(), [])
    df = r.panel()
    ev = eval_frame(r, sum(inc07.values(), [])).reset_index(drop=True)
    nt = r.net(ev, allinc)                                   # E2: la funcion de red excluye la propia estacion
    st = r.stations()
    p = pd.DataFrame({"station_code": ev.station_code, "date": ev.date, "period": ev.period,
                      "region": ev.region, "pm": ev.ET0_PM_FAO56_V1, "target_ok": ev.target_ok,
                      "altitude_m": ev.altitude_m, "n_pool": nt.n_pool.to_numpy(), "d1_km": nt.d1_km.to_numpy(),
                      "IDW": nt.IDW_PM.to_numpy(), "PM_vecina": nt.PM_1.to_numpy(), "OM_crudo": ev.et0_om_mm,
                      "E5_crudo": ev.e5_et0_mm if "e5_et0_mm" in ev else np.nan})
    s0 = r.features("HGB_S0", ev)
    p["s0_ok"] = np.isfinite(s0).all(1)
    key = p.station_code + "|" + p.date
    for m in T_MODELS:
        c = pd.read_csv(job_path(work, "T", m, None))
        p[m] = key.map(pd.Series(c.pred.to_numpy(), index=c.station_code + "|" + c.date))
    for kind, col in (("L", "HGB_S0_L"), ("TL", "HGB_S0_TL")):
        parts = [pd.read_csv(job_path(work, kind, reg, s)) for reg, sts in inc07.items() for s in sts]
        c = pd.concat(parts, ignore_index=True)
        p[col] = key.map(pd.Series(c.pred.to_numpy(), index=c.station_code + "|" + c.date))
    p["M_estrella"] = m_star(r, ev)
    # AHC: coeficientes mensuales por estacion en 2004-2019 (PM valida y Open-Meteo finito)
    dev = df[(df.period == "DEV") & df.target_ok & np.isfinite(df.et0_om_mm) & df.station_code.isin(allinc)]
    cbs = r.lc.ahc_by_station(dev, "et0_om_mm", "monthly")
    p["OM_AHC_T"] = r.lc.apply_ahc(ev, "et0_om_mm", r.lc.mean_coefs(cbs, inc06), "monthly")
    p["OM_AHC_vecina"] = ahc_nearest(r, ev, allinc, cbs)
    # PM_VIENTO_T (cociente de las del 06) y PM_VIENTO_L (de las otras de la region, LOSO)
    k = pm_viento(r, ev, None)
    kT = k[k.station_code.isin(inc06)].groupby("month").k.mean()
    p["PM_VIENTO_T"] = np.nan
    p["PM_VIENTO_L"] = np.nan
    for (s, reg), g in ev.groupby(["station_code", "region"]):
        idx = ev.index.get_indexer(g.index)
        p.loc[idx, "PM_VIENTO_T"] = np.clip(r.m08.pm_viento(g, kT)[0], 0, None)
        kL = k[k.station_code.isin(set(inc07[reg]) - {s})].groupby("month").k.mean()
        if len(kL):
            p.loc[idx, "PM_VIENTO_L"] = np.clip(r.m08.pm_viento(g, kL)[0], 0, None)
    cut = r.selection()["media_wd"]
    p["media_T"] = 0.5 * p.HGB_S0_T + 0.5 * p.IDW
    p["media_wd_T"] = r.media_wd(p.HGB_S0_T, p.IDW, p.d1_km, cut["d0_km"], cut["dmax_km"])
    p["media_E5_T"] = 0.5 * p.HGB_S0_E5_T + 0.5 * p.IDW
    p["media_T_sin_J01"] = 0.5 * p.HGB_S0_T_sin_J01 + 0.5 * p.IDW
    p["media_M_estrella"] = 0.5 * p.M_estrella + 0.5 * p.IDW
    p["red_MU"] = np.where(p.region != "MU", "", np.where(p.station_code.str.len() == 5, "regional", "ministerio"))
    dom = pd.read_csv(Path(work) / "cells/dominio_p1_p99.csv", index_col=0)
    X = ev[list(dom.columns)].to_numpy(float)
    p["fuera_dominio"] = ((X < dom.iloc[0].to_numpy()) | (X > dom.iloc[1].to_numpy())).any(1)
    return p


INFO = ["HGB_S0_TL", "PM_vecina", "OM_AHC_T", "OM_AHC_vecina", "E5_crudo", "HGB_S0_E5_T", "media_E5_T",
        "media_wd_T", "HGB_TERRENO_T", "HGB_S0_T_sin_altitud", "HGB_S0_T_sin_J01", "HGB_S0_T_sin_altitud_sin_J01",
        "media_T_sin_J01", "M_estrella", "media_M_estrella", "PM_VIENTO_L"]
ALL_METHODS = PRINCIPAL + INFO


MIXTO_METHODS = ["HGB_S0_T", "HGB_S0_L", "IDW", "media_T", "PM_VIENTO_T"]
MIXTO_PAIRS = {"H7_1": ("HGB_S0_T", "HGB_S0_L"), "H7_2_IDW": ("media_T", "IDW"), "H7_2_T": ("media_T", "HGB_S0_T"),
               "H7_4": ("HGB_S0_T", "PM_VIENTO_T")}


def cohort(p, period="TEST"):
    """E1."""
    m = (p.period == period) & p.target_ok & p.s0_ok & (p.n_pool > 0)
    m &= np.isfinite(p[PRINCIPAL].to_numpy(dtype=float)).all(1)
    return p[m]


# ------------------------------------------------------------------------------------------------ informe
def weekly(d, methods):
    """Sumas semanales (lunes-domingo, 7 dias) por estacion-semana."""
    d = d.assign(semana=pd.to_datetime(d.date).dt.to_period("W-SUN"))
    w = d.groupby(["station_code", "semana"]).agg(n=("pm", "size"), pm=("pm", "sum"),
                                                   **{m: (m, "sum") for m in methods}).reset_index()
    w = w[w.n == 7].copy()
    w["date"] = w.semana.dt.start_time.dt.strftime("%Y-%m-%d")    # anio del lunes para los bloques
    return w


def weekly_ci(r, w, a, b, margin_mm):
    """E3: RMSE semanal (a - b) en mm/semana con IC95/IC90 de bloques estacion-anio (paired_ci del 03.4)."""
    if not (np.isfinite(w[a]).all() and np.isfinite(w[b]).all()):
        return None
    bi = r.rp34.blocks(w, "2020-2025")
    draws = r.lc.boot_draws(bi.max() + 1)
    d0, lo, hi, lo9, hi9 = r.rp34.paired_ci(w[a].to_numpy(), w[b].to_numpy(), w.pm.to_numpy(), bi, draws)
    mpm = float(w.pm.mean())
    return {"a": a, "b": b, "semanas": int(len(w)), "delta_mm_sem": d0, "ic95": [lo, hi], "ic90": [lo9, hi9],
            "delta_pct": 100 * d0 / mpm, "margen_mm_sem": margin_mm, "mejor": hi < 0, "peor": lo > 0,
            "tost_equivalente": bool(lo9 > -margin_mm and hi9 < margin_mm)}


def daily_ci(r, d, a, b):
    if not (np.isfinite(d[a]).all() and np.isfinite(d[b]).all()):
        return None
    bi = r.rp34.blocks(d, "2020-2025")
    draws = r.lc.boot_draws(bi.max() + 1)
    d0, lo, hi, lo9, hi9 = r.rp34.paired_ci(d[a].to_numpy(), d[b].to_numpy(), d.pm.to_numpy(), bi, draws)
    return {"a": a, "b": b, "n": int(len(d)), "delta_mm_dia": d0, "ic95": [lo, hi], "ic90": [lo9, hi9]}


def sens(r, d, w, a, b):
    """Adenda 7.2: bootstrap jerarquico sobre el RMSE semanal (hier_boot del 06 sobre las sumas) y modelo mixto."""
    return {"jerarquico_rmse_semanal": r.hier_boot(w, a, b),
            "mixto": "results/sensibilidad_mixto.json (mixto.py en Actions: aqui no hay statsmodels)"}


def summary(d, w, methods):
    rows = []
    mpm = float(w.pm.mean())
    for m in methods:
        if m not in d:
            continue
        x = d[np.isfinite(d[m])]
        wx = w[np.isfinite(w[m])]
        if not len(x):
            continue
        bias = x.assign(e=x[m] - x.pm).groupby("station_code").e.mean()
        rows.append({"method": m, "n_dias": int(len(x)), "completo": bool(len(x) == len(d)),
                     "rmse_dia": float(np.sqrt(((x[m] - x.pm) ** 2).mean())), "sesgo_dia": float((x[m] - x.pm).mean()),
                     "rmse_sem_mm": float(np.sqrt(((wx[m] - wx.pm) ** 2).mean())),
                     "rmse_sem_pct": 100 * float(np.sqrt(((wx[m] - wx.pm) ** 2).mean())) / mpm,
                     "mae_sem_pct": 100 * float((wx[m] - wx.pm).abs().mean()) / mpm,
                     "sesgo_mediana_abs": float(bias.abs().median()), "sesgo_p10": float(bias.quantile(0.1)),
                     "sesgo_p90": float(bias.quantile(0.9)), "pct_est_sesgo_gt_0_2": 100 * float((bias.abs() > 0.2).mean()),
                     "n_estaciones": int(bias.size)})
    return rows


def region_report(r, d):
    meths = [m for m in ALL_METHODS if m in d]
    w = weekly(d, meths)
    mpm = float(w.pm.mean())
    mg = MARGIN * mpm
    sm = {x["method"]: x for x in summary(d, w, meths)}
    full = lambda m: m in w and np.isfinite(w[m]).all()  # noqa: E731
    h = {"n_dias": int(len(d)), "n_estaciones": int(d.station_code.nunique()), "semanas": int(len(w)),
         "et0_semanal_media_mm": mpm, "margen_mm_sem": mg}
    h["H7_0"] = weekly_ci(r, w, "HGB_S0_T", "OM_crudo", mg)
    h["H7_0"]["cumple"] = h["H7_0"]["mejor"]
    c = weekly_ci(r, w, "HGB_S0_T", "HGB_S0_L", mg)
    c["cumple"] = bool(c["tost_equivalente"] or c["mejor"])
    h["H7_1"] = c
    a, b = weekly_ci(r, w, "media_T", "IDW", mg), weekly_ci(r, w, "media_T", "HGB_S0_T", mg)
    h["H7_2"] = {"media_T_vs_IDW": a, "media_T_vs_HGB_S0_T": b, "cumple": bool(a["mejor"] and b["mejor"])}
    rel, pct = sm["HGB_S0_T"]["rmse_sem_pct"], sm["HGB_S0_T"]["pct_est_sesgo_gt_0_2"]
    h["H7_3"] = {"rmse_sem_pct": rel, "umbral_a": 1.25 * E06_RMSE_SEM_REL, "a": rel <= 1.25 * E06_RMSE_SEM_REL,
                 "pct_sesgo": pct, "umbral_b": E06_PCT_SESGO + 15, "b": pct <= E06_PCT_SESGO + 15,
                 "prediccion_registrada_rmse_sem_pct": E06_RMSE_SEM_REL}
    h["H7_3"]["cumple"] = bool(h["H7_3"]["a"] and h["H7_3"]["b"])
    c = weekly_ci(r, w, "HGB_S0_T", "PM_VIENTO_T", mg)
    c["cumple"] = bool(c["delta_mm_sem"] <= -mg and c["ic95"][1] < 0)
    c["veredicto"] = ("modelo aporta" if c["cumple"] else "equivalentes" if c["tost_equivalente"]
                      else "PM_VIENTO mejor por encima del margen" if (c["delta_mm_sem"] >= mg and c["ic95"][0] > 0)
                      else "PM_VIENTO mejor (IC95 > 0), por debajo del margen y sin equivalencia" if c["ic95"][0] > 0
                      else "modelo mejor (IC95 < 0), por debajo del margen" if c["ic95"][1] < 0
                      else "no concluyente")
    h["H7_4"] = c
    h["sensibilidad"] = {k: sens(r, d, w, a_, b_) for k, (a_, b_) in {
        "H7_1": ("HGB_S0_T", "HGB_S0_L"), "H7_2_IDW": ("media_T", "IDW"), "H7_2_T": ("media_T", "HGB_S0_T"),
        "H7_4": ("HGB_S0_T", "PM_VIENTO_T")}.items()}
    info = {}
    if full("HGB_TERRENO_T"):
        c = weekly_ci(r, w, "HGB_TERRENO_T", "HGB_S0_L", mg)
        c["cumple"] = bool(c["tost_equivalente"] or c["mejor"])
        info["H7_1_con_HGB_TERRENO_T"] = c
    for m in ("HGB_S0_TL", "OM_AHC_T", "OM_AHC_vecina", "E5_crudo", "HGB_S0_E5_T", "media_E5_T", "media_wd_T",
              "PM_vecina", "PM_VIENTO_L"):
        if full(m):
            info[f"{m}_vs_HGB_S0_T"] = weekly_ci(r, w, m, "HGB_S0_T", mg)
    for m in ("HGB_S0_T_sin_altitud", "HGB_S0_T_sin_J01", "HGB_S0_T_sin_altitud_sin_J01", "media_T_sin_J01",
              "M_estrella", "media_M_estrella"):
        if full(m):
            info[m] = {"vs_HGB_S0_T_semanal": weekly_ci(r, w, m, "HGB_S0_T", mg),
                       "vs_IDW_semanal": weekly_ci(r, w, m, "IDW", mg),
                       "vs_PM_vecina_semanal": weekly_ci(r, w, m, "PM_vecina", mg),
                       "vs_HGB_S0_T_diario": daily_ci(r, d, m, "HGB_S0_T"),
                       "vs_IDW_diario": daily_ci(r, d, m, "IDW"),
                       "mae_semanal_pts_vs_HGB_S0_T": r.weekly_mae_delta_ci(d, m, "HGB_S0_T"),
                       "mae_semanal_pts_vs_IDW": r.weekly_mae_delta_ci(d, m, "IDW")}
    h["informativo"] = info
    # 7.3: estaciones donde HGB_S0_T (y sin J01) es peor que OM crudo (RMSE diario por estacion)
    rm = lambda m: d.assign(e=(d[m] - d.pm) ** 2).groupby("station_code").e.mean() ** 0.5  # noqa: E731
    h["estaciones_peor_que_OM"] = {m: int((rm(m) > rm("OM_crudo")).sum())
                                  for m in ("HGB_S0_T", "HGB_S0_T_sin_J01") if full(m)}
    return h, list(sm.values())


def by_strata(d, col):
    rows = []
    for v, g in d.groupby(col):
        if v == "" or len(g) == 0:
            continue
        w = weekly(g, [m for m in ALL_METHODS if m in g])
        if len(w):
            for x in summary(g, w, [m for m in ALL_METHODS if m in g]):
                rows.append({col: v, **x})
    return rows


def baleares_transfer(r, work):
    """L24: HGB_S0_T aplicado a las 9 de Baleares frente al HGB-S0 LOSO del 03.2 en la cohorte de 19.251 filas.
    Se reentrena exactamente igual que HGB_S0_T (mismas filas, mismos hiperparametros, random_state 0)."""
    inc06, _ = lists(work)
    tr, X = r.train_rows("HGB_S0", inc06)
    bal = r.lc.test_cohort(r.lc.load_panel())
    pred = np.clip(r.fit_predict(r.selection()["hgb_params"], X, tr["ET0_PM_FAO56_V1"].to_numpy(),
                                 r.features("HGB_S0", bal)), 0, None)
    p32 = pd.read_csv(STUDIES / "03_2_loso_openmeteo_ml/results/predictions_test.csv.gz",
                      usecols=["scheme", "station_code", "date", "pm", "S0|HGB", "OM_crudo"])
    p32 = p32[p32.scheme == "F1_loso"]
    d = bal[["station_code", "date"]].assign(HGB_S0_T=pred).merge(p32, on=["station_code", "date"])
    d = d.rename(columns={"S0|HGB": "HGB_S0_03_2"})
    w = weekly(d, ["HGB_S0_T", "HGB_S0_03_2", "OM_crudo"])
    mg = MARGIN * float(w.pm.mean())
    return {"declaracion": "la PM de Baleares ya es conocida (informativo, L24)", "n": int(len(d)),
            "metricas": {m: r.lc.metrics(d[m].to_numpy(), d.pm.to_numpy()) for m in ("HGB_S0_T", "HGB_S0_03_2", "OM_crudo")},
            "resumen": summary(d, w, ["HGB_S0_T", "HGB_S0_03_2", "OM_crudo"]),
            "rmse_diario_T_menos_03_2": daily_ci(r, d, "HGB_S0_T", "HGB_S0_03_2"),
            "rmse_semanal_T_menos_03_2": weekly_ci(r, w, "HGB_S0_T", "HGB_S0_03_2", mg)}


def jdump(o, p):
    def conv(x):
        if isinstance(x, (np.bool_,)):
            return bool(x)
        if isinstance(x, (np.integer,)):
            return int(x)
        if isinstance(x, (np.floating,)):
            return None if not math.isfinite(x) else float(x)
        raise TypeError(type(x))
    p.write_text(json.dumps(o, indent=2, ensure_ascii=False, default=conv) + "\n", encoding="utf-8")


def cmd_report(work):
    r = r06(work)
    RES.mkdir(exist_ok=True)
    p = predictions(work)
    t = cohort(p)
    out = {"cohorte": {reg: {"dias": int((t.region == reg).sum()), "estaciones": int(t[t.region == reg].station_code.nunique())}
                       for reg in REGIONS},
           "filas_fuera_de_cohorte_por_motivo": {
               "sin_pm_valida": int(((p.period == "TEST") & ~p.target_ok).sum()),
               "sin_S0": int(((p.period == "TEST") & p.target_ok & ~p.s0_ok).sum()),
               "sin_metodo_principal": int(((p.period == "TEST") & p.target_ok & p.s0_ok &
                                            ~np.isfinite(p[PRINCIPAL].to_numpy(float)).all(1)).sum())},
           "regiones": {}, "papel": {"CLM": "confirmatoria", "MU": "confirmatoria", "GAL": "descriptiva"}}
    metrics, strata_rows = [], []
    for reg in REGIONS:
        d = t[t.region == reg].reset_index(drop=True)
        h, sm = region_report(r, d)
        out["regiones"][reg] = h
        metrics += [{"region": reg, "periodo": "TEST", **x} for x in sm]
        d = d.assign(banda_altitud=pd.cut(d.altitude_m, ALT_BANDS, labels=ALT_LABELS, right=False).astype(str))
        strata_rows += [{"region": reg, **x} for x in by_strata(d, "banda_altitud")]
        if reg == "MU":
            strata_rows += [{"region": reg, **x} for x in by_strata(d, "red_MU")]
        dd = d.assign(dominio=np.where(d.fuera_dominio, "fuera", "dentro"))
        strata_rows += [{"region": reg, **x} for x in by_strata(dd, "dominio")]
        out["regiones"][reg]["pct_filas_fuera_de_dominio"] = 100 * float(d.fuera_dominio.mean())
        # 2026: modelos de 2004-2019 sin reentrenar
        c26 = cohort(p, "C26")
        c26 = c26[c26.region == reg]
        if len(c26):
            w = weekly(c26, [m for m in ALL_METHODS if m in c26])
            metrics += [{"region": reg, "periodo": "2026", **x} for x in summary(c26, w, [m for m in ALL_METHODS if m in c26])]
    # Galicia por estacion (descriptiva, sin IC)
    g = t[t.region == "GAL"]
    gal = []
    for s, x in g.groupby("station_code"):
        w = weekly(x, [m for m in ALL_METHODS if m in x])
        gal += [{"station_code": s, **y} for y in summary(x, w, [m for m in ALL_METHODS if m in x])]
    out["galicia_regla_5"] = {"rmse_sem_pct_HGB_S0_T": out["regiones"]["GAL"]["H7_3"]["rmse_sem_pct"],
                              "doble_del_06": 2 * E06_RMSE_SEM_REL,
                              "supera_el_doble": out["regiones"]["GAL"]["H7_3"]["rmse_sem_pct"] > 2 * E06_RMSE_SEM_REL}
    out["baleares_L24"] = baleares_transfer(r, work)
    # por estacion (metricas, sin PM)
    st_rows = []
    for (reg, s), x in t.groupby(["region", "station_code"]):
        for m in ALL_METHODS:
            if m in x and np.isfinite(x[m]).all():
                e = x[m] - x.pm
                st_rows.append({"region": reg, "station_code": s, "method": m, "n": int(len(x)),
                                "rmse": float(np.sqrt((e ** 2).mean())), "sesgo": float(e.mean())})
    # Adenda 7.2: errores absolutos semanales por estacion-semana (sin la PM) para el modelo mixto (mixto.py, Actions)
    ae = []
    for reg in REGIONS:
        d = t[t.region == reg]
        w = weekly(d, MIXTO_METHODS)
        ae.append(pd.DataFrame({"region": reg, "station_code": w.station_code, "semana": w.date,
                                **{m: (w[m] - w.pm).abs() for m in MIXTO_METHODS}}))
    pd.concat(ae).to_csv(RES / "errores_semanales_abs.csv.gz", index=False, float_format="%.5f")
    pd.DataFrame(metrics).to_csv(RES / "metrics.csv", index=False, float_format="%.6f")
    pd.DataFrame(strata_rows).to_csv(RES / "metrics_strata.csv", index=False, float_format="%.6f")
    pd.DataFrame(st_rows).to_csv(RES / "metrics_by_station.csv", index=False, float_format="%.6f")
    pd.DataFrame(gal).to_csv(RES / "galicia_por_estacion.csv", index=False, float_format="%.6f")
    jdump(out, RES / "interpretation.json")
    print(json.dumps({reg: {k: out["regiones"][reg][k].get("cumple") for k in ("H7_0", "H7_1", "H7_2", "H7_3", "H7_4")}
                      for reg in REGIONS}, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("preparar")
    s.add_argument("--pm07", required=True, type=Path)
    s.add_argument("--pm06", required=True, type=Path)
    s.add_argument("--work", required=True, type=Path)
    for n in ("fit", "report"):
        s = sub.add_parser(n)
        s.add_argument("--work", required=True, type=Path)
        if n == "fit":
            s.add_argument("--workers", type=int, default=1)
    a = ap.parse_args(argv)
    if a.cmd == "preparar":
        cmd_preparar(a.pm07, a.pm06, a.work)
    elif a.cmd == "fit":
        r06(a.work)
        cmd_fit(a.work, a.workers)
    else:
        r06(a.work)
        cmd_report(a.work)


if __name__ == "__main__":
    main()
