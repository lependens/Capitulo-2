"""Estudio 03.4.1: informe. Une las celdas, calcula metricas, IC pareados, P1-P3 y la regla literal de
config/thresholds_v3_4_1.json. Fuente: AgERA5 v2.0 (Copernicus C3S, CC-BY 4.0, DOI 10.24381/f9c1f09d).

Comparadores sin reajustar nada (igual que el 03.4):
- 2020-2025: predictions_test.csv.gz del 03.2 (S0|HGB, S2|HGB, OM_crudo, IDW del dia) y, informativo, HGB-S0_AG del
  03.4 (6 variables, sin HR). Filas y orden comprobados contra las celdas.
- 2026: predictions_2026.csv.gz del 03.5 (HGB-S0, HGB-S2; cohorte en_cohorte) y HGB-S0_AG del 03.4.

Bootstrap: 2000 replicas, semilla 20261126; bloques estacion-anio (2020-2025) y estacion-mes (2026); IC 95 % e IC 90 %
para TOST +-0,05.

Lecturas fijadas ANTES de calcular:
- "Cumple" (P1, P2, P3) = equivalente por TOST o significativamente mejor (IC 95 % < 0).
- P3 contradice P2 solo si en 2026 HGB-S0P_AG es significativamente peor que HGB-S0 (extremo inferior del IC 95 % > 0).
- Orden de la regla: caso 1 si P2 se cumple y P3 no la contradice; si no, caso 2 si P1 se cumple; si no, caso 3.
  Si P2 se cumple pero P3 la contradice, se aplica el caso 2 o 3 segun P1 y se dice expresamente.
"""
from __future__ import annotations

import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = sys.modules.get("__main__") if getattr(sys.modules.get("__main__"), "fit_cell", None) else None
if R is None:
    import importlib.util
    _spec = importlib.util.spec_from_file_location("estudio03_4_1_run", Path(__file__).resolve().parent / "run.py")
    R = importlib.util.module_from_spec(_spec)
    sys.modules["estudio03_4_1_run"] = R
    _spec.loader.exec_module(R)
lc = R.lc

PRACT = R.THR["statistics"]["practical_threshold_mm_dia"]           # 0,05
S032 = lc.ROOT / "studies/03_2_loso_openmeteo_ml/results/predictions_test.csv.gz"
S035 = lc.ROOT / "studies/03_5_confirmacion_2026/results/predictions_2026.csv.gz"
S034_T = lc.ROOT / "studies/03_4_agera5/results/predictions_test.csv.gz"
S034_26 = lc.ROOT / "studies/03_4_agera5/results/predictions_2026.csv.gz"
FIG = R.HERE / "figures"

S0, S2 = "HGB-S0", "HGB-S2"                       # Open-Meteo, 9 variables (03.2 / 03.5)
P0A, P0O, P2A, P2O, X0A = "HGB-S0P_AG", "HGB-S0P_OM", "HGB-S2P_AG", "HGB-S2P_OM", "HGB-S0X_AG"
RP0A, RP0O = "Ridge-S0P_AG", "Ridge-S0P_OM"
S034 = "HGB-S0_AG_03.4"                          # AgERA5 sin HR (03.4)
IDW, OM, AG = "PM_IDW_mismo_dia", "OM_crudo", "AgERA5_crudo"
MODEL_METHODS = [f"{m}-{s}" for s in R.SCENARIOS for m in R.MODELS]
METHODS = MODEL_METHODS + [S0, S2, S034, IDW, OM, AG]


# ---------------------------------------------------------------- celdas
def read_cell(p):
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def load_cells(folds):
    cells, missing = {}, []
    for f in folds:
        for scen in R.SCENARIOS:
            for m in R.MODELS:
                p = R.cell_path(f["id"], scen, m)
                if p.exists():
                    cells[(f["id"], scen, m)] = read_cell(p)
                else:
                    missing.append(p.name)
    return cells, missing


def _name(scen, m):
    return f"{m}-{scen}"


def assemble_test(cells, folds):
    p32 = pd.read_csv(S032)
    p34 = pd.read_csv(S034_T)
    ag = R.agera5()
    out = []
    for f in folds:
        b = p32[p32.fold == f["id"]].reset_index(drop=True)
        b4 = p34[p34.fold == f["id"]].reset_index(drop=True)
        assert b4.station_code.tolist() == b.station_code.tolist() and b4.date.tolist() == b.date.tolist()
        fr = pd.DataFrame({"fold": f["id"], "scheme": f["scheme"], "station_code": b.station_code, "date": b.date,
                           "pm": b.pm, S0: b["S0|HGB"], S2: b["S2|HGB"], OM: b["OM_crudo"],
                           IDW: b["PM_IDW_estaciones_entrenamiento_mismo_dia"], S034: b4["HGB-S0_AG"]})
        for scen in R.SCENARIOS:
            for m in R.MODELS:
                c = cells[(f["id"], scen, m)]
                assert c["station_code"] == fr.station_code.tolist() and c["date"] == fr.date.tolist(), \
                    f"filas distintas del 03.2 en {f['id']} {scen} {m}"
                fr[_name(scen, m)] = np.asarray(c["pred"], float)
        fr[AG] = fr[["station_code", "date"]].merge(ag, how="left")["et0_ag_mm"].to_numpy()
        out.append(fr)
    return pd.concat(out, ignore_index=True)


def assemble_2026(cells, folds):
    p35 = pd.read_csv(S035)
    p35 = p35[p35.en_cohorte]
    p34 = pd.read_csv(S034_26)
    ag = R.agera5()
    out = []
    for f in folds:
        b = p35[p35.fold == f["id"]].reset_index(drop=True)
        fr = pd.DataFrame({"fold": f["id"], "scheme": f["scheme"], "station_code": b.station_code, "date": b.date,
                           "pm": b.pm, S0: b["HGB-S0"], S2: b["HGB-S2"], OM: b["OM_crudo"], IDW: b["PM_IDW_mismo_dia"]})
        fr[S034] = fr[["station_code", "date"]].merge(p34[p34.fold == f["id"]][["station_code", "date", "HGB-S0_AG"]],
                                                       how="left")["HGB-S0_AG"].to_numpy()
        key = fr.station_code + "|" + fr.date
        for scen in R.SCENARIOS:
            for m in R.MODELS:
                c = cells[(f["id"], scen, m)]["pred_2026"]
                s = pd.Series(c["pred"], index=[f"{a}|{d}" for a, d in zip(c["station_code"], c["date"])], dtype=float)
                fr[_name(scen, m)] = s.reindex(key).to_numpy()
        fr[AG] = fr[["station_code", "date"]].merge(ag, how="left")["et0_ag_mm"].to_numpy()
        fr["en_cohorte"] = np.isfinite(fr[METHODS].to_numpy(float)).all(1)
        out.append(fr)
    return pd.concat(out, ignore_index=True)


# ---------------------------------------------------------------- metricas
def scopes(pred):
    d = pred[pred.en_cohorte] if "en_cohorte" in pred else pred
    out = {"F1": d[d.scheme == "F1_loso"]}
    for fid in sorted(d.fold.unique()):
        if fid.startswith("F2_"):
            out[fid] = d[d.fold == fid]
    return out


def metric_tables(pred, period):
    g, s = [], []
    for scope, d in scopes(pred).items():
        for c in METHODS:
            g.append({"period": period, "scope": scope, "method": c, **lc.metrics(d[c], d.pm)})
            for st, gg in d.groupby("station_code"):
                s.append({"period": period, "scope": scope, "method": c, "station_code": st,
                          **lc.metrics(gg[c], gg.pm)})
    return pd.DataFrame(g), pd.DataFrame(s)


def blocks(d, period):
    n = 4 if period == "2020-2025" else 7          # estacion-anio / estacion-mes
    keys = d.station_code.astype(str).to_numpy() + "|" + d.date.str[:n].to_numpy()
    _, inv = np.unique(keys, return_inverse=True)
    return inv


def paired_ci(a, b, ref, bi, draws):
    """loso_common.paired_delta_ci con IC 95 % y 90 % (como paired_delta_ci2 del 03.3)."""
    ea, eb = (np.asarray(a) - ref) ** 2, (np.asarray(b) - ref) ** 2
    nb = bi.max() + 1
    n = np.bincount(bi, minlength=nb).astype(float)
    sa, sb = np.bincount(bi, ea, nb), np.bincount(bi, eb, nb)
    d0 = math.sqrt(sa.sum() / n.sum()) - math.sqrt(sb.sum() / n.sum())
    N, A, B = n[draws].sum(1), sa[draws].sum(1), sb[draws].sum(1)
    d = np.sqrt(A / N) - np.sqrt(B / N)
    lo95, hi95, lo90, hi90 = np.percentile(d, [2.5, 97.5, 5, 95])
    return float(d0), float(lo95), float(hi95), float(lo90), float(hi90)


COMPARISONS = [("P1", P0A, P0O), ("P2", P0A, S0),
               ("coste_viento_max_OM", P0O, S0), ("efecto_HR_AG", P0A, S034),
               ("S2P_AG_vs_S2P_OM", P2A, P2O), ("S2P_AG_vs_S2", P2A, S2), ("S2P_OM_vs_S2", P2O, S2),
               ("S0X_AG_vs_S0P_AG", X0A, P0A), ("S0X_AG_vs_S0", X0A, S0),
               ("Ridge_P1", RP0A, RP0O), ("Ridge_vs_HGB_S0P_AG", RP0A, P0A),
               ("crudo_AG_vs_crudo_OM", AG, OM)]


def paired(pred, period):
    rows = []
    for scope, d in scopes(pred).items():
        bi = blocks(d, period)
        draws = lc.boot_draws(bi.max() + 1)
        ref = d.pm.to_numpy()
        for k, a, b in COMPARISONS:
            d0, lo, hi, lo9, hi9 = paired_ci(d[a].to_numpy(), d[b].to_numpy(), ref, bi, draws)
            rows.append({"period": period, "scope": scope, "comparison": k, "A": a, "B": b, "n": len(d),
                         "n_blocks": int(bi.max() + 1), "rmse_A": lc.metrics(d[a], ref)["rmse"],
                         "rmse_B": lc.metrics(d[b], ref)["rmse"], "delta_rmse": d0, "ci95_lo": lo, "ci95_hi": hi,
                         "ci90_lo": lo9, "ci90_hi": hi9, "tost_equivalente_005": bool(lo9 > -PRACT and hi9 < PRACT)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- regla literal
def _row(pc, period, comp):
    r = pc[(pc.period == period) & (pc.scope == "F1") & (pc.comparison == comp)].iloc[0]
    out = {"A": r.A, "B": r.B, "n": int(r.n), "bloques": int(r.n_blocks), "rmse_A": float(r.rmse_A),
           "rmse_B": float(r.rmse_B), "delta": float(r.delta_rmse), "ci95": [float(r.ci95_lo), float(r.ci95_hi)],
           "ci90": [float(r.ci90_lo), float(r.ci90_hi)], "tost_equivalente": bool(r.tost_equivalente_005)}
    out["mejor"] = out["ci95"][1] < 0
    out["peor_significativo"] = out["ci95"][0] > 0
    out["cumple"] = bool(out["tost_equivalente"] or out["mejor"])
    return out


def interpretation(pc):
    H = R.THR["hypotheses"]
    out = {"criterios": "config/thresholds_v3_4_1.json (congelado 2026-12-01)", "fuente": R.CITE,
           "decisiones_de_Josep": R.THR["decisions"], "umbral_practico": PRACT, "regla": R.THR["interpretation_rule"]}
    p1 = {**_row(pc, "2020-2025", "P1"), "criterio": H["P1_paridad"]}
    p2 = {**_row(pc, "2020-2025", "P2"), "criterio": H["P2_operativa"]}
    p3 = {**_row(pc, "2026", "P2"), "criterio": H["P3_confirmacion_2026"]}
    p3["contradice_P2"] = p3["peor_significativo"]
    p1_26 = {**_row(pc, "2026", "P1"), "nota": "informativo"}
    out["hipotesis"] = {"P1": p1, "P2": p2, "P3": p3, "P1_2026_informativo": p1_26}
    out["lecturas_fijadas_antes_de_calcular"] = [
        "cumple = equivalente por TOST (IC 90 % dentro de +-0,05) o significativamente mejor (IC 95 % < 0)",
        "P3 contradice P2 solo si el extremo inferior del IC 95 % de 2026 es > 0",
        "orden: caso 1 si P2 y P3 no contradice; si no, caso 2 si P1; si no, caso 3"]
    if p2["cumple"] and not p3["contradice_P2"]:
        caso, fuente = 1, "AgERA5"
        txt = ("AgERA5 pasa a ser la fuente del servicio y del estudio 06, con atribucion a Copernicus (C3S, AgERA5 "
               "v2.0, DOI 10.24381/f9c1f09d); sustituye la conclusion del 03.4")
    elif p1["cumple"]:
        caso, fuente = 2, "sin cambio (Open-Meteo)"
        txt = ("con los mismos inputs las dos fuentes son equivalentes; la ventaja de Open-Meteo es el viento maximo, "
               "que AgERA5 no tiene. AgERA5 no se adopta y se documenta el coste en mm/dia de pasar a una fuente con "
               "licencia")
    else:
        caso, fuente = 3, "sin cambio (Open-Meteo)"
        txt = "AgERA5 es peor incluso en igualdad de inputs: la conclusion del 03.4 se mantiene"
    out["decision"] = {"caso": caso, "fuente_principal": fuente, "texto": txt,
                       "P2_cumple_pero_P3_contradice": bool(p2["cumple"] and p3["contradice_P2"])}
    cv = _row(pc, "2020-2025", "coste_viento_max_OM")
    out["coste_en_mm_dia"] = {
        "AgERA5_8_frente_a_OpenMeteo_9 (P2)": p2["delta"],
        "quitar_viento_max_a_OpenMeteo (HGB-S0P_OM - HGB-S0)": cv["delta"], "ci95_viento_max": cv["ci95"],
        "fuente_con_mismos_inputs (P1)": p1["delta"]}
    hr = _row(pc, "2020-2025", "efecto_HR_AG")
    out["informativo"] = {"efecto_de_anadir_HR_a_AgERA5 (HGB-S0P_AG - HGB-S0_AG del 03.4)": hr,
                          "S0X_AG_vs_S0P_AG": _row(pc, "2020-2025", "S0X_AG_vs_S0P_AG"),
                          "S2P_AG_vs_S2P_OM": _row(pc, "2020-2025", "S2P_AG_vs_S2P_OM"),
                          "Ridge_P1": _row(pc, "2020-2025", "Ridge_P1"),
                          "nota": "S0X_AG no cambia ninguna decision"}
    return out


# ---------------------------------------------------------------- HR cruda frente al sensor (informativo)
def hr_raw_table():
    p = R.panel()
    t = lc.test_cohort(p)[["station_code", "date"]].merge(p, how="left")
    rows = []
    pairs = [("HR media", "rh_mean_pct", "rhmean_ag_pct", "HumedadMedia"),
             ("HR maxima", "rh_max_pct", "rhmax_ag_pct", "HumedadMax"),
             ("HR minima", "rh_min_pct", "rhmin_ag_pct", "HumedadMin")]
    for lab, om, ag, siar in pairs:
        if siar not in t:
            continue
        for src, c in (("Open-Meteo", om), ("AgERA5", ag)):
            d = t[[c, siar]].dropna()
            e = d[c] - d[siar]
            rows.append({"variable": lab, "fuente": src, "n": len(d), "sesgo_pct": e.mean(),
                         "rmse_pct": float(np.sqrt((e ** 2).mean())), "r": float(d[c].corr(d[siar]))})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- figura
def figure(st_test, st_26):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIG.mkdir(exist_ok=True)
    INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
    ms = [S0, P0O, P0A]
    COL = {S0: "#257de0", P0O: "#8fbdf0", P0A: "#f47230"}
    LAB = {S0: "HGB-S0, Open-Meteo 9 var.", P0O: "HGB-S0P_OM, Open-Meteo 8 var.", P0A: "HGB-S0P_AG, AgERA5 8 var."}
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), sharey=True)
    for ax, st, title in ((axes[0], st_test, "2020-2025 (TEST)"), (axes[1], st_26, "2026 (confirmación)")):
        d = st[(st.scope == "F1") & st.method.isin(ms)]
        stations = sorted(d.station_code.unique())
        x = np.arange(len(stations))
        for i, m in enumerate(ms):
            v = d[d.method == m].set_index("station_code").loc[stations, "rmse"].to_numpy()
            ax.scatter(x + (i - 1) * 0.22, v, s=44, color=COL[m], label=LAB[m], zorder=3, edgecolor="white",
                       linewidth=1)
        ax.set_xticks(x, stations, fontsize=9, color=INK2)
        ax.set_title(title, fontsize=11, color=INK, loc="left")
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="y", colors=INK2, labelsize=9, length=0)
    axes[0].set_ylabel("RMSE frente a PM (mm/día)", color=INK2, fontsize=10)
    axes[0].legend(frameon=False, fontsize=8.5, loc="upper left")
    fig.suptitle("RMSE por estación no vista (F1) con los mismos inputs", fontsize=12, color=INK, x=0.01, ha="left")
    fig.text(0.01, 0.01, "AgERA5 v2.0, Copernicus C3S, CC-BY 4.0, DOI 10.24381/f9c1f09d", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    fig.savefig(FIG / "01_rmse_por_estacion_F1.png", dpi=150)
    plt.close(fig)


def main():
    folds = lc.build_folds()
    cells, missing = load_cells(folds)
    if missing:
        raise SystemExit(f"faltan {len(missing)} celdas: {missing[:4]}")
    t = assemble_test(cells, folds)
    t["en_cohorte"] = True
    assert np.isfinite(t[METHODS].to_numpy(float)).all(), "valores no finitos en 2020-2025"
    t26 = assemble_2026(cells, folds)
    g1, s1 = metric_tables(t, "2020-2025")
    g2, s2 = metric_tables(t26, "2026")
    pc = pd.concat([paired(t, "2020-2025"), paired(t26, "2026")], ignore_index=True)
    interp = interpretation(pc)
    res = R.RES
    res.mkdir(parents=True, exist_ok=True)
    pd.concat([g1, g2]).to_csv(res / "metrics_global.csv", index=False, float_format="%.6f")
    pd.concat([s1, s2]).to_csv(res / "metrics_by_station.csv", index=False, float_format="%.6f")
    pc.to_csv(res / "paired_ci.csv", index=False, float_format="%.6f")
    hr = hr_raw_table()
    hr.to_csv(res / "hr_cruda_frente_sensor.csv", index=False, float_format="%.4f")
    cols = ["fold", "scheme", "station_code", "date", "pm"] + METHODS
    t[cols].to_csv(res / "predictions_test.csv.gz", index=False, float_format="%.6f")
    t26[cols + ["en_cohorte"]].to_csv(res / "predictions_2026.csv.gz", index=False, float_format="%.6f")
    sel = [{"fold": c["fold"], "scenario": c["scenario"], "model": c["model"], "n_train": c["n_train"],
            "params": json.dumps(c["params"]), "cv_mean_rmse": min(x["mean_rmse"] for x in c["cv"]),
            "negatives_clipped": c["negatives_clipped"], "n_2026": len(c["pred_2026"]["pred"]),
            "seconds": c["seconds"]} for c in cells.values()]
    pd.DataFrame(sel).to_csv(res / "model_selection.csv", index=False, float_format="%.6f")
    (res / "interpretation.json").write_text(json.dumps(interp, indent=2, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
    env = next(iter(cells.values()))["env"]
    manifest = {"study": "03.4.1", "source": R.CITE, "criteria": "config/thresholds_v3_4_1.json",
                "inputs": {str(p.relative_to(lc.ROOT)): lc.sha256(p) for p in
                           (R.AG_CSV, R.AG_HR_CSV, S032, S035, S034_T, S034_26,
                            lc.ROOT / "config/thresholds_v3_4_1.json")},
                "cohorts": {"2020-2025_F1": int((t.scheme == "F1_loso").sum()),
                            "2026_F1": int(((t26.scheme == "F1_loso") & t26.en_cohorte).sum()),
                            "2026_F1_fuera_por_AgERA5": int(((t26.scheme == "F1_loso") & ~t26.en_cohorte).sum())},
                "bootstrap": {"reps": lc.BOOT_REPS, "seed": lc.BOOT_SEED,
                              "blocks": {"2020-2025": "estacion-anio", "2026": "estacion-mes"}}, "env": env}
    (res / "run_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                           encoding="utf-8")
    figure(s1, s2)
    print(json.dumps(interp, indent=2, ensure_ascii=False))
    print(g1[g1.scope == "F1"][["method", "rmse", "bias"]].to_string(index=False))
    print(g2[g2.scope == "F1"][["method", "n", "rmse", "bias"]].to_string(index=False))
    print(hr.to_string(index=False))


if __name__ == "__main__":
    main()
