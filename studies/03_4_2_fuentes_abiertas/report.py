"""Estudio 03.4.2: informe. Une las celdas, elige S0 o S0H por fuente con la validacion interna, calcula metricas,
IC pareados, Q1-Q6 y la regla literal de config/thresholds_v3_4_2.json.

Comparadores que no se reajustan:
- OM_BM: HGB-S0 / HGB-S2 / Ridge-S0 del 03.2 (predictions_test) y HGB-S0 / HGB-S2 del 03.5 (2026); IDW del dia.
- AgERA5 S0 y S2: HGB-S0P_AG, HGB-S2P_AG y Ridge-S0P_AG del 03.4.1 (2020-2025 y 2026).
Validacion interna (para elegir S0 o S0H): media en las particiones F1 del minimo de `mean_rmse` de la rejilla de HGB
(celdas del 03.2 para OMBM-S0, del 03.4.1 para AG-S0 y de este estudio para el resto). Nunca el TEST.

Bootstrap: 2000 replicas, semilla 20261126; bloques estacion-anio (2020-2025) y estacion-mes (2026); IC 95 % e IC 90 %.
Lecturas fijadas antes de calcular (como el 03.4.1): cumple = TOST (IC90 dentro de +-0,05) o mejor (IC95 < 0);
Q2 contradice Q1 solo si el extremo inferior del IC95 de 2026 es > 0.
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
    _spec = importlib.util.spec_from_file_location("estudio03_4_2_run", Path(__file__).resolve().parent / "run.py")
    R = importlib.util.module_from_spec(_spec)
    sys.modules["estudio03_4_2_run"] = R
    _spec.loader.exec_module(R)
lc = R.lc

PRACT = R.THR["statistics"]["practical_threshold_mm_dia"]
S032 = lc.ROOT / "studies/03_2_loso_openmeteo_ml/results"
S035 = lc.ROOT / "studies/03_5_confirmacion_2026/results/predictions_2026.csv.gz"
S0341 = lc.ROOT / "studies/03_4_1_agera5_paridad/results"
FIG = R.HERE / "figures"
REF = "HGB-OMBM-S0"
IDW = "PM_IDW_mismo_dia"
OPEN = ["ERA5L", "ERA5", "AG"]
LABEL = {"OMBM": "Open-Meteo best_match", "OMERA5": "Open-Meteo ERA5-Seamless", "ERA5L": "ERA5-Land (CDS)",
         "ERA5": "ERA5 (CDS)", "AG": "AgERA5"}


def read_cell(p):
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def load_cells(folds):
    cells, missing = {}, []
    for f in folds:
        for s in R.SCENARIOS:
            for m in R.MODELS:
                p = R.cell_path(f["id"], s, m)
                if p.exists():
                    cells[(f["id"], s, m)] = read_cell(p)
                else:
                    missing.append(p.name)
    return cells, missing


def methods():
    new = [f"{m}-{s}" for s in R.SCENARIOS for m in R.MODELS]
    reused = ["HGB-OMBM-S0", "HGB-OMBM-S2", "Ridge-OMBM-S0", "HGB-AG-S0", "HGB-AG-S2", "Ridge-AG-S0"]
    return new + reused


def _put_cells(fr, cells, fid, key, is26):
    k = fr.station_code + "|" + fr.date
    for s in R.SCENARIOS:
        for m in R.MODELS:
            c = cells[(fid, s, m)]
            if is26:
                c = c["pred_2026"]
            else:
                assert c["station_code"] == fr.station_code.tolist() and c["date"] == fr.date.tolist(), (fid, s, m)
            ser = pd.Series(c["pred"], index=[f"{a}|{d}" for a, d in zip(c["station_code"], c["date"])], dtype=float)
            fr[f"{m}-{s}"] = ser.reindex(k).to_numpy()


def assemble(cells, folds, is26):
    if is26:
        base = pd.read_csv(S035)
        base = base[base.en_cohorte]
        ag = pd.read_csv(S0341 / "predictions_2026.csv.gz")
    else:
        base = pd.read_csv(S032 / "predictions_test.csv.gz")
        ag = pd.read_csv(S0341 / "predictions_test.csv.gz")
    src = R.panel26() if is26 else R.panel()
    out = []
    for f in folds:
        b = base[base.fold == f["id"]].reset_index(drop=True)
        fr = pd.DataFrame({"fold": f["id"], "scheme": f["scheme"], "station_code": b.station_code, "date": b.date,
                           "pm": b.pm})
        if is26:
            fr["HGB-OMBM-S0"], fr["HGB-OMBM-S2"], fr[IDW] = b["HGB-S0"], b["HGB-S2"], b[IDW]
            fr["Ridge-OMBM-S0"] = np.nan
            fr["OM_crudo"] = b["OM_crudo"]
        else:
            fr["HGB-OMBM-S0"], fr["HGB-OMBM-S2"] = b["S0|HGB"], b["S2|HGB"]
            fr["Ridge-OMBM-S0"], fr[IDW] = b["S0|Ridge"], b["PM_IDW_estaciones_entrenamiento_mismo_dia"]
            fr["OM_crudo"] = b["OM_crudo"]
        a = ag[ag.fold == f["id"]][["station_code", "date", "HGB-S0P_AG", "HGB-S2P_AG", "Ridge-S0P_AG"]]
        m = fr[["station_code", "date"]].merge(a, how="left")
        fr["HGB-AG-S0"], fr["HGB-AG-S2"], fr["Ridge-AG-S0"] = m["HGB-S0P_AG"], m["HGB-S2P_AG"], m["Ridge-S0P_AG"]
        _put_cells(fr, cells, f["id"], None, is26)
        raw = fr[["station_code", "date"]].merge(src[["station_code", "date"] + [R.S0_COLS[s][0] for s in R.SOURCES]],
                                                 how="left")
        for s in R.SOURCES:
            fr[f"crudo-{s}"] = raw[R.S0_COLS[s][0]].to_numpy()
        for s in R.SOURCES:
            fr[f"media-{s}"] = 0.5 * fr[f"HGB-{s}-S0"] + 0.5 * fr[IDW]
        out.append(fr)
    d = pd.concat(out, ignore_index=True)
    dec = [c for c in methods() if not c.startswith("Ridge-OMBM")] + [f"media-{s}" for s in R.SOURCES]
    d["en_cohorte"] = np.isfinite(d[dec].to_numpy(float)).all(1)
    return d


def cv_table(cells, folds):
    f1 = [f["id"] for f in folds if f["scheme"] == "F1_loso"]
    rows = []
    for fid in f1:
        for s in R.SCENARIOS:
            c = cells[(fid, s, "HGB")]
            rows.append({"fold": fid, "scenario": s, "cv": min(x["mean_rmse"] for x in c["cv"])})
        for scen, p in (("OMBM-S0", S032 / f"cells/{fid}__S0__HGB.json.gz"),
                        ("AG-S0", S0341 / f"cells/{fid}__S0P_AG__HGB.json.gz")):
            c = read_cell(p)
            rows.append({"fold": fid, "scenario": scen, "cv": min(x["mean_rmse"] for x in c["cv"])})
    t = pd.DataFrame(rows).groupby("scenario").cv.mean()
    sel = {}
    for s in R.SOURCES:
        sel[s] = "S0H" if t[f"{s}-S0H"] < t[f"{s}-S0"] else "S0"
    return t, sel


# ---------------------------------------------------------------- estadistica (como el 03.4.1)
def scopes(pred):
    d = pred[pred.en_cohorte]
    out = {"F1": d[d.scheme == "F1_loso"]}
    for fid in sorted(d.fold.unique()):
        if fid.startswith("F2_"):
            out[fid] = d[d.fold == fid]
    return out


def blocks(d, period):
    n = 4 if period == "2020-2025" else 7
    keys = d.station_code.astype(str).to_numpy() + "|" + d.date.str[:n].to_numpy()
    _, inv = np.unique(keys, return_inverse=True)
    return inv


def paired_ci(a, b, ref, bi, draws):
    ea, eb = (np.asarray(a) - ref) ** 2, (np.asarray(b) - ref) ** 2
    nb = bi.max() + 1
    n = np.bincount(bi, minlength=nb).astype(float)
    sa, sb = np.bincount(bi, ea, nb), np.bincount(bi, eb, nb)
    d0 = math.sqrt(sa.sum() / n.sum()) - math.sqrt(sb.sum() / n.sum())
    N, A, B = n[draws].sum(1), sa[draws].sum(1), sb[draws].sum(1)
    d = np.sqrt(A / N) - np.sqrt(B / N)
    lo95, hi95, lo90, hi90 = np.percentile(d, [2.5, 97.5, 5, 95])
    return float(d0), float(lo95), float(hi95), float(lo90), float(hi90)


def comparisons(sel):
    c = []
    for s in OPEN:
        c.append((f"Q1_{s}", f"HGB-{s}-{sel[s]}", REF))
    for s in R.SOURCES:
        c.append((f"Q3_{s}", f"HGB-{s}-S0H", f"HGB-{s}-S0"))
        c.append((f"S0_{s}_vs_ref", f"HGB-{s}-S0", REF))
        c.append((f"S2_{s}_vs_ref_S2", f"HGB-{s}-S2" if s not in ("OMBM",) else "HGB-OMBM-S2H", "HGB-OMBM-S2"))
        c.append((f"Q6_{s}", f"media-{s}", "media-OMBM"))
        c.append((f"crudo_{s}_vs_crudo_OMBM", f"crudo-{s}", "crudo-OMBM"))
    c += [("Q4", "HGB-OMERA5-S0", REF), ("Q5", "HGB-ERA5L-S0", "HGB-OMERA5-S0"),
          ("Ridge_ERA5L_vs_OMBM", "Ridge-ERA5L-S0", "Ridge-OMBM-S0"), ("Ridge_ERA5_vs_OMBM", "Ridge-ERA5-S0",
                                                                     "Ridge-OMBM-S0")]
    seen, out = set(), []
    for k, a, b in c:
        if k not in seen and a != b:
            seen.add(k)
            out.append((k, a, b))
    return out


def paired(pred, period, comps):
    rows = []
    for scope, d in scopes(pred).items():
        bi = blocks(d, period)
        draws = lc.boot_draws(bi.max() + 1)
        ref = d.pm.to_numpy()
        for k, a, b in comps:
            if not (np.isfinite(d[a]).all() and np.isfinite(d[b]).all()):
                continue
            d0, lo, hi, lo9, hi9 = paired_ci(d[a].to_numpy(), d[b].to_numpy(), ref, bi, draws)
            rows.append({"period": period, "scope": scope, "comparison": k, "A": a, "B": b, "n": len(d),
                         "n_blocks": int(bi.max() + 1), "rmse_A": lc.metrics(d[a], ref)["rmse"],
                         "rmse_B": lc.metrics(d[b], ref)["rmse"], "delta_rmse": d0, "ci95_lo": lo, "ci95_hi": hi,
                         "ci90_lo": lo9, "ci90_hi": hi9, "tost_equivalente_005": bool(lo9 > -PRACT and hi9 < PRACT)})
    return pd.DataFrame(rows)


def metric_tables(pred, period, cols):
    g, s = [], []
    for scope, d in scopes(pred).items():
        for c in cols:
            if not np.isfinite(d[c]).all():
                continue
            g.append({"period": period, "scope": scope, "method": c, **lc.metrics(d[c], d.pm)})
            for st, gg in d.groupby("station_code"):
                s.append({"period": period, "scope": scope, "method": c, "station_code": st,
                          **lc.metrics(gg[c], gg.pm)})
    return pd.DataFrame(g), pd.DataFrame(s)


def _row(pc, period, comp, scope="F1"):
    r = pc[(pc.period == period) & (pc.scope == scope) & (pc.comparison == comp)]
    if r.empty:
        return None
    r = r.iloc[0]
    o = {"A": r.A, "B": r.B, "n": int(r.n), "rmse_A": float(r.rmse_A), "rmse_B": float(r.rmse_B),
         "delta": float(r.delta_rmse), "ci95": [float(r.ci95_lo), float(r.ci95_hi)],
         "ci90": [float(r.ci90_lo), float(r.ci90_hi)], "tost_equivalente": bool(r.tost_equivalente_005)}
    o["mejor"] = o["ci95"][1] < 0
    o["peor_significativo"] = o["ci95"][0] > 0
    o["cumple"] = bool(o["tost_equivalente"] or o["mejor"])
    return o


def interpretation(pc, cv, sel):
    H = R.THR["hypotheses"]
    out = {"criterios": "config/thresholds_v3_4_2.json (congelado 2026-12-01)", "fuentes": R.CITE,
           "decisiones_de_Josep": R.THR["decisions"], "umbral_practico": PRACT, "regla": R.THR["interpretation_rule"],
           "validacion_interna_HGB_F1": {k: round(float(v), 4) for k, v in cv.items()},
           "version_elegida_por_validacion_interna": sel, "Q1": {}, "Q2": {}, "Q3": {}, "Q6": {}}
    q5 = _row(pc, "2020-2025", "Q5")
    q5["invalida_fuentes_CDS"] = abs(q5["delta"]) > PRACT
    for s in OPEN:
        q1 = _row(pc, "2020-2025", f"Q1_{s}")
        q2 = _row(pc, "2026", f"Q1_{s}")
        q2["contradice_Q1"] = q2["peor_significativo"]
        out["Q1"][s] = {**q1, "criterio": H["Q1_fuente_abierta"], "version": sel[s]}
        out["Q2"][s] = {**q2, "criterio": H["Q2_confirmacion_2026"]}
    for s in R.SOURCES:
        out["Q3"][s] = _row(pc, "2020-2025", f"Q3_{s}")
        q6 = _row(pc, "2020-2025", f"Q6_{s}")
        if q6:
            out["Q6"][s] = q6
    q4 = _row(pc, "2020-2025", "Q4")
    q4["ventaja_del_IFS"] = bool(q4["delta"] > PRACT and q4["ci95"][0] > 0)
    out["Q4"], out["Q5"] = q4, q5
    cand = []
    for s in OPEN:
        ok = out["Q1"][s]["cumple"] and not out["Q2"][s]["contradice_Q1"]
        if s in ("ERA5L", "ERA5") and q5["invalida_fuentes_CDS"]:
            ok = False
        if ok:
            cand.append(s)
    if cand:
        cand.sort(key=lambda s: out["Q1"][s]["rmse_A"])
        caso = 1
        txt = (f"fuente(s) abierta(s) candidata(s): {', '.join(LABEL[s] for s in cand)}; por RMSE, "
               f"{LABEL[cand[0]]}. La adopcion la decide Josep con los resultados; repetirla en el 06 es recomendable")
    elif q4["ventaja_del_IFS"]:
        caso = 2
        best = min(OPEN, key=lambda s: out["Q1"][s]["rmse_A"])
        txt = (f"con reanalisis abiertos no se iguala a Open-Meteo: la ventaja viene del modelo IFS. Mejor fuente "
               f"abierta: {LABEL[best]} (+{out['Q1'][best]['delta']:.3f} mm/dia). Se propone estudiar el IFS "
               f"historico y el Open-Meteo autoalojado")
    else:
        caso = 3
        txt = "ninguna fuente abierta iguala y Q4 no ve ventaja del IFS: causa en el procesado o la malla; se para"
    out["decision"] = {"caso": caso, "candidatas": cand, "texto": txt}
    return out


def figure(pc, sel):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIG.mkdir(exist_ok=True)
    INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
    items = [("OMERA5", "Q4"), ("ERA5L", "Q1_ERA5L"), ("ERA5", "Q1_ERA5"), ("AG", "Q1_AG")]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8), sharey=True)
    for ax, period in zip(axes, ("2020-2025", "2026")):
        for i, (s, comp) in enumerate(items):
            r = _row(pc, period, comp)
            if r is None:
                continue
            col = "#8fbdf0" if s == "OMERA5" else "#f47230"
            ax.errorbar(r["delta"], i, xerr=[[r["delta"] - r["ci95"][0]], [r["ci95"][1] - r["delta"]]], fmt="o",
                        color=col, ecolor=col, elinewidth=2, capsize=0, markersize=7)
        ax.axvspan(-PRACT, PRACT, color="#eeeeee", zorder=0)
        ax.axvline(0, color=INK2, linewidth=0.8)
        ax.set_title(period + (" (TEST)" if period == "2020-2025" else " (confirmación)"), loc="left", fontsize=11,
                     color=INK)
        ax.grid(axis="x", color=GRID)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=9, length=0)
        ax.set_xlabel("Δ RMSE frente a HGB-S0 de Open-Meteo (mm/día)", color=INK2, fontsize=9)
    axes[0].set_yticks(range(len(items)), [f"{LABEL[s]} ({'S0' if s == 'OMERA5' else sel[s]})" for s, _ in items])
    axes[0].invert_yaxis()
    fig.suptitle("Distancia a la referencia por fuente (F1, IC 95 %; franja gris = ±0,05)", fontsize=12, color=INK,
                 x=0.01, ha="left")
    fig.text(0.01, 0.01, "Open-Meteo (CC BY 4.0); ERA5/ERA5-Land y AgERA5 (Copernicus C3S/ECMWF, CC-BY 4.0; AgERA5 "
             "DOI 10.24381/f9c1f09d)", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.05, 1, 0.93))
    fig.savefig(FIG / "01_delta_por_fuente.png", dpi=150)
    plt.close(fig)


def main():
    folds = lc.build_folds()
    cells, missing = load_cells(folds)
    if missing:
        raise SystemExit(f"faltan {len(missing)} celdas: {missing[:4]}")
    cv, sel = cv_table(cells, folds)
    t = assemble(cells, folds, False)
    t26 = assemble(cells, folds, True)
    assert t.en_cohorte.all(), "valores no finitos en 2020-2025"
    comps = comparisons(sel)
    pc = pd.concat([paired(t, "2020-2025", comps), paired(t26, "2026", comps)], ignore_index=True)
    interp = interpretation(pc, cv, sel)
    cols = methods() + [f"media-{s}" for s in R.SOURCES] + [f"crudo-{s}" for s in R.SOURCES] + [IDW]
    g1, s1 = metric_tables(t, "2020-2025", cols)
    g2, s2 = metric_tables(t26, "2026", cols)
    res = R.RES
    res.mkdir(parents=True, exist_ok=True)
    pd.concat([g1, g2]).to_csv(res / "metrics_global.csv", index=False, float_format="%.6f")
    pd.concat([s1, s2]).to_csv(res / "metrics_by_station.csv", index=False, float_format="%.6f")
    pc.to_csv(res / "paired_ci.csv", index=False, float_format="%.6f")
    cv.rename("cv_rmse_medio_F1").to_csv(res / "validacion_interna.csv", float_format="%.6f")
    keep = ["fold", "scheme", "station_code", "date", "pm"] + cols
    t[keep].to_csv(res / "predictions_test.csv.gz", index=False, float_format="%.5f")
    t26[keep + ["en_cohorte"]].to_csv(res / "predictions_2026.csv.gz", index=False, float_format="%.5f")
    sel_rows = [{"fold": c["fold"], "scenario": c["scenario"], "model": c["model"], "n_train": c["n_train"],
                 "params": json.dumps(c["params"]), "cv_mean_rmse": min(x["mean_rmse"] for x in c["cv"]),
                 "negatives_clipped": c["negatives_clipped"], "n_2026": len(c["pred_2026"]["pred"]),
                 "seconds": c["seconds"]} for c in cells.values()]
    pd.DataFrame(sel_rows).to_csv(res / "model_selection.csv", index=False, float_format="%.6f")
    (res / "interpretation.json").write_text(json.dumps(interp, indent=2, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
    ins = [R.PROC / f for f in ("openmeteo_archive.csv", "openmeteo_archive_era5s.csv", "era5land_h_d.csv.gz",
                                "era5_h_d.csv.gz", "agera5.csv", "agera5_hr.csv", "agera5_rh.csv")]
    manifest = {"study": "03.4.2", "source": R.CITE, "criteria": "config/thresholds_v3_4_2.json",
                "inputs": {str(p.relative_to(lc.ROOT)): lc.sha256(p) for p in
                           ins + [lc.ROOT / "config/thresholds_v3_4_2.json", lc.ROOT / "data/raw_0342/manifest.csv"]},
                "cohorts": {"2020-2025_F1": int((t.scheme == "F1_loso").sum()),
                            "2026_F1": int(((t26.scheme == "F1_loso") & t26.en_cohorte).sum()),
                            "2026_F1_fuera": int(((t26.scheme == "F1_loso") & ~t26.en_cohorte).sum())},
                "bootstrap": {"reps": lc.BOOT_REPS, "seed": lc.BOOT_SEED}, "env": next(iter(cells.values()))["env"]}
    (res / "run_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                           encoding="utf-8")
    figure(pc, sel)
    print(json.dumps({k: interp[k] for k in ("version_elegida_por_validacion_interna", "decision")}, indent=2,
                     ensure_ascii=False))
    print(pc[pc.scope == "F1"][["period", "comparison", "rmse_A", "rmse_B", "delta_rmse", "ci95_lo", "ci95_hi",
                                "tost_equivalente_005"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
