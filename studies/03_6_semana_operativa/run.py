"""Estudio 03.6 (L25): la ET0 semanal operativa con las latencias reales de SIAR (config/thresholds_v3_6.json).

Escrito el 09-12-2026, ANTES de mirar ninguna latencia de O1 (Josep: "preparar y esperar"). Se ejecuta cuando O1
tenga >= 28 dias validos (~29-12-2026):

    python3 tools/siar_latency_probe.py analyze          # O1 -> studies/03_5_confirmacion_2026/results/o1/
    python3 studies/03_6_semana_operativa/run.py         # 03.6 -> studies/03_6_semana_operativa/results/

Que hace (todo fijado en el JSON; lo que el JSON no dice se anota como "decision de implementacion"):
- Disponibilidad. Para cada estacion s, retraso k (dias desde d hasta el momento del calculo) y hora T, la proporcion
  de dias de O1 en que el dato de d estaba completo a las T de d+k (columnas disp_d{k}_{T}h de latencia_por_dia.csv;
  "sin_determinar" cuenta como no, como en O1). Decision de implementacion: los dias "fuera_de_ventana" (la captura
  acabo antes de saberse) no cuentan en la proporcion de ese retraso: son dias censurados, no dias sin dato.
- Semana: lunes-domingo; se calcula el lunes siguiente a la hora T, asi que el dia d tiene retraso k = 7 - weekday(d)
  (domingo k = 1, lunes k = 7). "Ayer": el dia d se calcula en d+1 a la hora T (k = 1).
- Regla principal (90 %): s entra en la IDW del dia d si su proporcion para (k, T) es >= 0,90.
  Sensibilidad (Monte Carlo, 1.000 sorteos, semilla 20261126): para cada sorteo, estacion y dia d se sortea un dia
  de O1 de esa estacion (entre los validos para el retraso k) y se usa su disponibilidad. Un mismo dia sorteado sirve
  para las cuatro horas T, asi que la disponibilidad nunca empeora al retrasar la hora.
- Metodos: HGB_S0; MEDIA_IDEAL = 0,5 HGB-S0 + 0,5 IDW con toda la red (la de los estudios, se comprueba que coincide);
  MEDIA_OPER_T = 0,5 HGB-S0 + 0,5 IDW (p = 2) de las estaciones de entrenamiento con PM valida ese dia y disponibles a
  la hora T; si no hay ninguna, HGB-S0.
- Semanas y cohorte: las del 05.1 (studies/05_1_lluvia_kc_dual/semanal.py, F1, 7 dias en la cohorte con todas las
  fuentes). MAE semanal en % = MAE de la suma / suma media de la PM (metrica de referencia).
- IC: bootstrap de bloques estacion-anio (2020-2025) y estacion-mes (2026, descriptivo, como el 03.5 y el 05.1),
  2.000 replicas, semilla 20261126. Margen de H36.2: 5 % de la suma semanal media de la PM; TOST con IC 90 %.
- Informativo: el "ayer" diario, MAE por estacion (IB08), y una variante con la disponibilidad del mismo dia de la
  semana (O1 da unos 4 dias por dia de la semana: solo orienta).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CFG = json.loads((ROOT / "config/thresholds_v3_6.json").read_text(encoding="utf-8"))
O1_DAYS = ROOT / "studies/03_5_confirmacion_2026/results/o1/latencia_por_dia.csv"
O1_SUMMARY = ROOT / "studies/03_5_confirmacion_2026/results/o1/o1_resumen.json"
RESULTS = HERE / "results"
STATIONS = ["IB01", "IB02", "IB03", "IB04", "IB05", "IB06", "IB08", "IB10", "IB11"]
HOURS = CFG["simulation"]["hours_local"]
LAGS = list(range(1, 8))
THRESH = 0.90
N_MC, NBOOT, SEED = 1000, 2000, 20261126
MIN_O1_DAYS = 28
MARGIN_FRAC = 0.05
H_MAIN = 8
AYER_MIN_FRAC = 0.50
POWER = 2.0
COLS = {"2020-2025": dict(hgb="S0|HGB", idw="PM_IDW_estaciones_entrenamiento_mismo_dia", media="media_S0"),
        "2026": dict(hgb="HGB-S0", idw="PM_IDW_mismo_dia", media="media_S0")}


# ------------------------------------------------------------------ O1 -> disponibilidad
def availability_table(o1):
    """o1: latencia_por_dia.csv. Devuelve {(s, k): matriz bool (dias validos x horas)} y {(s, k): weekdays}."""
    tab, wds = {}, {}
    for s, g in o1.groupby("estacion"):
        wd = pd.to_datetime(g["fecha"]).dt.weekday.to_numpy()
        for k in LAGS:
            cols = [f"disp_d{k}_{h:02d}h" for h in HOURS]
            v = g[cols].to_numpy(dtype=str)
            ok = ~(v == "fuera_de_ventana").any(axis=1)
            tab[(s, k)] = v[ok] == "si"
            wds[(s, k)] = wd[ok]
    return tab, wds


def rule90(tab, thresh=THRESH):
    """{(s, k): array bool por hora}: disponible si lo estuvo en >= 90 % de los dias de O1."""
    return {key: (m.mean(axis=0) >= thresh) if len(m) else np.zeros(len(HOURS), bool) for key, m in tab.items()}


def o1_valid_dates(o1):
    return int(o1["fecha"].nunique())


# ------------------------------------------------------------------ red e IDW
def pm_pool(ref_files):
    """PM_FAO56_V1 de las 9 estaciones (target_ok: finita y >= 0, como el 03.2), fechas x estaciones."""
    ref = pd.concat([pd.read_csv(p, usecols=["station_code", "date", "ET0_PM_FAO56_V1"]) for p in ref_files])
    ref = ref[ref.station_code.isin(STATIONS)]
    pm = ref["ET0_PM_FAO56_V1"]
    ref = ref[pm.notna() & np.isfinite(pm) & (pm >= 0)]
    return ref.pivot(index="date", columns="station_code", values="ET0_PM_FAO56_V1").reindex(columns=STATIONS)


def weight_matrix(dist, power=POWER):
    """W[t, s] = 1 / d(t, s)^p, 0 en la diagonal (LOSO: la estacion evaluada nunca entra en su IDW)."""
    W = np.zeros((len(STATIONS), len(STATIONS)))
    for i, t in enumerate(STATIONS):
        for j, s in enumerate(STATIONS):
            if i != j:
                W[i, j] = 1.0 / dist[(t, s)] ** power
    return W


def idw_masked(P, M, W):
    """P: PM (dias x estaciones, NaN si no hay); M: disponible (bool, mismo tamanio). Devuelve IDW (dias x
    estacion evaluada), NaN si no queda ninguna estacion."""
    ok = np.isfinite(P) & M
    num = np.where(ok, P, 0.0) @ W.T
    den = ok.astype(float) @ W.T
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / den, np.nan)


# ------------------------------------------------------------------ datos de los estudios
def _load(name, path):
    import importlib.util
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def daily_frames():
    """Filas diarias F1 de 2020-2025 (03.2/03.3) y 2026 (03.5), con la cohorte de semanas del 05.1."""
    sys.path.insert(0, str(ROOT / "studies/05_balance_hidrico"))
    S = _load("semanal", ROOT / "studies/05_1_lluvia_kc_dual/semanal.py")
    out = {}
    for label, (d, src) in (("2020-2025", S.daily_2020_2025()), ("2026", S.daily_2026())):
        d = d[d.scheme == "F1_loso"].dropna(subset=["pm"] + src)
        c = COLS[label]
        out[label] = d[["station_code", "date", "pm", c["hgb"], c["idw"], c["media"]]].rename(
            columns={c["hgb"]: "hgb", c["idw"]: "idw_estudio", c["media"]: "media_estudio"}).reset_index(drop=True)
    return out


# ------------------------------------------------------------------ simulacion
def setup(daily, P_frame):
    """Indices de la fila diaria en la matriz de la red y retraso k de cada fecha de la red."""
    dates = P_frame.index.to_numpy()
    di = pd.Index(dates).get_indexer(daily["date"])
    assert (di >= 0).all(), "fechas de la cohorte sin fila en la referencia"
    si = pd.Index(STATIONS).get_indexer(daily["station_code"])
    wd = pd.to_datetime(pd.Series(dates)).dt.weekday.to_numpy()
    return di, si, 7 - wd, wd


def mask_rule(avail, lag_of_date, hour_idx, ndates, fixed_lag=None):
    M = np.zeros((ndates, len(STATIONS)), bool)
    for j, s in enumerate(STATIONS):
        for k in LAGS:
            on = avail.get((s, k), np.zeros(len(HOURS), bool))[hour_idx]
            if fixed_lag is None:
                M[lag_of_date == k, j] = on
            elif k == fixed_lag:
                M[:, j] = on
    return M


def mask_rule_dow(tab, wds, lag_of_date, wd_of_date, hour_idx, ndates, fixed_lag=None):
    """Informativo: proporcion calculada solo con los dias de O1 del mismo dia de la semana que d."""
    M = np.zeros((ndates, len(STATIONS)), bool)
    for j, s in enumerate(STATIONS):
        for w in range(7):
            k = (7 - w) if fixed_lag is None else fixed_lag
            m, ww = tab.get((s, k), np.zeros((0, len(HOURS)), bool)), wds.get((s, k), np.zeros(0, int))
            sel = m[ww == w]
            on = bool(sel[:, hour_idx].mean() >= THRESH) if len(sel) else False
            M[wd_of_date == w, j] = on
    return M


def mc_masks(tab, lag_of_date, ndates, rng, fixed_lag=None):
    """Un sorteo: dias x estaciones x horas (bool)."""
    M = np.zeros((ndates, len(STATIONS), len(HOURS)), bool)
    for j, s in enumerate(STATIONS):
        for k in LAGS:
            rows = np.flatnonzero(lag_of_date == k) if fixed_lag is None else (
                np.arange(ndates) if k == fixed_lag else np.zeros(0, int))
            m = tab.get((s, k))
            if len(rows) == 0 or m is None or len(m) == 0:
                continue
            M[rows, j, :] = m[rng.integers(0, len(m), size=len(rows))]
    return M


def oper_series(daily, di, si, idw_all):
    v = idw_all[di, si]
    return np.where(np.isfinite(v), 0.5 * daily["hgb"].to_numpy() + 0.5 * v, daily["hgb"].to_numpy()), np.isfinite(v)


def weekly(daily, series):
    """Sumas lunes-domingo (solo semanas con los 7 dias). series: {nombre: array diario}."""
    t = pd.to_datetime(daily["date"])
    key = (t - pd.to_timedelta(t.dt.weekday, unit="D")).dt.strftime("%Y-%m-%d")
    d = pd.DataFrame({"station_code": daily["station_code"].to_numpy(), "semana": key.to_numpy(),
                      "pm": daily["pm"].to_numpy(), **series})
    g = d.groupby(["station_code", "semana"])
    s = g.sum()
    s = s[g.size() == 7].reset_index()
    return s


def mae_pct(s, col):
    return 100 * float((s[col] - s["pm"]).abs().mean()) / float(s["pm"].mean())


def boot_weights(s, label):
    key = s["semana"].str[:4] if label == "2020-2025" else s["semana"].str[:7]
    block = (s["station_code"] + "_" + key).to_numpy()
    ub, inv = np.unique(block, return_inverse=True)
    rng = np.random.default_rng(SEED)
    counts = np.stack([np.bincount(d, minlength=len(ub)) for d in rng.integers(0, len(ub), size=(NBOOT, len(ub)))])
    return counts[:, inv].astype(float), len(ub)


def paired(s, w, a, b):
    """Diferencia de MAE semanal (a - b) en mm y en puntos de %, con IC 95 % y 90 %."""
    pm = float(s["pm"].mean())
    fa, fb = (s[a] - s["pm"]).abs().to_numpy(), (s[b] - s["pm"]).abs().to_numpy()
    pt = fa.mean() - fb.mean()
    bs = (w @ fa - w @ fb) / w.sum(axis=1)
    lo95, hi95, lo90, hi90 = np.percentile(bs, [2.5, 97.5, 5, 95])
    return dict(a=a, b=b, dif_mm=pt, ic95_lo_mm=lo95, ic95_hi_mm=hi95, ic90_lo_mm=lo90, ic90_hi_mm=hi90,
                dif_pts=100 * pt / pm, ic95_lo_pts=100 * lo95 / pm, ic95_hi_pts=100 * hi95 / pm,
                ic90_lo_pts=100 * lo90 / pm, ic90_hi_pts=100 * hi90 / pm)


def simulate(daily, P_frame, W, tab, wds, label, n_mc=N_MC):
    """Devuelve (tablas por metodo, IC pareados, Monte Carlo, ayer, por estacion) para un periodo."""
    P = P_frame.to_numpy(dtype=float)
    di, si, lag, wd = setup(daily, P_frame)
    nd = len(P)
    full = idw_masked(P, np.ones_like(P, bool), W)[di, si]
    ok = np.isfinite(daily["idw_estudio"].to_numpy())
    assert np.allclose(full[ok], daily["idw_estudio"].to_numpy()[ok], rtol=0, atol=1e-5), "IDW distinta del estudio"  # CSV con 5 decimales
    hgb = daily["hgb"].to_numpy()
    series = {"HGB_S0": hgb, "MEDIA_IDEAL": 0.5 * hgb + 0.5 * full}
    me = daily["media_estudio"].to_numpy()
    assert np.allclose(series["MEDIA_IDEAL"][np.isfinite(me)], me[np.isfinite(me)], atol=1e-4), "media distinta"
    avail = rule90(tab)
    cover, ayer_series, ayer_cover = {}, {}, {}
    for h_i, h in enumerate(HOURS):
        x, c = oper_series(daily, di, si, idw_masked(P, mask_rule(avail, lag, h_i, nd), W))
        series[f"MEDIA_OPER_{h:02d}"], cover[h] = x, c
        x, c = oper_series(daily, di, si, idw_masked(P, mask_rule_dow(tab, wds, lag, wd, h_i, nd), W))
        series[f"MEDIA_OPER_{h:02d}_mismo_dia_semana"] = x
        x, c = oper_series(daily, di, si, idw_masked(P, mask_rule(avail, lag, h_i, nd, fixed_lag=1), W))
        ayer_series[f"AYER_OPER_{h:02d}"], ayer_cover[h] = x, c
    s = weekly(daily, series)
    pm_mean = float(s["pm"].mean())
    w, nblocks = boot_weights(s, label)
    metodos = []
    for col in series:
        e = s[col] - s["pm"]
        metodos.append(dict(datos=label, metodo=col, n_semanas=len(s), suma_media_pm_mm=pm_mean,
                            mae_mm=float(e.abs().mean()), mae_pct=mae_pct(s, col),
                            rmse_mm=float(np.sqrt((e ** 2).mean())), sesgo_mm=float(e.mean())))
    pares = []
    for h in HOURS:
        for b in ("HGB_S0", "MEDIA_IDEAL"):
            pares.append(dict(datos=label, n_bloques=nblocks, **paired(s, w, f"MEDIA_OPER_{h:02d}", b)))
    pares.append(dict(datos=label, n_bloques=nblocks, **paired(s, w, "MEDIA_IDEAL", "HGB_S0")))
    # Monte Carlo (sumas semanales con indices precalculados: mismas semanas que weekly())
    t = pd.to_datetime(daily["date"])
    wkey = daily["station_code"].to_numpy() + "_" + (t - pd.to_timedelta(t.dt.weekday, unit="D")).dt.strftime(
        "%Y-%m-%d").to_numpy()
    uk, gid = np.unique(wkey, return_inverse=True)
    full_week = np.bincount(gid, minlength=len(uk)) == 7
    pm_w = np.bincount(gid, weights=daily["pm"].to_numpy(), minlength=len(uk))[full_week]
    assert full_week.sum() == len(s)

    def mae_week(x):
        xs = np.bincount(gid, weights=x, minlength=len(uk))[full_week]
        return 100 * float(np.abs(xs - pm_w).mean()) / float(pm_w.mean())

    rng = np.random.default_rng(SEED)
    mc = []
    for r in range(n_mc):
        Mw = mc_masks(tab, lag, nd, rng)
        Ma = mc_masks(tab, lag, nd, rng, fixed_lag=1)
        for h_i, h in enumerate(HOURS):
            xw, _ = oper_series(daily, di, si, idw_masked(P, Mw[:, :, h_i], W))
            xa, _ = oper_series(daily, di, si, idw_masked(P, Ma[:, :, h_i], W))
            mc.append(dict(datos=label, sorteo=r, hora=h, mae_pct_semana=mae_week(xw),
                           mae_diario_mm_ayer=float(np.abs(xa - daily["pm"].to_numpy()).mean())))
    mc = pd.DataFrame(mc)
    # ayer (diario)
    pmd = daily["pm"].to_numpy()
    ayer = []
    for name, x in [("HGB_S0", hgb), ("MEDIA_IDEAL", series["MEDIA_IDEAL"])] + list(ayer_series.items()):
        e = x - pmd
        h = int(name[-2:]) if name.startswith("AYER") else None
        ayer.append(dict(datos=label, metodo=name, n_dias=len(e), mae_mm=float(np.abs(e).mean()),
                         mae_pct=100 * float(np.abs(e).mean()) / float(pmd.mean()),
                         rmse_mm=float(np.sqrt((e ** 2).mean())),
                         frac_dias_con_idw=float(ayer_cover[h].mean()) if h is not None else 1.0))
    # por estacion (informativo)
    est = []
    for st, g in s.groupby("station_code"):
        for col in ("HGB_S0", "MEDIA_IDEAL", f"MEDIA_OPER_{H_MAIN:02d}"):
            e = g[col] - g["pm"]
            est.append(dict(datos=label, estacion=st, metodo=col, n_semanas=len(g),
                            mae_pct=100 * float(e.abs().mean()) / float(g["pm"].mean()),
                            sesgo_pct=100 * float(e.mean()) / float(g["pm"].mean())))
    cob = [dict(datos=label, hora=h, frac_dias_con_idw_semana=float(cover[h].mean())) for h in HOURS]
    return dict(metodos=metodos, pares=pares, mc=mc, ayer=ayer, estaciones=est, cobertura=cob,
                margen_mm=MARGIN_FRAC * pm_mean, suma_media_pm_mm=pm_mean)


# ------------------------------------------------------------------ interpretacion (regla del JSON)
def interpret(res, o1_summary):
    p = pd.DataFrame(res["2020-2025"]["pares"])
    m = res["2020-2025"]["margen_mm"]
    h1 = p[(p.a == f"MEDIA_OPER_{H_MAIN:02d}") & (p.b == "HGB_S0")].iloc[0]
    h36_1 = bool(h1.ic95_hi_mm < 0)
    tost = {}
    for h in HOURS:
        r = p[(p.a == f"MEDIA_OPER_{h:02d}") & (p.b == "MEDIA_IDEAL")].iloc[0]
        tost[h] = bool(r.ic90_lo_mm > -m and r.ic90_hi_mm < m)
    hora = next((h for h in HOURS if tost[h]), 12)
    p26 = pd.DataFrame(res["2026"]["pares"])
    c26 = p26[(p26.a == f"MEDIA_OPER_{H_MAIN:02d}") & (p26.b == "HGB_S0")].iloc[0]
    lect = (o1_summary or {}).get("lectura") or {}
    lag1 = (o1_summary or {}).get("ayer_por_dia", {})
    return {
        "H36_1": dict(se_cumple=h36_1, dif_pts=float(h1.dif_pts), ic95_pts=[float(h1.ic95_lo_pts),
                                                                         float(h1.ic95_hi_pts)],
                      confirmacion_2026_descriptiva=dict(dif_pts=float(c26.dif_pts),
                                                         ic95_pts=[float(c26.ic95_lo_pts), float(c26.ic95_hi_pts)])),
        "H36_2": {f"{h:02d}h": tost[h] for h in HOURS} | {"margen_mm": m,
                                                          "margen_pts": 100 * MARGIN_FRAC},
        "semana_pasada": ("media operativa (0,5 HGB-S0 + 0,5 IDW de las estaciones publicadas)" if h36_1
                          else "HGB-S0 solo (no depende de SIAR)"),
        "hora_calculo_lunes": f"{hora:02d}:00" if h36_1 else None,
        "ayer": dict(regla="si a las 08 hay < 50 % de estaciones con el dia de ayer, HGB-S0 para ayer y se sustituye "
                           "cuando llegue el dato (regla en vivo de la web)", **lag1),
        "recalcular_si_siar_revisa": lect.get("recalcular_semana_si_siar_revisa"),
        "nota": "Nada de esto cambia los resultados de los estudios anteriores (regla 4).",
    }


def ayer_by_day(o1, hour=H_MAIN):
    """Para cada dia d de O1: fraccion de las 9 estaciones con el dato de d completo a las HH de d+1."""
    col = f"disponible_{hour:02d}h"
    g = o1.groupby("fecha")[col].apply(lambda v: (v == "si").sum() / len(STATIONS))
    return dict(n_dias=int(len(g)), dias_con_menos_del_50pct=int((g < AYER_MIN_FRAC).sum()),
                frac_dias_con_menos_del_50pct=float((g < AYER_MIN_FRAC).mean()) if len(g) else None,
                mediana_frac_estaciones=float(g.median()) if len(g) else None)


def run(o1_days=O1_DAYS, o1_summary=O1_SUMMARY, out=RESULTS, n_mc=N_MC, allow_short=False):
    o1 = pd.read_csv(o1_days, dtype=str)
    nvalid = o1_valid_dates(o1)
    if nvalid < MIN_O1_DAYS and not allow_short:
        raise SystemExit(f"O1 tiene {nvalid} dias validos (< {MIN_O1_DAYS}): no se ejecuta (thresholds_v3_6.json)")
    tab, wds = availability_table(o1)
    summary = json.loads(Path(o1_summary).read_text(encoding="utf-8")) if Path(o1_summary).exists() else {}
    summary["ayer_por_dia"] = ayer_by_day(o1)
    sys.path.insert(0, str(ROOT / "studies/03_2_loso_openmeteo_ml"))
    lc = _load("loso_common", ROOT / "studies/03_2_loso_openmeteo_ml/loso_common.py")
    W = weight_matrix(lc.distances())
    P = {"2020-2025": pm_pool([ROOT / "data/reference/reference_2020_2025.csv"]),
         "2026": pm_pool([ROOT / "data/reference/reference_2026.csv"])}
    res = {label: simulate(d, P[label], W, tab, wds, label, n_mc=n_mc) for label, d in daily_frames().items()}
    write(res, summary, out, nvalid)
    return res


def write(res, summary, out, nvalid):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for key in ("metodos", "pares", "ayer", "estaciones", "cobertura"):
        pd.concat([pd.DataFrame(r[key]) for r in res.values()]).to_csv(out / f"{key}.csv", index=False,
                                                                       float_format="%.4f")
    mc = pd.concat([r["mc"] for r in res.values()])
    mc.to_csv(out / "montecarlo.csv.gz", index=False, float_format="%.4f")
    mcs = mc.groupby(["datos", "hora"]).agg(
        mae_pct_semana_media=("mae_pct_semana", "mean"), mae_pct_semana_p2_5=("mae_pct_semana", lambda v: v.quantile(.025)),
        mae_pct_semana_p97_5=("mae_pct_semana", lambda v: v.quantile(.975)),
        mae_diario_mm_ayer_media=("mae_diario_mm_ayer", "mean")).reset_index()
    mcs.to_csv(out / "montecarlo_resumen.csv", index=False, float_format="%.4f")
    interp = interpret(res, summary)
    interp["o1_dias_validos"] = nvalid
    interp["config"] = "config/thresholds_v3_6.json"
    (out / "interpretation.json").write_text(json.dumps(interp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(interp, indent=2, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n-mc", type=int, default=N_MC)
    a = ap.parse_args(argv)
    run(n_mc=a.n_mc)


if __name__ == "__main__":
    main()
