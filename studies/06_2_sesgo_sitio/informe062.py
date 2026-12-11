"""Estudio 06.2, informe: partes 1-4 en TEST 2020-2025, H62.1-H62.5, regla literal, informativos, figura y tabla web.

    E06_DATA=DIR E061_RES=DIR061 python studies/06_2_sesgo_sitio/run062.py report

DIR: datos completos del 06 (con TEST y 2026) y predictions_06.csv.gz (asset predictions.csv.gz de la release
datos-06). DIR061: seleccion_061.json y cells/ con las celdas de celdas_061.zip (06.1). Importa sin copiar run062.py,
informe.py del 06.1 (fold_predictions, cohorte, weekly_ci, hier_weekly, full_compare, veredictos, PM_VIENTO limpio) y,
a traves de ellos, run.py del 06 y el 08 (PM FAO-56 con viento corregido).

Decisiones de la evaluacion (fijadas con K*, en el mismo commit, ANTES de mirar ningun dato de 2020 en adelante):
  P9  Mes de una semana lunes-domingo: el de su jueves (el que tiene al menos 4 de sus 7 dias).
  P10 Cohorte: la de TEST del 06.1 (cohorte r = 0 del 06, pool limpio no vacio, 126 estaciones sin J01) con todas
      las predicciones nuevas finitas (K1-K4, HGB_N1-N3, PM_N1-N3, HS). M* en TEST = las predicciones LOSO de B6 del
      06.1 (celdas_061.zip: mismo modelo y datos, entrenado sin la estacion evaluada; no se reentrena nada). El
      fichero modelo/m_estrella.joblib se entreno CON las 126 en 2017-2019: aplicado a una estacion ya vista
      arrastraria su propio sesgo de sitio, que es justo lo que mide el 06.2. Se informa como brazo informativo
      (M_estrella_guardado), con su SHA256 comprobado.
  P11 Hargreaves-Samani (informativo): ET0_HS_RA_V1 de la referencia (temperatura medida de SIAR y Ra) por un
      coeficiente unico = suma de PM / suma de HS en la cohorte de DESARROLLO 2017-2019 de las demas estaciones.
  P12 PM_N: PM FAO-56 del 08 (m08.pm_viento, sin cambios) con las columnas de Open-Meteo sustituidas por las medidas
      del nivel (N1 tmax/tmin; N2 + HR maxima y minima; N3 + radiacion) y el viento de Open-Meteo por el cociente
      mensual de PM_VIENTO de las demas estaciones del pool limpio (2004-2019). La formula no usa Tmedia ni HR media.
  P13 Calibracion: semanas lunes-domingo; las k desde el primer lunes de abril deben tener sus 7 dias en la cohorte
      (si no, esa estacion-anio no entra); f = suma PM / suma M* en esas semanas, recortado a [0,7; 1,3]; se aplica a
      los dias de junio a septiembre; error semanal sobre las semanas lunes-domingo con los 7 dias en junio-septiembre
      y en la cohorte. H62.4 y los informativos de k = 2 y 8 usan cada uno sus estaciones-anio validas.
  P14 Intervalos: q(m) = percentil 90 (numpy, lineal) de |(M - PM) / M| de la suma semanal, con M = M* fuera de
      grupo en 2017-2019 (semanas con 7 dias en la cohorte de la seleccion). Cobertura en TEST: la suma semanal de PM
      dentro de M* x (1 +- q(m)). H62.5 se cumple si la cobertura global esta entre el 85 % y el 95 %; solido si
      ademas los IC95 de bloques estacion-anio y jerarquico (2.000 replicas, semilla 20261126) quedan dentro.
  P15 Tabla web: por caso, MAE semanal en % y percentil 90 del error relativo semanal |pred - PM| / PM en TEST.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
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


G = _load("estudio06_2_run", HERE / "run062.py")
R, r06, lc = G.R, G.r06, G.lc
I61 = _load("estudio06_1_informe", HERE.parent / "06_1_limpieza_hgb/informe.py")
THR = G.THR
SEED, NB = 20261126, 2000
SIN = "J01"
STAR = G.STAR
K_WEEKS = [2, 4, 8]
CLIP = (0.7, 1.3)
ALT_BINS, ALT_LABELS = I61.ALT_BINS, I61.ALT_LABELS
D1_BINS, D1_LABELS = [0, 10, 20, 30, float("inf")], ["0-10 km", "10-20 km", "20-30 km", "mas de 30 km"]
PM_N = {"N1_T": {"tmax_c": "TempMax", "tmin_c": "TempMin"},
        "N2_T_HR": {"tmax_c": "TempMax", "tmin_c": "TempMin", "rh_max_pct": "HumedadMax", "rh_min_pct": "HumedadMin"},
        "N3_T_HR_RS": {"tmax_c": "TempMax", "tmin_c": "TempMin", "rh_max_pct": "HumedadMax",
                       "rh_min_pct": "HumedadMin", "shortwave_sum_mj_m2": "Radiacion"}}


# ---------------------------------------------------------------- utilidades de semanas
def week_month(semana):
    """P9: mes del jueves de la semana (Period W-SUN)."""
    return (semana.dt.start_time + pd.Timedelta(days=3)).dt.month


def weekly_sums(d, cols):
    """Sumas semanales lunes-domingo con los 7 dias, por estacion; con mes (P9) y anio."""
    d = d.assign(semana=pd.to_datetime(d.date).dt.to_period("W-SUN"))
    w = d.groupby(["station_code", "semana"]).agg(n=("pm", "size"), pm=("pm", "sum"),
                                                  **{c: (c, "sum") for c in cols}).reset_index()
    w = w[w.n == 7].copy()
    w["month"] = week_month(w.semana)
    w["year"] = w.semana.dt.start_time.dt.year
    return w


# ---------------------------------------------------------------- parte 1
def apply_k(t, method):
    surf = pd.read_csv(G.RES / f"superficie_loso_{method}.csv", index_col=0)
    surf.columns = surf.columns.astype(int)
    d = t[["station_code", "date", "OM_crudo"]].assign(M=t.M_estrella.to_numpy())
    return G.apply_surface(d, method, surf)


# ---------------------------------------------------------------- parte 2
def hgb_n(t, level):
    out = pd.Series(np.nan, index=t.index)
    for s, g in t.groupby("station_code"):
        c = G.read_cell(s, level)
        if c is not None:
            out.loc[g.index] = g.date.map(c).to_numpy()
    return out


def panel_rows(t):
    pan = R.panel()
    keys = t[["station_code", "date"]].reset_index()
    rows = keys.merge(pan, on=["station_code", "date"], how="left", validate="one_to_one").set_index("index")
    return rows.loc[t.index]


def pm_n(t, wind_k):
    """P12. wind_k: cocientes de viento por estacion y mes (m08.wind_ratios con el panel del 06)."""
    rows = panel_rows(t)
    pool = set(R.clean_pool())
    out = {lv: pd.Series(np.nan, index=t.index) for lv in PM_N}
    for st, g in rows.groupby("station_code"):
        kk = wind_k[wind_k.station_code.isin(pool - {st})].groupby("month").k.mean()
        for lv, sub in PM_N.items():
            gg = g.copy()
            for om, si in sub.items():
                gg[om] = gg[si].to_numpy(float)
            pred, _ = r06.m08.pm_viento(gg, kk)
            out[lv].loc[g.index] = np.clip(pred, 0, None)
    return out


def wind_ratios_clean():
    import types
    pan = R.panel()
    r06.m08.wind_ratios.cache_clear()
    with r06.m08.patched(r06.m08, r35=types.SimpleNamespace(panel=lambda: pan)):
        k = r06.m08.wind_ratios()
    r06.m08.wind_ratios.cache_clear()
    return k


def hs_cal(t):
    """P11."""
    dev = G.dev_cohort()
    rows = panel_rows(t)
    g = dev.groupby("station_code").agg(pm=("ET0_PM_FAO56_V1", "sum"), hs=("ET0_HS_RA_V1", "sum"))
    out = pd.Series(np.nan, index=t.index)
    coefs = {}
    for st, idx in rows.groupby("station_code").groups.items():
        o = g.drop(index=st, errors="ignore")
        coefs[st] = float(o.pm.sum() / o.hs.sum())
        out.loc[idx] = rows.loc[idx, "ET0_HS_RA_V1"].to_numpy(float) * coefs[st]
    return out, coefs


# ---------------------------------------------------------------- parte 3
def first_monday_april(y):
    d = pd.Timestamp(f"{y}-04-01")
    return d + pd.Timedelta(days=(7 - d.weekday()) % 7)


def calibration_factors(t, k, truth="pm", model="M_estrella"):
    """P13: f por estacion-anio (NaN si las k semanas no estan completas en la cohorte)."""
    dt = pd.to_datetime(t.date)
    rows = []
    for (s, y), g in t.assign(_dt=dt, _y=dt.dt.year).groupby(["station_code", "_y"]):
        a = first_monday_april(y)
        b = a + pd.Timedelta(days=7 * k - 1)
        w = g[(g._dt >= a) & (g._dt <= b)]
        ok = len(w) == 7 * k and np.isfinite(w[truth]).all() and np.isfinite(w[model]).all()
        f_raw = float(w[truth].sum() / w[model].sum()) if ok else np.nan
        rows.append({"station_code": s, "year": int(y), "f_bruto": f_raw,
                     "f": float(np.clip(f_raw, *CLIP)) if ok else np.nan})
    return pd.DataFrame(rows)


def calibrated(t, k, truth="pm", name=None):
    """Filas de junio-septiembre de estaciones-anio con f valido, con la columna f x M*."""
    name = name or f"M_cal_{k}"
    f = calibration_factors(t, k, truth)
    dt = pd.to_datetime(t.date)
    js = t[dt.dt.month.between(6, 9).to_numpy()].assign(year=dt.dt.year)
    js = js.merge(f[["station_code", "year", "f"]], on=["station_code", "year"], how="inner")
    js = js[np.isfinite(js.f)].copy()
    js[name] = js.f * js.M_estrella
    return js, f


def summer_factor(t):
    """f real de junio-septiembre (PM / M*) por estacion-anio, para medir si el sesgo cambia de abril a verano."""
    dt = pd.to_datetime(t.date)
    js = t[dt.dt.month.between(6, 9).to_numpy()].assign(year=dt.dt.year)
    g = js.groupby(["station_code", "year"])
    return (g.pm.sum() / g.M_estrella.sum()).rename("f_verano").reset_index()


# ---------------------------------------------------------------- parte 4
def q_month():
    """P14 con las predicciones fuera de grupo de M* en 2017-2019."""
    d = G.oog().rename(columns={"M_oog": "M"})
    w = weekly_sums(d, ["M"])
    w["rel"] = ((w.M - w.pm) / w.M).abs()
    return w.groupby("month").rel.quantile(0.9), int(len(w))


def coverage(t, q):
    w = weekly_sums(t, ["M_estrella"])
    qq = w.month.map(q).to_numpy()
    lo, hi = w.M_estrella * (1 - qq), w.M_estrella * (1 + qq)
    w["dentro"] = ((w.pm >= lo) & (w.pm <= hi)).astype(float)
    w["ancho_mm"] = hi - lo
    return w


def cov_ci(w, seed=SEED, n_boot=NB):
    """IC95 de la cobertura: bloques estacion-anio y jerarquico (estaciones y, dentro, anios)."""
    g = w.groupby(["station_code", "year"]).agg(c=("dentro", "sum"), n=("dentro", "size")).reset_index()
    c, n = g.c.to_numpy(), g.n.to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(n_boot, len(g)))
    blk = 100 * c[idx].sum(1) / n[idx].sum(1)
    by_st = [x[["c", "n"]].to_numpy() for _, x in g.groupby("station_code")]
    rng = np.random.default_rng(seed)
    hb = np.empty(n_boot)
    for i in range(n_boot):
        tot = np.zeros(2)
        for j in rng.integers(0, len(by_st), size=len(by_st)):
            yy = by_st[j]
            tot += yy[rng.integers(0, len(yy), size=len(yy))].sum(0)
        hb[i] = 100 * tot[0] / tot[1]
    return {"cobertura_pct": float(100 * c.sum() / n.sum()),
            "ic95_bloques": [float(np.percentile(blk, 2.5)), float(np.percentile(blk, 97.5))],
            "ic95_jerarquico": [float(np.percentile(hb, 2.5)), float(np.percentile(hb, 97.5))]}


def coverage_report(t, q):
    w = coverage(t, q)
    ci = cov_ci(w)
    by_m = w.groupby("month").agg(cobertura_pct=("dentro", lambda x: 100 * x.mean()),
                                  ancho_mm=("ancho_mm", "mean"), semanas=("dentro", "size"))
    by_s = w.groupby("station_code").dentro.mean() * 100
    lo, hi = THR_COV
    return {**ci, "cumple": bool(lo <= ci["cobertura_pct"] <= hi),
            "solido": bool(lo <= ci["cobertura_pct"] <= hi and lo <= ci["ic95_bloques"][0]
                           and ci["ic95_bloques"][1] <= hi and lo <= ci["ic95_jerarquico"][0]
                           and ci["ic95_jerarquico"][1] <= hi),
            "semanas": int(len(w)), "ancho_medio_mm_semana": float(w.ancho_mm.mean()),
            "ancho_medio_pct_de_M": float(100 * (w.ancho_mm / w.M_estrella).mean()),
            "por_mes": by_m.round(3).to_dict(orient="index"),
            "estaciones_por_debajo_80": int((by_s < 80).sum()), "estaciones": int(len(by_s)),
            "cobertura_estacion_min_mediana_max": [float(by_s.min()), float(by_s.median()), float(by_s.max())]}, w


THR_COV = (85.0, 95.0)


# ---------------------------------------------------------------- tabla web
def web_row(d, col, label):
    w = weekly_sums(d, [col])
    rel = (w[col] - w.pm).abs() / w.pm
    return {"caso": label, "metodo": col, "semanas": int(len(w)), "estaciones": int(w.station_code.nunique()),
            "mae_semanal_pct": float(100 * (w[col] - w.pm).abs().mean() / w.pm.mean()),
            "p90_error_relativo_pct": float(100 * rel.quantile(0.9)),
            "mae_semanal_mm": float((w[col] - w.pm).abs().mean())}


# ---------------------------------------------------------------- figura
def figure(path, kstar):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.path import Path as MPath
    from scipy.spatial import ConvexHull
    c = pd.read_csv(G.RES / "coeficiente_c_2017_2019.csv", index_col=0)
    c.columns = c.columns.astype(int)
    st = r06.stations().loc[c.index]
    lat, lon = st.latitude_deg.to_numpy(float), st.longitude_deg_derived.to_numpy(float)
    xy = G.xy_km().loc[c.index].to_numpy(float)
    gl = np.linspace(lon.min() - .2, lon.max() + .2, 120)
    ga = np.linspace(lat.min() - .2, lat.max() + .2, 100)
    LON, LAT = np.meshgrid(gl, ga)
    gx, gy = G.to_xy(LAT.ravel(), LON.ravel())
    hull = ConvexHull(np.column_stack([lon, lat]))
    inside = MPath(np.column_stack([lon, lat])[hull.vertices]).contains_points(np.column_stack([LON.ravel(), LAT.ravel()]),
                                                                             radius=0.15)
    meth = kstar if kstar in ("K1_IDW", "K2_KRIGING") else "K2_KRIGING"
    from matplotlib.colors import TwoSlopeNorm
    norm = TwoSlopeNorm(vmin=0.70, vcenter=1.0, vmax=1.10)          # 1 = Open-Meteo acierta
    fig, axes = plt.subplots(3, 4, figsize=(15, 10.5), sharex=True, sharey=True, constrained_layout=True)
    names = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    for m, ax in zip(range(1, 13), axes.ravel()):
        v = c[m].to_numpy(float)
        ok = np.isfinite(v)
        gz = G.idw(xy[ok], v[ok], np.column_stack([gx, gy])) if meth == "K1_IDW" else \
            G.kriging(xy[ok], v[ok], np.column_stack([gx, gy]))[0]
        gz = np.where(inside, gz, np.nan).reshape(LON.shape)
        im = ax.pcolormesh(LON, LAT, gz, cmap="RdBu", norm=norm, shading="auto")
        ax.scatter(lon[ok], lat[ok], c=v[ok], cmap="RdBu", norm=norm, s=14, edgecolors="k", linewidths=.4)
        ax.set_title(f"{names[m - 1]}  (mediana {np.nanmedian(v):.2f})", fontsize=10)
        ax.set_aspect(1 / np.cos(np.radians(lat.mean())))
    for ax in axes[-1]:
        ax.set_xlabel("longitud")
    for ax in axes[:, 0]:
        ax.set_ylabel("latitud")
    cb = fig.colorbar(im, ax=axes, shrink=0.8)
    cb.set_label("c = PM / ET0 de Open-Meteo (2017-2019); < 1: Open-Meteo se pasa")
    fig.suptitle(f"Estudio 06.2: coeficiente mensual PM / Open-Meteo en Andalucia y Extremadura "
                 f"(superficie: {meth.split('_')[0]}; puntos: estaciones SIAR)", fontsize=12)
    fig.get_layout_engine().set(h_pad=0.1)
    fig.supxlabel("Datos: SiAR (MAPA), Open-Meteo (CC BY 4.0). Elaboracion propia.", fontsize=8, x=0.02, ha="left")
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return meth


# ---------------------------------------------------------------- informe
def rule(h):
    out = []
    out.append("(1) H62.1 solida: el mapa K* es el metodo sin red para los puntos sin estacion, como alternativa o "
               "complemento de M*." if h["H62_1"]["veredicto"]["solido"] else
               "(1) H62.1 no solida: se queda OM x AHC como comparador simple.")
    out.append("(2) H62.2 se cumple: se puede servir el mapa (sencillo y explicable) en lugar de M* o junto a el; se "
               "elige el mas sencillo si son equivalentes." if h["H62_2"]["veredicto"]["cumple"] else
               "(2) H62.2 no se cumple: el mapa no sustituye a M*.")
    out.append("(3) H62.3 solida: la web puede ofrecer 'con tu sensor de T y HR, error de X %', con los requisitos de "
               "instalacion; se informan tambien N1 y N3." if h["H62_3"]["veredicto"]["solido"] else
               "(3) H62.3 no solida: la web no ofrece el sensor de T y HR como mejora demostrada.")
    out.append("(4) H62.4 solida: se puede ofrecer 'calibra tu finca con 4 semanas'; se informa k = 2 y 8."
               if h["H62_4"]["veredicto"]["solido"] else
               "(4) H62.4 no solida: no se ofrece la calibracion con 4 semanas.")
    out.append("(5) H62.5 se cumple: la web puede mostrar 'ET0 +- margen' con el q(m) del estudio."
               if h["H62_5"]["cumple"] else "(5) H62.5 no se cumple: no se muestran intervalos.")
    return out


def main():
    import gzip  # noqa: F401
    sel = G.selection()
    kstar = sel["K_estrella"]
    res = G.RES
    preds06 = r06._read("predictions_06.csv")
    r0_06, _ = I61.cohort06(preds06)
    p06 = preds06[preds06.r == 0][["station_code", "date", "HGB_S0", "IDW", "media"]].rename(
        columns={"HGB_S0": "HGB_S0_06", "IDW": "IDW_06", "media": "media_06"})
    folds = [f for f in R.build_folds([STAR]) if f["r"] == 0 and f["test"] != SIN]
    preds = pd.concat([I61.fold_predictions(f, STAR) for f in folds], ignore_index=True)
    p0 = preds.merge(r0_06[["station_code", "date"]], on=["station_code", "date"])
    p0 = p0.merge(p06, on=["station_code", "date"], how="left", validate="one_to_one").reset_index(drop=True)
    base_req = ["M_estrella", "IDW", "OM_AHC", "OM_crudo", "media_06"]
    p0 = p0[(p0.n_pool > 0) & np.isfinite(p0[base_req].to_numpy(float)).all(1)].reset_index(drop=True)
    n_061 = {"TEST": int((p0.period == "TEST").sum()), "C26": int((p0.period == "C26").sum())}
    # parte 1
    for m in G.KS:
        p0[m] = apply_k(p0, m)
    p0["K_estrella"] = p0[kstar]
    # parte 2
    for lv in G.LEVELS:
        p0[G.hgb_name(lv)] = hgb_n(p0, lv).to_numpy()
    wk = wind_ratios_clean()
    for lv, s in pm_n(p0, wk).items():
        p0["PM_" + lv.split("_")[0]] = s.to_numpy()
    p0["HS_cal"], hs_coefs = hs_cal(p0)
    p0["HS_cal"] = p0.HS_cal.to_numpy()
    new = G.KS + ["HGB_N1", "HGB_N2", "HGB_N3", "PM_N1", "PM_N2", "PM_N3", "HS_cal"]
    keep = np.isfinite(p0[new].to_numpy(float)).all(1)
    lost = {"TEST": int((~keep & (p0.period == "TEST")).sum()), "C26": int((~keep & (p0.period == "C26")).sum())}
    p0 = p0[keep].reset_index(drop=True)
    # M* guardado (informativo, P10)
    import joblib
    chk = G.check_model()
    if chk["coincide"]:
        mdl = joblib.load(G.MODEL_DIR / "m_estrella.joblib")
        rows = panel_rows(p0)
        p0["M_estrella_guardado"] = np.clip(mdl.predict(R.features(STAR, rows)), 0, None)
    p0["media_K_M"] = 0.5 * p0.K_estrella + 0.5 * p0.M_estrella
    t = p0[p0.period == "TEST"].reset_index(drop=True)
    c26 = p0[p0.period == "C26"].reset_index(drop=True)
    fc = I61.full_compare
    # parte 3
    cal = {}
    for k in K_WEEKS:
        js, f = calibrated(t, k)
        cal[k] = (js, f)
    js4 = cal[4][0]
    # hipotesis
    h = {}
    c1 = fc(t, "K_estrella", "OM_AHC")
    h["H62_1"] = {"comparacion": "K* - OM_AHC", **c1, "veredicto": I61.verdict_better(c1)}
    c2 = fc(t, "K_estrella", "M_estrella")
    h["H62_2"] = {"comparacion": "K* frente a M* (equivalente +-5 puntos o mejor)", **c2,
                  "veredicto": I61.verdict_equiv(c2)}
    c3 = fc(t, "HGB_N2", "M_estrella")
    h["H62_3"] = {"comparacion": "HGB_N2 - M*", **c3, "veredicto": I61.verdict_better(c3)}
    c4 = fc(js4, "M_cal_4", "M_estrella")
    h["H62_4"] = {"comparacion": "f x M* (k = 4) - M*, junio-septiembre", **c4, "veredicto": I61.verdict_better(c4),
                  "estaciones_anio": int(js4.groupby(["station_code", "year"]).ngroups),
                  "estaciones_anio_posibles": int(cal[4][1].shape[0])}
    q, n_q = q_month()
    cov, wcov = coverage_report(t, q)
    h["H62_5"] = {"comparacion": "cobertura del intervalo M* x (1 +- q(m)) en TEST", "q_mes": q.round(4).to_dict(),
                  "semanas_q": n_q, **cov}
    for k in ("H62_1", "H62_2", "H62_3", "H62_4"):
        v = h[k]["veredicto"]
        h[k]["veredicto_txt"] = ("si, solida" if v["solido"] else ("si, no solida" if v["cumple"] else "no"))
    h["H62_5"]["veredicto_txt"] = "si" + (", solida" if cov["solido"] else "") if cov["cumple"] else "no"
    # informativos
    sf = summer_factor(t)
    fk = {k: cal[k][1].merge(sf, on=["station_code", "year"]) for k in K_WEEKS}
    info = {
        "parte1_todos_los_K_vs_OM_AHC": {m: I61.weekly_ci(t, m, "OM_AHC") for m in G.KS},
        "parte1_todos_los_K_vs_M_estrella": {m: I61.weekly_ci(t, m, "M_estrella") for m in G.KS},
        "media_K_M_vs_M_estrella": fc(t, "media_K_M", "M_estrella"),
        "media_K_M_vs_IDW": I61.weekly_ci(t, "media_K_M", "IDW"),
        "K_estrella_vs_IDW": I61.weekly_ci(t, "K_estrella", "IDW"),
        "parte2_HGB_N_vs_M_estrella": {m: fc(t, m, "M_estrella") for m in ("HGB_N1", "HGB_N2", "HGB_N3")},
        "parte2_N3_vs_N2": I61.weekly_ci(t, "HGB_N3", "HGB_N2"),
        "parte2_N2_vs_N1": I61.weekly_ci(t, "HGB_N2", "HGB_N1"),
        "parte2_PM_N_vs_M_estrella": {m: I61.weekly_ci(t, m, "M_estrella") for m in ("PM_N1", "PM_N2", "PM_N3")},
        "parte2_HGB_N_vs_PM_N": {f"HGB_N{i}": I61.weekly_ci(t, f"HGB_N{i}", f"PM_N{i}") for i in (1, 2, 3)},
        "HS_cal_vs_M_estrella": I61.weekly_ci(t, "HS_cal", "M_estrella"),
        "HS_cal_vs_HGB_N1": I61.weekly_ci(t, "HS_cal", "HGB_N1"),
        "HS_coeficiente_mediana": float(np.median(list(hs_coefs.values()))),
        "parte3_k": {k: {"vs_M_estrella": I61.weekly_ci(cal[k][0], f"M_cal_{k}", "M_estrella"),
                         "jerarquico": I61.hier_weekly(cal[k][0], f"M_cal_{k}", "M_estrella"),
                         "estaciones_anio": int(cal[k][0].groupby(["station_code", "year"]).ngroups),
                         "f_recortado_pct": float(100 * (cal[k][1].f_bruto.dropna().sub(1).abs() > .3).mean()),
                         "spearman_f_abril_vs_f_verano": float(fk[k][["f_bruto", "f_verano"]].dropna()
                                                               .corr(method="spearman").iloc[0, 1]),
                         "mediana_abs_f_abril_menos_f_verano": float((fk[k].f_bruto - fk[k].f_verano).abs().median())}
                     for k in K_WEEKS},
        "M_estrella_guardado_vs_LOSO": (I61.weekly_ci(t, "M_estrella_guardado", "M_estrella")
                                        if "M_estrella_guardado" in t else {"omitido": chk}),
    }
    # calibracion con HGB_N2 como verdad local (k = 4)
    js_n2, _ = calibrated(t, 4, truth="HGB_N2", name="M_cal_4_N2")
    info["parte3_calibracion_con_HGB_N2_k4"] = {
        "vs_M_estrella": I61.weekly_ci(js_n2, "M_cal_4_N2", "M_estrella"),
        "jerarquico": I61.hier_weekly(js_n2, "M_cal_4_N2", "M_estrella")}
    # K* con coeficientes de 2004-2019 (si K* usa c)
    kc = kstar if kstar != "K4_MSTAR_RESIDUO" else min(
        G.KS[:3], key=lambda m: sel["puntuacion_mae_semanal_pct"][m])      # el mejor mapa del coeficiente c
    info["mapa_c_coef_2004_2019"] = {"metodo": kc, **k_2004_2019(t, kc)}
    # 2026 (informativo)
    info["confirmacion_2026"] = {"H62_1": I61.weekly_ci(c26, "K_estrella", "OM_AHC"),
                                 "H62_2": I61.weekly_ci(c26, "K_estrella", "M_estrella"),
                                 "H62_3": I61.weekly_ci(c26, "HGB_N2", "M_estrella"),
                                 "cobertura": cov_ci(coverage(c26, q))}
    methods = ["M_estrella", "K_estrella"] + [m for m in G.KS if m != kstar] + [
        "media_K_M", "OM_AHC", "IDW", "media_06", "HGB_N1", "HGB_N2", "HGB_N3", "PM_N1", "PM_N2", "PM_N3", "HS_cal",
        "OM_crudo"] + (["M_estrella_guardado"] if "M_estrella_guardado" in t else [])
    rows = I61.table(t, methods, "TEST") + I61.table(c26, methods, "2026")
    tb = t.assign(alt=pd.cut(t.altitude_m, ALT_BINS, labels=ALT_LABELS, right=False).astype(str),
                  d1=pd.cut(t.d1_km, D1_BINS, labels=D1_LABELS, right=False).astype(str))
    for k, g in tb.groupby("alt"):
        rows += I61.table(g, methods, f"altitud {k}")
    for k, g in tb.groupby("d1"):
        rows += I61.table(g, methods, f"distancia a la estacion mas cercana {k}")
    for k, g in t.groupby("region"):
        rows += I61.table(g, methods, f"region {k}")
    info["peor_que_comparador"] = {
        "K_estrella_peor_que_OM_AHC": I61.worse_than_raw(t.assign(OM_crudo=t.OM_AHC), ["K_estrella"])["K_estrella"],
        "HGB_N2_peor_que_M_estrella": I61.worse_than_raw(t.assign(OM_crudo=t.M_estrella), ["HGB_N2"])["HGB_N2"],
        "K_estrella_peor_que_M_estrella": I61.worse_than_raw(t.assign(OM_crudo=t.M_estrella), ["K_estrella"])["K_estrella"]}
    info["sesgo"] = I61.bias_by_station(t, ["M_estrella", "K_estrella", "OM_AHC", "HGB_N2", "PM_N2"])
    # tabla web
    web = [web_row(t, "M_estrella", "sin sensor (M*)"), web_row(t, "K_estrella", "sin sensor, mapa (K*)"),
           web_row(t, "HGB_N1", "sensor N1 (temperatura)"), web_row(t, "HGB_N2", "sensor N2 (T + HR)"),
           web_row(t, "HGB_N3", "sensor N3 (T + HR + radiacion)"),
           web_row(js4, "M_estrella", "sin sensor, junio-septiembre (comparador de la calibracion)"),
           web_row(js4, "M_cal_4", "calibrado 4 semanas (junio-septiembre)")]
    fig = figure(res / "mapa_coeficiente_mes.png", kstar)
    out = {"estudio": "06.2", "K_estrella": kstar, "decisiones": "P1-P8 (run062.py) y P9-P15 (informe062.py)",
           "modelo_M": chk,
           "cohorte": {"cohorte_061": n_061, "filas_perdidas_nuevas": lost, "TEST": int(len(t)),
                       "estaciones": int(t.station_code.nunique()), "2026": int(len(c26))},
           "hipotesis": h, "regla_aplicada": rule(h), "informativo": info, "tabla_web": web,
           "figura": {"fichero": "mapa_coeficiente_mes.png", "superficie": fig},
           "fuentes": "SiAR (MAPA); Open-Meteo (CC BY 4.0); Copernicus DEM GLO-30 (TPI de K3)"}
    res.mkdir(parents=True, exist_ok=True)
    (res / "interpretation.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=float) + "\n",
                                             encoding="utf-8")
    pd.DataFrame(rows).to_csv(res / "metrics.csv", index=False, float_format="%.6f")
    by_st = []
    for s, g in t.groupby("station_code"):
        by_st += [{"station_code": s, **x} for x in I61.table(g, methods, "TEST")]
    pd.DataFrame(by_st).to_csv(res / "metrics_by_station.csv", index=False, float_format="%.6f")
    pd.DataFrame(web).to_csv(res / "tabla_web.csv", index=False, float_format="%.3f")
    wcov.groupby("station_code").dentro.mean().mul(100).rename("cobertura_pct").to_csv(
        res / "cobertura_por_estacion.csv", float_format="%.2f")
    pd.concat([cal[k][1].assign(k=k) for k in K_WEEKS]).merge(sf, on=["station_code", "year"], how="left").to_csv(
        res / "calibracion_factores.csv", index=False, float_format="%.4f")
    cols = ["station_code", "date", "period", "pm"] + methods
    p0[cols].to_csv(res / "predictions_062.csv.gz", index=False, float_format="%.5f")
    print(json.dumps({k: v["veredicto_txt"] for k, v in h.items()}, indent=2))
    print("\n".join(out["regla_aplicada"]))
    return out


def k_2004_2019(t, kstar):
    """Informativo: K* con c(s,m) de 2004-2019 (cohorte de DESARROLLO con PM valida y entradas de M* finitas)."""
    df = R.panel()
    ev = df[(df.period == "DEV") & df.target_ok & df.station_code.isin(R.clean_pool())]
    ev = ev[np.isfinite(R.features(STAR, ev)).all(1)]
    d = pd.DataFrame({"station_code": ev.station_code, "date": ev.date, "pm": ev.ET0_PM_FAO56_V1.astype(float),
                      "OM_crudo": ev.et0_om_mm.astype(float), "M_oog": np.nan})
    c = G.monthly_ratio(d, "pm", "OM_crudo").pivot(index="station_code", columns="month", values="v")
    surf = G.loso_surfaces(c, c, methods=[kstar])[kstar]
    tt = t.assign(K_2004=G.apply_surface(t[["station_code", "date", "OM_crudo"]].assign(M=np.nan), kstar, surf))
    return {"vs_mismo_mapa_2017_2019": I61.weekly_ci(tt, "K_2004", kstar),
            "vs_OM_AHC": I61.weekly_ci(tt, "K_2004", "OM_AHC")}
