"""Estudio 04, fase A (EXPLORATORIA, sin veredicto): previsión de ET0 a D+1..D+7 en estaciones no vistas.

Uso (desde la raíz del repo):
    python studies/04_prevision_et0/run.py [--product previous_runs] [--workers 2]

Datos: previsiones de Open-Meteo por horizonte (Previous Runs API, tabla data/processed/openmeteo_<product>.csv),
objetivo PM_FAO56_V1 de SIAR del día D+L. Periodo: fechas objetivo 2024-01-01..2025-12-31 (nunca >= 2026-12-01, ni
capturas propias). Particiones: LOSO (9) como en el 03.2.

Métodos por horizonte L = 1..7 (fecha de emisión D = fecha objetivo - L):
- PERS_D:    PM IDW de la red (estaciones de entrenamiento) del día D (definición de thresholds_v4).
- PERS_Dm1:  PM IDW de la red del día D-1 (lo que de verdad se conoce al emitir por la mañana del día D).
- CLIMA:     media de PM de las estaciones de entrenamiento en DESARROLLO (2004-2019), día del año +-15.
- RAW:       ET0 prevista de Open-Meteo.
- RAW_AHC:   RAW x coeficiente mensual AHC transferido del 03.2 (ajustado con el reanálisis en DESARROLLO).
- HGB_S0_32: HGB-S0 del 03.2 (reanálisis, DESARROLLO, hiperparámetros elegidos por el 03.2) aplicado a la previsión.
- HGB_L:     HGB entrenado con previsiones tal como se emitieron, un modelo con L como input (LOSO).
- HGB_PL:    ídem, un modelo por horizonte (mismos hiperparámetros que HGB_L).
- HGB_L_ERR: HGB_L + error reciente de la red: IDW de (PM - previsión L=0) en D-1.

Salvedad principal: HGB_L/PL se entrenan y evalúan en el mismo periodo (separación solo espacial). La fase B añade
la separación temporal.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
S032 = ROOT / "studies/03_2_loso_openmeteo_ml"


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

PERIOD = ("2024-01-01", "2025-12-31")
PHASE_B_START = "2026-12-01"
LEADS = list(range(1, 8))
RES = HERE / "results"
FC_COLS = r32.OM_COLS  # et0, tmax, tmin, radiación, viento medio y máx., HR media/máx/mín
METHODS = ["PERS_D", "PERS_Dm1", "CLIMA", "RAW", "RAW_AHC", "HGB_S0_32", "HGB_L", "HGB_PL", "HGB_L_ERR"]


# ---------------------------------------------------------------- datos
def load_forecast(product):
    fc = pd.read_csv(ROOT / f"data/processed/openmeteo_{product}.csv")
    fc = fc[(fc.date >= PERIOD[0]) & (fc.date <= PERIOD[1]) & fc.lead_days.between(0, 7)]
    assert fc.date.max() < PHASE_B_START
    return fc.drop(columns=["product", "fetched_at_utc", "api_elevation_m", "n_hours"], errors="ignore")


def load_pm():
    ref = pd.concat([pd.read_csv(ROOT / f"data/reference/reference_{p}.csv") for p in ("2004_2019", "2020_2025")])
    ref = ref[ref.station_code.isin(lc.STATIONS)]
    pm = ref["ET0_PM_FAO56_V1"]
    ref = ref[pm.notna() & np.isfinite(pm) & (pm >= 0)]
    return ref.pivot(index="date", columns="station_code", values="ET0_PM_FAO56_V1").sort_index()


def build_panel(fc, pmw):
    st = lc.load_stations()
    d = fc[fc.lead_days >= 1].copy()
    d["issue_date"] = (pd.to_datetime(d.date) - pd.to_timedelta(d.lead_days, "D")).dt.strftime("%Y-%m-%d")
    d["pm"] = [pmw.at[t, s] if t in pmw.index and s in pmw.columns else np.nan for s, t in zip(d.station_code, d.date)]
    d["lat"] = d.station_code.map(st.latitude_deg)
    d["altitude_m"] = d.station_code.map(st.altitude_m).astype(float)
    dt = pd.to_datetime(d.date)
    d["doy"], d["month"] = dt.dt.dayofyear, dt.dt.month
    d["Ra"] = lc.ra_fao56(d.lat.to_numpy(), d.doy.to_numpy())
    # error reciente de la red: PM - previsión L=0 del día D-1, por estación (se hace IDW por partición)
    f0 = fc[fc.lead_days == 0].set_index(["station_code", "date"]).et0_om_mm
    d["dm1"] = (pd.to_datetime(d.issue_date) - pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d")
    return d[d.pm.notna()].reset_index(drop=True), f0


# ---------------------------------------------------------------- piezas por partición
def idw_value(pmw, day, target, train, dist, power=2.0):
    if day not in pmw.index:
        return np.nan
    row = pmw.loc[day, [s for s in train if s in pmw.columns]].dropna()
    if row.empty:
        return np.nan
    w = np.array([1 / dist[(target, s)] ** power for s in row.index])
    return float(np.sum(w * row.to_numpy()) / w.sum())


def climatology(pmw, train, window=15):
    """{doy: media de PM de train en DESARROLLO con |doy - d| <= window (circular)}."""
    dev = pmw.loc[(pmw.index >= lc.DEV[0]) & (pmw.index <= lc.DEV[1]), [s for s in train if s in pmw.columns]]
    doy = pd.to_datetime(dev.index).dayofyear.to_numpy()
    vals = dev.to_numpy()
    out = {}
    for k in range(1, 367):
        dd = np.abs(doy - k)
        m = np.minimum(dd, 366 - dd) <= window
        out[k] = float(np.nanmean(vals[m]))
    return out


def features(d, with_lead=True, with_err=False):
    cols = [d[c].to_numpy(float) for c in FC_COLS]
    ang = 2 * np.pi * d["doy"].to_numpy() / 365.25
    cols += [np.sin(ang), np.cos(ang), d["Ra"].to_numpy(), d["altitude_m"].to_numpy()]
    if with_lead:
        cols.append(d["lead_days"].to_numpy(float))
    if with_err:
        cols.append(d["err_net"].to_numpy(float))
    return np.column_stack(cols)


def hgb(params, X, y, Xp):
    from sklearn.ensemble import HistGradientBoostingRegressor
    m = HistGradientBoostingRegressor(max_iter=500, early_stopping=False, random_state=0, **params)
    return m.fit(X, y).predict(Xp)


def select_params(X, y, groups):
    """Rejilla HGB del 03.2 con LOSO interno; media simple del RMSE por estación retenida."""
    best = None
    cv = []
    for p in lm.GRIDS["HGB"]:
        r = []
        for s in np.unique(groups):
            tr, va = groups != s, groups == s
            r.append(float(np.sqrt(np.mean((hgb(p, X[tr], y[tr], X[va]) - y[va]) ** 2))))
        cv.append({"params": p, "mean_rmse": float(np.mean(r))})
        if best is None or np.mean(r) < best[1] - lm.TIE:
            best = (p, float(np.mean(r)))
    return best[0], cv


def s032_params(fold_id):
    import gzip
    f = S032 / f"results/cells/{fold_id}__S0__HGB.json.gz"
    return json.load(gzip.open(f))["params"]


def run_fold(fold, panel, pmw, f0, arch, dist):
    test_st = fold["test"][0]
    train = fold["train"]
    tr = panel[panel.station_code.isin(train)].copy()
    te = panel[panel.station_code == test_st].copy()
    # comparadores
    te["PERS_D"] = [idw_value(pmw, d, test_st, train, dist) for d in te.issue_date]
    te["PERS_Dm1"] = [idw_value(pmw, d, test_st, train, dist) for d in te.dm1]
    clim = climatology(pmw, train)
    te["CLIMA"] = te.doy.map(clim)
    te["RAW"] = te.et0_om_mm
    dev = arch[(arch.period == "DEV") & arch.target_ok & arch.station_code.isin(train)]
    ok = np.isfinite(r32.features("S0", dev)).all(1)
    dev = dev[ok]
    coefs = lc.mean_coefs(lc.ahc_by_station(dev, "et0_om_mm", "monthly"), train)
    te["RAW_AHC"] = lc.apply_ahc(te, "et0_om_mm", coefs, "monthly")
    te["HGB_S0_32"] = hgb(s032_params(fold["id"]), r32.features("S0", dev), dev.ET0_PM_FAO56_V1.to_numpy(),
                          features(te, with_lead=False))
    # error reciente de la red (IDW de PM - previsión L=0 en D-1, solo estaciones de entrenamiento)
    err = {}
    for day in sorted(set(panel.dm1)):
        vals = {s: pmw.at[day, s] - f0.get((s, day), np.nan) for s in train if day in pmw.index and s in pmw.columns}
        err[day] = vals
    for df in (tr, te):
        out = []
        for st_code, day in zip(df.station_code, df.dm1):
            v = {s: x for s, x in err.get(day, {}).items() if s != st_code and np.isfinite(x)}
            if not v:
                out.append(np.nan)
                continue
            w = np.array([1 / dist[(st_code, s)] ** 2 for s in v])
            out.append(float(np.sum(w * np.array(list(v.values()))) / w.sum()))
        df["err_net"] = out
    # HGB con previsiones tal como se emitieron
    X, y, g = features(tr), tr.pm.to_numpy(), tr.station_code.to_numpy()
    okx = np.isfinite(X).all(1)
    params, cv = select_params(X[okx], y[okx], g[okx])
    Xt = features(te)
    te["HGB_L"] = hgb(params, X[okx], y[okx], Xt)
    te["HGB_PL"] = np.nan
    for L in LEADS:
        m, mt = (tr.lead_days == L).to_numpy() & okx, (te.lead_days == L).to_numpy()
        te.loc[mt, "HGB_PL"] = hgb(params, X[m], y[m], Xt[mt])
    Xe, Xet = features(tr, with_err=True), features(te, with_err=True)
    oke = np.isfinite(Xe).all(1)
    te["HGB_L_ERR"] = np.where(np.isfinite(Xet).all(1),
                               hgb(params, Xe[oke], y[oke], np.nan_to_num(Xet)), np.nan)
    for c in ("HGB_S0_32", "HGB_L", "HGB_PL", "HGB_L_ERR"):
        te[c] = np.maximum(te[c], 0)
    return te, {"fold": fold["id"], "params": params, "cv": cv, "n_train": int(okx.sum())}


# ---------------------------------------------------------------- métricas
def lead_metrics(res):
    rows = []
    for L, g in res.groupby("lead_days"):
        for m in METHODS:
            met = lc.metrics(g[m], g.pm)
            rows.append({"lead": L, "method": m, **met, "rel_mae_pct": 100 * met["mae"] / g.pm.mean()})
    out = pd.DataFrame(rows)
    pers = out[out.method == "PERS_Dm1"].set_index("lead").rmse
    out["skill_vs_PERS_Dm1"] = 1 - out.rmse / out.lead.map(pers)
    return out


def weekly(res):
    """Suma D+1..D+7 por (estación, emisión) con los 7 horizontes presentes."""
    g = res.groupby(["station_code", "issue_date"])
    full = g.lead_days.transform("count") == 7
    w = res[full].groupby(["station_code", "issue_date"])[["pm"] + METHODS].sum().reset_index()
    rows = []
    for m in METHODS:
        e = w[m] - w.pm
        rows.append({"method": m, "n": len(w), "mae_mm": float(e.abs().mean()), "rmse_mm": float(np.sqrt((e ** 2).mean())),
                     "bias_mm": float(e.mean()), "rel_mae_pct": float(100 * e.abs().mean() / w.pm.mean()),
                     "rel_mae_JJA_pct": float(100 * e[w.issue_date.str[5:7].isin(["06", "07", "08"])].abs().mean()
                                              / w.pm[w.issue_date.str[5:7].isin(["06", "07", "08"])].mean())})
    return pd.DataFrame(rows), w


def bootstrap_blocks(res, a, b, scheme, reps=lc.BOOT_REPS):
    """RMSE(a) - RMSE(b) con IC95 por bloques: station_month, station_week, station_year, month (red)."""
    d = pd.to_datetime(res.date)
    key = {"station_month": res.station_code + "|" + res.date.str[:7],
           "station_week": res.station_code + "|" + d.dt.strftime("%G-%V"),
           "station_year": res.station_code + "|" + res.date.str[:4],
           "month": res.date.str[:7]}[scheme]
    blocks, uniq = pd.factorize(key)
    draws = lc.boot_draws(len(uniq), reps)
    d0, lo, hi = lc.paired_delta_ci(res[a].to_numpy(), res[b].to_numpy(), res.pm.to_numpy(), blocks, draws)
    return {"a": a, "b": b, "scheme": scheme, "n_blocks": len(uniq), "delta": d0, "lo": lo, "hi": hi}


def error_autocorr(res, m, lags=(1, 2, 3, 7, 14, 30)):
    out = {}
    for L, g in res.groupby("lead_days"):
        e = g.assign(e=g[m] - g.pm).pivot(index="date", columns="station_code", values="e").sort_index()
        e.index = pd.to_datetime(e.index)
        e = e.asfreq("D")
        out[int(L)] = {k: float(np.nanmean([e[c].autocorr(k) for c in e.columns])) for k in lags}
    return out


def main(product, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    fc = load_forecast(product)
    pmw = load_pm()
    panel, f0 = build_panel(fc, pmw)
    arch = lc.load_panel()
    dist = lc.distances()
    folds = [f for f in lc.build_folds() if f["scheme"] == "F1_loso"]
    parts, info = [], []
    for f in folds:
        te, inf = run_fold(f, panel, pmw, f0, arch, dist)
        parts.append(te)
        info.append(inf)
        print(f["id"], inf["params"], len(te), flush=True)
    res = pd.concat(parts, ignore_index=True)
    allm = res[METHODS].notna().all(axis=1)
    print("filas sin algún método (fuera de la cohorte común):", int((~allm).sum()))
    res = res[allm].reset_index(drop=True)
    assert res.date.max() < PHASE_B_START
    res[["station_code", "issue_date", "date", "lead_days", "pm"] + METHODS].to_csv(out_dir / "predictions.csv.gz",
                                                                                   index=False, float_format="%.4f")
    lead_metrics(res).to_csv(out_dir / "metrics_by_lead.csv", index=False, float_format="%.4f")
    wk, _ = weekly(res)
    wk.to_csv(out_dir / "metrics_weekly.csv", index=False, float_format="%.4f")
    st = []
    for (s, L), g in res.groupby(["station_code", "lead_days"]):
        for m in ("PERS_Dm1", "RAW", "RAW_AHC", "HGB_L"):
            st.append({"station": s, "lead": L, "method": m, **lc.metrics(g[m], g.pm)})
    pd.DataFrame(st).to_csv(out_dir / "metrics_by_station_lead.csv", index=False, float_format="%.4f")
    boots = []
    for L in LEADS:
        g = res[res.lead_days == L]
        for b in ("PERS_Dm1", "PERS_D", "RAW", "RAW_AHC", "HGB_S0_32"):
            for sch in ("station_month", "station_week", "station_year", "month"):
                boots.append({"lead": L, **bootstrap_blocks(g, "HGB_L", b, sch)})
    pd.DataFrame(boots).to_csv(out_dir / "bootstrap_blocks.csv", index=False, float_format="%.4f")
    meta = {"study": "04", "phase": "A (exploratoria, sin veredicto)", "product": product, "period": PERIOD,
            "n_rows": int(len(res)), "folds": info, "autocorr_err_HGB_L": error_autocorr(res, "HGB_L"),
            "autocorr_err_PERS_Dm1": error_autocorr(res, "PERS_Dm1"), "env": r32.env_info()}
    (out_dir / "run_info.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
    print(lead_metrics(res).pivot(index="lead", columns="method", values="rmse").round(3).to_string())
    print(wk.round(3).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--product", default="previous_runs")
    a = ap.parse_args()
    main(a.product, RES / a.product)
