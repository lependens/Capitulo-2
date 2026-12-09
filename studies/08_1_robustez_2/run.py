"""Estudio 08.1: robustez 2 para la comunicacion (POST HOC declarado).

Uso (desde la raiz del repo):
    python studies/08_1_robustez_2/run.py fit      # Ridge-S0 de 2026 (E18): 9 reajustes con el alpha del 03.2
    python studies/08_1_robustez_2/run.py report   # E9, E11, E12, E16-E20 -> results/

Criterios: config/thresholds_v8_1.json (congelado, post hoc). Nada de aqui cambia un veredicto prerregistrado.

Codigo importado sin copiar: todo lo del 08 (studies/08_robustez_comunicacion/run.py), que a su vez importa 03.2,
03.3, 03.5, 05 y 05.1: particiones, filas, coeficientes AHC (ahc_by_station, mean_coefs), distancias, bloques,
remuestreos, series diarias y semanales, PM con viento corregido (E4.7 del 08), jackknife y prueba de signos, y el
balance hidrico del 05 (build_inputs, kc_series, water_balance, annual, error_table, summarize).
Calculos nuevos: el motor de IC que da a la vez bloques, bootstrap por estacion y jackknife para RMSE diario, MAE
semanal y error de riego; IDW de coeficientes y regresion mensual (E11); sesgo por anio (E12); climatologia (E19).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util
import json
import math
import os
import platform
import sys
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


r08 = _load("estudio08_run", STUDIES / "08_robustez_comunicacion/run.py")
lc, lm, r32, r35, SEM, SMAE, B, rep05 = r08.lc, r08.lm, r08.r32, r08.r35, r08.SEM, r08.SMAE, r08.B, r08.rep05
rep35 = _load("estudio03_5_report", STUDIES / "03_5_confirmacion_2026/report.py")

THR = json.loads((ROOT / "config/thresholds_v8_1.json").read_text(encoding="utf-8"))
RES = Path(os.environ.get("E081_RES_DIR", HERE / "results"))
CELLS = RES / "cells"
HGB, RIDGE, AHC, NEAR, IDW, OM, MEDIA = r08.HGB, r08.RIDGE, r08.AHC, r08.NEAR, r08.IDW, r08.OM, r08.MEDIA
PMV = r08.PM_VIENTO
IDW_AHC, REG = "IDW_AHC", "REG_MENSUAL"
E9_SOURCES = [HGB, IDW, MEDIA, AHC, NEAR, OM, RIDGE, PMV]
STATIONS = list(lc.STATIONS)
# Cambios de ciclo del IFS (ECMWF). Fuentes en IFS_FUENTES; ver el README.
IFS_CYCLES = [("47r1", "2020-06-30"), ("47r2", "2021-05-11"), ("47r3", "2021-10-12"), ("48r1", "2023-06-27"),
              ("49r1", "2024-11-12"), ("50r1", "2026-05-12")]
IFS_FUENTES = {
    "pagina_oficial": "https://www.ecmwf.int/en/forecasts/documentation-and-support/changes-ecmwf-model",
    "47r1": "https://confluence.ecmwf.int/spaces/FCST/pages/179736603/Implementation+of+IFS+Cycle+47r1",
    "47r2": "https://www.ecmwf.int/sites/default/files/elibrary/2021/20115-ifs-upgrade-provides-more-skilful-ensemble-forecasts.pdf",
    "47r3": "https://confluence.ecmwf.int/spaces/FCST/pages/226510127/Implementation+of+IFS+Cycle+47r3",
}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def abr_sep_daily(d):
    return d[pd.to_datetime(d.date).dt.month.between(4, 9)]


def abr_sep_weekly(s):
    return s[r08.week_month(s.periodo).between(4, 9).to_numpy()]


# ===================================================================================== motor de IC
def _blocks_daily(d, label):
    if label == "2020-2025":
        inv, u = lc.block_index(d.station_code, d.date)
    else:
        inv, u = rep35.block_index_month(d.station_code, d.date)
    return inv, len(u)


def _blocks_weekly(s, label):
    """Igual que semanal_mae.boot_pairs (05.1): estacion-anio en 2020-2025, estacion-mes en 2026."""
    key = s["periodo"].str[:4] if label == "2020-2025" else s["periodo"].str[:7]
    ub, inv = np.unique((s["station_code"] + "_" + key).to_numpy(), return_inverse=True)
    return inv, len(ub)


def _contrib(df, a, b, kind):
    ea = (df[a] - df["pm"]).to_numpy() if kind != "riego" else df["e|" + a].to_numpy()
    eb = None if b is None else ((df[b] - df["pm"]).to_numpy() if kind != "riego" else df["e|" + b].to_numpy())
    f = (lambda e: e ** 2) if kind == "rmse" else np.abs
    cols = [f(ea), np.zeros(len(df)) if eb is None else f(eb), np.ones(len(df))]
    return np.column_stack(cols)


def _value(S, kind, single, scale):
    """S: (..., 3) sumas [A, B, n]. rmse: raiz de medias; mae/riego: medias por la escala (100/pm medio o 100)."""
    if kind == "rmse":
        va, vb = np.sqrt(S[..., 0] / S[..., 2]), np.sqrt(S[..., 1] / S[..., 2])
    else:
        va, vb = scale * S[..., 0] / S[..., 2], scale * S[..., 1] / S[..., 2]
    return va if single else va - vb


def ci_all(df, a, b, kind, blocks, nblocks):
    """Valor (o A - B) con IC 95 %: bloques (los del estudio de origen), bootstrap por estacion (9 conglomerados,
    mismos remuestreos que E2 del 08) y jackknife por estacion (t con 8 g.l.); mas valores y signo por estacion.
    kind: 'rmse' (diario, mm/dia), 'mae' (semanal, % de la suma media de PM, denominador fijo como el 05.1) o
    'riego' (|e| medio del riego anual, %, unidades estacion-anio del 05)."""
    from scipy.stats import t as tdist
    single = b is None
    M = _contrib(df, a, b, kind)
    scale = 100.0 / df["pm"].mean() if kind == "mae" else 100.0
    tot = M.sum(0)
    v0 = float(_value(tot, kind, single, scale))
    Gb = np.stack([np.bincount(blocks, M[:, j], nblocks) for j in range(3)], 1)
    vb = _value(Gb[lc.boot_draws(nblocks)].sum(1), kind, single, scale)
    st = r08.station_index(df["station_code"])
    Gs = np.stack([np.bincount(st, M[:, j], 9) for j in range(3)], 1)
    present = Gs[:, 2] > 0
    assert present.all(), "falta alguna estacion"
    vs = _value(Gs[lc.boot_draws(9)].sum(1), kind, single, scale)
    th = np.array([float(_value(tot - Gs[i], kind, single, scale)) for i in range(9)])
    se = math.sqrt(8 / 9 * float(np.sum((th - th.mean()) ** 2)))
    q = float(tdist.ppf(0.975, 8))
    per = np.array([float(_value(Gs[i], kind, single, scale)) for i in range(9)])
    out = {"A": a, "B": b or "", "kind": kind, "n": len(df), "n_bloques": nblocks, "valor": v0,
           "ic_bloques_lo": float(np.percentile(vb, 2.5)), "ic_bloques_hi": float(np.percentile(vb, 97.5)),
           "ic_estacion_boot_lo": float(np.percentile(vs, 2.5)), "ic_estacion_boot_hi": float(np.percentile(vs, 97.5)),
           "jackknife_ee": se, "ic_jackknife_lo": v0 - q * se, "ic_jackknife_hi": v0 + q * se}
    if not single:
        w, n, p = r08.sign_test(per)
        out.update({"estaciones_gana_A": w, "estaciones_con_signo": n, "p_signos": p})
    out["por_estacion"] = dict(zip(STATIONS, per))
    return out


def rows_ci(df, pairs, kind, label, weekly=False, extra=None):
    blocks, nb = (_blocks_weekly(df, label) if weekly else _blocks_daily(df, label))
    out = []
    for a, b in pairs:
        r = ci_all(df, a, b, kind, blocks, nb)
        r.pop("por_estacion")
        out.append({"periodo": label, **(extra or {}), **r})
    return out


def per_station(df, cols, kind, label, extra=None):
    st = df["station_code"]
    rows = []
    for s in STATIONS:
        g = df[st == s]
        r = {"periodo": label, **(extra or {}), "station_code": s, "n": len(g)}
        for c in cols:
            e = g[c] - g["pm"]
            r[c] = math.sqrt(float((e ** 2).mean())) if kind == "rmse" else 100 * float(e.abs().mean()) / df["pm"].mean()
        rows.append(r)
    return rows


# ===================================================================================== E18: Ridge 2026 (fit)
def ridge_cell_path(fid):
    return CELLS / f"{fid}__S0__Ridge_2026.json.gz"


def fit_ridge(fold):
    src = r08.read_cell(STUDIES / "03_2_loso_openmeteo_ml/results/cells" / f"{fold['id']}__S0__Ridge.json.gz")
    dev, X, test, Xt = r32.train_test(fold, "S0", r35.panel())
    assert len(dev) == int(src["n_train"])
    r26, X26 = r35.rows_2026(fold, "HGB-S0")      # features S0 (las mismas para Ridge)
    y = dev["ET0_PM_FAO56_V1"].to_numpy()
    pred = lm._fit_predict_simple("Ridge", src["params"], X, y, np.vstack([Xt, X26]))
    pred, nneg = lm.clip_negative(pred)
    dif = float(np.max(np.abs(pred[:len(Xt)] - np.asarray(src["pred"]))))
    out = {"study": "08.1", "analysis": "E18", "fold": fold["id"], "params": src["params"],
           "source_cell": f"studies/03_2_loso_openmeteo_ml/results/cells/{fold['id']}__S0__Ridge.json.gz",
           "n_train": len(dev), "negatives_clipped": nneg, "max_abs_dif_vs_03_2_2020_2025": dif,
           "pred_2026": {"station_code": r26.station_code.tolist(), "date": r26.date.tolist(),
                         "pred": pred[len(Xt):].tolist()}, "env": r35.env_info()}
    p = ridge_cell_path(fold["id"])
    p.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(p, "wt", encoding="utf-8") as f:
        json.dump(out, f)
    return p.name, dif


def cmd_fit():
    for f in r08.f1_folds():
        print(*fit_ridge(f), flush=True)


# ===================================================================================== series
@lru_cache(maxsize=1)
def wind_k():
    return r08.wind_ratios()


@lru_cache(maxsize=1)
def new_comparators():
    """IDW_AHC y REG_MENSUAL (E11) en 2020-2025 y 2026, y PM_VIENTO en 2026 (E4.7 del 08 sin cambios)."""
    df = r35.panel()
    p26 = r35.panel26("archive")
    test = lc.test_cohort(df)
    dist = lc.distances()
    k = wind_k()
    o20, o26, coefs = [], [], []
    for f in r08.f1_folds():
        tr, s = f["train"], f["test"][0]
        dev = df[(df.period == "DEV") & df.target_ok & df.station_code.isin(tr)]
        om_dev = dev[np.isfinite(dev["et0_om_mm"])]
        per = lc.ahc_by_station(om_dev, "et0_om_mm", "monthly")
        w = {t: 1.0 / dist[(s, t)] ** 2 for t in tr}
        cidw = {m: sum(w[t] * per[t][m] for t in tr) / sum(w.values()) for m in range(1, 13)}
        reg = {}
        for m in range(1, 13):
            g = om_dev[om_dev.month == m]
            b, a = np.polyfit(g["et0_om_mm"].to_numpy(), g["ET0_PM_FAO56_V1"].to_numpy(), 1)
            reg[m] = (float(a), float(b))
        for m in range(1, 13):
            coefs.append({"fold": f["id"], "station_code": s, "month": m, "coef_IDW_AHC": cidw[m],
                          "coef_AHC_medio": float(np.mean([per[t][m] for t in tr])),
                          "reg_a": reg[m][0], "reg_b": reg[m][1]})
        kk = k[k.station_code.isin(tr)].groupby("month").k.mean()
        for rows, out, pmv in ((test[test.station_code == s], o20, False), (p26[p26.station_code == s], o26, True)):
            x = rows["et0_om_mm"].to_numpy()
            mo = rows["month"].to_numpy()
            d = pd.DataFrame({"fold": f["id"], "station_code": s, "date": rows.date.to_numpy(),
                              IDW_AHC: x * np.array([cidw[m] for m in mo]),
                              REG: np.array([reg[m][0] for m in mo]) + x * np.array([reg[m][1] for m in mo]),
                              "AHC_control": lc.apply_ahc(rows, "et0_om_mm", lc.mean_coefs(per, tr), "monthly")})
            if pmv:
                ok = rows[["tmax_c", "tmin_c", "rh_max_pct", "rh_min_pct", "wind10_mean_ms",
                           "shortwave_sum_mj_m2"]].notna().all(axis=1).to_numpy()
                v = np.full(len(rows), np.nan)
                v[ok] = r08.pm_viento(rows[ok], kk)[0]
                d[PMV] = v
            out.append(d)
    return pd.concat(o20, ignore_index=True), pd.concat(o26, ignore_index=True), pd.DataFrame(coefs)


def ridge_2026():
    out = []
    for f in r08.f1_folds():
        p = ridge_cell_path(f["id"])
        if not p.exists():
            raise SystemExit("faltan las celdas de Ridge 2026: ejecuta antes `run.py fit`")
        c = r08.read_cell(p)
        out.append(pd.DataFrame(c["pred_2026"]).assign(fold=f["id"]).rename(columns={"pred": RIDGE}))
    return pd.concat(out, ignore_index=True)


@lru_cache(maxsize=1)
def daily(label):
    k = ["fold", "station_code", "date"]
    c20, c26, _ = new_comparators()
    if label == "2020-2025":
        d, src = r08.daily_2020_2025()
        d = d.merge(c20[k + [IDW_AHC, REG, "AHC_control"]], on=k, how="left", validate="one_to_one")
        src = src + [IDW_AHC, REG]
    else:
        d, src = r08.daily_2026()
        d = d.merge(c26[k + [IDW_AHC, REG, PMV, "AHC_control"]], on=k, how="left", validate="one_to_one")
        d = d.merge(ridge_2026(), on=k, how="left", validate="one_to_one")
        src = src + [IDW_AHC, REG, PMV, RIDGE]
    need = [HGB, IDW, MEDIA, AHC, NEAR, OM, RIDGE, PMV, IDW_AHC, REG]
    assert d[need].notna().all().all(), d[need].isna().sum()
    assert np.allclose(d["AHC_control"], d[AHC], rtol=0, atol=1e-5), "AHC recalculado != AHC publicado (CSV a 6 decimales)"
    return d, src


@lru_cache(maxsize=2)
def weekly(label):
    d, src = daily(label)
    return SEM.aggregate(d, src, "semana")


# ===================================================================================== E9
def e9():
    d, s = daily("2026"), weekly("2026")
    d = d[0]
    pairs = [(HGB, AHC), (HGB, NEAR), (HGB, IDW)]
    rows = rows_ci(d, pairs, "rmse", "2026", extra={"metrica": "RMSE diario"})
    rows += rows_ci(s, pairs, "mae", "2026", weekly=True, extra={"metrica": "MAE semanal %"})
    lev = []
    for lab in ("2020-2025", "2026"):
        sw = abr_sep_weekly(weekly(lab))
        src = [c for c in E9_SOURCES if c in sw]
        lev += rows_ci(sw, [(c, None) for c in src], "mae", lab, weekly=True,
                       extra={"metrica": "MAE semanal % abr-sep", "n_semanas": len(sw)})
    return pd.DataFrame(rows), pd.DataFrame(lev)


# ===================================================================================== E11
def e11():
    rows, lev = [], []
    for lab in ("2020-2025", "2026"):
        d, _ = daily(lab)
        s = weekly(lab)
        pairs = [(c, o) for c in (IDW_AHC, REG) for o in (HGB, AHC, PMV)]
        rows += rows_ci(d, pairs, "rmse", lab, extra={"metrica": "RMSE diario"})
        rows += rows_ci(s, pairs, "mae", lab, weekly=True, extra={"metrica": "MAE semanal %"})
        pm = s["pm"].mean()
        for c in (IDW_AHC, REG, AHC, PMV, HGB):
            m = lc.metrics(d[c], d.pm)
            lev.append({"periodo": lab, "fuente": c, **m,
                        "mae_semanal_pct": 100 * float((s[c] - s.pm).abs().mean()) / pm})
    return pd.DataFrame(rows), pd.DataFrame(lev), new_comparators()[2]


def rule2(e11c, e16c):
    """Regla 2: IC por estacion (bootstrap o jackknife) de A - HGB-S0 que incluye 0."""
    out = {}
    t = pd.concat([e11c, e16c], ignore_index=True)
    t = t[t["subconjunto"].fillna("todo") == "todo"]
    t = t[(t.metrica == "RMSE diario") & (((t.B == HGB) & t.A.isin([IDW_AHC, REG])) | ((t.A == HGB) & (t.B == PMV)))]
    for r in t.itertuples():
        name = r.A if r.B == HGB else r.B
        out[f"{name}|{r.periodo}"] = {
            "delta_vs_HGB": float(r.valor) * (1 if r.B == HGB else -1),
            "boot_estacion_incluye_0": bool(r.ic_estacion_boot_lo <= 0 <= r.ic_estacion_boot_hi),
            "jackknife_incluye_0": bool(r.ic_jackknife_lo <= 0 <= r.ic_jackknife_hi)}
    return out


# ===================================================================================== E12
def e12():
    rows = []
    for lab in ("2020-2025", "2026"):
        d, _ = daily(lab)
        d = d.assign(year=d.date.str[:4].astype(int))
        for (y, s), g in d.groupby(["year", "station_code"]):
            for c in (HGB, AHC, OM):
                rows.append({"anio": y, "station_code": s, "fuente": c, "n": len(g),
                             "sesgo_mm_dia": float((g[c] - g.pm).mean())})
        for y, g in d.groupby("year"):
            for c in (HGB, AHC, OM):
                rows.append({"anio": y, "station_code": "todas", "fuente": c, "n": len(g),
                             "sesgo_mm_dia": float((g[c] - g.pm).mean())})
    t = pd.DataFrame(rows).sort_values(["fuente", "station_code", "anio"]).reset_index(drop=True)
    t["cambio_vs_anio_anterior"] = t.groupby(["fuente", "station_code"]).sesgo_mm_dia.diff()
    prev = t.groupby(["fuente", "station_code"]).sesgo_mm_dia.shift()
    t["cambio_signo"] = (np.sign(prev) * np.sign(t.sesgo_mm_dia) < 0)
    t["salto_mayor_0_1"] = t.cambio_vs_anio_anterior.abs() > 0.1
    return t


def e12_figure(t, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = {HGB: "HGB-S0", AHC: "OM × coef. mensual", OM: "Open-Meteo crudo"}
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharex=True)
    for ax, c in zip(axes, (HGB, AHC, OM)):
        g = t[t.fuente == c]
        for s in STATIONS:
            x = g[g.station_code == s]
            ax.plot(x.anio + 0.5, x.sesgo_mm_dia, color="#9aa5b1", lw=0.9, alpha=0.8)
        x = g[g.station_code == "todas"]
        ax.plot(x.anio + 0.5, x.sesgo_mm_dia, color="#1f4e79", lw=2.4, marker="o", label="9 estaciones")
        for cyc, dt in IFS_CYCLES:
            ts = pd.Timestamp(dt)
            xx = ts.year + (ts.dayofyear - 1) / 365.25
            ax.axvline(xx, color="#c0504d", lw=0.8, ls="--")
            ax.text(xx, 1.0, cyc, transform=ax.get_xaxis_transform(), rotation=90, va="top", ha="right",
                    fontsize=7, color="#c0504d")
        ax.axhline(0, color="black", lw=0.6)
        ax.set_title(names[c], fontsize=10)
        ax.set_xlabel("año (2026: enero-octubre)")
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("sesgo medio (mm/día)")
    axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle("Sesgo diario por año y estación (gris) y global (azul); líneas rojas: ciclos del IFS (ECMWF)",
                 fontsize=10)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ===================================================================================== E16
def e16():
    rows, per = [], []
    for lab in ("2020-2025", "2026"):
        d, _ = daily(lab)
        s = weekly(lab)
        rows += rows_ci(d, [(HGB, PMV)], "rmse", lab, extra={"metrica": "RMSE diario", "subconjunto": "todo"})
        rows += rows_ci(s, [(HGB, PMV)], "mae", lab, weekly=True, extra={"metrica": "MAE semanal %", "subconjunto": "todo"})
        da, sa = abr_sep_daily(d), abr_sep_weekly(s)
        rows += rows_ci(da, [(HGB, PMV)], "rmse", lab, extra={"metrica": "RMSE diario", "subconjunto": "abr-sep"})
        rows += rows_ci(sa, [(HGB, PMV)], "mae", lab, weekly=True,
                        extra={"metrica": "MAE semanal %", "subconjunto": "abr-sep"})
        per += per_station(d, [PMV, HGB], "rmse", lab, {"metrica": "RMSE diario"})
        per += per_station(s, [PMV, HGB], "mae", lab, {"metrica": "MAE semanal %"})
    per = pd.DataFrame(per)
    per["HGB_menos_PMV"] = per[HGB] - per[PMV]
    signs = []
    for (lab, met), g in per.groupby(["periodo", "metrica"]):
        w, n, p = r08.sign_test(g.HGB_menos_PMV)
        signs.append({"periodo": lab, "metrica": met, "estaciones_gana_HGB": w, "estaciones": n, "p_signos": p})
    return pd.DataFrame(rows), per, pd.DataFrame(signs)


# ---- E16: riego (tabla 4)
@lru_cache(maxsize=1)
def riego_units():
    """Balance del 05 (mismo codigo y mismas reglas de relleno) para PM_VIENTO en F1 con lluvia SIAR, y control
    con PM: debe reproducir units.csv.gz del 05."""
    cfg, crops, soils = B.load_config()
    inp = B.build_inputs()
    inp = inp[inp.scheme == "F1_loso"]
    k = ["fold", "station_code", "date"]
    pmv = r08.e4_7_predictions()[k + [PMV]]
    inp = inp.merge(pmv, on=k, how="left", validate="one_to_one")
    inp[PMV] = np.where(inp.en_cohorte, inp[PMV].fillna(inp["PM"]), inp["PM"])
    days = B.dates_between()
    rows = []
    for (scheme, fold, st), g in inp.groupby(["scheme", "fold", "station_code"], sort=True):
        g = g.sort_values("date")
        assert len(g) == len(days)
        coh = g.groupby(g["date"].str[:4].astype(int))["en_cohorte"].sum()
        p = g["lluvia_siar"].tolist()
        for cname, crop in crops.items():
            kc, act, ini = B.kc_series(crop, days)
            for sname, soil in soils.items():
                taw = soil["agua_disponible_mm_por_m"] * crop["Zr_m"]
                raw = crop["p"] * taw
                for src in ("PM", PMV):
                    res = B.annual(days, B.water_balance(g[src].tolist(), p, kc, act, ini, taw, raw), act)
                    for y, r in res.items():
                        nd = 366 if y % 4 == 0 else 365
                        rows.append({"scheme": scheme, "fold": fold, "station_code": st, "year": y, "rain": "siar",
                                     "crop": cname, "soil": sname, "source": src, "TAW": taw, "RAW": raw, **r,
                                     "dias_fuera_cohorte": nd - int(coh[y])})
    new = pd.DataFrame(rows)
    old = pd.read_csv(r08.UNITS_05)
    old = old[(old.scheme == "F1_loso") & (old.rain == "siar")]
    kk = ["fold", "station_code", "year", "crop", "soil"]
    chk = old[old.source == "PM"].merge(new[new.source == "PM"], on=kk, suffixes=("", "_n"))
    assert len(chk) == len(old[old.source == "PM"]) and np.allclose(chk.R, chk.R_n, atol=0.01), "PM no reproduce el 05"
    return pd.concat([old, new[new.source == PMV]], ignore_index=True)


def e16_riego():
    units = riego_units()
    ev = list(rep05.EVAL) + [PMV]
    with r08.patched(rep05, EVAL=ev, PAIRS=[(HGB, PMV), (PMV, AHC), (PMV, IDW)]):
        w = rep05.error_table(units)
        summ, prs = rep05.summarize(w, units)
    d = w[(w.scheme == "F1_loso") & (w.rain == "siar") & w.valida].copy()
    d["pm"] = 1.0                                   # no se usa en 'riego'
    stx = []
    for (crop, soil), g in d.groupby(["crop", "soil"]):
        g = g.sort_values(["station_code", "year"]).reset_index(drop=True)
        ub, inv = np.unique((g.station_code + "_" + g.year.astype(str)).to_numpy(), return_inverse=True)
        for a, b in [(PMV, None), (HGB, None), (AHC, None), (HGB, PMV), (PMV, AHC)]:
            r = ci_all(g, a, b, "riego", inv, len(ub))
            r.pop("por_estacion")
            stx.append({"crop": crop, "soil": soil, **r})
    summ = summ[summ.source.isin([PMV, HGB, AHC, IDW, NEAR, OM, MEDIA])]
    prs = prs[prs.apply(lambda r: (r.a, r.b) in [(HGB, PMV), (PMV, AHC), (PMV, IDW)], axis=1)]
    return summ, prs.drop(columns=["b_es_mejor_corregida"]), pd.DataFrame(stx)


# ===================================================================================== E17, E18
def e17():
    rows = []
    for lab in ("2020-2025", "2026"):
        d, _ = daily(lab)
        rows += rows_ci(d, [(MEDIA, HGB)], "rmse", lab, extra={"metrica": "RMSE diario"})
        rows += rows_ci(weekly(lab), [(MEDIA, HGB)], "mae", lab, weekly=True, extra={"metrica": "MAE semanal %"})
    return pd.DataFrame(rows)


def e18():
    rows, lev = [], []
    for lab, sub in (("2026", "todo"), ("2020-2025", "abr-sep"), ("2026", "abr-sep")):
        d, _ = daily(lab)
        s = weekly(lab)
        if sub == "abr-sep":
            d, s = abr_sep_daily(d), abr_sep_weekly(s)
        ex = {"subconjunto": sub}
        rows += rows_ci(d, [(HGB, RIDGE)], "rmse", lab, extra={"metrica": "RMSE diario", **ex})
        rows += rows_ci(s, [(HGB, RIDGE)], "mae", lab, weekly=True, extra={"metrica": "MAE semanal %", **ex})
        for c in (RIDGE, HGB):
            lev.append({"periodo": lab, "subconjunto": sub, "fuente": c, **lc.metrics(d[c], d.pm),
                        "mae_semanal_pct": 100 * float((s[c] - s.pm).abs().mean()) / s.pm.mean(),
                        "n_semanas": len(s)})
    return pd.DataFrame(rows), pd.DataFrame(lev)


# ===================================================================================== E19
@lru_cache(maxsize=1)
def climatology():
    """Climatologia semanal 2004-2019 por estacion: 7 x PM diaria media de cada semana ISO (todos los dias con PM
    valida de 2004-2019 de esa semana ISO)."""
    df = r35.panel()
    d = df[(df.period == "DEV") & df.target_ok]
    wk = pd.to_datetime(d.date).dt.isocalendar().week.astype(int).to_numpy()
    c = d.assign(isow=wk).groupby(["station_code", "isow"])["ET0_PM_FAO56_V1"].mean() * 7
    return c


def e19():
    clim = climatology()
    dist = lc.distances()
    near = {f["test"][0]: lc.neighbours(f["test"][0], f["train"], dist)[0] for f in r08.f1_folds()}
    rows = []
    for lab in ("2020-2025", "2026"):
        s = weekly(lab).copy()
        w = pd.to_datetime(s.periodo).dt.isocalendar().week.astype(int).to_numpy()
        s["clim_propia"] = [clim[(a, b)] for a, b in zip(s.station_code, w)]
        s["clim_cercana"] = [clim[(near[a], b)] for a, b in zip(s.station_code, w)]
        for sub, g in (("todo", s), ("abr-sep", abr_sep_weekly(s))):
            mae = {c: float((g[c] - g.pm).abs().mean()) for c in E9_SOURCES + ["clim_propia", "clim_cercana"]
                   if c in g}
            pm = g.pm.mean()
            for c in E9_SOURCES:
                if c not in g:
                    continue
                rows.append({"periodo": lab, "subconjunto": sub, "fuente": c, "n_semanas": len(g),
                             "mae_semanal_pct": 100 * mae[c] / pm,
                             "mae_clim_propia_pct": 100 * mae["clim_propia"] / pm,
                             "mae_clim_cercana_pct": 100 * mae["clim_cercana"] / pm,
                             "skill_vs_clim_propia": 1 - mae[c] / mae["clim_propia"],
                             "skill_vs_clim_cercana": 1 - mae[c] / mae["clim_cercana"]})
    return pd.DataFrame(rows)


# ===================================================================================== E20
def e20():
    dist = lc.distances()
    st = lc.load_stations()
    d20, _ = daily("2020-2025")
    rows = []
    for s in STATIONS:
        o = sorted((t for t in STATIONS if t != s), key=lambda t: dist[(s, t)])
        g = d20[d20.station_code == s]
        rows.append({"station_code": s, "estacion_mas_cercana": o[0], "d1_km": dist[(s, o[0])],
                     "segunda": o[1], "d2_km": dist[(s, o[1])],
                     "distancia_media_red_km": float(np.mean([dist[(s, t)] for t in o])),
                     "altitud_m": float(st.altitude_m[s]) if "altitude_m" in st else np.nan,
                     "rmse_HGB_S0": r08.rmse(g[HGB] - g.pm), "rmse_IDW": r08.rmse(g[IDW] - g.pm),
                     "rmse_cercana": r08.rmse(g[NEAR] - g.pm)})
    return pd.DataFrame(rows).sort_values("d1_km").reset_index(drop=True)


# ===================================================================================== controles
def controls():
    out = {}
    # Ridge 2026: las mismas predicciones de 2020-2025 que el 03.2
    difs = [r08.read_cell(ridge_cell_path(f["id"]))["max_abs_dif_vs_03_2_2020_2025"] for f in r08.f1_folds()]
    out["E18_ridge_reproduce_03_2"] = bool(max(difs) < 1e-6)
    # IC de bloques de H1 en 2026 = 03.5
    pc = pd.read_csv(STUDIES / "03_5_confirmacion_2026/results/paired_ci.csv")
    a = pc[(pc.scope == "F1") & (pc.A == "HGB-S0") & (pc.B == AHC)].iloc[0]
    d, _ = daily("2026")
    b = rows_ci(d, [(HGB, AHC)], "rmse", "2026")[0]
    out["E9_H1_2026_bloques_reproduce_03_5"] = bool(abs(a.ci95_lo - b["ic_bloques_lo"]) < 1e-6
                                                   and abs(a.ci95_hi - b["ic_bloques_hi"]) < 1e-6)
    # IC de bloques semanal = semanal_mae.boot_pairs del 05.1 (via el 08)
    s = weekly("2020-2025")
    ref = r08.weekly_mae_ci(s, "2020-2025", [(HGB, IDW)])
    ref = ref[ref.metrica == "MAE"].iloc[0]
    mine = rows_ci(s, [(HGB, IDW)], "mae", "2020-2025", weekly=True)[0]
    out["semanal_bloques_reproduce_05_1"] = bool(abs(ref.ic_lo_pts - mine["ic_bloques_lo"]) < 1e-9
                                                and abs(ref.ic_hi_pts - mine["ic_bloques_hi"]) < 1e-9)
    # bootstrap por estacion y jackknife de H1 2020-2025 = E2 del 08
    e2 = pd.read_csv(r08.RES / "e2_ic_por_estacion.csv").set_index("comparacion").loc["H1"]
    d20, _ = daily("2020-2025")
    m = rows_ci(d20, [(HGB, AHC)], "rmse", "2020-2025")[0]
    out["estacion_reproduce_E2_08"] = bool(abs(e2.ic95_cluster_estacion_lo - m["ic_estacion_boot_lo"]) < 1e-5
                                           and abs(e2.ic95_jackknife_hi - m["ic_jackknife_hi"]) < 1e-5)
    # PM_VIENTO 2020-2025 = E4.7 del 08
    p = pd.read_csv(r08.RES / "e4_7_pm_viento.csv").set_index("fuente").loc[PMV]
    out["PMV_reproduce_E4_7_08"] = bool(abs(p.rmse - lc.metrics(d20[PMV], d20.pm)["rmse"]) < 1e-5)
    # AHC recalculado = publicado (se comprueba en daily())
    out["AHC_recalculado_igual"] = True
    return out


# ===================================================================================== main
def main():
    RES.mkdir(parents=True, exist_ok=True)
    ctrl = controls()
    if not all(ctrl.values()):
        raise SystemExit(f"control fallido: {ctrl}")
    f = "%.6f"
    w = lambda df, n: df.to_csv(RES / n, index=False, float_format=f)  # noqa: E731
    c9, l9 = e9()
    w(c9, "e9_2026_ic_por_estacion.csv")
    w(l9, "e9_abr_sep_mae_ic.csv")
    c11, l11, k11 = e11()
    w(c11, "e11_comparaciones.csv")
    w(l11, "e11_metricas.csv")
    w(k11, "e11_coeficientes.csv")
    t12 = e12()
    w(t12, "e12_sesgo_anio_estacion.csv")
    pd.DataFrame([{"ciclo": c, "fecha": d} for c, d in IFS_CYCLES]).to_csv(RES / "e12_ciclos_ifs.csv", index=False)
    e12_figure(t12, HERE / "figures/e12_sesgo_anio.png")
    c16, p16, s16 = e16()
    w(c16, "e16_comparaciones.csv")
    w(p16, "e16_por_estacion.csv")
    w(s16, "e16_signos.csv")
    rs, rp, rx = e16_riego()
    w(rs, "e16_riego_resumen.csv")
    w(rp, "e16_riego_pares_bloques.csv")
    w(rx, "e16_riego_ic_por_estacion.csv")
    w(e17(), "e17_media_ic_por_estacion.csv")
    c18, l18 = e18()
    w(c18, "e18_ridge_comparaciones.csv")
    w(l18, "e18_ridge_metricas.csv")
    w(e19(), "e19_skill_climatologia.csv")
    w(e20(), "e20_distancias.csv")
    g12 = t12[t12.station_code == "todas"]
    interp = {"post_hoc": True, "criterios": "config/thresholds_v8_1.json",
              "regla_2_empates_con_HGB": rule2(c11, c16),
              "regla_3_global": {r.fuente: {"saltos_mayor_0_1": g12[(g12.fuente == r.fuente) & g12.salto_mayor_0_1].anio.tolist(),
                                            "cambios_signo": g12[(g12.fuente == r.fuente) & g12.cambio_signo].anio.tolist()}
                                 for r in g12.drop_duplicates("fuente").itertuples()},
              "regla_3_estaciones_con_salto_HGB": sorted(t12[(t12.fuente == HGB) & (t12.station_code != "todas")
                                                             & t12.salto_mayor_0_1].station_code.unique().tolist()),
              "ifs": {"ciclos": IFS_CYCLES, "fuentes": IFS_FUENTES}, "regla": THR["interpretation_rule"]}
    (RES / "interpretation.json").write_text(json.dumps(interp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    import sklearn
    code = [HERE / "run.py", STUDIES / "08_robustez_comunicacion/run.py"]
    man = {"study": "08.1", "post_hoc": True, "controles": ctrl,
           "codigo_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in code},
           "entradas_08_sha256": {p.name: sha256(p) for p in sorted((r08.RES).glob("*.csv"))},
           "celdas_ridge_2026": {p.name: sha256(p) for p in sorted(CELLS.glob("*.json.gz"))},
           "salidas_sha256": {p.name: sha256(p) for p in sorted(RES.glob("*.csv"))},
           "env": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                   "scikit-learn": sklearn.__version__}}
    (RES / "run_manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("controles:", ctrl)
    print(json.dumps(interp["regla_2_empates_con_HGB"], indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["fit", "report"])
    a = ap.parse_args()
    cmd_fit() if a.stage == "fit" else main()
