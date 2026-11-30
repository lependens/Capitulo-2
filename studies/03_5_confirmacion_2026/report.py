"""Informe del estudio 03.5: une las celdas reajustadas, construye la IDW de 2026, las medias, residuo_IDW y los
comparadores; cohorte 2026; metricas, IC pareados (bloques estacion-mes), TOST, C1-C4, O2, O3, interpretation.json
(regla literal de thresholds_v3_5.json), figuras y manifiesto.

Uso: python studies/03_5_confirmacion_2026/run.py report
Se niega a seguir si falta alguna celda o si alguna no reprodujo 2020-2025 (<= 1e-6).
"""
from __future__ import annotations

import json
import math
import os
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def _run_module():
    name = "estudio03_5_run"
    if name not in sys.modules:
        import importlib.util
        spec = importlib.util.spec_from_file_location(name, HERE / "run.py")
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


R = _run_module()
lc, lm, nw, r33, THR = R.lc, R.lm, R.nw, R.r33, R.THR
rep33 = R._load("estudio03_3_report", R.S033 / "report.py")
FIG = Path(os.environ.get("E035_FIG_DIR", HERE / "figures"))
PRACT = THR["statistics"]["practical_threshold_mm_dia"]                 # 0.05
C4_REF = {"HGB-S0": 0.433, "PM_IDW_mismo_dia": 0.434}
C4_LIMIT = 0.10

HGB_S0, HGB_S2, VAL = "HGB-S0", "HGB-S2", "Valiantzas_S"
IDW, NEAR, AHC_T, OM = ("PM_IDW_mismo_dia", "PM_estacion_mas_cercana_mismo_dia",
                        "OM_AHC_mensual_medio_entrenamiento", "OM_crudo")
MS0, MS2, MVAL, MP, RIDW = "media_S0", "media_S2", "media_Valiantzas", "media_ponderada", "residuo_IDW"
S0_HF, IDW_AYER, MS0_AYER = "HGB-S0_historical_forecast", "PM_IDW_dia_anterior", "media_S0_IDW_ayer"
MAIN = [HGB_S0, HGB_S2, VAL, IDW, NEAR, AHC_T, OM, MS0, MS2, MVAL, MP, RIDW]     # cohorte: todos finitos
OWN = [MS0, MS2, MVAL, MP, RIDW, HGB_S0, HGB_S2, VAL]
COMPARATORS = [HGB_S0, HGB_S2, VAL, IDW, NEAR, AHC_T, OM]
EXTRA = [S0_HF, IDW_AYER, MS0_AYER]
ID_COLS = ("fold", "scheme", "station_code", "date", "pm", "d1_km", "n_pool", "n_pool_ayer", "en_cohorte")
HYPOTHESES = {"C1": ("F1", MS0, HGB_S0), "C2": ("F1", MS0, IDW), "C3": ("F1", MS2, HGB_S2)}


# ---------------------------------------------------------------- celdas
def load_cells(folds):
    cells, missing, failed = {}, [], []
    for f in folds:
        for _, m in [a for a in R.all_cells([f["id"]])]:
            p = R.cell_path(f["id"], m)
            if not p.exists():
                missing.append(p.name)
                continue
            c = R.read_cell(p)
            if not c["check_passed"] or "pred_2026" not in c:
                failed.append(p.name)
            cells[(f["id"], m)] = c
    return cells, missing, failed


def _series(c, key, rows):
    d = c[key]
    s = pd.Series(d["pred"], index=pd.MultiIndex.from_arrays([d["station_code"], d["date"]]), dtype=float)
    return s.reindex(pd.MultiIndex.from_arrays([rows.station_code, rows.date])).to_numpy()


# ---------------------------------------------------------------- metodos de 2026 (sin entrenar)
def pm_table_with_history():
    """Tabla fecha x estacion de PM valida 2004-2026 (para la red del dia d y del d-1, incluido 2025-12-31)."""
    cols = ["station_code", "date", "ET0_PM_FAO56_V1", "target_ok"]
    return nw.pm_wide(pd.concat([R.panel()[cols], R.panel26()[cols]], ignore_index=True))


def network_2026(rows, pool, pmw, days_back=0):
    dates = rows.date.to_numpy() if days_back == 0 else r33.shift_dates(rows.date, -days_back)
    return nw.network_features(rows.station_code.to_numpy(), dates, pool, pmw, lc.distances())


def media_ponderada_w():
    m = json.loads((R.S033 / "results/run_manifest.json").read_text(encoding="utf-8"))
    return {k: v["w"] for k, v in m["media_ponderada_w"].items()}


def assemble():
    df26 = R.panel26()
    dev_all = R.panel()
    pmw = pm_table_with_history()
    dist = lc.distances()
    folds = lc.build_folds()
    cells, missing, failed = load_cells(folds)
    if missing or failed:
        raise SystemExit(f"Se para: celdas que faltan {len(missing)} {missing[:3]}; que no reproducen 2020-2025 "
                         f"{len(failed)} {failed[:3]}")
    wsel = media_ponderada_w()
    blocks, counts = [], {}
    for f in folds:
        te = df26[df26.station_code.isin(f["test"])].reset_index(drop=True)
        n_all = len(te)
        te = te[te.core].reset_index(drop=True)
        cols = {}
        for m in R.MODELS:
            cols[m] = _series(cells[(f["id"], m)], "pred_2026", te)
        cols[S0_HF] = _series(cells[(f["id"], HGB_S0)], "pred_2026_historical_forecast", te)
        # comparadores: mismo codigo que el 03.2 (fold_baselines) y la IDW de network.py (03.3)
        dev = dev_all[(dev_all.period == "DEV") & dev_all.target_ok & dev_all.station_code.isin(f["train"])]
        per = lc.ahc_by_station(dev[np.isfinite(dev["et0_om_mm"])], "et0_om_mm", "monthly")
        cols[OM] = te["et0_om_mm"].to_numpy(dtype=float)
        cols[AHC_T] = lc.apply_ahc(te, "et0_om_mm", lc.mean_coefs(per, f["train"]), "monthly")
        near, idw_lc, _ = lc.pm_nearest_and_idw(df26, te, f["train"], dist)
        net = network_2026(te, f["train"], pmw)
        net_y = network_2026(te, f["train"], pmw, days_back=1)
        ok = np.isfinite(net.IDW_PM.to_numpy())
        assert np.allclose(net.IDW_PM.to_numpy()[ok], idw_lc[ok], rtol=0, atol=1e-9)    # misma IDW que el 03.2
        cols[NEAR], cols[IDW] = near, net.IDW_PM.to_numpy()
        cols[IDW_AYER] = net_y.IDW_PM.to_numpy()
        cols[MS0] = 0.5 * cols[HGB_S0] + 0.5 * cols[IDW]
        cols[MS2] = 0.5 * cols[HGB_S2] + 0.5 * cols[IDW]
        cols[MVAL] = 0.5 * cols[VAL] + 0.5 * cols[IDW]
        cols[MP] = wsel[f["id"]] * cols[HGB_S0] + (1 - wsel[f["id"]]) * cols[IDW]
        nested = [{"station_code": cells[(f["id"], f"{R.NESTED}_{s}")]["pred_2026"]["station_code"],
                   "date": cells[(f["id"], f"{R.NESTED}_{s}")]["pred_2026"]["date"],
                   "pred": cells[(f["id"], f"{R.NESTED}_{s}")]["pred_2026"]["pred"]} for s in f["train"]]
        restab = rep33.residual_table(nested, df26)
        cols[RIDW], corr = rep33.residuo_idw(te, cols[HGB_S0], f, restab)
        cols[RIDW] = np.where(np.isfinite(corr) & np.isfinite(cols[HGB_S0]), cols[RIDW], np.nan)
        cols[MS0_AYER] = 0.5 * cols[HGB_S0] + 0.5 * cols[IDW_AYER]
        frame = pd.DataFrame({"fold": f["id"], "scheme": f["scheme"], "station_code": te.station_code,
                              "date": te.date, "pm": te.ET0_PM_FAO56_V1.to_numpy(), "d1_km": net.d1_km.to_numpy(),
                              "n_pool": net.n_pool.to_numpy(), "n_pool_ayer": net_y.n_pool.to_numpy()} | cols)
        fin = np.isfinite(frame[MAIN].to_numpy(dtype=float))
        frame["en_cohorte"] = fin.all(1)
        counts[f["id"]] = {"filas_2026_estaciones_evaluadas": int(n_all),
                           "fuera_por_PM_o_sensor_V2_no_validos": int(n_all - len(te)),
                           "filas_core": int(len(te)),
                           "sin_red_dia_d": int((~ok).sum()),
                           "sin_algun_metodo_finito": {m: int((~np.isfinite(frame[m].to_numpy(float))).sum())
                                                       for m in MAIN},
                           "filas_cohorte": int(frame.en_cohorte.sum()),
                           "O2_sin_historical_forecast": int((frame.en_cohorte & ~np.isfinite(frame[S0_HF])).sum()),
                           "O3_sin_red_dia_anterior": int((frame.en_cohorte & ~np.isfinite(frame[IDW_AYER])).sum())}
        blocks.append(frame)
    return pd.concat(blocks, ignore_index=True), counts, wsel, cells, folds


# ---------------------------------------------------------------- metricas
def scopes(pred):
    d = pred[pred.en_cohorte]
    out = {"F1": d[d.scheme == "F1_loso"]}
    for fid in sorted(d.fold.unique()):
        if fid.startswith("F2_"):
            out[fid] = d[d.fold == fid]
    return out


def metric_tables(pred):
    g, s, m = [], [], []
    for scope, d in scopes(pred).items():
        season = lc.season_label(d.date).str[5:]
        for c in MAIN + EXTRA:
            sub = d[np.isfinite(d[c])]
            g.append({"scope": scope, "method": c, "n_cohorte": len(d), **lc.metrics(sub[c], sub.pm)})
            for st, gg in sub.groupby("station_code"):
                s.append({"scope": scope, "method": c, "station_code": st, **lc.metrics(gg[c], gg.pm)})
            seas = season.loc[sub.index]
            for lab, key in (("month", sub.date.str[5:7]), ("season", seas)):
                for k, gg in sub.groupby(key):
                    m.append({"scope": scope, "method": c, "breakdown": lab, "key": k, **lc.metrics(gg[c], gg.pm)})
    return pd.DataFrame(g), pd.DataFrame(s), pd.DataFrame(m)


def block_index_month(stations, dates):
    """Bloques estacion-mes (thresholds_v3_5: 9 x 10 = 90 en F1)."""
    keys = pd.Series(stations).astype(str).to_numpy() + "|" + pd.Series(dates).str[:7].to_numpy()
    uniq, inv = np.unique(keys, return_inverse=True)
    return inv, uniq


def comparisons():
    out = []
    for a in OWN:
        for b in COMPARATORS:
            if a != b:
                out.append(("vs_comparador", a, b))
    out += [("media_vs_su_modelo", MVAL, VAL)]
    return out


EXTRA_COMPARISONS = [("O2", S0_HF, HGB_S0), ("O3", MS0_AYER, MS0), ("O3", MS0_AYER, HGB_S0)]


def _pc_row(scope, d, kind, a, b, hyp=""):
    bi, _ = block_index_month(d.station_code, d.date)
    draws = lc.boot_draws(bi.max() + 1)
    ref = d.pm.to_numpy()
    d0, lo, hi, lo9, hi9 = rep33.paired_delta_ci2(d[a].to_numpy(), d[b].to_numpy(), ref, bi, draws)
    return {"scope": scope, "hypothesis": hyp, "kind": kind, "A": a, "B": b, "n": len(d),
            "n_blocks": int(bi.max() + 1), "rmse_A": lc.metrics(d[a], ref)["rmse"],
            "rmse_B": lc.metrics(d[b], ref)["rmse"], "delta_rmse": d0, "ci95_lo": lo, "ci95_hi": hi,
            "ci90_lo": lo9, "ci90_hi": hi9, "verdict": rep33.verdict(d0, lo, hi),
            "tost_equivalente_005": bool(lo9 > -PRACT and hi9 < PRACT)}


def paired(pred):
    """Mismos remuestreos para todas las comparaciones de un ambito (generador nuevo con la semilla fija). O2 y O3 se
    evaluan en la subcohorte con su dato disponible (mismas filas para A y B)."""
    hyp = {(sc, a, b): h for h, (sc, a, b) in HYPOTHESES.items()}
    rows = []
    for scope, d in scopes(pred).items():
        for kind, a, b in comparisons():
            rows.append(_pc_row(scope, d, kind, a, b, hyp.get((scope, a, b), "")))
        for kind, a, b in EXTRA_COMPARISONS:
            sub = d[np.isfinite(d[a]) & np.isfinite(d[b])]
            rows.append(_pc_row(scope, sub, kind, a, b))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- regla de interpretacion (literal)
def _row(pc, scope, a, b):
    r = pc[(pc.scope == scope) & (pc.A == a) & (pc.B == b)]
    if r.empty:
        return None
    r = r.iloc[0]
    return {"A": a, "B": b, "n": int(r.n), "rmse_A": float(r.rmse_A), "rmse_B": float(r.rmse_B),
            "delta": float(r.delta_rmse), "ci95": [float(r.ci95_lo), float(r.ci95_hi)],
            "ci90": [float(r.ci90_lo), float(r.ci90_hi)]}


def interpretation(pc, glob):
    out = {"criterios": "config/thresholds_v3_5.json (congelado)", "umbral_practico": PRACT,
           "regla": THR["interpretation_rule"], "hipotesis": {}}
    for h, (sc, a, b) in HYPOTHESES.items():
        r = _row(pc, sc, a, b)
        r["criterio"] = "Delta < 0 y extremo superior del IC95 < 0"
        r["cumple"] = bool(r["delta"] < 0 and r["ci95"][1] < 0)
        r["Delta<=-0.05"] = bool(r["delta"] <= -PRACT)
        out["hipotesis"][h] = r
    c1, c2, c3 = (out["hipotesis"][k]["cumple"] for k in ("C1", "C2", "C3"))
    if c1 and c2:
        caso = 1
        dec = ("CONFIRMADA: la media HGB-S0 + IDW pasa a brazo principal prerregistrado en Andalucia (L4) como "
               "metodo cerca de la red")
        if out["hipotesis"]["C1"]["Delta<=-0.05"] and out["hipotesis"]["C2"]["Delta<=-0.05"]:
            dec += ", con interes practico (los dos Delta <= -0,05)"
    elif c1 or c2:
        caso = 2
        dec = (f"confirmacion PARCIAL: solo se cumple {'C1' if c1 else 'C2'}; la media no se adopta sin Andalucia")
    else:
        caso = 3
        dec = ("NO confirmada: la media 0,377 fue un efecto del periodo 2020-2025; el servicio sigue con HGB-S0 "
               "lejos de la red y la IDW cerca")
    out["media_S0"] = {"caso": caso, "C1": c1, "C2": c2, "decision": dec}
    out["media_S2_termohigrometro"] = {
        "C3": c3, "decision": "confirmada para el usuario con termohigrometro (C3 se cumple)" if c3 else
        "no confirmada para el usuario con termohigrometro (C3 no se cumple)",
        "nota": "La regla dice que C3 decide lo mismo para el usuario con termohigrometro; no fija una segunda "
                "comparacion frente a la IDW. Se aplica solo C3."}
    g = glob[glob.scope == "F1"].set_index("method")
    c4 = {}
    for m, ref in C4_REF.items():
        v = float(g.loc[m, "rmse"])
        c4[m] = {"rmse_2026": v, "rmse_2020_2025": ref, "abs_diff": abs(v - ref), "supera_0.10": abs(v - ref) > C4_LIMIT}
    out["C4_estabilidad"] = {"valores": c4, "cambio_de_regimen": any(v["supera_0.10"] for v in c4.values()),
                             "nota": "informativo, sin veredicto propio; si hay cambio de regimen, C1-C3 se leen "
                                     "con esa salvedad"}
    o2 = _row(pc, "F1", S0_HF, HGB_S0)
    o2["regla"] = "si Delta <= +0,05 se puede usar el modelo de archive con datos recientes; si no, el servicio " \
                  "necesita un modelo entrenado con ese producto (estudio 04)"
    o2["producto"] = "historical_forecast (dia 0), ver README"
    o2["resultado"] = ("se puede usar el modelo de archive con datos recientes" if o2["delta"] <= PRACT else
                       "el servicio necesita un modelo entrenado con el producto reciente (estudio 04)")
    out["O2"] = o2
    out["O3"] = {"vs_media_S0": _row(pc, "F1", MS0_AYER, MS0), "vs_HGB-S0": _row(pc, "F1", MS0_AYER, HGB_S0),
                 "nota": "sin veredicto"}
    out["O1"] = "ver results/o1_latencia_siar.* (sin veredicto)"
    return out


# ---------------------------------------------------------------- figuras
LABEL = {HGB_S0: "HGB-S0", HGB_S2: "HGB-S2", VAL: "Valiantzas S", IDW: "PM IDW del día", NEAR: "PM estación más cercana",
         AHC_T: "OM + AHC transferido", OM: "OM crudo", MS0: "media HGB-S0 + IDW", MS2: "media HGB-S2 + IDW",
         MVAL: "media Valiantzas + IDW", MP: "media ponderada", RIDW: "residuo IDW",
         S0_HF: "HGB-S0 con historical_forecast", MS0_AYER: "media HGB-S0 + IDW de ayer"}


def figures(pc, by_st, glob):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    SERIES, INK, INK2, GRID, _style = rep33.SERIES, rep33.INK, rep33.INK2, rep33.GRID, rep33._style
    FIG.mkdir(exist_ok=True)
    # 1: C1-C3 y medias informativas (F1)
    pairs = [(MS0, HGB_S0, "C1"), (MS0, IDW, "C2"), (MS2, HGB_S2, "C3"), (MVAL, VAL, ""), (MVAL, IDW, ""),
             (MP, HGB_S0, ""), (RIDW, HGB_S0, ""), (S0_HF, HGB_S0, "O2"), (MS0_AYER, MS0, "O3"),
             (MS0_AYER, HGB_S0, "O3")]
    d = pd.DataFrame([_row(pc, "F1", a, b) | {"tag": t} for a, b, t in pairs])
    fig, ax = plt.subplots(figsize=(9, 0.45 * len(d) + 1.4))
    y = np.arange(len(d))[::-1]
    ax.axvspan(-PRACT, PRACT, color="#f2f2f2", zorder=0)
    ax.axvline(0, color=INK2, lw=1)
    col = [SERIES[0] if t in ("C1", "C2", "C3") else SERIES[1] if t in ("O2", "O3") else INK2 for t in d.tag]
    ax.hlines(y, [c[0] for c in d.ci95], [c[1] for c in d.ci95], color=col, lw=2)
    ax.scatter(d.delta, y, s=60, color=col, edgecolor="white", linewidth=1.5, zorder=3)
    for yi, (_, r) in zip(y, d.iterrows()):
        ax.text(max(r.ci95[1], 0) + 0.004, yi, f"{r.delta:+.3f}", va="center", fontsize=8, color=INK)
    ax.set_yticks(y, [f"{(t + ': ') if t else ''}{LABEL[a]} − {LABEL[b]}" for a, b, t in zip(d.A, d.B, d.tag)])
    ax.set_xlabel("ΔRMSE 2026 (mm/día), IC 95 % bootstrap estación-mes; banda gris = ±0,05")
    ax.set_title("F1 2026: hipótesis C1–C3 (azul), O2–O3 (naranja) e informativas (gris)", fontsize=10, color=INK,
                 loc="left")
    _style(ax)
    fig.tight_layout()
    fig.savefig(FIG / "01_hipotesis_F1_2026.png", dpi=150)
    plt.close(fig)
    # 2: RMSE por estacion (F1)
    s = by_st[by_st.scope == "F1"].pivot(index="station_code", columns="method", values="rmse")
    ser = [HGB_S0, IDW, MS0, HGB_S2, MS2]
    fig, ax = plt.subplots(figsize=(11, 4.4))
    w = 0.8 / len(ser)
    for i, k in enumerate(ser):
        ax.bar(np.arange(len(s)) + (i - (len(ser) - 1) / 2) * w, s[k], w * 0.92, label=LABEL[k], color=SERIES[i])
    ax.set_xticks(range(len(s)), s.index)
    ax.set_ylabel("RMSE 2026 (mm/día)")
    ax.set_title("RMSE por estación dejada fuera (F1), enero–octubre de 2026", fontsize=10, color=INK, loc="left")
    ax.legend(fontsize=8, ncol=5, frameon=False, loc="upper left")
    _style(ax)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(FIG / "02_rmse_por_estacion_F1_2026.png", dpi=150)
    plt.close(fig)
    # 3: 2026 frente a 2020-2025 (C4 y medias), F1
    ref = {HGB_S0: 0.433, IDW: 0.434, MS0: 0.377, HGB_S2: 0.396, MS2: 0.358, MVAL: 0.410}
    g = glob[glob.scope == "F1"].set_index("method")
    k = list(ref)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    x = np.arange(len(k))
    ax.bar(x - 0.2, [ref[m] for m in k], 0.38, color=SERIES[0], label="TEST 2020–2025 (estudios previos)")
    ax.bar(x + 0.2, [g.loc[m, "rmse"] for m in k], 0.38, color=SERIES[1], label="2026 (este estudio)")
    ax.set_xticks(x, [LABEL[m] for m in k], fontsize=8)
    ax.set_ylabel("RMSE F1 (mm/día)")
    ax.set_title("Mismos métodos, periodo nuevo (las cifras de 2020–2025 son de sus estudios)", fontsize=10,
                 color=INK, loc="left")
    ax.legend(fontsize=8, frameon=False)
    _style(ax)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(FIG / "03_2026_frente_a_2020_2025.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- principal
def main():
    import sklearn
    R.RES.mkdir(exist_ok=True)
    pred, counts, wsel, cells, folds = assemble()
    lc.write_folds(R.RES / "folds.json", folds)
    glob, by_st, by_m = metric_tables(pred)
    glob.to_csv(R.RES / "metrics_global.csv", index=False, float_format="%.6f")
    by_st.to_csv(R.RES / "metrics_by_station.csv", index=False, float_format="%.6f")
    by_m.to_csv(R.RES / "metrics_by_month.csv", index=False, float_format="%.6f")
    pc = paired(pred)
    pc.to_csv(R.RES / "paired_ci.csv", index=False, float_format="%.6f")
    pc[["scope", "hypothesis", "kind", "A", "B", "n", "delta_rmse", "ci90_lo", "ci90_hi", "tost_equivalente_005"]] \
        .to_csv(R.RES / "equivalencia.csv", index=False, float_format="%.6f")
    pred.to_csv(R.RES / "predictions_2026.csv.gz", index=False, float_format="%.5f", compression="gzip")
    conv = lambda o: o.item() if hasattr(o, "item") else str(o)  # noqa: E731
    interp = interpretation(pc, glob)
    (R.RES / "interpretation.json").write_text(json.dumps(interp, indent=2, ensure_ascii=False, default=conv) + "\n",
                                               encoding="utf-8")
    figures(pc, by_st, glob)
    refit = pd.DataFrame([{"fold": k[0], "model": k[1], "n_train": c["n_train"], "n_check": c["n_check"],
                           "check_max_abs_diff": c["check_max_abs_diff"], "check_passed": c["check_passed"],
                           "params": json.dumps(c["params"]), "source_cell": c["source_cell"],
                           "n_pred_2026": len(c["pred_2026"]["pred"])} for k, c in cells.items()])
    refit.to_csv(R.RES / "refit_check.csv", index=False)
    inputs = ["config/thresholds_v3_5.json", "config/thresholds_v3.json", "config/stations.csv",
              "data/reference/reference_2004_2019.csv", "data/reference/reference_2020_2025.csv",
              "data/reference/siar_inputs_2004_2019.csv", "data/reference/siar_inputs_2020_2025.csv",
              "data/reference/reference_2026.csv", "data/reference/siar_inputs_2026.csv",
              "data/processed/openmeteo_archive.csv", "data/processed/openmeteo_historical_forecast.csv",
              "data/v2/et0_v2_annual_2020_2025.csv", "studies/03_3_om_red_residual/results/run_manifest.json",
              "studies/03_2_loso_openmeteo_ml/loso_common.py", "studies/03_2_loso_openmeteo_ml/loso_models.py",
              "studies/03_2_loso_openmeteo_ml/run.py", "studies/03_1_loso_inputs_siar/run.py",
              "studies/03_3_om_red_residual/run.py", "studies/03_3_om_red_residual/report.py",
              "studies/03_1_2_loso_sensor_red/network.py"]
    man = {"study": "03.5", "criteria": "config/thresholds_v3_5.json (congelado)", "period": list(R.PERIOD),
           "inputs_sha256": {p: lc.sha256(lc.ROOT / p) for p in inputs},
           "versions_report": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                               "scikit-learn": sklearn.__version__},
           "refit": {"cells": int(len(refit)), "all_passed": bool(refit.check_passed.all()),
                     "max_abs_diff": float(refit.check_max_abs_diff.max()), "tolerance": R.TOL},
           "bootstrap": {"blocks": "estacion-mes", "reps": lc.BOOT_REPS, "seed": lc.BOOT_SEED},
           "cohorte": {"rows_F1": int(((pred.scheme == "F1_loso") & pred.en_cohorte).sum()),
                       "rule": "core_2026 (quality_status WARN/PASS, PM valida, Tmax/Tmin/HR media/Rs finitas) e "
                               "interseccion de filas con todos los metodos principales finitos (incluye red del dia)",
                       "por_particion": counts},
           "media_ponderada_w": wsel,
           "n_F1_por_estacion": pred[(pred.scheme == "F1_loso") & pred.en_cohorte].station_code.value_counts()
           .sort_index().to_dict()}
    (R.RES / "run_manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False, default=conv) + "\n",
                                             encoding="utf-8")
    print(json.dumps({k: interp[k] for k in ("media_S0", "media_S2_termohigrometro")}, indent=1, ensure_ascii=False))
