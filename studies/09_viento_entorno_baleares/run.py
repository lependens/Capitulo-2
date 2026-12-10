"""Estudio 09: viento SiAR frente a AEMET y entorno regado (Baleares).

Uso (desde la raiz del repo):
    python studies/09_viento_entorno_baleares/run.py fase0    # inventario AEMET con viento y pares (no compara)
    python studies/09_viento_entorno_baleares/run.py report   # A1-A4, H9.1, H9.2 y regla -> results/

Criterios: config/thresholds_v9.json (congelado). Detalles operativos fijados en la fase 0 del README antes de
comparar (definicion del cociente diario, bloques, anios validos, fraccion regada, islas).

Codigo importado sin copiar: conversion FAO-56 ec. 47 (WIND_10M_TO_2M de src/openmeteo_et0/pm.py), distancia,
bloques estacion-anio y semilla/replicas del bootstrap (studies/03_2_loso_openmeteo_ml/loso_common.py), lectura de
coordenadas DMS de AEMET (tools/download_052.py). Nuevo: cocientes de viento, Sen y Mann-Kendall, fraccion regada.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from openmeteo_et0.pm import WIND_10M_TO_2M  # noqa: E402


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


lc = _load("estudio03_2_loso_common", STUDIES / "03_2_loso_openmeteo_ml/loso_common.py")
d052 = _load("download_052", ROOT / "tools/download_052.py")

THR = json.loads((ROOT / "config/thresholds_v9.json").read_text(encoding="utf-8"))
RES = HERE / "results"
AEMET_DIRS = [ROOT / "data/raw_09/aemet", ROOT / "data/raw_052/aemet"]
INV = ROOT / "data/raw_052/aemet/inventario_baleares.json"
ALTURAS = HERE / "alturas_anemometro.json"
STATIONS = list(lc.STATIONS)
PERIOD = ("2004-01-01", "2025-12-31")
MAX_KM = 15.0
MIN_YEARS = 5.0
AIRPORTS = {"B278": "Palma", "B893": "Menorca", "B954": "Ibiza"}
MIN_DAYS_YEAR = 292  # 80 % de los dias para que un anio entre en A2
SEASONS = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA",
           9: "SON", 10: "SON", 11: "SON"}
H91_MAX, H92_MIN, DRIFT = 0.85, 1.15, 2.0
RADII = (500, 1000, 5000)
DIST_BINS = [0, 5, 10, 20, 30, np.inf]
DIST_LABELS = ["<5", "5-10", "10-20", "20-30", ">30"]


# ===================================================================================== utilidades
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def u2_from(uz, z):
    """FAO-56 ec. 47: u2 = uz * 4,87 / ln(67,8 z - 5,42). Con z = 10 m es WIND_10M_TO_2M (0,748)."""
    return uz * (WIND_10M_TO_2M if z == 10 else 4.87 / math.log(67.8 * z - 5.42))


def num(s):
    if s in (None, ""):
        return np.nan
    try:
        return float(str(s).replace(",", "."))
    except ValueError:
        return np.nan


def stations_siar():
    with open(ROOT / "config/stations.csv", encoding="utf-8") as f:
        return {r["station_code"]: (float(r["latitude_deg"]), float(r["longitude_deg_derived"]))
                for r in csv.DictReader(f)}


def inventory_aemet():
    inv = json.loads(INV.read_text(encoding="utf-8"))
    return {e["indicativo"]: {"nombre": e["nombre"], "lat": d052.dms(e["latitud"]), "lon": d052.dms(e["longitud"]),
                              "altitud": float(e["altitud"]), "indsinop": e.get("indsinop") or ""} for e in inv}


def heights():
    """Altura del anemometro por estacion AEMET segun las fichas (fase 0); 10 m si la ficha no la da."""
    if not ALTURAS.exists():
        return {}
    return {k: v["z_m"] for k, v in json.loads(ALTURAS.read_text(encoding="utf-8"))["estaciones"].items()
            if v.get("z_m")}


def km(a, b):
    return float(lc.haversine_km(a[0], a[1], b[0], b[1]))


# ===================================================================================== datos
def load_siar():
    parts = [pd.read_csv(ROOT / f"data/reference/siar_inputs_{p}.csv", usecols=["station_code", "date", "VelViento"])
             for p in ("2004_2019", "2020_2025")]
    d = pd.concat(parts, ignore_index=True).rename(columns={"VelViento": "u2_siar"})
    d = d[d.date.between(*PERIOD) & np.isfinite(d.u2_siar) & d.station_code.isin(STATIONS)]
    return d.drop_duplicates(["station_code", "date"])


def load_om():
    d = pd.read_csv(ROOT / "data/processed/openmeteo_archive.csv",
                    usecols=["station_code", "date", "product", "wind10_mean_ms", "wind10_max_ms"])
    d = d[(d["product"] == "archive") & d.date.between(*PERIOD)]
    d["u2_om"] = d.wind10_mean_ms * WIND_10M_TO_2M
    return d[["station_code", "date", "u2_om", "wind10_max_ms"]].dropna(subset=["u2_om"])


def load_aemet_raw():
    """velmedia diaria (m/s, a la altura del anemometro) de todos los ficheros AEMET descargados (05.2 y 09)."""
    rows = []
    for d in AEMET_DIRS:
        for p in sorted(d.glob("diarios_*.json.gz")):
            for r in json.loads(gzip.decompress(p.read_bytes()).decode("utf-8")):
                rows.append((r.get("indicativo"), r.get("fecha"), num(r.get("velmedia"))))
    a = pd.DataFrame(rows, columns=["indicativo", "date", "velmedia"])
    a = a.dropna(subset=["velmedia"]).drop_duplicates(["indicativo", "date"])
    return a[a.date.between(*PERIOD)].reset_index(drop=True)


def load_aemet():
    a = load_aemet_raw()
    z = heights()
    a["z_m"] = a.indicativo.map(z).fillna(10.0)
    a["u2_aemet"] = [u2_from(v, h) for v, h in zip(a.velmedia, a.z_m)]
    return a


# ===================================================================================== fase 0
def inventory_table(a):
    """Anios, dias con viento y huecos por estacion AEMET (solo disponibilidad; no se mira ningun valor)."""
    inv = inventory_aemet()
    out = []
    for code, e in inv.items():
        s = pd.to_datetime(a.loc[a.indicativo == code, "date"]).sort_values()
        if s.empty:
            out.append({"indicativo": code, "nombre": e["nombre"], "n_dias_viento": 0})
            continue
        gaps = s.diff().dt.days.fillna(1) - 1
        yrs = s.dt.year.value_counts()
        full = int((yrs >= MIN_DAYS_YEAR).sum())
        out.append({"indicativo": code, "nombre": e["nombre"], "altitud_m": e["altitud"], "indsinop": e["indsinop"],
                    "n_dias_viento": len(s), "primera": s.iloc[0].date().isoformat(),
                    "ultima": s.iloc[-1].date().isoformat(), "anios_con_dato": int(len(yrs)),
                    "anios_80pct": full, "hueco_max_dias": int(gaps.max()),
                    "huecos_30d": int((gaps >= 30).sum())})
    return pd.DataFrame(out)


def pairs_table(siar, a):
    """Para cada SiAR, candidatas AEMET por distancia; par = la mas cercana con viento y >= 5 anios comunes."""
    sts, inv = stations_siar(), inventory_aemet()
    have = {k: set(g.date) for k, g in a.groupby("indicativo")}
    days = {s: set(siar.loc[siar.station_code == s, "date"]) for s in STATIONS}

    def row(s, k, dist, tipo):
        common = len(days[s] & have.get(k, set()))
        return {"siar": s, "aemet": k, "nombre": inv[k]["nombre"], "km": round(dist, 2), "dias_comunes": common,
                "anios_comunes": round(common / 365.25, 2), "tipo": tipo}
    rows = []
    for s in STATIONS:
        for dist, k in sorted((km(sts[s], (e["lat"], e["lon"])), k) for k, e in inv.items()):
            if len(days[s] & have.get(k, set())) / 365.25 >= MIN_YEARS:
                rows.append(row(s, k, dist, "principal" if dist <= MAX_KM else "lejano (>15 km)"))
                break
    # aeropuertos (informativo): cada uno con la SiAR mas cercana, aunque este a mas de 15 km
    for k, name in AIRPORTS.items():
        dist, s = min((km(sts[s], (inv[k]["lat"], inv[k]["lon"])), s) for s in STATIONS)
        hit = [r for r in rows if r["siar"] == s and r["aemet"] == k]
        if hit:
            hit[0]["tipo"] += f"; aeropuerto ({name})"
        else:
            rows.append(row(s, k, dist, f"aeropuerto ({name}), informativo"))
    p = pd.DataFrame(rows)
    return p.sort_values(["siar", "km"]).reset_index(drop=True)


# ===================================================================================== A1
def daily_pairs(pairs, siar, om, a):
    out = []
    for r in pairs.itertuples():
        d = siar[siar.station_code == r.siar].merge(a[a.indicativo == r.aemet][["date", "u2_aemet"]], on="date")
        d = d.merge(om[om.station_code == r.siar][["date", "u2_om"]], on="date", how="left")
        d["par"] = f"{r.siar}-{r.aemet}"
        d["siar"], d["aemet"], d["tipo"], d["km"] = r.siar, r.aemet, r.tipo, r.km
        out.append(d)
    d = pd.concat(out, ignore_index=True)
    ok = d.u2_aemet > 0                       # cociente definido solo con viento AEMET > 0 (fase 0)
    d["r_siar"] = np.where(ok, d.u2_siar / d.u2_aemet, np.nan)
    d["r_om"] = np.where(ok, d.u2_om / d.u2_aemet, np.nan)
    d["season"] = pd.to_datetime(d.date).dt.month.map(SEASONS)
    d["year"] = d.date.str[:4]
    return d


def _pair_stats(g, col):
    x = g[col].dropna()
    num_ = {"r_siar": "u2_siar", "r_om": "u2_om"}[col]
    gg = g.dropna(subset=[col])
    return {"n": len(x), "mediana": float(x.median()), "media": float(x.mean()),
            "cociente_de_medias": float(gg[num_].sum() / gg.u2_aemet.sum())}


def _strat_boot(d, col, stat, reps=lc.BOOT_REPS, seed=lc.BOOT_SEED):
    """Bootstrap de bloques par-anio, estratificado por par: cada par conserva su numero de anios.
    stat(dict par -> array de valores) -> escalar."""
    rng = np.random.default_rng(seed)
    blocks = {p: [g[col].dropna().to_numpy() for _, g in gp.groupby("year")] for p, gp in d.groupby("par")}
    out = np.empty(reps)
    for i in range(reps):
        samp = {}
        for p, bl in blocks.items():
            idx = rng.integers(0, len(bl), len(bl))
            samp[p] = np.concatenate([bl[j] for j in idx])
        out[i] = stat(samp)
    return out


def a1(d):
    rows = []
    for col in ("r_siar", "r_om"):
        for (par, tipo), g in d.groupby(["par", "tipo"]):
            for season, gs in [("anual", g)] + list(g.groupby("season")):
                st = _pair_stats(gs, col)
                if season == "anual":
                    bs = _strat_boot(gs, col, lambda s: float(np.median(next(iter(s.values())))), reps=1000)
                    st["ic95_lo"], st["ic95_hi"] = (float(x) for x in np.percentile(bs, [2.5, 97.5]))
                rows.append({"cociente": col, "par": par, "tipo": tipo, "estacion_anio": season,
                             "km": float(g.km.iloc[0]), **st})
    return pd.DataFrame(rows)


def pooled(d, col, season=None):
    """Mediana de pares (de las medianas diarias por par) con IC95 de bloques par-anio; pares a <= 15 km."""
    g = d[d.tipo.str.startswith("principal")]
    if season:
        g = g[g.season == season]

    def stat(s):
        return float(np.median([np.median(v) for v in s.values()]))
    v0 = stat({p: gp[col].dropna().to_numpy() for p, gp in g.groupby("par")})
    bs = _strat_boot(g, col, stat)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    # sensibilidad: jackknife por par (t con k-1 g.l.)
    from scipy.stats import t as tdist
    meds = {p: float(np.median(gp[col].dropna())) for p, gp in g.groupby("par")}
    k = len(meds)
    th = np.array([np.median([v for q, v in meds.items() if q != p]) for p in meds])
    se = math.sqrt((k - 1) / k * float(np.sum((th - th.mean()) ** 2)))
    q = float(tdist.ppf(0.975, k - 1))
    return {"cociente": col, "estacion_anio": season or "anual", "n_pares": k, "mediana_de_pares": v0,
            "ic95_lo": float(lo), "ic95_hi": float(hi), "jk_lo": v0 - q * se, "jk_hi": v0 + q * se,
            "pares_bajo_1": int(sum(v < 1 for v in meds.values())), "pares_sobre_1": int(sum(v > 1 for v in meds.values()))}


# ===================================================================================== A2
def sen_mk(years, vals):
    from scipy.stats import kendalltau, theilslopes
    y, v = np.asarray(years, float), np.asarray(vals, float)
    if len(v) < 5:
        return {"n_anios": len(v), "sen": np.nan, "sen_lo": np.nan, "sen_hi": np.nan, "mk_tau": np.nan, "mk_p": np.nan,
                "nivel": np.nan, "pct_anio": np.nan}
    s, _i, lo, hi = theilslopes(v, y, 0.95)
    tau, p = kendalltau(y, v)
    lvl = float(np.median(v))
    return {"n_anios": len(v), "sen": float(s), "sen_lo": float(lo), "sen_hi": float(hi), "mk_tau": float(tau),
            "mk_p": float(p), "nivel": lvl, "pct_anio": 100 * float(s) / lvl if lvl else np.nan}


def annual(df, key, col, how="mean"):
    g = df.dropna(subset=[col]).groupby([key, df.date.str[:4]])[col]
    t = g.agg(["count", how]).reset_index().rename(columns={"date": "year", how: "valor"})
    return t[t["count"] >= MIN_DAYS_YEAR]


def a2(siar, a, d, pairs):
    rows = []
    for s, g in annual(siar, "station_code", "u2_siar").groupby("station_code"):
        rows.append({"serie": "viento SiAR", "id": s, **sen_mk(g.year.astype(int), g.valor)})
    for k in sorted(set(pairs.aemet)):
        g = annual(a[a.indicativo == k], "indicativo", "u2_aemet")
        rows.append({"serie": "viento AEMET", "id": k, **sen_mk(g.year.astype(int), g.valor)})
    for p, g in annual(d, "par", "r_siar", how="median").groupby("par"):
        r = sen_mk(g.year.astype(int), g.valor)
        rows.append({"serie": "cociente SiAR/AEMET", "id": p, **r,
                     "deriva_mayor_2pct": bool(abs(r["pct_anio"]) > DRIFT) if np.isfinite(r["pct_anio"]) else None})
    return pd.DataFrame(rows)


# ===================================================================================== A3 y A4
def a3(a1t):
    f = RES / "sigpac_fracciones.csv"
    if not f.exists():
        return None, None
    fr = pd.read_csv(f)
    bias = pd.read_csv(STUDIES / "03_2_loso_openmeteo_ml/results/metrics_by_station.csv")
    bias = bias[(bias.scope == "F1") & (bias.method == "S0|HGB")].set_index("station_code")["bias"]
    an = a1t[(a1t.cociente == "r_siar") & (a1t.estacion_anio == "anual") & a1t.tipo.str.startswith("principal")]
    an = an.assign(siar=an.par.str[:4], aemet=an.par.str[5:])
    rows = []
    for r in an.itertuples():
        row = {"siar": r.siar, "aemet": r.aemet, "cociente_mediana": r.mediana, "sesgo_hgb_s0": float(bias[r.siar])}
        for rad in RADII:
            for who, code in (("siar", r.siar), ("aemet", r.aemet)):
                m = fr[(fr.punto == code) & (fr.radio_m == rad)]
                row[f"frac_{who}_{rad}"] = float(m.frac_regada.iloc[0]) if len(m) else np.nan
            row[f"dif_{rad}"] = row[f"frac_siar_{rad}"] - row[f"frac_aemet_{rad}"]
        rows.append(row)
    t = pd.DataFrame(rows)
    from scipy.stats import spearmanr
    cor = []
    for rad in RADII:
        for x in (f"frac_siar_{rad}", f"dif_{rad}"):
            for y in ("cociente_mediana", "sesgo_hgb_s0"):
                ok = t[[x, y]].dropna()
                rho, p = spearmanr(ok[x], ok[y]) if len(ok) >= 3 else (np.nan, np.nan)
                cor.append({"x": x, "y": y, "n": len(ok), "spearman_rho": float(rho), "p_descriptivo": float(p)})
    # sesgo de HGB-S0 frente a la fraccion de las 9 SiAR (aunque no tengan par a <= 15 km)
    for rad in RADII:
        m = fr[(fr.radio_m == rad) & fr.punto.isin(STATIONS)].set_index("punto")["frac_regada"]
        ok = pd.concat([m, bias], axis=1, keys=["f", "b"]).dropna()
        rho, p = spearmanr(ok.f, ok.b)
        cor.append({"x": f"frac_siar_{rad} (9 SiAR)", "y": "sesgo_hgb_s0", "n": len(ok), "spearman_rho": float(rho),
                    "p_descriptivo": float(p)})
    return t, pd.DataFrame(cor)


def island(lon, lat):
    lon, lat = np.asarray(lon), np.asarray(lat)
    return np.where(lon < 1.75, "Ibiza y Formentera", np.where((lon > 3.75) & (lat > 39.75), "Menorca", "Mallorca"))


def a4():
    f = RES / "sigpac_regadio_recintos.csv.gz"
    if not f.exists():
        return None
    r = pd.read_csv(f)
    sts = stations_siar()
    dist = np.column_stack([lc.haversine_km(r.lat.to_numpy(), r.lon.to_numpy(), la, lo) for la, lo in sts.values()])
    r["km_siar"] = dist.min(1)
    r["siar_cercana"] = np.array(list(sts))[dist.argmin(1)]
    r["ha_regadas"] = r.superficie_ha * r.coef_regadio / 100
    r["isla"] = island(r.lon, r.lat)
    r["tramo"] = pd.cut(r.km_siar, DIST_BINS, labels=DIST_LABELS, right=False)
    rows = []
    for isla, g in [("Baleares", r)] + list(r.groupby("isla")):
        tot, tot_bruto = g.ha_regadas.sum(), g.superficie_ha.sum()
        for t in DIST_LABELS:
            m = g.tramo == t
            rows.append({"isla": isla, "tramo_km": t, "ha_regadas": float(g.ha_regadas[m].sum()),
                         "pct_ha_regadas": 100 * float(g.ha_regadas[m].sum()) / tot,
                         "pct_ha_recintos_regadio": 100 * float(g.superficie_ha[m].sum()) / tot_bruto,
                         "n_recintos": int(m.sum())})
    return pd.DataFrame(rows)


def reparto(t1, h1, h2):
    """Regla 3: cuanto del cociente Open-Meteo/SiAR se debe a cada parte, en escala logaritmica:
    ln(OM/SiAR) = ln(OM/AEMET) - ln(SiAR/AEMET). Con las medianas de pares (principal) y por par."""
    def part(r_om, r_si):
        tot = math.log(r_om) - math.log(r_si)
        return {"om_sobre_siar": r_om / r_si, "parte_open_meteo_pct": 100 * math.log(r_om) / tot,
                "parte_siar_pct": -100 * math.log(r_si) / tot}
    rows = [{"par": "mediana de pares (principal)", **part(h2["mediana_de_pares"], h1["mediana_de_pares"])}]
    an = t1[(t1.estacion_anio == "anual") & t1.tipo.str.startswith("principal")]
    for par, g in an.groupby("par"):
        m = g.set_index("cociente")["mediana"]
        rows.append({"par": par, **part(m["r_om"], m["r_siar"])})
    return pd.DataFrame(rows)


# ===================================================================================== regla
def decide(h1, h2):
    h91 = bool(h1["mediana_de_pares"] < H91_MAX and h1["ic95_hi"] < 1)
    h92 = bool(h2["mediana_de_pares"] > H92_MIN and h2["ic95_lo"] > 1)
    rule = {(True, False): 1, (False, True): 2, (True, True): 3, (False, False): 4}[(h91, h92)]
    return h91, h92, rule


def figure(t1, pool):
    """Cociente por par (mediana diaria e IC95) y mediana de pares, SiAR/AEMET y Open-Meteo/AEMET."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker  # noqa: F401
    an = t1[(t1.estacion_anio == "anual") & t1.tipo.str.startswith("principal")].copy()
    pars = sorted(an.par.unique(), key=lambda p: an[(an.par == p) & (an.cociente == "r_siar")].mediana.iloc[0])
    fig, ax = plt.subplots(figsize=(6.4, 4.4), dpi=150)
    col = {"r_siar": ("#257de0", "SiAR / AEMET"), "r_om": ("#f47230", "Open-Meteo / AEMET")}
    for k, (c, lab) in col.items():
        g = an[an.cociente == k].set_index("par").loc[pars]
        y = np.arange(len(pars)) + (0.15 if k == "r_siar" else -0.15)
        ax.hlines(y, g.ic95_lo, g.ic95_hi, color=c, lw=2)
        ax.plot(g.mediana, y, "o", color=c, ms=6, mec="white", mew=1, label=lab)
        pv = pool[(pool.cociente == k) & (pool.estacion_anio == "anual")].iloc[0]
        ax.axvline(pv.mediana_de_pares, color=c, lw=1, ls=":")
    ax.axvline(1, color="#444", lw=1)
    for v in (H91_MAX, H92_MIN):
        ax.axvline(v, color="#999", lw=0.8, ls="--")
    ax.set_xscale("log")
    ax.set_xticks([0.25, 0.5, 0.85, 1, 1.15, 2])
    ax.set_xticklabels(["0,25", "0,5", "0,85", "1", "1,15", "2"])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlim(0.22, 2.3)
    ax.set_yticks(np.arange(len(pars)))
    ax.set_yticklabels([f"{p} ({an[an.par == p].km.iloc[0]:.1f} km)".replace(".", ",") for p in pars], fontsize=8)
    ax.set_xlabel("Cociente de viento a 2 m (mediana diaria, IC 95 %; escala log)")
    ax.set_title("Viento a 2 m frente a AEMET, 9 pares a ≤ 15 km, 2004–2025", fontsize=10)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="x", color="#e5e5e5", lw=0.6)
    ax.legend(loc="upper left", fontsize=8, frameon=False)
    fig.text(0.01, 0.01, "Líneas de puntos: mediana de pares. AEMET a 10 m × 0,748 (FAO-56 ec. 47); altura no verificada.",
             fontsize=6.5, color="#666")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    (HERE / "figures").mkdir(exist_ok=True)
    fig.savefig(HERE / "figures/a1_cocientes.png")
    plt.close(fig)


# ===================================================================================== main
def fase0():
    RES.mkdir(exist_ok=True)
    a = load_aemet_raw()
    inv = inventory_table(a)
    inv.to_csv(RES / "fase0_inventario_aemet.csv", index=False)
    a = load_aemet()
    p = pairs_table(load_siar(), a)
    p.to_csv(RES / "fase0_pares.csv", index=False)
    print(inv.to_string(index=False))
    print(p.to_string(index=False))


def report():
    RES.mkdir(exist_ok=True)
    siar, om, a = load_siar(), load_om(), load_aemet()
    pairs = pd.read_csv(RES / "fase0_pares.csv")
    d = daily_pairs(pairs, siar, om, a)
    t1 = a1(d)
    t1.to_csv(RES / "a1_cocientes_por_par.csv", index=False)
    pool = [pooled(d, c, s) for c in ("r_siar", "r_om") for s in (None, "DJF", "MAM", "JJA", "SON")]
    pool = pd.DataFrame(pool)
    pool.to_csv(RES / "a1_mediana_de_pares.csv", index=False)
    h1 = pool[(pool.cociente == "r_siar") & (pool.estacion_anio == "anual")].iloc[0].to_dict()
    h2 = pool[(pool.cociente == "r_om") & (pool.estacion_anio == "anual")].iloc[0].to_dict()
    h91, h92, rule = decide(h1, h2)
    figure(t1, pool)
    rep = reparto(t1, h1, h2)
    rep.to_csv(RES / "reparto_regla3.csv", index=False)
    t2 = a2(siar, a, d, pairs)
    t2.to_csv(RES / "a2_tendencias.csv", index=False)
    t3, c3 = a3(t1)
    if t3 is not None:
        t3.to_csv(RES / "a3_entorno.csv", index=False)
        c3.to_csv(RES / "a3_correlaciones.csv", index=False)
    t4 = a4()
    if t4 is not None:
        t4.to_csv(RES / "a4_cobertura.csv", index=False)
    drift = t2[(t2.serie == "cociente SiAR/AEMET") & (t2.deriva_mayor_2pct == True)].id.tolist()  # noqa: E712
    dec = {"thresholds": "config/thresholds_v9.json", "H9_1": h91, "H9_2": h92, "regla": rule,
           "H9_1_valor": h1, "H9_2_valor": h2,
           "reparto_regla3": rep.iloc[0].to_dict() if rule == 3 else None, "deriva_mayor_2pct": drift,
           "n_dias_pares": int(d.r_siar.notna().sum()),
           "entradas_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in sorted(
               [ROOT / "data/processed/openmeteo_archive.csv", ROOT / "data/reference/siar_inputs_2004_2019.csv",
                ROOT / "data/reference/siar_inputs_2020_2025.csv"]
               + [q for dd in AEMET_DIRS for q in dd.glob("diarios_*.json.gz")])}}
    (RES / "decision.json").write_text(json.dumps(dec, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in dec.items() if k != "entradas_sha256"}, indent=1, default=str))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fase0", "report"])
    a = ap.parse_args()
    fase0() if a.cmd == "fase0" else report()


if __name__ == "__main__":
    main()
