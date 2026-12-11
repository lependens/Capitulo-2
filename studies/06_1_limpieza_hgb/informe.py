"""Estudio 06.1, informe: H61.1-H61.3, regla literal, informativos y M* guardado (modelo, columnas, SHA256).

    E06_DATA=DIR python studies/06_1_limpieza_hgb/run061.py report

DIR: datos completos del 06 (con TEST y 2026) y predictions_06.csv.gz (asset predictions.csv.gz de la release
datos-06). Decisiones E1-E5 en el README (fijadas con M*, antes de mirar 2020 en adelante). Importa sin copiar run.py
del 06 (red, cohortes, weekly_abs, compare, hier_boot, pm_viento_r0), run061.py y limpieza.py.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


R = _load("estudio06_1_run", HERE / "run061.py")
r06, lc, lim = R.r06, R.lc, R.lim
THR = R.THR
SEED, NB = 20261126, 2000
MARGIN_PTS = 5.0
SIN = "J01"
DIAG = ["AL12", "GR10", "J04", "J01"]
ALT_BINS, ALT_LABELS = [0, 200, 400, 800, float("inf")], ["0-200 m", "200-400 m", "400-800 m", "mas de 800 m"]
MODEL_DIR = HERE / "modelo"


# ---------------------------------------------------------------- estadistica
def weekly_ci(d, a, b, seed=SEED):
    """weekly_mae_delta_ci del 06 (mismos remuestreos de bloques estacion-anio) con el IC90 ademas del IC95."""
    w = r06.weekly_abs(d, [a, b])
    blk = w.station_code + "_" + w.year.astype(str)
    codes, inv = np.unique(blk, return_inverse=True)
    ea, eb, pm = (np.bincount(inv, w[c].to_numpy()) for c in (f"ae_{a}", f"ae_{b}", "pm"))
    n = np.bincount(inv)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(codes), size=(r06.N_BOOT_SENS, len(codes)))
    mean_pm = pm[idx].sum(1) / n[idx].sum(1)
    dd = 100 * (ea[idx].sum(1) - eb[idx].sum(1)) / n[idx].sum(1) / mean_pm
    m_pm = pm.sum() / n.sum()
    return {"a": a, "b": b, "mae_sem_pct_a": 100 * ea.sum() / n.sum() / m_pm,
            "mae_sem_pct_b": 100 * eb.sum() / n.sum() / m_pm,
            "mae_sem_mm_a": ea.sum() / n.sum(), "mae_sem_mm_b": eb.sum() / n.sum(),
            "et0_semanal_media_mm": m_pm, "delta_pts": 100 * (ea.sum() - eb.sum()) / n.sum() / m_pm,
            "ic95_pts": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))],
            "ic90_pts": [float(np.percentile(dd, 5)), float(np.percentile(dd, 95))], "semanas": int(len(w)),
            "estaciones": int(w.station_code.nunique())}


def hier_weekly(d, a, b, seed=SEED, n_boot=NB):
    """E3: esquema de hier_boot del 06 (estaciones con reemplazo y, dentro, anios) sobre el MAE semanal en %."""
    w = r06.weekly_abs(d, [a, b])
    g = w.groupby(["station_code", "year"]).agg(ea=(f"ae_{a}", "sum"), eb=(f"ae_{b}", "sum"),
                                                 pm=("pm", "sum")).reset_index()
    by_st = [x[["ea", "eb", "pm"]].to_numpy() for _, x in g.groupby("station_code")]
    rng = np.random.default_rng(seed)
    dd = np.empty(n_boot)
    for i in range(n_boot):
        tot = np.zeros(3)
        for j in rng.integers(0, len(by_st), size=len(by_st)):
            yy = by_st[j]
            tot += yy[rng.integers(0, len(yy), size=len(yy))].sum(0)
        dd[i] = 100 * (tot[0] - tot[1]) / tot[2]
    d0 = 100 * (g.ea.sum() - g.eb.sum()) / g.pm.sum()
    return {"delta_pts": float(d0), "ic95_pts": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))],
            "ic90_pts": [float(np.percentile(dd, 5)), float(np.percentile(dd, 95))]}


def full_compare(d, a, b):
    """Principal semanal, jerarquico semanal, RMSE diario (compare del 06) y hier_boot del 06 tal cual."""
    return {"semanal": weekly_ci(d, a, b), "jerarquico_semanal": hier_weekly(d, a, b),
            "rmse_diario": r06.compare(d, a, b, "2020-2025"), "hier_boot_rmse_06": r06.hier_boot(d, a, b)}


def verdict_better(c):
    main = c["semanal"]["ic95_pts"][1] < 0
    hier = c["jerarquico_semanal"]["ic95_pts"][1] < 0
    return {"cumple": main, "jerarquico": hier, "solido": main and hier}


def verdict_equiv(c):
    def ok(x):
        return (-MARGIN_PTS < x["ic90_pts"][0] and x["ic90_pts"][1] < MARGIN_PTS) or x["ic95_pts"][1] < 0
    main, hier = ok(c["semanal"]), ok(c["jerarquico_semanal"])
    return {"cumple": main, "jerarquico": hier, "solido": main and hier,
            "equivalente_tost": -MARGIN_PTS < c["semanal"]["ic90_pts"][0] and c["semanal"]["ic90_pts"][1] < MARGIN_PTS,
            "mejor": c["semanal"]["ic95_pts"][1] < 0}


# ---------------------------------------------------------------- predicciones
def fold_predictions(fold, star):
    df = R.panel()
    ev = df[df.period.isin(["TEST", "C26"]) & (df.station_code == fold["test"])].reset_index(drop=True)
    nt = r06.net(ev, fold["train"])
    out = pd.DataFrame({"station_code": ev.station_code, "date": ev.date, "period": ev.period, "r": fold["r"],
                        "pm": ev.ET0_PM_FAO56_V1, "n_pool": nt.n_pool, "d1_km": nt.d1_km, "IDW": nt.IDW_PM,
                        "PM_vecina": nt.PM_1, "OM_crudo": ev.et0_om_mm, "region": ev.region,
                        "altitude_m": ev.altitude_m})
    dev = df[(df.period == "DEV") & df.target_ok & df.station_code.isin(fold["train"]) & np.isfinite(df.et0_om_mm)]
    coefs = lc.mean_coefs(lc.ahc_by_station(dev, "et0_om_mm", "monthly"), sorted(set(dev.station_code)))
    out["OM_AHC"] = lc.apply_ahc(ev, "et0_om_mm", coefs, "monthly")
    for m in fold["models"]:
        p = R.cell_path(fold["id"], m)
        if p.exists():
            import gzip
            with gzip.open(p, "rt", encoding="utf-8") as f:
                c = json.load(f)
            out[m] = out.date.map(pd.Series(c["pred"], index=c["date"], dtype=float))
        else:
            out[m] = np.nan
    out["M_estrella"] = out[star]
    out["media_estrella"] = 0.5 * out.M_estrella + 0.5 * out.IDW
    return out


def pm_viento_clean(t0):
    """PM_VIENTO del 06 (pm_viento_r0) con el pool limpio: se sustituye included() del 06 solo durante la llamada."""
    r06.panel()
    pool = R.clean_pool()
    with r06.m08.patched(r06, included=lambda: pool):
        pred, _ = r06.pm_viento_r0(t0)
    return pred


def cohort06(preds06):
    r0, rad = r06.cohorts(preds06)
    return r0, rad


# ---------------------------------------------------------------- informativos
def wk_pct(g, m):
    w = r06.weekly_error(g, [m])
    return float(w.mae_rel_pct.iloc[0]) if len(w) else float("nan")


def table(d, methods, scope):
    rows = []
    for m in methods:
        x = d[np.isfinite(d[m])]
        if len(x):
            rows.append({"scope": scope, "method": m, "n": int(len(x)), "estaciones": int(x.station_code.nunique()),
                         **lc.metrics(x[m].to_numpy(), x.pm.to_numpy()), "mae_semanal_pct": wk_pct(x, m)})
    return rows


def worse_than_raw(d, methods):
    out = {}
    groups = [x for _, x in d.groupby("station_code")]
    raw = np.array([wk_pct(x, "OM_crudo") for x in groups])
    for m in methods:
        v = np.array([wk_pct(x, m) for x in groups])
        out[m] = {"peor_que_OM_crudo_semanal": int((v > raw).sum()), "de": len(groups)}
    return out


def bias_by_station(d, methods):
    out = {}
    for m in methods:
        b = (d[m] - d.pm).groupby(d.station_code).mean()
        out[m] = {"sesgo_global": float((d[m] - d.pm).mean()), "mediana_estaciones": float(b.median()),
                  "p10": float(b.quantile(.1)), "p90": float(b.quantile(.9)), "n_mas_0_2": int((b.abs() > .2).sum())}
    return out


# ---------------------------------------------------------------- M* guardado
def save_model(star):
    import joblib
    import sklearn
    from sklearn.ensemble import HistGradientBoostingRegressor
    pool = R.clean_pool()
    tr, X = R.train_rows(star, pool)
    model = HistGradientBoostingRegressor(max_iter=500, early_stopping=False, random_state=0, **R.PARAMS)
    model.fit(X, tr.ET0_PM_FAO56_V1.to_numpy())
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    p = MODEL_DIR / "m_estrella.joblib"
    joblib.dump(model, p)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    ficha = {"modelo": star, "estudio": "06.1", "entradas": R.CANDIDATES[star],
             "entradas_calculo": "doy_sin, doy_cos = sin/cos(2 pi doy / 365,25); Ra FAO-56 (loso_common.ra_fao56) con la "
                                 "latitud de la estacion; el resto, columnas diarias de Open-Meteo (archive) como en el 03.2",
             "hiperparametros": {"max_iter": 500, "early_stopping": False, "random_state": 0, **R.PARAMS},
             "entrenamiento": {"periodo": [str(tr.date.min()), str(tr.date.max())], "filas": int(len(tr)),
                               "estaciones": sorted(set(tr.station_code)), "excluidas": lim.excluded(),
                               "pm": "PM_FAO56_V1 del 06 (release datos-06; SHA256 en lista.manifest.json)"},
             "salida": "ET0 mm/dia; recortar a >= 0", "sha256": sha,
             "entorno": {"scikit-learn": sklearn.__version__, "numpy": np.__version__, "pandas": pd.__version__},
             "uso": "07 (adenda 7.3, brazo informativo) y Baleares (sin reentrenar, informativo)",
             "fuentes": "SiAR (MAPA) para la PM de referencia; Open-Meteo para las entradas"}
    (MODEL_DIR / "ficha.json").write_text(json.dumps(ficha, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return ficha


# ---------------------------------------------------------------- informe
def rule(h):
    out = []
    h1 = h["H61_1"]["veredicto"]
    if h1["solido"]:
        out.append("(1) H61_1 solida: M* es el metodo sin red candidato del servicio peninsular, pendiente del 07")
    elif h1["cumple"]:
        out.append("(1) H61_1 solo con el IC principal: indicio, decide el 07")
    else:
        out.append("(1) H61_1 no: el metodo sin red sigue siendo OM x AHC (o el mapa del 06.2)")
    out.append("(2) H61_2 se cumple: M* sirve como alternativa a la red donde no hay estacion"
               if h["H61_2"]["veredicto"]["cumple"] else "(2) H61_2 no: cerca de la red mandan la IDW o la media")
    out.append("(3) H61_3 solida: la media del servicio pasa a usar M*" if h["H61_3"]["veredicto"]["solido"]
               else "(3) H61_3 no solida: se mantiene la media del 06")
    out.append("(4) En todo caso, M* y media* entran en el 07 como brazos informativos (adenda 7.3) y se aplican sin "
               "reentrenar a las 9 de Baleares (informativo)")
    return out


def hypotheses(t):
    h = {"H61_1": full_compare(t, "M_estrella", "OM_AHC"), "H61_2": full_compare(t, "M_estrella", "IDW"),
         "H61_3": full_compare(t, "media_estrella", "media_06")}
    h["H61_1"]["veredicto"] = verdict_better(h["H61_1"])
    h["H61_2"]["veredicto"] = verdict_equiv(h["H61_2"])
    h["H61_3"]["veredicto"] = verdict_better(h["H61_3"])
    return h


def main():
    sel = R.selection()
    star = sel["M_estrella"]
    res = R.RES
    preds06 = r06._read("predictions_06.csv")
    r0_06, rad_06 = cohort06(preds06)
    p06 = preds06[preds06.r == 0][["station_code", "date", "HGB_S0", "IDW", "media"]].rename(
        columns={"HGB_S0": "HGB_S0_06", "IDW": "IDW_06", "media": "media_06"})
    opt = [m for m in R.OPTIONAL if any(R.CELLS.glob(f"R0_*__{m}.json.gz"))]   # informativo post hoc (2026-12-11)
    folds = R.build_folds(R.eval_models() + opt)
    preds = pd.concat([fold_predictions(f, star) for f in folds], ignore_index=True)
    # E1: cohorte r = 0 del 06 con las predicciones nuevas finitas y pool limpio no vacio
    p0 = preds[preds.r == 0].merge(r0_06[["station_code", "date"]], on=["station_code", "date"])
    p0 = p0.merge(p06, on=["station_code", "date"], how="left", validate="one_to_one")
    p0["PM_VIENTO"] = pm_viento_clean(p0).to_numpy()
    req = list(dict.fromkeys(R.eval_models() + ["M_estrella", "media_estrella", "IDW", "OM_AHC", "OM_crudo",
                                                "HGB_S0_06", "media_06", "PM_VIENTO"]))
    keep = (p0.n_pool > 0) & np.isfinite(p0[req].to_numpy(float)).all(1)
    lost = int((~keep).sum())
    r0 = p0[keep].reset_index(drop=True)
    t_all = r0[r0.period == "TEST"]
    t = t_all[t_all.station_code != SIN]                       # ambito principal (E5)
    c26 = r0[(r0.period == "C26") & (r0.station_code != SIN)]
    h = hypotheses(t)
    h_sec = hypotheses(t_all)
    methods = list(dict.fromkeys(["M_estrella"] + R.eval_models() + ["media_estrella", "OM_AHC", "IDW", "media_06",
                                                                     "HGB_S0_06", "PM_VIENTO", "PM_vecina", "OM_crudo"]))
    rows = table(t, methods + opt, "principal_TEST") + table(t_all, methods, "127_TEST") + table(c26, methods, "principal_2026")
    tb = t.assign(alt=pd.cut(t.altitude_m, ALT_BINS, labels=ALT_LABELS, right=False).astype(str))
    for k, g in tb.groupby("alt"):
        rows += table(g, methods + opt, f"altitud {k}")
    for k, g in t.groupby("region"):
        rows += table(g, methods, f"region {k}")
    for s in DIAG:
        rows += table(t_all[t_all.station_code == s], methods + opt, f"estacion {s}")
    # radio (informativo): cohorte de radio del 06, r = 0 (mismas filas de la cohorte r0), 50 y 100 km
    rk = rad_06[rad_06.r == 100][["station_code", "date"]]
    rad_rows = []
    pr = preds[preds.r.isin(R.RADII)].merge(rk, on=["station_code", "date"])
    pr0 = r0.merge(rk, on=["station_code", "date"]).assign(r=0)
    curve = pd.concat([pr0, pr], ignore_index=True)
    curve = curve[curve.period == "TEST"]
    curve = curve[np.isfinite(curve[["M_estrella", "IDW", "OM_AHC"]].to_numpy(float)).all(1) & (curve.n_pool > 0)]
    keys = curve.groupby(["station_code", "date"]).r.nunique()
    keys = keys[keys == 1 + len(R.RADII)].reset_index()[["station_code", "date"]]
    curve = curve.merge(keys, on=["station_code", "date"])
    for r, g in curve.groupby("r"):
        rad_rows += table(g, ["M_estrella", "IDW", "OM_AHC", "OM_crudo"], f"radio r{r}")
    radio = {f"r{r}": {"M_estrella_vs_IDW": weekly_ci(g, "M_estrella", "IDW"),
                       "M_estrella_vs_OM_AHC": weekly_ci(g, "M_estrella", "OM_AHC")} for r, g in curve.groupby("r")}
    info = {
        "candidatos_vs_HGB_S0_06": {m: weekly_ci(t, m, "HGB_S0_06") for m in R.eval_models()},
        "candidatos_vs_HGB_S0_06_rmse": {m: r06.compare(t, m, "HGB_S0_06", "2020-2025") for m in R.eval_models()},
        "B1_vs_B2_terreno": weekly_ci(t, "B2_TERRENO_REL", "B1_SIN_ALT"),
        "B1_vs_B0_altitud": weekly_ci(t, "B1_SIN_ALT", "B0_S0_LIMPIO"),
        "M_estrella_vs_B1_periodo": weekly_ci(t, "M_estrella", "B1_SIN_ALT") if star != "B1_SIN_ALT" else None,
        "M_estrella_vs_PM_VIENTO": weekly_ci(t, "M_estrella", "PM_VIENTO"),
        "media_estrella_vs_IDW": weekly_ci(t, "media_estrella", "IDW"),
        "confirmacion_2026": {k: weekly_ci(c26, a, b) for k, (a, b) in
                              {"H61_1": ("M_estrella", "OM_AHC"), "H61_2": ("M_estrella", "IDW"),
                               "H61_3": ("media_estrella", "media_06")}.items()},
        "peor_que_OM_crudo": worse_than_raw(t, methods[:-1]),
        "sesgo": bias_by_station(t, methods),
        "radio": radio,
        "opcionales_post_hoc": {m: {"filas": int(np.isfinite(t[m]).sum()),
                                    "vs_M_estrella": weekly_ci(t[np.isfinite(t[m])], m, "M_estrella"),
                                    "vs_HGB_S0_06": weekly_ci(t[np.isfinite(t[m])], m, "HGB_S0_06"),
                                    "rmse_vs_M_estrella": r06.compare(t[np.isfinite(t[m])], m, "M_estrella", "2020-2025"),
                                    "2026_vs_M_estrella": weekly_ci(c26[np.isfinite(c26[m])], m, "M_estrella")}
                                for m in opt},
        "no_hechos": {"B3_B4_B5_LOSO": "hechos en Kaggle (post hoc 2026-12-11)" if opt else "opcionales; no ajustados",
                      "B7_MULTIFUENTE": "opcional; no ajustado (AgERA5 con ~8 dias de retraso, no es candidato)"}}
    out = {"estudio": "06.1", "M_estrella": star, "decisiones": "E1-E5 del README",
           "cohorte": {"principal_TEST": int(len(t)), "principal_estaciones": int(t.station_code.nunique()),
                       "127_TEST": int(len(t_all)), "principal_2026": int(len(c26)),
                       "filas_cohorte_06_perdidas": lost, "radio_TEST_por_r": int(len(curve) // (1 + len(R.RADII))),
                       "radio_estaciones": int(curve.station_code.nunique())},
           "hipotesis_principal": h, "hipotesis_127": h_sec, "regla_aplicada": rule(h),
           "regla_con_127": rule(h_sec), "informativo": info}
    out["modelo"] = save_model(star)
    res.mkdir(parents=True, exist_ok=True)
    (res / "interpretation.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=float) + "\n",
                                             encoding="utf-8")
    pd.DataFrame(rows + rad_rows).to_csv(res / "metrics.csv", index=False, float_format="%.6f")
    by_st = []
    for s, g in t_all.groupby("station_code"):
        by_st += [{"station_code": s, **x} for x in table(g, methods, "TEST")]
    pd.DataFrame(by_st).to_csv(res / "metrics_by_station.csv", index=False, float_format="%.6f")
    preds.merge(p06, on=["station_code", "date"], how="left").to_csv(res / "predictions.csv.gz", index=False,
                                                                       float_format="%.5f")
    print(json.dumps({k: v["veredicto"] for k, v in h.items()}, indent=2))
    print("\n".join(out["regla_aplicada"]))
    return out


if __name__ == "__main__":
    main()
