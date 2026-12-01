"""Estudio 05.1: metricas, IC pareados, L1, L2, regla literal, informativos, figuras y manifiesto.

Lee results/units.csv.gz (run.py), results/error_semanal_mensual.csv (semanal.py) y config/thresholds_v5_1.json
(CONGELADO; tabla de Kc dual aprobada en el PR #46). Reutiliza el bootstrap, los nombres y el estilo del 05.

Error de riego: e = R(fuente, lluvia, modo de Kc) / R(PM de la estacion, lluvia SIAR, mismo modo) - 1, por estacion-anio
(lo que le pasa al usuario frente a la referencia). Unidades validas: las del 05 (<= 36 dias fuera de la cohorte).

Uso:
    python studies/05_1_lluvia_kc_dual/report.py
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
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "studies/05_balance_hidrico"))
sys.path.insert(0, str(HERE))
import importlib.util  # noqa: E402

import balance as B  # noqa: E402
import run as RUN  # noqa: E402

_spec = importlib.util.spec_from_file_location("report05", ROOT / "studies/05_balance_hidrico/report.py")
R05 = importlib.util.module_from_spec(_spec)  # informe del 05 (mismo nombre de fichero que este)
_spec.loader.exec_module(R05)

RESULTS, FIGURES = HERE / "results", HERE / "figures"
CONFIG = ROOT / "config/thresholds_v5_1.json"
SEED, NBOOT, MAX_MISSING = 20261126, 2000, 36
PRACTICAL = 3.0  # puntos (statistics.practical_threshold_pct)
S0 = "S0|HGB"
SOIL = "franco_arenoso"
RAIN_NAMES = {"siar": "SIAR (referencia)", "om": "OM cruda", "om_umbral": "OM umbral", "om_cuantiles": "OM cuantiles",
              "siar_idw": "SIAR IDW", "ag": "AgERA5 cruda", "ag_cuantiles": "AgERA5 cuantiles"}
CROPS = list(R05.CROP_NAMES)
EVAL = R05.EVAL


def sha256(p):
    return R05.sha256(p)


# ------------------------------------------------------------------------------------------ tablas
def error_table(units):
    keys = ["scheme", "fold", "kc", "crop", "soil", "station_code", "year"]
    ref = units[(units.source == "PM") & (units.rain == "siar")].set_index(keys)
    d = units.set_index(keys).join(ref[["R", "dias_fuera_cohorte"]].rename(columns={"R": "R_ref", "dias_fuera_cohorte": "_m"}))
    d = d.reset_index()
    d["e"] = d["R"] / d["R_ref"].where(d["R_ref"] > 0) - 1
    d["valida"] = d["_m"] <= MAX_MISSING
    return d.drop(columns="_m")


class Boot:
    """Mismos remuestreos de unidades (estacion, anio) para todas las comparaciones de un esquema."""

    def __init__(self, w, scheme):
        u = w[(w.scheme == scheme) & w.valida][["station_code", "year"]].drop_duplicates()
        self.uid = u.sort_values(["station_code", "year"]).reset_index(drop=True)
        self.pos = {(r.station_code, r.year): i for i, r in enumerate(self.uid.itertuples())}
        self.idx = R05.boot_idx(len(self.uid), SEED, NBOOT)

    def vec(self, g):
        """e ordenado por unidad (nan si falta)."""
        v = np.full(len(self.uid), np.nan)
        for a, b, e in zip(g.station_code, g.year, g.e):
            if (a, b) in self.pos:
                v[self.pos[(a, b)]] = e
        return v

    def stat(self, v, f):
        return f(v), f(v[self.idx], axis=1) if f is not None else None


def sel(w, scheme="F1_loso", kc="simple", rain="siar", crop=None, soil=SOIL, source=S0):
    d = w[(w.scheme == scheme) & (w.kc == kc) & (w.rain == rain) & (w.soil == soil) & (w.source == source) & w.valida]
    return d if crop is None else d[d.crop == crop]


def summary(w, bt, scheme):
    rows = []
    d = w[(w.scheme == scheme) & w.valida & (w.source != "PM")]
    for (kc, rain, crop, soil, src), g in d.groupby(["kc", "rain", "crop", "soil", "source"]):
        v = bt.vec(g)
        mae_b = np.nanmean(np.abs(v)[bt.idx], axis=1)
        bias_b = np.nanmean(v[bt.idx], axis=1)
        rows.append({"scheme": scheme, "kc": kc, "rain": rain, "crop": crop, "soil": soil, "source": src,
                     "n_unidades": int(np.sum(~np.isnan(v))),
                     "sesgo_pct": 100 * np.nanmean(v), "sesgo_ic_lo": 100 * R05.ci(bias_b)[0],
                     "sesgo_ic_hi": 100 * R05.ci(bias_b)[1],
                     "error_abs_medio_pct": 100 * np.nanmean(np.abs(v)), "error_abs_ic_lo": 100 * R05.ci(mae_b)[0],
                     "error_abs_ic_hi": 100 * R05.ci(mae_b)[1], "R_mm_anio": g["R"].mean(),
                     "riegos_anio": g["n_riegos"].mean()})
    ref = w[(w.scheme == scheme) & w.valida & (w.source == "PM")]
    for (kc, rain, crop, soil), g in ref.groupby(["kc", "rain", "crop", "soil"]):
        rows.append({"scheme": scheme, "kc": kc, "rain": rain, "crop": crop, "soil": soil, "source": "PM",
                     "n_unidades": len(g), "R_mm_anio": g["R"].mean(), "riegos_anio": g["n_riegos"].mean(),
                     "E_suelo_mm_anio": g["E"].mean() if "E" in g else np.nan})
    return pd.DataFrame(rows)


def mae_diff(w, bt, a, b, **kw):
    """Diferencia de error absoluto medio a - b (puntos) con IC; a y b: dicts con rain/kc/source."""
    va = bt.vec(sel(w, **{**kw, **a}))
    vb = bt.vec(sel(w, **{**kw, **b}))
    pt = 100 * (np.nanmean(np.abs(va)) - np.nanmean(np.abs(vb)))
    boot = 100 * (np.nanmean(np.abs(va)[bt.idx], axis=1) - np.nanmean(np.abs(vb)[bt.idx], axis=1))
    lo, hi = R05.ci(boot)
    return pt, lo, hi


# -------------------------------------------------------------------------------------- hipotesis
def hyp_L1(w, bt):
    rows = []
    for c in CROPS:
        pt, lo, hi = mae_diff(w, bt, {"rain": "om_cuantiles"}, {"rain": "om"}, crop=c, kc="simple")
        rows.append({"crop": c, "dif_pts": pt, "ic_lo": lo, "ic_hi": hi, "cumple": bool(hi < 0 and pt <= -PRACTICAL)})
    n = sum(r["cumple"] for r in rows)
    return {"por_cultivo": rows, "n_cumple": n, "cumple": n >= 4,
            "definicion": "Kc simple, F1, franco-arenoso, HGB-S0: MAE(e) con OM_cuantiles - MAE(e) con OM_cruda, "
                          "IC95 < 0 y <= -3 puntos, en >= 4 de 6 cultivos"}


def hyp_L2(w, bt, soil=SOIL):
    rows = []
    for c in CROPS:
        D, Db = {}, {}
        for kc in ("simple", "dual"):
            vo = bt.vec(sel(w, kc=kc, rain="om", crop=c, soil=soil))
            vs = bt.vec(sel(w, kc=kc, rain="siar", crop=c, soil=soil))
            D[kc] = 100 * (np.nanmean(vo) - np.nanmean(vs))
            Db[kc] = 100 * (np.nanmean(vo[bt.idx], axis=1) - np.nanmean(vs[bt.idx], axis=1))
        ratio = abs(D["dual"]) / abs(D["simple"]) if D["simple"] != 0 else np.nan
        rb = np.abs(Db["dual"]) / np.abs(Db["simple"])
        lo, hi = R05.ci(rb)
        rows.append({"crop": c, "soil": soil, "D_simple_pts": D["simple"], "D_dual_pts": D["dual"],
                     "cociente_dual_simple": ratio, "cociente_ic_lo": lo, "cociente_ic_hi": hi,
                     "cumple": bool(abs(D["dual"]) <= 0.5 * abs(D["simple"]))})
    n = sum(r["cumple"] for r in rows)
    return {"por_cultivo": rows, "n_cumple": n, "cumple": n >= 4,
            "definicion": "D = sesgo medio de e (HGB-S0) con lluvia OM_cruda - con lluvia SIAR; se cumple en un cultivo si "
                          "|D_dual| <= 0,5 |D_simple|; L2 si en >= 4 de 6 (F1). DECISION de ejecucion: suelo franco-arenoso, "
                          "el de L1 (el JSON no fija suelo); el franco-arcilloso se informa"}


def informativos(w, bt):
    """Variantes de lluvia frente a la OM cruda y frente al mapeo de cuantiles (HGB-S0, F1, los dos modos y suelos)."""
    rows = []
    for kc in ("simple", "dual"):
        for soil in ("franco_arenoso", "franco_arcilloso"):
            for c in CROPS:
                for rv in ("om_umbral", "om_cuantiles", "siar_idw", "ag", "ag_cuantiles"):
                    for ref in ("om", "om_cuantiles"):
                        if rv == ref or sel(w, kc=kc, rain=rv, crop=c, soil=soil).empty:
                            continue
                        pt, lo, hi = mae_diff(w, bt, {"rain": rv}, {"rain": ref}, crop=c, kc=kc, soil=soil)
                        rows.append({"kc": kc, "soil": soil, "crop": c, "a": rv, "b": ref,
                                     "dif_pts": pt, "ic_lo": lo, "ic_hi": hi})
    return pd.DataFrame(rows)


def rule(l1, l2, summ):
    """Regla de interpretacion de thresholds_v5_1.json, al pie de la letra."""
    s = summ[(summ.kc == "simple") & (summ.soil == SOIL) & (summ.source == S0)].set_index(["crop", "rain"])
    idw_mejor = sum(s.loc[(c, "siar_idw"), "error_abs_medio_pct"] < s.loc[(c, "om_cuantiles"), "error_abs_medio_pct"]
                    for c in CROPS)
    out = {"L1": l1["cumple"], "L2": l2["cumple"], "IDW_mejor_que_cuantiles_en_n_cultivos": int(idw_mejor)}
    if l1["cumple"]:
        m1 = "El servicio corrige la lluvia con el mapeo de cuantiles"
        if idw_mejor >= 4:
            m1 += " (cerca de la red, con la IDW de la lluvia SIAR, que es mejor en el informativo en " \
                  f"{idw_mejor} de 6 cultivos)"
        m1 += "."
    else:
        m1 = "L1 no se cumple: la lluvia de Open-Meteo se usa con un aviso."
    if l2["cumple"]:
        m2 = ("L2 se cumple: el balance del servicio usa Kc dual y la conclusion del 05 sobre la lluvia se reescribe como "
              "efecto del modelo de Kc simple.")
    else:
        m2 = "L2 no se cumple: la conclusion del 05 sobre la lluvia se mantiene."
    m3 = "El error semanal se publica como la cifra de precision del servicio."
    out["mensajes"] = [m1, m2, m3]
    return out


# ----------------------------------------------------------------------------------- lluvia descrita
def rain_description():
    d = pd.read_csv(RESULTS / "rain_daily.csv.gz")
    d = d[(d.scheme == "F1_loso") & d.en_cohorte]
    rows = []
    for rv in [c[len("lluvia_"):] for c in d.columns if c.startswith("lluvia_")]:
        x, y = d[f"lluvia_{rv}"], d["lluvia_siar"]
        rows.append({"lluvia": rv, "mm_anio": x.sum() / (len(d) / 365.25 / d.station_code.nunique()) / d.station_code.nunique(),
                     "frac_dias_gt1": float((x > 1).mean()), "frac_dias_gt0": float((x > 0).mean()),
                     "corr_diaria_con_siar": float(np.corrcoef(x, y)[0, 1]),
                     "mae_diario_mm": float((x - y).abs().mean())})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------- figuras
INK, INK2, GRID, NEUTRAL = R05.INK, R05.INK2, R05.GRID, R05.NEUTRAL
CAT = {"om": "#f47230", "om_umbral": "#f2a600", "om_cuantiles": "#257de0", "siar_idw": "#00b894", "siar": "#6b6b6b"}


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def fig_lluvias(summ, path, kc="simple"):
    plt = _plt()
    s = summ[(summ.kc == kc) & (summ.soil == SOIL) & (summ.source == S0)]
    order = ["om", "om_umbral", "om_cuantiles", "siar_idw", "siar"]
    fig, ax = plt.subplots(figsize=(10, 5))
    n, wbar = len(order), 0.15
    for j, rv in enumerate(order):
        g = s[s.rain == rv].set_index("crop").loc[CROPS]
        x = np.arange(len(CROPS)) + (j - (n - 1) / 2) * wbar
        ax.bar(x, g["error_abs_medio_pct"], width=wbar - 0.02, color=CAT[rv], label=RAIN_NAMES[rv], zorder=2)
        ax.errorbar(x, g["error_abs_medio_pct"], yerr=[g["error_abs_medio_pct"] - g["error_abs_ic_lo"],
                                                      g["error_abs_ic_hi"] - g["error_abs_medio_pct"]],
                    fmt="none", ecolor=INK2, lw=0.8, zorder=3)
    ax.set_xticks(np.arange(len(CROPS)), [R05.CROP_NAMES[c] for c in CROPS], fontsize=9)
    ax.set_ylabel("error absoluto medio del riego, e (%)", fontsize=8, color=INK2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, ncol=5, loc="upper left", bbox_to_anchor=(0, 1.08))
    title = "Kc simple" if kc == "simple" else "Kc dual"
    fig.suptitle(f"Error del riego con HGB-S0 segun la lluvia ({title}, F1, franco-arenoso, 48 estacion-anios)",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.text(0.01, 0.01, "Referencia: PM de la estacion con lluvia SIAR. Barras: IC95 bootstrap de las unidades.",
             fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def fig_L2(l2, path):
    plt = _plt()
    r = pd.DataFrame(l2["por_cultivo"]).set_index("crop").loc[CROPS]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = np.arange(len(CROPS))
    ax.bar(x - 0.18, r["D_simple_pts"], width=0.34, color="#f47230", label="Kc simple", zorder=2)
    ax.bar(x + 0.18, r["D_dual_pts"], width=0.34, color="#257de0", label="Kc dual", zorder=2)
    for i, (a, b) in enumerate(zip(r["D_simple_pts"], r["D_dual_pts"])):
        ax.text(i - 0.18, a + 0.25, f"{a:+.1f}", ha="center", va="bottom", fontsize=7.5, color="white")
        ax.text(i + 0.18, b + 0.25, f"{b:+.1f}", ha="center", va="bottom", fontsize=7.5, color="white")
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(x, [R05.CROP_NAMES[c] for c in CROPS], fontsize=9)
    ax.set_ylabel("sesgo con lluvia OM - sesgo con lluvia SIAR (puntos)", fontsize=8, color=INK2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.suptitle("L2: cuanto cambia el riego al usar la lluvia de Open-Meteo (HGB-S0, F1, franco-arenoso)",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def fig_semanal(ws, path):
    plt = _plt()
    d = ws[(ws.scheme == "F1_loso") & (ws.periodo == "semana")]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True)
    for ax, lab in zip(axes, ("2020-2025", "2026")):
        g = d[d.datos == lab].sort_values("rmse_rel_pct", ascending=False)
        y = np.arange(len(g))
        colr = ["#f47230" if "OM_crudo" in f else "#257de0" for f in g.fuente]
        ax.barh(y, g["rmse_rel_pct"], color=colr, height=0.7, zorder=2)
        for i, (v, mm) in enumerate(zip(g["rmse_rel_pct"], g["rmse_mm"])):
            ax.text(v + 0.3, i, f"{v:.1f} % ({mm:.1f} mm)", va="center", fontsize=7, color=INK)
        ax.set_yticks(y, [R05.SHORT.get(f, f) for f in g.fuente], fontsize=7.5)
        ax.set_title(f"{lab} (F1, {int(g.n.iloc[0])} semanas-estacion)", fontsize=10, color=INK, loc="left")
        R05._style(ax)
        ax.set_xlabel("RMSE de la ET0 semanal / ET0 semanal media de la PM (%)", fontsize=8, color=INK2)
    fig.suptitle("Error de la ET0 acumulada en una semana (lunes-domingo completas)", x=0.01, ha="left", fontsize=11,
                 color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def rain_by_year():
    """Lluvia anual media de las 9 estaciones (dias con SIAR), 2004-2025: descriptivo, mirado tras ver L1."""
    om = pd.read_csv(B.RAIN_OM, usecols=["station_code", "date", "precip_mm"]).rename(columns={"precip_mm": "om"})
    si = pd.concat([pd.read_csv(RUN.RAIN_SIAR_DEV), pd.read_csv(B.RAIN_SIAR)]).rename(columns={"precip_mm": "siar"})
    d = om.merge(si, on=["station_code", "date"])
    ag = RUN.ag_rain()
    if ag is not None:
        d = d.merge(ag.rename(columns={"precip_mm": "ag"}), on=["station_code", "date"], how="left")
    d["anio"] = d.date.str[:4].astype(int)
    cols = [c for c in ("siar", "om", "ag") if c in d]
    g = d.groupby("anio")[cols].mean() * 365.25
    for c in cols:
        g[f"frac_dias_gt1_{c}"] = d.groupby("anio")[c].apply(lambda x: float((x > 1).mean()))
    g["om_entre_siar"] = g["om"] / g["siar"]
    if "ag" in g:
        g["ag_entre_siar"] = g["ag"] / g["siar"]
    return g.reset_index()


def fig_regimen(g, path):
    plt = _plt()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    ax = axes[0]
    ax.plot(g.anio, g.om_entre_siar, "-o", color="#f47230", lw=2, ms=5, mec="white", label="Open-Meteo archive")
    if "ag_entre_siar" in g:
        ax.plot(g.anio, g.ag_entre_siar, "-o", color="#00b894", lw=2, ms=5, mec="white", label="AgERA5")
    ax.axhline(1, color=INK2, lw=0.8)
    ax.axvspan(2019.5, 2025.5, color=NEUTRAL, zorder=0)
    ax.text(2022.5, 0.62, "TEST", ha="center", fontsize=8, color=INK2)
    ax.set_ylabel("lluvia anual / lluvia SIAR", fontsize=8, color=INK2)
    ax.set_title("Lluvia anual frente a SIAR", fontsize=10, color=INK, loc="left")
    ax.legend(frameon=False, fontsize=8)
    ax = axes[1]
    for c, colr, lab in (("siar", "#6b6b6b", "SIAR"), ("om", "#f47230", "Open-Meteo archive"), ("ag", "#00b894", "AgERA5")):
        if f"frac_dias_gt1_{c}" in g:
            ax.plot(g.anio, 100 * g[f"frac_dias_gt1_{c}"], "-o", color=colr, lw=2, ms=5, mec="white", label=lab)
    ax.axvspan(2019.5, 2025.5, color=NEUTRAL, zorder=0)
    ax.set_ylabel("dias con mas de 1 mm (%)", fontsize=8, color=INK2)
    ax.set_title("Frecuencia de dias de lluvia", fontsize=10, color=INK, loc="left")
    ax.legend(frameon=False, fontsize=8)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(labelsize=8)
    fig.suptitle("La lluvia de Open-Meteo cambia hacia 2017-2018 (media de las 9 estaciones, dias con dato SIAR)",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


# -------------------------------------------------------------------------------------------- main
def main():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    units = pd.read_csv(RESULTS / "units.csv.gz")
    w = error_table(units)
    # e por unidad no se guarda (7 MB): se recalcula de units.csv.gz con error_table()

    # control: el modo simple con lluvia SIAR y OM reproduce el 05
    u05 = pd.read_csv(B.RESULTS / "units.csv.gz")
    keys = ["scheme", "fold", "station_code", "year", "rain", "crop", "soil", "source"]
    m = units[units.kc == "simple"].merge(u05, on=keys, suffixes=("", "_05"))
    control = {"filas_comparadas": int(len(m)), "filas_05": int(len(u05)),
               "max_dif_R_mm": float((m["R"] - m["R_05"]).abs().max()),
               "max_dif_I_mm": float((m["I"] - m["I_05"]).abs().max())}
    assert control["filas_comparadas"] == control["filas_05"] and control["max_dif_R_mm"] < 1e-3, control

    summ, bts = [], {}
    for scheme in ("F1_loso", "F2_island"):
        bts[scheme] = Boot(w, scheme)
        summ.append(summary(w, bts[scheme], scheme))
    summ = pd.concat(summ, ignore_index=True)
    summ.to_csv(RESULTS / "metrics_summary.csv", index=False, float_format="%.3f")
    bt = bts["F1_loso"]
    assert len(bt.uid) == 48, len(bt.uid)

    l1, l2 = hyp_L1(w, bt), hyp_L2(w, bt)
    l2_clay = hyp_L2(w, bt, soil="franco_arcilloso")
    inf = informativos(w, bt)
    inf.to_csv(RESULTS / "paired_ci.csv", index=False, float_format="%.3f")
    rd = rain_description()
    rd.to_csv(RESULTS / "lluvia_descripcion.csv", index=False, float_format="%.4f")
    ws = pd.read_csv(RESULTS / "error_semanal_mensual.csv")
    rl = rule(l1, l2, summ[summ.scheme == "F1_loso"])

    # ranking de fuentes con Kc dual (lluvia SIAR) frente al simple
    rk = summ[(summ.scheme == "F1_loso") & (summ.rain == "siar") & (summ.source != "PM")]
    rank = rk.pivot_table(index=["soil", "crop", "source"], columns="kc", values="error_abs_medio_pct").reset_index()
    ranking = {}
    for (soil, c), g in rank.groupby(["soil", "crop"]):
        cor = g[g.source.isin(B.CORRECTED)]
        ranking[f"{soil}|{c}"] = {"mejor_corregida_simple": cor.loc[cor.simple.idxmin(), "source"],
                                  "mejor_corregida_dual": cor.loc[cor.dual.idxmin(), "source"]}

    interp = {"estudio": "05.1", "fecha": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
              "L1": l1, "L2": l2, "L2_franco_arcilloso_informativo": l2_clay, "regla": rl,
              "ranking_fuentes_kc_dual": ranking, "control_modo_simple_05": control,
              "parametros_lluvia": json.loads((RESULTS / "rain_params.json").read_text())}
    (RESULTS / "interpretation.json").write_text(json.dumps(interp, indent=1, ensure_ascii=False, default=float),
                                                 encoding="utf-8")

    FIGURES.mkdir(exist_ok=True)
    fig_lluvias(summ[summ.scheme == "F1_loso"], FIGURES / "error_riego_por_lluvia_kc_simple.png", "simple")
    fig_lluvias(summ[summ.scheme == "F1_loso"], FIGURES / "error_riego_por_lluvia_kc_dual.png", "dual")
    fig_L2(l2, FIGURES / "L2_diferencia_lluvia_om_siar.png")
    fig_semanal(ws, FIGURES / "error_et0_semanal.png")
    ry = rain_by_year()
    ry.to_csv(RESULTS / "lluvia_anual_2004_2025.csv", index=False, float_format="%.4f")
    fig_regimen(ry, FIGURES / "lluvia_open_meteo_por_anio.png")

    inputs = [RUN.RAIN_AG, B.PRED_032, B.PRED_033, B.REFERENCE, B.RAIN_SIAR, B.RAIN_OM, RUN.RAIN_SIAR_DEV, RUN.FOLDS, CONFIG,
              ROOT / "config/thresholds_v5.json", ROOT / "studies/03_5_confirmacion_2026/results/predictions_2026.csv.gz"]
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = ""
    manifest = {"fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "commit": commit,
                "semilla": SEED, "replicas": NBOOT, "python": platform.python_version(),
                "numpy": np.__version__, "pandas": pd.__version__, "agera5": "lluvia precip_ag_mm de data/processed/agera5.csv (03.4), informativa",
                "entradas": {str(p.relative_to(ROOT)): sha256(p) for p in inputs if p.exists()},
                "salidas": {p.name: sha256(p) for p in sorted(RESULTS.glob("*")) if p.name != "run_manifest.json"}}
    (RESULTS / "run_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    print(json.dumps({"L1": [l1["n_cumple"], l1["cumple"]], "L2": [l2["n_cumple"], l2["cumple"]],
                      "regla": rl["mensajes"]}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
