"""Estudio 05.2: la lluvia de una finca sin pluviometro (Baleares).

Especificacion: config/thresholds_v5_2.json + adenda config/thresholds_v5_2_1.json. Reutiliza (importa, no copia) el
balance del 05 (studies/05_balance_hidrico/balance.py), su bootstrap (report.py) y la IDW del 05.1
(studies/05_1_lluvia_kc_dual/lluvia.py). Sin ANN. Solo esquema F1 (LOSO).

Reglas de calculo fijadas ANTES de ver ningun resultado (tambien en el README, seccion «Calculo»):
- Verdad: lluvia SIAR diaria de la estacion; cohorte del 05.1 (en_cohorte, F1) en 2020-2025 y la del 03.5 en 2026.
- LOSO: ninguna fuente de pluviometros usa la estacion evaluada ni los pluviometros AEMET a < 2 km de ella.
- AEMET: 'Ip' = 0 mm; 'Acum' o vacio = sin dato; el dia 07-07 se asigna al dia en que empieza.
- R1: pluviometro SIAR mas cercano con dato ese dia. R2/R3/R4: IDW potencia 2 de los que tienen dato ese dia.
- R6a: factor semanal = suma de pluviometros (SIAR de entrenamiento + AEMET permitidos) a <= 50 km / suma de R6 en
  sus celdas, sobre los pares pluviometro-dia con ambos datos de esa semana; factor 1 si esa suma de R6 < 1 mm o no hay pares.
- Semana: lunes-domingo con los 7 dias en la cohorte y con verdad y fuente. Cada fuente se evalua en sus semanas; las
  comparaciones pareadas, solo en las semanas comunes a las fuentes comparadas (adenda 1, punto 3).
- R8: la de menor MAE semanal en 2020-2022 entre R3, R4, R6, R6a y R7 (las disponibles), en las semanas comunes a todas.
- H52.1 y H52.2 en 2020-2025; H52.3 en 2023-2025 (R8 no se elige con esos anios); 2026, confirmacion descriptiva.
- Balance: el del 05 (Kc simple, 6 cultivos, 2 suelos) con ET0 HGB-S0 (F1) y cada lluvia; referencia: PM y lluvia SIAR
  (relleno del 05). Huecos de una fuente: se rellenan con R2 y se cuentan; el anio-estacion con > 18 dias rellenos
  queda fuera para esa fuente. Unidades validas como en el 05 (<= 36 dias fuera de la cohorte). H52.3 con franco_arenoso.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "studies/05_balance_hidrico"))
sys.path.insert(0, str(ROOT / "studies/05_1_lluvia_kc_dual"))
import balance as B  # noqa: E402
import lluvia as L  # noqa: E402


def _load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R05 = _load("report_05", ROOT / "studies/05_balance_hidrico/report.py")  # bootstrap y MAX_MISSING del 05

RAW = ROOT / "data/raw_052"
RESULTS = HERE / "results"
RAIN_SIAR_2026 = ROOT / "data/reference/siar_lluvia_2026.csv"
REF_2026 = ROOT / "data/reference/reference_2026.csv"
PRED_2026 = ROOT / "studies/03_5_confirmacion_2026/results/predictions_2026.csv.gz"
COHORT_0520 = ROOT / "studies/05_1_lluvia_kc_dual/results/rain_daily.csv.gz"
START, END = "2020-01-01", "2026-10-31"
EXCL_KM, RADIUS_KM, R6A_MIN = 2.0, 50.0, 1.0
MAX_FILLED = 18
SOIL = "franco_arenoso"
CANDIDATES = ["R3", "R4", "R6", "R6a", "R7"]
DAY_00_24 = ["R0", "R1", "R2", "R5", "R6", "R6a", "R7"]
SOURCES = ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R6a", "R7"]


# ------------------------------------------------------------------------------------------- datos
def calendar():
    return pd.Index(pd.date_range(START, END).strftime("%Y-%m-%d"), name="date")


def siar_positions():
    return L_pos(pd.read_csv(B.STATIONS), "station_code", "latitude_deg", "longitude_deg_derived")


def L_pos(df, k, la, lo):
    return {r[k]: (float(r[la]), float(r[lo])) for _, r in df.iterrows()}


def aemet_value(v):
    if v in (None, "", "Acum", "Varias"):
        return np.nan
    if v == "Ip":
        return 0.0
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return np.nan


def load_aemet(cal):
    import gzip
    inv = json.loads((RAW / "aemet/inventario_baleares.json").read_text(encoding="utf-8"))

    def dms(s):
        v = int(s[:-5]) + int(s[-5:-3]) / 60 + int(s[-3:-1]) / 3600
        return -v if s[-1] in "WS" else v
    pos = {e["indicativo"]: (dms(e["latitud"]), dms(e["longitud"])) for e in inv}
    cols = {}
    for code in pos:
        rows = json.loads(gzip.decompress((RAW / f"aemet/diarios_{code}.json.gz").read_bytes()))
        s = pd.Series({r["fecha"]: aemet_value(r.get("prec")) for r in rows}, dtype=float)
        cols[code] = s.reindex(cal)
    return pd.DataFrame(cols, index=cal), pos


def load_siar(cal):
    a = pd.read_csv(B.RAIN_SIAR)
    b = pd.read_csv(RAIN_SIAR_2026)
    return pd.concat([a, b]).pivot(index="date", columns="station_code", values="precip_mm").reindex(cal)


def load_om(cal):
    a = pd.read_csv(B.RAIN_OM)
    a = a[a.date >= START][["station_code", "date", "precip_mm"]]
    b = pd.read_csv(RAW / "openmeteo/om_lluvia_2026.csv.gz")
    return pd.concat([a, b]).pivot(index="date", columns="station_code", values="precip_mm").reindex(cal)


def load_points(path, col="point"):
    if not Path(path).exists():
        return None
    d = pd.read_csv(path)
    return d.pivot_table(index="date", columns=col, values="precip_mm", aggfunc="first")


def load_euradclim():
    """EURADCLIM v3 trae acumulados de 24 h moviles cada hora: dia D = la ventana que empieza en D 00:00 UTC
    (00:05 por el desfase de ODYSSEY)."""
    path = RAW / "euradclim/euradclim_daily.csv.gz"
    if not path.exists():
        return None
    d = pd.read_csv(path)
    v = d.ventana_utc.astype(str)
    d = d[v.str[8:14].isin(["000500", "000000"])].copy()
    d["date"] = pd.to_datetime(v[d.index].str[:8]).dt.strftime("%Y-%m-%d")
    return d.pivot_table(index="date", columns="point", values="precip_mm", aggfunc="first")


def load_imerg():
    fs = sorted((RAW / "imerg").glob("imerg_daily*.csv.gz"))
    if not fs:
        return None
    d = pd.concat(pd.read_csv(f) for f in fs).drop_duplicates(["point", "date"])
    return d.pivot_table(index="date", columns="point", values="precip_mm", aggfunc="first")


def load_opera(cal):
    fs = sorted((RAW / "opera").glob("opera_daily_*.csv.gz"))
    if not fs:
        return None
    d = pd.concat(pd.read_csv(f) for f in fs)
    return d.pivot_table(index="date", columns="point", values="precip_mm", aggfunc="first").reindex(cal)


def cohort(cal, stations):
    c = pd.read_csv(COHORT_0520, usecols=["scheme", "station_code", "date", "en_cohorte"])
    c = c[c.scheme == "F1_loso"]
    w = c.pivot(index="date", columns="station_code", values="en_cohorte")
    p = pd.read_csv(PRED_2026, usecols=["scheme", "station_code", "date", "en_cohorte"])
    p = p[(p.scheme == "F1_loso") & p.en_cohorte.astype(bool)]
    w26 = p.assign(v=True).pivot(index="date", columns="station_code", values="v")
    return pd.concat([w, w26]).reindex(cal)[stations].fillna(False).astype(bool)


# -------------------------------------------------------------------------------------- fuentes
def build_sources(cal):
    """Tabla diaria larga (station_code, date, verdad, en_cohorte, R0..R7) y exclusiones por estacion."""
    pos = siar_positions()
    stations = sorted(pos)
    siar = load_siar(cal)
    aem, apos = load_aemet(cal)
    om = load_om(cal)
    opera = load_opera(cal)
    eur = load_euradclim()
    imerg = load_imerg()
    coh = cohort(cal, stations)
    allpos = {**pos, **apos}
    frames, excl = [], {}
    for st in stations:
        others = [s for s in stations if s != st]
        near = [a for a in apos if L.haversine(pos[st], apos[a]) < EXCL_KM]
        aok = [a for a in apos if a not in near]
        excl[st] = near
        out = pd.DataFrame(index=cal)
        out["station_code"] = st
        out["en_cohorte"] = coh[st].to_numpy()
        out["verdad"] = siar[st]
        out["R0"] = om[st]
        order = sorted(others, key=lambda o: L.haversine(pos[st], pos[o]))
        r1 = pd.Series(np.nan, index=cal)
        for o in order:
            r1 = r1.fillna(siar[o])
        out["R1"] = r1
        sv = {s: siar[s].to_numpy() for s in others}
        av = {a: aem[a].to_numpy() for a in aok}
        out["R2"] = L.idw_series(pos[st], sv, pos)
        out["R3"] = L.idw_series(pos[st], av, apos)
        out["R4"] = L.idw_series(pos[st], {**sv, **av}, allpos)
        out["R5"] = eur[st].reindex(cal) if eur is not None and st in eur else np.nan
        if opera is not None:
            out["R6"] = opera[st] if st in opera else np.nan
            gauges = [g for g in others + aok if L.haversine(pos[st], allpos[g]) <= RADIUS_KM and g in opera]
            gv = pd.DataFrame({g: (siar[g] if g in siar else aem[g]) for g in gauges}, index=cal)
            rv = opera[gauges].reindex(cal)
            both = gv.notna() & rv.notna()
            wk = week_key(pd.Series(cal, index=cal))
            num = gv.where(both).sum(axis=1).groupby(wk).transform("sum")
            den = rv.where(both).sum(axis=1).groupby(wk).transform("sum")
            fac = (num / den).where(den >= R6A_MIN, 1.0).fillna(1.0)
            out["R6a"] = out["R6"] * fac
            out["factor_R6a"] = fac
            out["n_pluvios_R6a"] = len(gauges)
        else:
            out["R6"] = out["R6a"] = np.nan
        out["R7"] = imerg[st].reindex(cal) if imerg is not None and st in imerg else np.nan
        frames.append(out.reset_index())
    return pd.concat(frames, ignore_index=True), excl


def week_key(dates):
    t = pd.to_datetime(pd.Series(dates).to_numpy())
    return pd.Index((t - pd.to_timedelta(t.weekday, unit="D")).strftime("%Y-%m-%d"))


def weekly(d, src):
    """Semanas lunes-domingo completas en la cohorte con verdad; fuente con los 7 dias (si no, NaN)."""
    d = d.copy()
    d["semana"] = week_key(d["date"]).to_numpy()
    ok = d.en_cohorte & d.verdad.notna()
    rows = []
    g = d.assign(_ok=ok).groupby(["station_code", "semana"])
    base = g.agg(n_ok=("_ok", "sum"), verdad=("verdad", "sum"))
    for s in src:
        base[s] = g[s].sum(min_count=7).where(g[s].count() == 7)
    base = base[base.n_ok == 7].drop(columns="n_ok").reset_index()
    base["year"] = base.semana.str[:4].astype(int)
    return base


# -------------------------------------------------------------------------------------- metricas
def basic(err):
    return {"n": int(err.size), "mae": float(np.abs(err).mean()), "rmse": float(np.sqrt((err ** 2).mean())),
            "sesgo": float(err.mean())}


def boot_diff(blocks, a_abs, b_abs):
    """Diferencia de MAE a - b con IC95 por bootstrap de bloques estacion-anio (semilla y replicas del 05)."""
    keys = pd.Series(blocks).astype(str).to_numpy()
    uk, inv = np.unique(keys, return_inverse=True)
    sa = np.bincount(inv, weights=a_abs)
    sb = np.bincount(inv, weights=b_abs)
    n = np.bincount(inv)
    idx = R05.boot_idx(len(uk))
    diffs = (sa[idx].sum(1) - sb[idx].sum(1)) / n[idx].sum(1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return float(a_abs.mean() - b_abs.mean()), float(lo), float(hi)


def error_tables(d, w, periods):
    rows = []
    for label, (y0, y1) in periods.items():
        ww = w[(w.year >= y0) & (w.year <= y1)]
        dd = d[(d.date.str[:4].astype(int) >= y0) & (d.date.str[:4].astype(int) <= y1) & d.en_cohorte & d.verdad.notna()]
        for s in SOURCES:
            x = ww.dropna(subset=[s])
            if len(x):
                rows.append({"periodo": label, "escala": "semana", "fuente": s, **basic((x[s] - x.verdad).to_numpy()),
                             "n_estaciones": x.station_code.nunique(),
                             "sesgo_rel_pct": 100 * (x[s].sum() / x.verdad.sum() - 1)})
            if s in DAY_00_24:
                y = dd.dropna(subset=[s])
                if len(y):
                    obs, est = y.verdad >= 1.0, y[s] >= 1.0
                    rows.append({"periodo": label, "escala": "dia", "fuente": s, **basic((y[s] - y.verdad).to_numpy()),
                                 "n_estaciones": y.station_code.nunique(),
                                 "POD": float((obs & est).sum() / max(1, obs.sum())),
                                 "FAR": float((~obs & est).sum() / max(1, est.sum()))})
    return pd.DataFrame(rows)


def desgloses(w):
    """MAE y sesgo semanales 2020-2025 por estacion, isla, estacion del anio e intensidad (informativo)."""
    x = w[(w.year >= 2020) & (w.year <= 2025)].copy()
    x["isla"] = x.station_code.map({"IB01": "Ibiza", "IB11": "Formentera", "IB08": "Menorca"}).fillna("Mallorca")
    x["estacion_anio"] = x.semana.str[5:7].astype(int).map(
        lambda m: {0: "invierno", 1: "primavera", 2: "verano", 3: "otono"}[m % 12 // 3])
    x["intensidad"] = pd.cut(x.verdad, [-1, 1, 10, 30, 1e9], labels=["<=1 mm", "1-10 mm", "10-30 mm", ">30 mm"]).astype(str)
    rows = []
    for by in ("station_code", "isla", "estacion_anio", "intensidad"):
        for k, g in x.groupby(by):
            for s in SOURCES:
                q = g.dropna(subset=[s])
                if len(q):
                    rows.append({"por": by, "grupo": k, "fuente": s, **basic((q[s] - q.verdad).to_numpy())})
    return pd.DataFrame(rows)


def coverage(d, w):
    rows = []
    for st, g in w.groupby("station_code"):
        r = {"station_code": st, "semanas_verdad": len(g)}
        for s in SOURCES:
            r[s] = int(g[s].notna().sum())
        rows.append(r)
    return pd.DataFrame(rows)


def paired(w, a, b, y0, y1):
    x = w[(w.year >= y0) & (w.year <= y1)].dropna(subset=[a, b])
    ea, eb = (x[a] - x.verdad).abs().to_numpy(), (x[b] - x.verdad).abs().to_numpy()
    blocks = x.station_code + "_" + x.year.astype(str)
    dlt, lo, hi = boot_diff(blocks.to_numpy(), ea, eb)
    return {"a": a, "b": b, "periodo": f"{y0}-{y1}", "n_semanas": len(x), "mae_a": float(ea.mean()),
            "mae_b": float(eb.mean()), "delta": dlt, "ic95": [lo, hi]}


def select_r8(w):
    cands = [c for c in CANDIDATES if w[c].notna().any()]
    x = w[(w.year >= 2020) & (w.year <= 2022)].dropna(subset=cands)
    mae = {c: float((x[c] - x.verdad).abs().mean()) for c in cands}
    return min(mae, key=mae.get), mae, len(x), cands


# ---------------------------------------------------------------------------------------- balance
def et0_tables():
    """ET0 diaria (PM y HGB-S0, F1) 2020-2025 del 05 y 2026 del 03.5; fuera de la cohorte, PM de la estacion o la vecina."""
    inp = B.build_inputs()
    inp = inp[inp.scheme == "F1_loso"][["station_code", "date", "PM", "S0|HGB"]]
    p = pd.read_csv(PRED_2026, usecols=["scheme", "station_code", "date", "pm", "HGB-S0"])
    p = p[p.scheme == "F1_loso"]
    ref = pd.read_csv(REF_2026, usecols=["station_code", "date", "ET0_PM_FAO56_V1"])
    cal26 = pd.Index(pd.date_range("2026-01-01", END).strftime("%Y-%m-%d"), name="date")
    rw = ref.pivot(index="date", columns="station_code", values="ET0_PM_FAO56_V1").reindex(cal26)
    nb = B.neighbours()
    fr = []
    for st, g in p.groupby("station_code"):
        g = g.set_index("date").reindex(cal26)
        fill = B._fill_nearest(rw, st, nb[st])
        o = pd.DataFrame({"station_code": st, "PM": g["pm"].fillna(fill), "S0|HGB": g["HGB-S0"].fillna(g["pm"]).fillna(fill)},
                         index=cal26)
        fr.append(o.reset_index())
    return pd.concat([inp] + fr, ignore_index=True)


def balance_runs(d, et0, crops, soils):
    """Balance del 05 por estacion, por tramo (2020-2025 seguido; 2026 desde Dr = 0) y por lluvia."""
    nb = B.neighbours()
    siar_w = d.pivot(index="date", columns="station_code", values="verdad")
    rows = []
    for st, g in d.groupby("station_code"):
        g = g.set_index("date")
        e = et0[et0.station_code == st].set_index("date")
        ref_rain = B._fill_nearest(siar_w, st, nb[st])
        for a, b in (("2020-01-01", "2025-12-31"), ("2026-01-01", END)):
            days = B.dates_between(pd.Timestamp(a).date(), pd.Timestamp(b).date())
            ix = [x.isoformat() for x in days]
            gg, ee = g.loc[ix], e.loc[ix]
            year = pd.Series([x.year for x in days], index=ix)
            coh = gg.en_cohorte.groupby(year).sum()
            rains = {"ref": ref_rain.loc[ix].fillna(0.0)}
            filled = {"ref": pd.Series(0, index=ix)}
            for s in SOURCES:
                if gg[s].notna().sum() == 0:
                    continue
                filled[s] = gg[s].isna().astype(int)
                rains[s] = gg[s].fillna(gg["R2"]).fillna(0.0)
            for cname, crop in crops.items():
                kc, act, ini = B.kc_series(crop, days)
                for sname, soil in soils.items():
                    taw = soil["agua_disponible_mm_por_m"] * crop["Zr_m"]
                    raw = crop["p"] * taw
                    for rv, p in rains.items():
                        et_col = "PM" if rv == "ref" else "S0|HGB"
                        res = B.annual(days, B.water_balance(ee[et_col].tolist(), p.tolist(), kc, act, ini, taw, raw), act)
                        nf = filled[rv].groupby(year).sum()
                        for y, r in res.items():
                            ndays = int((year == y).sum())
                            rows.append({"station_code": st, "year": y, "rain": rv, "crop": cname, "soil": sname,
                                         "R": r["R"], "I": r["I"], "dias_fuera_cohorte": ndays - int(coh[y]),
                                         "dias_rellenos": int(nf[y])})
    u = pd.DataFrame(rows)
    ref = u[u.rain == "ref"][["station_code", "year", "crop", "soil", "R"]].rename(columns={"R": "R_ref"})
    u = u[u.rain != "ref"].merge(ref, on=["station_code", "year", "crop", "soil"])
    u["e"] = u.R / u.R_ref - 1
    u["valida"] = (u.dias_fuera_cohorte <= R05.MAX_MISSING) & (u.dias_rellenos <= MAX_FILLED) & (u.R_ref > 0)
    return u


def riego_summary(u, sources, y0, y1, soil=SOIL):
    x = u[(u.year >= y0) & (u.year <= y1) & (u.soil == soil) & u.valida & u.rain.isin(sources)]
    rows = []
    for crop, g in x.groupby("crop"):
        k = g.pivot_table(index=["station_code", "year"], columns="rain", values="e").dropna()
        r = {"crop": crop, "n": len(k)}
        for s in sources:
            r[f"mae_pct_{s}"] = 100 * float(k[s].abs().mean()) if s in k else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def riego_pairs(u, sources, y0, y1):
    """Error de riego de cada fuente frente a R0 en las unidades comunes a las dos, con IC95 por bloques estacion-anio."""
    x = u[(u.year >= y0) & (u.year <= y1) & u.valida]
    rows = []
    for (soil, crop), g in x.groupby(["soil", "crop"]):
        k = g.pivot_table(index=["station_code", "year"], columns="rain", values="e").abs() * 100
        for s in sources:
            if s == "R0" or s not in k or "R0" not in k:
                continue
            q = k[["R0", s]].dropna()
            if q.empty:
                continue
            dif = (q["R0"] - q[s]).to_numpy()
            lo, hi = np.percentile(dif[R05.boot_idx(len(dif))].mean(1), [2.5, 97.5])
            rows.append({"soil": soil, "crop": crop, "fuente": s, "n": len(q), "mae_pct_R0": q["R0"].mean(),
                         "mae_pct_fuente": q[s].mean(), "mejora_puntos": dif.mean(), "ic_lo": lo, "ic_hi": hi})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------------- run
def run():
    t0 = time.time()
    RESULTS.mkdir(parents=True, exist_ok=True)
    cal = calendar()
    d, excl = build_sources(cal)
    d.to_csv(RESULTS / "rain_daily_052.csv.gz", index=False, compression="gzip", float_format="%.3f")
    w = weekly(d, SOURCES)
    w.to_csv(RESULTS / "rain_weekly_052.csv.gz", index=False, compression="gzip", float_format="%.3f")
    periods = {"2020-2022": (2020, 2022), "2023-2025": (2023, 2025), "2020-2025": (2020, 2025), "2026": (2026, 2026)}
    err = error_tables(d, w, periods)
    err.to_csv(RESULTS / "error_lluvia.csv", index=False, float_format="%.4f")
    coverage(d, w).to_csv(RESULTS / "cobertura_semanas.csv", index=False)

    r8, mae_sel, n_sel, cands = select_r8(w)
    w["R8"] = w[r8]
    d["R8"] = d[r8]
    h = {"R8": {"elegida": r8, "mae_2020_2022": mae_sel, "n_semanas_comunes": n_sel, "candidatas": cands}}
    h["H52_1"] = paired(w, "R4", "R2", 2020, 2025)
    h["H52_1"]["cumple"] = bool(h["H52_1"]["delta"] < 0 and h["H52_1"]["ic95"][1] < 0 and abs(h["H52_1"]["delta"]) >= 1.0)
    h["H52_2"] = paired(w, "R6a", "R4", 2020, 2025)
    h["H52_2"]["cumple"] = bool(h["H52_2"]["delta"] < 0 and h["H52_2"]["ic95"][1] < 0)
    h["frente_a_R2_2020_2025"] = [paired(w, s, "R2", 2020, 2023 if s == "R5" else 2025) for s in SOURCES
                                  if s != "R2" and w[s].notna().any()]
    h["pares_informativos"] = [paired(w, a, b, y0, y1) for a, b, (y0, y1) in (
        ("R8", "R0", (2023, 2025)), ("R8", "R2", (2023, 2025)), ("R4", "R2", (2026, 2026)),
        ("R6a", "R4", (2026, 2026)), ("R8", "R0", (2026, 2026)), ("R6a", "R6", (2020, 2025)),
        ("R5", "R4", (2020, 2023)), ("R4", "R0", (2020, 2025)), ("R4", "R0", (2026, 2026)))
        if w[a].notna().any() and w[b].notna().any()]

    _, crops, soils = B.load_config()
    et0 = et0_tables()
    srcs = [s for s in SOURCES if d[s].notna().any()]
    u = balance_runs(d[["station_code", "date", "en_cohorte", "verdad"] + srcs], et0, crops, soils)
    u.to_csv(RESULTS / "units_052.csv.gz", index=False, compression="gzip", float_format="%.4f")
    rs = riego_summary(u, srcs, 2023, 2025)
    rs.to_csv(RESULTS / "riego_2023_2025.csv", index=False, float_format="%.3f")
    riego_summary(u, srcs, 2026, 2026).to_csv(RESULTS / "riego_2026.csv", index=False, float_format="%.3f")
    riego_summary(u, srcs, 2020, 2025).to_csv(RESULTS / "riego_2020_2025.csv", index=False, float_format="%.3f")
    # H52.3: solo las unidades comunes a R8 y R0 (regla del README), no a todas las fuentes
    par = riego_pairs(u, srcs, 2023, 2025)
    par.to_csv(RESULTS / "riego_pares_R0_2023_2025.csv", index=False, float_format="%.3f")
    riego_pairs(u, srcs, 2020, 2025).to_csv(RESULTS / "riego_pares_R0_2020_2025.csv", index=False, float_format="%.3f")
    riego_pairs(u, srcs, 2026, 2026).to_csv(RESULTS / "riego_pares_R0_2026.csv", index=False, float_format="%.3f")
    h52 = par[(par.fuente == r8) & (par.soil == SOIL)]
    mejora = {r.crop: float(r.mejora_puntos) for r in h52.itertuples()}
    n_ok = sum(v >= 2.0 for v in mejora.values())
    h["H52_3"] = {"R8": r8, "periodo": "2023-2025", "suelo": SOIL,
                  "n_unidades": int(h52.n.min()) if len(h52) else 0, "mejora_puntos_por_cultivo": mejora,
                  "cultivos_con_mejora_>=2": n_ok,
                  "evaluable": bool(len(h52)), "cumple": bool(n_ok >= 4) if len(h52) else None}
    if not len(h52):
        h["H52_3"]["motivo"] = (f"{r8} tiene mas de {MAX_FILLED} dias sin dato en todas las unidades estacion-anio de "
                                "2023-2025: ninguna es valida con la regla fijada antes de los resultados")
    desgloses(w).to_csv(RESULTS / "error_desglose_2020_2025.csv", index=False, float_format="%.3f")
    h["excluidos_AEMET_<2km"] = excl
    h["segundos"] = round(time.time() - t0, 1)
    (RESULTS / "hipotesis.json").write_text(json.dumps(h, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: h[k] for k in ("R8", "H52_1", "H52_2", "H52_3")}, ensure_ascii=False, indent=1))
    return h


if __name__ == "__main__":
    run()
