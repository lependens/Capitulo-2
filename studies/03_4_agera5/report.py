"""Estudio 03.4: informe. Une las celdas, calcula metricas, IC pareados, A1-A3 y la regla literal de
config/thresholds_v3_4.json. Fuente: AgERA5 v2.0 (Copernicus C3S, CC-BY 4.0, DOI 10.24381/f9c1f09d).

Comparadores de Open-Meteo sin reajustar nada:
- 2020-2025: results/predictions_test.csv.gz del 03.2 (S0|HGB, S2|HGB, OM_crudo, IDW del dia). Las filas y su orden
  se comprueban contra las celdas del 03.4.
- 2026: results/predictions_2026.csv.gz del 03.5 (HGB-S0, HGB-S2 reajustados con DESARROLLO y comprobados; IDW del
  dia; cohorte en_cohorte). Cohorte de A3: en_cohorte del 03.5 y prediccion AgERA5 finita.

Bootstrap: 2000 replicas, semilla 20261126 (loso_common.boot_draws); bloques estacion-anio en 2020-2025 y estacion-mes
en 2026; IC 95 % percentil e IC 90 % para TOST +-0,05 (umbral practico).

Lectura fijada ANTES de calcular (la regla dice "si A1 se cumple (y A3 no lo contradice)" sin definir contradecir):
A3 contradice A1 solo si en 2026 HGB-S0_AG es significativamente PEOR que HGB-S0 (extremo inferior del IC 95 % > 0).
Si A3 no se cumple pero tampoco contradice (IC que cruza 0 sin equivalencia), se dice asi y A1 decide.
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
    _spec = importlib.util.spec_from_file_location("estudio03_4_run", Path(__file__).resolve().parent / "run.py")
    R = importlib.util.module_from_spec(_spec)
    sys.modules["estudio03_4_run"] = R
    _spec.loader.exec_module(R)
lc = R.lc

PRACT = R.THR["statistics"]["practical_threshold_mm_dia"]           # 0,05
S032 = lc.ROOT / "studies/03_2_loso_openmeteo_ml/results/predictions_test.csv.gz"
S035 = lc.ROOT / "studies/03_5_confirmacion_2026/results/predictions_2026.csv.gz"
FIG = R.HERE / "figures"

S0, S2 = "HGB-S0", "HGB-S2"                       # Open-Meteo (03.2 / 03.5)
S0A, S2A = "HGB-S0_AG", "HGB-S2_AG"
R0A, R2A = "Ridge-S0_AG", "Ridge-S2_AG"
IDW, OM, AG = "PM_IDW_mismo_dia", "OM_crudo", "AgERA5_crudo"
MS0A, MS0 = "media_S0_AG", "media_S0"
METHODS = [S0A, S2A, R0A, R2A, S0, S2, MS0A, MS0, IDW, OM, AG]
HYP = {"A1": (S0A, S0), "A2": (MS0A, S0A), "A3": (S0A, S0)}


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
    ag = R.agera5()
    out = []
    for f in folds:
        b = p32[p32.fold == f["id"]].reset_index(drop=True)
        fr = pd.DataFrame({"fold": f["id"], "scheme": f["scheme"], "station_code": b.station_code, "date": b.date,
                           "pm": b.pm, S0: b["S0|HGB"], S2: b["S2|HGB"], OM: b["OM_crudo"],
                           IDW: b["PM_IDW_estaciones_entrenamiento_mismo_dia"]})
        for scen in R.SCENARIOS:
            for m in R.MODELS:
                c = cells[(f["id"], scen, m)]
                assert c["station_code"] == fr.station_code.tolist() and c["date"] == fr.date.tolist(), \
                    f"filas distintas del 03.2 en {f['id']} {scen} {m}"
                fr[_name(scen, m)] = np.asarray(c["pred"], float)
        fr[AG] = fr[["station_code", "date"]].merge(ag, how="left")["et0_ag_mm"].to_numpy()
        fr[MS0A] = 0.5 * fr[S0A] + 0.5 * fr[IDW]
        fr[MS0] = 0.5 * fr[S0] + 0.5 * fr[IDW]
        out.append(fr)
    return pd.concat(out, ignore_index=True)


def assemble_2026(cells, folds):
    p35 = pd.read_csv(S035)
    p35 = p35[p35.en_cohorte]
    ag = R.agera5()
    out = []
    for f in folds:
        b = p35[p35.fold == f["id"]].reset_index(drop=True)
        fr = pd.DataFrame({"fold": f["id"], "scheme": f["scheme"], "station_code": b.station_code, "date": b.date,
                           "pm": b.pm, S0: b["HGB-S0"], S2: b["HGB-S2"], OM: b["OM_crudo"], IDW: b["PM_IDW_mismo_dia"]})
        key = fr.station_code + "|" + fr.date
        for scen in R.SCENARIOS:
            for m in R.MODELS:
                c = cells[(f["id"], scen, m)]["pred_2026"]
                s = pd.Series(c["pred"], index=[f"{a}|{d}" for a, d in zip(c["station_code"], c["date"])], dtype=float)
                fr[_name(scen, m)] = s.reindex(key).to_numpy()
        fr[AG] = fr[["station_code", "date"]].merge(ag, how="left")["et0_ag_mm"].to_numpy()
        fr[MS0A] = 0.5 * fr[S0A] + 0.5 * fr[IDW]
        fr[MS0] = 0.5 * fr[S0] + 0.5 * fr[IDW]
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


COMPARISONS = [("A1", S0A, S0), ("A2", MS0A, S0A), ("S2_AG_vs_S2", S2A, S2), ("S2_AG_vs_S0_AG", S2A, S0A),
               ("media_AG_vs_media_OM", MS0A, MS0), ("media_AG_vs_IDW", MS0A, IDW), ("Ridge_vs_HGB_S0_AG", R0A, S0A),
               ("Ridge_vs_HGB_S2_AG", R2A, S2A), ("crudo_AG_vs_crudo_OM", AG, OM), ("S0_AG_vs_crudo_AG", S0A, AG)]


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
    return {"A": r.A, "B": r.B, "n": int(r.n), "bloques": int(r.n_blocks), "rmse_A": float(r.rmse_A),
            "rmse_B": float(r.rmse_B), "delta": float(r.delta_rmse), "ci95": [float(r.ci95_lo), float(r.ci95_hi)],
            "ci90": [float(r.ci90_lo), float(r.ci90_hi)], "tost_equivalente": bool(r.tost_equivalente_005)}


def interpretation(pc, latency):
    out = {"criterios": "config/thresholds_v3_4.json (congelado 2026-12-01)", "fuente": R.CITE,
           "umbral_practico": PRACT, "regla": R.THR["interpretation_rule"], "hipotesis": {}}
    a1 = _row(pc, "2020-2025", "A1")
    a1["criterio"] = R.THR["hypotheses"]["A1_fuente_equivalente"]
    a1["mejor"] = a1["ci95"][1] < 0
    a1["cumple"] = bool(a1["tost_equivalente"] or a1["mejor"])
    a2 = _row(pc, "2020-2025", "A2")
    a2["criterio"] = R.THR["hypotheses"]["A2_media"]
    a2["cumple"] = bool(a2["ci95"][1] < 0)
    a3 = _row(pc, "2026", "A1")
    a3["criterio"] = R.THR["hypotheses"]["A3_confirmacion_2026"]
    a3["mejor"] = a3["ci95"][1] < 0
    a3["cumple"] = bool(a3["tost_equivalente"] or a3["mejor"])
    a3["contradice_A1"] = bool(a3["ci95"][0] > 0)
    a3["lectura_contradecir"] = ("fijada antes de calcular: A3 contradice A1 solo si en 2026 HGB-S0_AG es "
                                 "significativamente peor que HGB-S0 (extremo inferior del IC 95 % > 0)")
    out["hipotesis"] = {"A1": a1, "A2": a2, "A3": a3}
    if a1["cumple"] and not a3["contradice_A1"]:
        dec = ("AgERA5 pasa a ser la fuente del servicio y del estudio 06, con atribucion a Copernicus "
               "(C3S, AgERA5 v2.0, DOI 10.24381/f9c1f09d)")
        caso = "A1 se cumple y A3 no lo contradice"
    elif a1["delta"] > PRACT:
        dec = ("AgERA5 es peor en mas de 0,05: Open-Meteo queda para investigacion y el servicio necesita la "
               "suscripcion comercial de Open-Meteo o un servidor propio")
        caso = "AgERA5 peor en mas de 0,05"
    else:
        dec = ("la regla no cubre este caso de forma literal (A1 no se cumple o A3 lo contradice, sin que AgERA5 sea "
               "peor en mas de 0,05): no se adopta AgERA5 como fuente principal sin decision explicita")
        caso = "sin caso literal"
    out["decision"] = {"caso": caso, "fuente_principal": "AgERA5" if caso.startswith("A1 se cumple") else "sin cambio",
                       "texto": dec}
    if latency:
        lag = latency.get("lag_days_data")
        out["retraso_publicacion"] = {**latency, "varios_dias": bool(lag is not None and lag >= 2),
                                      "consecuencia": ("el servicio usa la prevision de ECMWF abierta (estudio 04) "
                                                       "para los dias recientes") if lag and lag >= 2 else
                                      "sin consecuencia"}
    out["A2_nota"] = "A2 no decide la fuente; dice si la media con la red sigue sirviendo con AgERA5"
    return out


# ---------------------------------------------------------------- figura
def figure(st_test, st_26):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIG.mkdir(exist_ok=True)
    INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
    COL = {S0: "#257de0", S0A: "#f47230"}
    LAB = {S0: "HGB-S0 (Open-Meteo)", S0A: "HGB-S0_AG (AgERA5)"}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for ax, st, title in ((axes[0], st_test, "2020-2025 (TEST)"), (axes[1], st_26, "2026 (confirmación)")):
        d = st[(st.scope == "F1") & st.method.isin([S0, S0A])]
        stations = sorted(d.station_code.unique())
        x = np.arange(len(stations))
        for i, m in enumerate([S0, S0A]):
            v = d[d.method == m].set_index("station_code").loc[stations, "rmse"].to_numpy()
            ax.scatter(x + (i - 0.5) * 0.22, v, s=46, color=COL[m], label=LAB[m], zorder=3,
                       edgecolor="white", linewidth=1)
        ax.set_xticks(x, stations, fontsize=9, color=INK2)
        ax.set_title(title, fontsize=11, color=INK, loc="left")
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="y", colors=INK2, labelsize=9, length=0)
    axes[0].set_ylabel("RMSE frente a PM (mm/día)", color=INK2, fontsize=10)
    axes[0].legend(frameon=False, fontsize=9, loc="upper left")
    fig.suptitle("RMSE por estación no vista (F1): Open-Meteo frente a AgERA5", fontsize=12, color=INK, x=0.01,
                 ha="left")
    fig.text(0.01, 0.01, "AgERA5 v2.0, Copernicus C3S, CC-BY 4.0, DOI 10.24381/f9c1f09d", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    fig.savefig(FIG / "01_rmse_por_estacion_F1.png", dpi=150)
    plt.close(fig)


def latest_latency():
    d = lc.ROOT / "data/raw/agera5_latency"
    fs = sorted(d.glob("summary_*.json")) if d.exists() else []
    return json.loads(fs[-1].read_text(encoding="utf-8")) if fs else None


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
    lat = latest_latency()
    interp = interpretation(pc, lat)
    res = R.RES
    pd.concat([g1, g2]).to_csv(res / "metrics_global.csv", index=False, float_format="%.6f")
    pd.concat([s1, s2]).to_csv(res / "metrics_by_station.csv", index=False, float_format="%.6f")
    pc.to_csv(res / "paired_ci.csv", index=False, float_format="%.6f")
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
    manifest = {"study": "03.4", "source": R.CITE, "criteria": "config/thresholds_v3_4.json",
                "inputs": {str(p.relative_to(lc.ROOT)): lc.sha256(p) for p in
                           (R.AG_CSV, S032, S035, lc.ROOT / "config/thresholds_v3_4.json")},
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


if __name__ == "__main__":
    main()
