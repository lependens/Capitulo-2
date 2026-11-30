"""Estudio 05: metricas, IC pareados, hipotesis B5.1-B5.4, regla de interpretacion literal, figuras y manifiesto.

Lee results/units.csv.gz (de balance.py run) y config/thresholds_v5.json (CONGELADO).

Uso:
    python studies/05_balance_hidrico/report.py
"""

import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import balance as B  # noqa: E402

RESULTS, FIGURES = HERE / "results", HERE / "figures"
SEED, NBOOT, MAX_MISSING = 20261126, 2000, 36
PRACTICAL = 0.05

NAMES = {
    "PM": "PM SIAR de la propia estacion (referencia)",
    "OM_crudo": "Open-Meteo crudo",
    "PM_estacion_mas_cercana_mismo_dia": "PM estacion mas cercana",
    "OM_AHC_mensual_medio_entrenamiento": "OM + AHC mensual",
    "PM_IDW_estaciones_entrenamiento_mismo_dia": "IDW mismo dia",
    "S0|HGB": "HGB-S0 (sin sensor)",
    "S2|HGB": "HGB-S2 (+T, HR)",
    "L2|HGB": "HGB-L2 (solo sensor)",
    "media_S0": "media S0 (0,5 HGB-S0 + 0,5 IDW)",
    "media_S2": "media S2 (0,5 HGB-S2 + 0,5 IDW)",
    "residuo_IDW": "residuo_IDW (03.3)",
}
SHORT = {
    "OM_crudo": "OM crudo", "PM_estacion_mas_cercana_mismo_dia": "Estacion cercana",
    "OM_AHC_mensual_medio_entrenamiento": "OM + AHC", "PM_IDW_estaciones_entrenamiento_mismo_dia": "IDW",
    "S0|HGB": "HGB-S0", "S2|HGB": "HGB-S2", "L2|HGB": "HGB-L2", "media_S0": "media S0",
    "media_S2": "media S2", "residuo_IDW": "residuo_IDW",
}
CROP_NAMES = {"cesped": "Cesped", "almendro": "Almendro", "olivo": "Olivo", "vina": "Vina",
              "citricos": "Citricos", "tomate_verano": "Tomate de verano"}
SOIL_NAMES = {"franco_arenoso": "franco-arenoso", "franco_arcilloso": "franco-arcilloso (T19 silt clay loam)"}
EVAL = [s for s in B.SOURCES if s != "PM"]
IDW, NEAR, S0 = "PM_IDW_estaciones_entrenamiento_mismo_dia", "PM_estacion_mas_cercana_mismo_dia", "S0|HGB"
PAIRS = [  # (a, b): diferencia de error absoluto medio a - b
    (S0, IDW), (S0, NEAR), (S0, "OM_AHC_mensual_medio_entrenamiento"), (S0, "S2|HGB"),
    ("media_S0", S0), ("residuo_IDW", S0), ("media_S2", "S2|HGB"), ("media_S0", IDW), ("residuo_IDW", "media_S0"),
]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------ tablas
def error_table(units, metric="R"):
    """Una fila por (scheme, rain, crop, soil, station, year) con e = metric_fuente / metric_PM - 1 por fuente."""
    keys = ["scheme", "fold", "rain", "crop", "soil", "station_code", "year"]
    w = units.pivot_table(index=keys, columns="source", values=metric).reset_index()
    ref = w["PM"].where(w["PM"] > 0)
    for s in EVAL:
        w["e|" + s] = w[s] / ref - 1
    miss = units[units.source == "PM"].set_index(keys)["dias_fuera_cohorte"]
    w["dias_fuera_cohorte"] = miss.reindex(pd.MultiIndex.from_frame(w[keys])).to_numpy()
    w["valida"] = w["dias_fuera_cohorte"] <= MAX_MISSING
    w["ref_no_positiva"] = w["PM"].le(0)
    return w


def boot_idx(n, seed=SEED, nboot=NBOOT):
    return np.random.default_rng(seed).integers(0, n, size=(nboot, n))


def ci(samples):
    lo, hi = np.nanpercentile(samples, [2.5, 97.5])
    return float(lo), float(hi)


def summarize(w, units, scheme="F1_loso", rain="siar", subset="validas", metric="R"):
    """Resumen por cultivo, suelo y fuente + diferencias pareadas, con los mismos remuestreos para todo."""
    d = w[(w.scheme == scheme) & (w.rain == rain)]
    if subset == "validas":
        d = d[d.valida]
    uid = d[["station_code", "year"]].drop_duplicates().sort_values(["station_code", "year"]).reset_index(drop=True)
    idx = boot_idx(len(uid))
    pos = {(r.station_code, r.year): i for i, r in enumerate(uid.itertuples())}
    u = units[(units.scheme == scheme) & (units.rain == rain)]
    rows, prs = [], []
    for (crop, soil), g in d.groupby(["crop", "soil"]):
        g = g.assign(_u=[pos[(a, b)] for a, b in zip(g.station_code, g.year)]).sort_values("_u")
        assert g["_u"].tolist() == list(range(len(uid))), "unidades distintas entre cultivos"
        E = {s: g["e|" + s].to_numpy() for s in EVAL}
        mae_b = {s: np.nanmean(np.abs(E[s])[idx], axis=1) for s in EVAL}
        bias_b = {s: np.nanmean(E[s][idx], axis=1) for s in EVAL}
        uu = u[(u.crop == crop) & (u.soil == soil)].merge(uid, on=["station_code", "year"])
        for s in ["PM"] + EVAL:
            us = uu[uu.source == s]
            rec = {"scheme": scheme, "rain": rain, "subset": subset, "metric": metric, "crop": crop, "soil": soil,
                   "source": s, "n_unidades": len(uid), "R_mm_anio": us["R"].mean(), "I_mm_anio": us["I"].mean(),
                   "riegos_anio": us["n_riegos"].mean(), "percolacion_mm_anio": us["DP"].mean()}
            if s != "PM":
                e = E[s]
                tot = g.groupby("station_code")[[s, "PM"]].sum()
                est = tot[s] / tot["PM"] - 1
                rec.update({
                    "sesgo_pct": 100 * np.nanmean(e), "sesgo_ic_lo": 100 * ci(bias_b[s])[0], "sesgo_ic_hi": 100 * ci(bias_b[s])[1],
                    "error_abs_medio_pct": 100 * np.nanmean(np.abs(e)),
                    "error_abs_ic_lo": 100 * ci(mae_b[s])[0], "error_abs_ic_hi": 100 * ci(mae_b[s])[1],
                    "p90_abs_pct": 100 * np.nanpercentile(np.abs(e), 90),
                    "peor_estacion": est.abs().idxmax(), "peor_estacion_pct": 100 * est[est.abs().idxmax()],
                    "unidades_ref_no_positiva": int(g["ref_no_positiva"].sum()),
                })
            rows.append(rec)
        pairs = list(PAIRS)
        best = min(B.CORRECTED, key=lambda s: np.nanmean(np.abs(E[s])))
        pairs += [(s, best) for s in B.CORRECTED if s != best and (s, best) not in pairs]
        for a, b in pairs:
            diff = mae_b[a] - mae_b[b]
            pt = np.nanmean(np.abs(E[a])) - np.nanmean(np.abs(E[b]))
            lo, hi = ci(diff)
            prs.append({"scheme": scheme, "rain": rain, "subset": subset, "metric": metric, "crop": crop, "soil": soil,
                        "a": a, "b": b, "b_es_mejor_corregida": b == best and a in B.CORRECTED,
                        "dif_error_abs_pts": 100 * pt, "ic_lo": 100 * lo, "ic_hi": 100 * hi})
    return pd.DataFrame(rows), pd.DataFrame(prs)


# -------------------------------------------------------------------------------------- hipotesis
def hypotheses(summ, pairs):
    s = summ[(summ.source != "PM")].set_index(["crop", "soil", "source"])
    crops, soils = sorted(summ.crop.unique()), sorted(summ.soil.unique())
    out = {}
    # B5.1
    det = {}
    for c in crops:
        for so in soils:
            r = s.loc[(c, so, "OM_crudo")]
            det[f"{c}|{so}"] = {"sesgo_pct": round(r.sesgo_pct, 2), "ic": [round(r.sesgo_ic_lo, 2), round(r.sesgo_ic_hi, 2)],
                                "cumple": bool(r.sesgo_pct > 10 and r.sesgo_ic_lo > 5)}
    out["B5_1"] = {"cumple": all(v["cumple"] for v in det.values()),
                   "n_cumple": sum(v["cumple"] for v in det.values()), "de": len(det), "detalle": det}
    # B5.2 (franco-arenoso)
    p = pairs.set_index(["crop", "soil", "a", "b"])
    det, n, n5 = {}, 0, 0
    for c in crops:
        d1, d2 = p.loc[(c, "franco_arenoso", S0, IDW)], p.loc[(c, "franco_arenoso", S0, NEAR)]
        ok = bool(d1.dif_error_abs_pts < 0 and d1.ic_hi < 0 and d2.dif_error_abs_pts < 0 and d2.ic_hi < 0)
        big = bool(ok and d1.dif_error_abs_pts <= -5 and d2.dif_error_abs_pts <= -5)
        n += ok
        n5 += big
        det[c] = {"S0_menos_IDW": [round(d1.dif_error_abs_pts, 2), round(d1.ic_lo, 2), round(d1.ic_hi, 2)],
                  "S0_menos_vecina": [round(d2.dif_error_abs_pts, 2), round(d2.ic_lo, 2), round(d2.ic_hi, 2)],
                  "cumple": ok, "diferencia_ge_5_puntos": big}
    out["B5_2"] = {"cumple": n >= 4, "n_cultivos_cumple": n, "n_cultivos_con_diferencia_ge_5": n5,
                   "cumple_con_diferencia_ge_5": bool(n >= 4 and n5 >= 4), "detalle": det}
    # B5.3
    det = {}
    for c in crops:
        for so in soils:
            m = {k: s.loc[(c, so, k)].error_abs_medio_pct for k in B.CORRECTED}
            best = min(m, key=m.get)
            gap = max(m.values()) - m[best]
            det[f"{c}|{so}"] = {"mejor": best, "error_abs_mejor": round(m[best], 2),
                                "peor": max(m, key=m.get), "distancia_max_pts": round(gap, 2), "cumple": bool(gap < 5)}
    out["B5_3"] = {"cumple": all(v["cumple"] for v in det.values()),
                   "n_cumple": sum(v["cumple"] for v in det.values()), "de": len(det), "detalle": det}
    # B5.4 (informativo)
    det = {}
    for c in crops:
        for so in soils:
            for a in ("media_S0", "residuo_IDW"):
                r = p.loc[(c, so, a, S0)]
                det[f"{c}|{so}|{a}"] = {"dif_pts": round(r.dif_error_abs_pts, 2), "ic": [round(r.ic_lo, 2), round(r.ic_hi, 2)],
                                        "cambia_mas_de_5_puntos": bool(abs(r.dif_error_abs_pts) >= 5)}
    out["B5_4_informativo"] = {"alguna_cambia_mas_de_5_puntos": any(v["cambia_mas_de_5_puntos"] for v in det.values()),
                               "detalle": det}
    return out


def rule(h):
    """Regla de interpretacion de thresholds_v5.json, aplicada al pie de la letra."""
    b1, b2, b3 = h["B5_1"]["cumple"], h["B5_2"]["cumple"], h["B5_3"]["cumple"]
    if not b1:
        msg = "B5.1 no se cumple: el argumento del riego de mas con Open-Meteo crudo no se sostiene, y se dice asi."
    elif b3:
        msg = "Lo que importa es corregir Open-Meteo; con cualquier correccion se riega bien."
        if b2 and h["B5_2"]["cumple_con_diferencia_ge_5"]:
            msg += " Y el modelo del proyecto es la correccion mas fiel en cada finca."
    else:
        msg = ("B5.1 se cumple pero B5.3 no: la regla no fija mensaje para este caso. Hay que corregir Open-Meteo, pero no "
               "basta cualquier correccion (ver B5.3 y B5.2).")
    return {"B5_1": b1, "B5_2": b2, "B5_2_con_diferencia_ge_5": h["B5_2"]["cumple_con_diferencia_ge_5"], "B5_3": b3,
            "mensaje": msg}


# ----------------------------------------------------------------------------------------- figuras
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
BLUE, ORANGE, NEUTRAL = "#257de0", "#f47230", "#f2f2f2"


def _style(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(colors=INK2, labelcolor=INK, labelsize=8, length=0)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def fig_por_fuente(summ, col, lo, hi, title, xlabel, path, band):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    crops = list(CROP_NAMES)
    fig, axes = plt.subplots(2, 3, figsize=(12, 7.5), sharex=True, sharey=True)
    for ax, c in zip(axes.flat, crops):
        g = summ[(summ.crop == c) & (summ.source != "PM")].set_index("source").loc[EVAL[::-1]]
        y = np.arange(len(g))
        ax.axvspan(*band, color=NEUTRAL, zorder=0)
        if band[0] < 0:
            ax.axvline(0, color=INK2, lw=0.8)
        for i, (s, r) in enumerate(g.iterrows()):
            colr = ORANGE if s == "OM_crudo" else BLUE
            ax.plot([r[lo], r[hi]], [i, i], color=colr, lw=2, solid_capstyle="round")
            ax.plot(r[col], i, "o", ms=6, color=colr, mec="white", mew=1.5)
        ax.set_yticks(y, [SHORT[s] for s in g.index])
        ax.set_title(CROP_NAMES[c], fontsize=10, color=INK, loc="left")
        _style(ax)
    for ax in axes[-1]:
        ax.set_xlabel(xlabel, fontsize=8, color=INK2)
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=INK)
    fig.text(0.01, 0.005, "Punto: media de las estaciones-anio validas (F1, lluvia SIAR, suelo franco-arenoso). Linea: IC95 bootstrap. "
             "Franja gris: incertidumbre tipica del Kc (+/-10 %). Naranja: Open-Meteo crudo.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.96))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def fig_por_estacion(w, path, scheme="F1_loso", rain="siar", soil="franco_arenoso"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
    cmap = LinearSegmentedColormap.from_list("div", ["#1757ac", "#84b9f3", "#f2f2f2", "#f7a47a", "#c4470f"])
    d = w[(w.scheme == scheme) & (w.rain == rain) & (w.soil == soil) & w.valida]
    fig, axes = plt.subplots(2, 3, figsize=(13, 8.5), sharex=True, sharey=True)
    for ax, c in zip(axes.flat, CROP_NAMES):
        g = d[d.crop == c].groupby("station_code")[["PM"] + EVAL].sum()
        m = np.vstack([100 * (g[s] / g["PM"] - 1) for s in EVAL])
        im = ax.imshow(m, cmap=cmap, norm=TwoSlopeNorm(0, -40, 40), aspect="auto")
        for i in range(m.shape[0]):
            for j in range(m.shape[1]):
                ax.text(j, i, f"{m[i, j]:+.0f}", ha="center", va="center", fontsize=6.5,
                        color="white" if abs(m[i, j]) > 25 else INK)
        ax.set_xticks(range(len(g)), g.index, fontsize=7, rotation=90)
        ax.set_yticks(range(len(EVAL)), [SHORT[s] for s in EVAL], fontsize=7)
        ax.set_title(CROP_NAMES[c], fontsize=10, color=INK, loc="left")
        ax.tick_params(length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
    cb = fig.colorbar(im, ax=axes, shrink=0.6, pad=0.02)
    cb.set_label("desviacion del riego de 2020-2025 frente a la PM de la estacion (%)", fontsize=8)
    fig.suptitle("Desviacion del riego por estacion (suma de los anios validos, F1, suelo franco-arenoso)", x=0.01,
                 ha="left", fontsize=11, color=INK)
    fig.savefig(path, dpi=150, facecolor="white", bbox_inches="tight")
    plt.close(fig)


# -------------------------------------------------------------------------------------------- main
def main():
    cfg, crops, soils = B.load_config()
    assert cfg["status"] == "CONGELADO", "los criterios no estan congelados"
    units = pd.read_csv(RESULTS / "units.csv.gz")
    # Como en el 03.2: "fuera Mallorca" (3 estaciones de entrenamiento) se informa aparte y no entra en F2
    units.loc[units.fold == "F2_Mallorca_informativo", "scheme"] = "F2_mallorca_informativo"
    if "om" in set(units.rain):
        # Informativo: lo que le pasaria al usuario de verdad (su ET0 y la lluvia de Open-Meteo) frente a la referencia
        # completa (PM y lluvia SIAR de la estacion). Mezcla el error de la ET0 con el de la lluvia.
        user = pd.concat([units[(units.rain == "om") & (units.source != "PM")],
                          units[(units.rain == "siar") & (units.source == "PM")]]).assign(rain="om_frente_a_siar")
        units = pd.concat([units, user], ignore_index=True)
    rains = [r for r in ("siar", "om", "om_frente_a_siar") if r in set(units.rain)]
    w = error_table(units, "R")
    wI = error_table(units, "I")

    blocks = []
    for scheme in ("F1_loso", "F2_island", "F2_mallorca_informativo"):
        for rain in rains:
            for subset in ("validas", "todas"):
                blocks.append(summarize(w, units, scheme, rain, subset, "R"))
    blocks.append(summarize(wI, units, "F1_loso", "siar", "validas", "I"))
    summ = pd.concat([b[0] for b in blocks], ignore_index=True)
    pairs = pd.concat([b[1] for b in blocks], ignore_index=True)

    main_s = summ[(summ.scheme == "F1_loso") & (summ.rain == "siar") & (summ.subset == "validas") & (summ.metric == "R")]
    main_p = pairs[(pairs.scheme == "F1_loso") & (pairs.rain == "siar") & (pairs.subset == "validas") & (pairs.metric == "R")]
    h = hypotheses(main_s, main_p)
    r = rule(h)
    # Las mismas hipotesis en las variantes, solo como informacion
    variantes = {}
    for (sc, ra, sb, me), g in summ.groupby(["scheme", "rain", "subset", "metric"]):
        if (sc, ra, sb, me) == ("F1_loso", "siar", "validas", "R") or sc != "F1_loso":
            continue
        gp = pairs[(pairs.scheme == sc) & (pairs.rain == ra) & (pairs.subset == sb) & (pairs.metric == me)]
        hv = hypotheses(g, gp)
        variantes[f"{sc}|lluvia_{ra}|{sb}|{me}"] = {k: v["cumple"] for k, v in hv.items() if "cumple" in v}

    RESULTS.mkdir(exist_ok=True)
    FIGURES.mkdir(exist_ok=True)
    rnd = lambda df: df.round(3)  # noqa: E731
    rnd(summ).to_csv(RESULTS / "metrics_summary.csv", index=False)
    rnd(pairs).to_csv(RESULTS / "paired_ci.csv", index=False)
    cols = ["scheme", "fold", "rain", "crop", "soil", "station_code", "year", "valida", "dias_fuera_cohorte", "PM"] + \
           EVAL + ["e|" + s for s in EVAL]
    rnd(w[cols]).to_csv(RESULTS / "errors_by_unit.csv.gz", index=False, compression="gzip")

    nvalid = int(w[(w.scheme == "F1_loso") & (w.rain == "siar")][["station_code", "year", "valida"]].drop_duplicates().valida.sum())
    excl = (w[(w.scheme == "F1_loso") & (w.rain == "siar") & ~w.valida][["station_code", "year", "dias_fuera_cohorte"]]
            .drop_duplicates().astype({"year": int}).to_dict("records"))
    interp = {
        "estudio": "05_balance_hidrico",
        "criterios": "config/thresholds_v5.json (CONGELADO, PR #35)",
        "analisis_principal": "F1, lluvia SIAR, unidades validas, metrica R (riego neto corregido por almacenamiento)",
        "unidades_validas": nvalid, "unidades_excluidas": excl,
        "hipotesis": h, "regla": r,
        "variantes_informativas": variantes,
        "vara_de_medir": "incertidumbre del Kc +/-10-20 % y de la eficiencia del riego: lo que cae dentro no tiene importancia practica",
        "generado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (RESULTS / "interpretation.json").write_text(json.dumps(interp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    sandy = main_s[main_s.soil == "franco_arenoso"]
    fig_por_fuente(sandy, "error_abs_medio_pct", "error_abs_ic_lo", "error_abs_ic_hi",
                   "Error absoluto medio del riego anual por fuente de ET0 y cultivo", "error absoluto medio (%)",
                   FIGURES / "error_riego_por_fuente_y_cultivo.png", (0, 10))
    fig_por_fuente(sandy, "sesgo_pct", "sesgo_ic_lo", "sesgo_ic_hi",
                   "Sesgo del riego anual por fuente de ET0 y cultivo", "sesgo medio (%)",
                   FIGURES / "sesgo_riego_por_fuente_y_cultivo.png", (-10, 10))
    fig_por_estacion(w, FIGURES / "error_riego_por_estacion.png")

    try:
        commit = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = ""
    inputs = [B.CONFIG, B.PRED_032, B.PRED_033, B.REFERENCE, B.RAIN_SIAR, B.STATIONS] + ([B.RAIN_OM] if B.RAIN_OM.exists() else [])
    import matplotlib
    man = {
        "study": "05_balance_hidrico", "git_commit": commit,
        "inputs_sha256": {str(p.relative_to(B.ROOT)): sha256(p) for p in inputs},
        "units_csv_sha256": sha256(RESULTS / "units.csv.gz"),
        "bootstrap": {"replicas": NBOOT, "semilla": SEED, "unidad": "estacion-anio", "ic": "percentiles 2,5-97,5"},
        "unidad_valida_max_dias_fuera_cohorte": MAX_MISSING,
        "lluvias": rains, "esquemas": ["F1_loso", "F2_island (Ibiza y Menorca)", "F2_mallorca_informativo"],
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                     "matplotlib": matplotlib.__version__},
        "generated_utc": interp["generado_utc"],
    }
    (RESULTS / "run_manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(r, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
