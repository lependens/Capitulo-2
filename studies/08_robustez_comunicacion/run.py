"""Estudio 08: robustez para la comunicacion (POST HOC declarado).

Uso (desde la raiz del repo):
    python studies/08_robustez_comunicacion/run.py fit [--workers N]   # E3: 9 HGB-S0 entrenados con 2017-2019
    python studies/08_robustez_comunicacion/run.py report             # E2, E3 y E4.1-E4.7 -> results/

Criterios: config/thresholds_v8.json (congelado, post hoc). Lista cerrada de analisis: E2, E3, E4.1-E4.7.
Nada de lo de aqui cambia un veredicto prerregistrado.

Codigo importado sin copiar:
- 03.2 (loso_common, loso_models, run.py): particiones, filas de entrenamiento y TEST, features S0, ajuste HGB,
  metricas, bloques estacion-anio, remuestreos comunes (boot_draws) y paired_delta_ci.
- 03.3 (report.py): paired_delta_ci2 (IC 95 % y 90 % para el TOST).
- 03.5 (run.py, report.py): panel de 2026, filas de 2026 de HGB-S0 y bloques estacion-mes.
- 05.1 (semanal.py, semanal_mae.py): series diarias de 2020-2025 y 2026, sumas semanales, MAE relativo y su
  bootstrap pareado.
- 05 (report.py): tabla de errores de riego por unidad estacion-anio (error_table) y su bootstrap pareado (summarize).
- src/openmeteo_et0/pm.py: PM FAO-56 diaria (E4.7).
Los unicos calculos nuevos son los propios de cada analisis (cluster por estacion, jackknife, prueba de signos,
seleccion por temporada, reponderacion, descomposicion y coeficientes de viento).
"""
from __future__ import annotations

import argparse
import contextlib
import gzip
import hashlib
import importlib.util
import json
import math
import os
import platform
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent
S032, S033, S035 = (STUDIES / n for n in ("03_2_loso_openmeteo_ml", "03_3_om_red_residual",
                                          "03_5_confirmacion_2026"))
S05, S051 = STUDIES / "05_balance_hidrico", STUDIES / "05_1_lluvia_kc_dual"


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


r35 = _load("estudio03_5_run", S035 / "run.py")
lc, lm, r32 = r35.lc, r35.lm, r35.r32
rep33 = _load("estudio03_3_report", S033 / "report.py")
for p in (S05, S051, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import balance as B  # noqa: E402  (05)
import semanal as SEM  # noqa: E402  (05.1)
import semanal_mae as SMAE  # noqa: E402  (05.1)
from openmeteo_et0.pm import et0_pm  # noqa: E402

rep05 = _load("estudio05_report", S05 / "report.py")

THR = json.loads((ROOT / "config/thresholds_v8.json").read_text(encoding="utf-8"))
RES = Path(os.environ.get("E08_RES_DIR", HERE / "results"))         # E08_RES_DIR solo para pruebas
CELLS = Path(os.environ.get("E08_CELLS_DIR", RES / "cells"))
PRED_032 = S032 / "results/predictions_test.csv.gz"
PRED_033 = S033 / "results/predictions_test.csv.gz"
PRED_035 = S035 / "results/predictions_2026.csv.gz"
UNITS_05 = S05 / "results/units.csv.gz"
TRAIN_2017 = ("2017-01-01", "2019-12-31")                            # E3
PRACT = 0.05
SEED, REPS = lc.BOOT_SEED, lc.BOOT_REPS                              # 20261126, 2000

HGB, RIDGE = "S0|HGB", "S0|Ridge"
AHC, NEAR, IDW, OM = ("OM_AHC_mensual_medio_entrenamiento", "PM_estacion_mas_cercana_mismo_dia",
                      "PM_IDW_estaciones_entrenamiento_mismo_dia", "OM_crudo")
MEDIA = "media_S0"
S0_2017, PM_VIENTO, SIN_ALT = "S0_2017|HGB", "PM_OM_viento_corregido", "S0_sin_alt|HGB"
# nombres de 2026 (03.5) -> nombres de 2020-2025 (03.2)
MAP_2026 = {"HGB-S0": HGB, "PM_IDW_mismo_dia": IDW}
TABLE1 = [OM, NEAR, AHC, IDW, HGB, MEDIA]                           # fuentes de la tabla 1 de la comunicacion
SEASONS = {12: "DEF", 1: "DEF", 2: "DEF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA",
           9: "SON", 10: "SON", 11: "SON"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@contextlib.contextmanager
def patched(mod, **attrs):
    """Cambia temporalmente constantes de un modulo importado (p. ej. la lista de pares de un bootstrap) para
    reutilizar su funcion tal cual en lugar de copiarla."""
    old = {k: getattr(mod, k) for k in attrs}
    try:
        for k, v in attrs.items():
            setattr(mod, k, v)
        yield mod
    finally:
        for k, v in old.items():
            setattr(mod, k, v)


# ===================================================================================== E3: ajuste (fit)
def f1_folds():
    return [f for f in lc.build_folds() if f["scheme"] == "F1_loso"]


def cell_path(fold_id):
    return CELLS / f"{fold_id}__S0_2017__HGB.json.gz"


def read_cell(p):
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def training_2017(fold):
    """Filas de DESARROLLO exactamente como la celda HGB-S0 del 03.2 (r32.train_test) y recortadas a 2017-2019."""
    dev, X, test, Xt = r32.train_test(fold, "S0", r35.panel())
    m = (dev.date >= TRAIN_2017[0]).to_numpy() & (dev.date <= TRAIN_2017[1]).to_numpy()
    return dev, X, m, test, Xt


def fit_cell(fold):
    t0 = time.time()
    src = read_cell(S032 / "results/cells" / f"{fold['id']}__S0__HGB.json.gz")
    dev, X, m, test, Xt = training_2017(fold)
    # control: mismas filas que la celda de origen (las de 2004-2019 y las de TEST, en el mismo orden)
    assert len(dev) == int(src["n_train"]), (fold["id"], len(dev), src["n_train"])
    assert list(test.station_code) == src["station_code"] and list(test.date) == src["date"]
    r26, X26 = r35.rows_2026(fold, "HGB-S0")
    y = dev["ET0_PM_FAO56_V1"].to_numpy()
    pred = lm._fit_predict_simple("HGB", src["params"], X[m], y[m], np.vstack([Xt, X26]))
    pred, nneg = lm.clip_negative(pred)
    d = dev[m]
    out = {"study": "08", "analysis": "E3", "fold": fold["id"], "model": "HGB", "scenario": "S0",
           "source_cell": f"studies/03_2_loso_openmeteo_ml/results/cells/{fold['id']}__S0__HGB.json.gz",
           "params": src["params"], "train_period": list(TRAIN_2017), "train_stations": sorted(set(d.station_code)),
           "n_train": int(m.sum()), "n_train_2004_2019": int(len(dev)), "train_date_min": d.date.min(),
           "train_date_max": d.date.max(), "negatives_clipped": nneg,
           "pred_2020_2025": {"station_code": test.station_code.tolist(), "date": test.date.tolist(),
                              "pred": pred[:len(Xt)].tolist()},
           "pred_2026": {"station_code": r26.station_code.tolist(), "date": r26.date.tolist(),
                         "pred": pred[len(Xt):].tolist()},
           "seconds": round(time.time() - t0, 1), "env": r35.env_info()}
    p = cell_path(fold["id"])
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(out, f)
    tmp.replace(p)
    return p.name, out["n_train"], out["seconds"]


def cmd_fit(workers):
    todo = [f for f in f1_folds() if not cell_path(f["id"]).exists()]
    print(f"celdas E3: 9; pendientes: {len(todo)}", flush=True)
    if workers <= 1:
        for f in todo:
            print(*fit_cell(f), flush=True)
        return
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for fu in as_completed([ex.submit(fit_cell, f) for f in todo]):
            print(*fu.result(), flush=True)


def e3_predictions():
    rows20, rows26 = [], []
    for f in f1_folds():
        p = cell_path(f["id"])
        if not p.exists():
            raise SystemExit(f"falta la celda E3 {p.name}: ejecuta antes `run.py fit`")
        c = read_cell(p)
        rows20.append(pd.DataFrame(c["pred_2020_2025"]).assign(fold=f["id"]))
        rows26.append(pd.DataFrame(c["pred_2026"]).assign(fold=f["id"]))
    return (pd.concat(rows20).rename(columns={"pred": S0_2017}),
            pd.concat(rows26).rename(columns={"pred": S0_2017}))


# ===================================================================================== datos comunes
@lru_cache(maxsize=1)
def pred032_f1():
    d = pd.read_csv(PRED_032)
    d = d[d.scheme == "F1_loso"].reset_index(drop=True)
    assert len(d) == 19251
    return d


def station_index(stations):
    """Indice 0..8 de estacion para el bootstrap de conglomerados (orden de lc.STATIONS)."""
    pos = {s: i for i, s in enumerate(lc.STATIONS)}
    return np.array([pos[s] for s in stations])


def rmse(e):
    e = np.asarray(e, float)
    return math.sqrt(float(np.mean(e ** 2)))


# ===================================================================================== E2
E2_PAIRS = {"H1": (HGB, AHC), "H2": (HGB, NEAR), "HGB-IDW": (HGB, IDW), "HGB-Ridge": (HGB, RIDGE)}


def jackknife(pred_a, pred_b, ref, st):
    """Jackknife por estacion: 9 deltas dejando fuera una estacion; EE de jackknife; IC = delta +- t(0,975; 8) EE."""
    from scipy.stats import t as tdist
    ea, eb = (np.asarray(pred_a) - ref) ** 2, (np.asarray(pred_b) - ref) ** 2
    ids = np.unique(st)
    th = np.array([math.sqrt(ea[st != i].mean()) - math.sqrt(eb[st != i].mean()) for i in ids])
    k = len(ids)
    se = math.sqrt((k - 1) / k * float(np.sum((th - th.mean()) ** 2)))
    d0 = math.sqrt(ea.mean()) - math.sqrt(eb.mean())
    q = float(tdist.ppf(0.975, k - 1))
    return d0, se, d0 - q * se, d0 + q * se, th


def sign_test(per_station_delta):
    """Prueba de signos bilateral (binomial, p = 0,5) sobre las estaciones con delta != 0."""
    from scipy.stats import binomtest
    d = np.asarray(per_station_delta, float)
    d = d[d != 0]
    wins = int((d < 0).sum())
    return wins, len(d), float(binomtest(wins, len(d), 0.5, alternative="two-sided").pvalue)


def e2():
    d = pred032_f1()
    ref = d.pm.to_numpy()
    yb, yu = lc.block_index(d.station_code, d.date)
    draws_y = lc.boot_draws(len(yu))
    st = station_index(d.station_code)
    draws_s = lc.boot_draws(9)
    rows, per_st = [], []
    for name, (a, b) in E2_PAIRS.items():
        pa, pb = d[a].to_numpy(), d[b].to_numpy()
        d0, lo, hi = lc.paired_delta_ci(pa, pb, ref, yb, draws_y)
        _, clo, chi = lc.paired_delta_ci(pa, pb, ref, st, draws_s)
        _, se, jlo, jhi, th = jackknife(pa, pb, ref, st)
        deltas = {s: rmse(pa[st == i] - ref[st == i]) - rmse(pb[st == i] - ref[st == i])
                  for i, s in enumerate(lc.STATIONS)}
        wins, n, p = sign_test(list(deltas.values()))
        rows.append({"comparacion": name, "A": a, "B": b, "n": len(d), "rmse_A": rmse(pa - ref),
                     "rmse_B": rmse(pb - ref), "delta_rmse": d0,
                     "ic95_bloques_lo": lo, "ic95_bloques_hi": hi, "n_bloques": len(yu),
                     "ic95_cluster_estacion_lo": clo, "ic95_cluster_estacion_hi": chi,
                     "jackknife_ee": se, "ic95_jackknife_lo": jlo, "ic95_jackknife_hi": jhi,
                     "estaciones_gana_A": wins, "estaciones_con_signo": n, "p_signos_bilateral": p,
                     "ic_bloques_bajo_0": hi < 0, "ic_cluster_bajo_0": chi < 0, "ic_jackknife_bajo_0": jhi < 0})
        for i, s in enumerate(lc.STATIONS):
            per_st.append({"comparacion": name, "A": a, "B": b, "station_code": s, "n": int((st == i).sum()),
                           "rmse_A": rmse(pa[st == i] - ref[st == i]), "rmse_B": rmse(pb[st == i] - ref[st == i]),
                           "delta_rmse": deltas[s], "jackknife_delta_sin_estacion": th[i]})
    return pd.DataFrame(rows), pd.DataFrame(per_st)


# ===================================================================================== series diarias y semanales
@lru_cache(maxsize=1)
def daily_2020_2025():
    """Series del 05.1 (03.2 + 03.3) mas Ridge-S0 (03.2), HGB-S0 2017-2019 (E3) y la PM con viento corregido (E4.7)."""
    d, src = SEM.daily_2020_2025()
    extra = pred032_f1()[["fold", "station_code", "date", RIDGE]]
    e3, _ = e3_predictions()
    pmv = e4_7_predictions()[["fold", "station_code", "date", PM_VIENTO]]
    d = d[d.scheme == "F1_loso"]
    for x in (extra, e3, pmv):
        d = d.merge(x, on=["fold", "station_code", "date"], how="left", validate="one_to_one")
    assert len(d) == 19251 and d[[RIDGE, S0_2017, PM_VIENTO]].notna().all().all()
    return d, src + [RIDGE, S0_2017, PM_VIENTO]


@lru_cache(maxsize=1)
def daily_2026():
    d, src = SEM.daily_2026()
    d = d[d.scheme == "F1_loso"]
    _, e3 = e3_predictions()
    d = d.merge(e3, on=["fold", "station_code", "date"], how="left", validate="one_to_one")
    assert len(d) == 2664 and d[S0_2017].notna().all()
    d = d.rename(columns=MAP_2026)
    src = [MAP_2026.get(c, c) for c in src] + [S0_2017]
    return d, src


def weekly(label):
    d, src = daily_2020_2025() if label == "2020-2025" else daily_2026()
    return SEM.aggregate(d, src, "semana"), src


def weekly_mae_ci(s, label, pairs):
    """Bootstrap pareado del 05.1 (semanal_mae.boot_pairs) para otros pares: bloques estacion-anio en 2020-2025 y
    estacion-mes en 2026, 2.000 replicas, semilla 20261126. Devuelve MAE y RMSE de la suma."""
    names = {}
    comp = []
    for i, (a, b) in enumerate(pairs):
        names[f"a{i}"], names[f"b{i}"] = a, b
        comp.append((f"a{i}", f"b{i}"))
    with patched(SMAE, PAIRS={label: names}, COMPARE=comp):
        return pd.DataFrame(SMAE.boot_pairs(s.assign(scheme="F1_loso"), label, "semana"))


def week_month(periodo):
    """Mes de una semana lunes-domingo: el de su jueves (dia central; regla ISO)."""
    return (pd.to_datetime(periodo) + pd.Timedelta(days=3)).dt.month


def mae_rel(s, src):
    pm = s["pm"].mean()
    return {c: {"mae_mm": float((s[c] - s["pm"]).abs().mean()),
                "mae_rel_pct": 100 * float((s[c] - s["pm"]).abs().mean()) / pm} for c in src}, float(pm)


# ===================================================================================== E3: informe
def e3_report():
    rows, comps = [], []
    # diario 2020-2025, bloques estacion-anio (54)
    d, _ = daily_2020_2025()
    ref = d.pm.to_numpy()
    yb, yu = lc.block_index(d.station_code, d.date)
    # diario 2026, bloques estacion-mes (90), como el 03.5
    d6, _ = daily_2026()
    ref6 = d6.pm.to_numpy()
    rep35 = _load("estudio03_5_report", S035 / "report.py")
    mb, mu = rep35.block_index_month(d6.station_code, d6.date)
    for lab, dd, rr, bl, nb in (("2020-2025", d, ref, yb, len(yu)), ("2026", d6, ref6, mb, len(mu))):
        draws = lc.boot_draws(nb)
        d0, lo, hi, lo9, hi9 = rep33.paired_delta_ci2(dd[S0_2017].to_numpy(), dd[HGB].to_numpy(), rr, bl, draws)
        comps.append({"periodo": lab, "metrica": "RMSE diario (mm/dia)", "A": S0_2017, "B": HGB, "n": len(dd),
                      "n_bloques": nb, "bloques": "estacion-anio" if lab == "2020-2025" else "estacion-mes",
                      "valor_A": rmse(dd[S0_2017] - rr), "valor_B": rmse(dd[HGB] - rr), "delta": d0,
                      "ic95_lo": lo, "ic95_hi": hi, "ic90_lo": lo9, "ic90_hi": hi9,
                      "tost_equivalente_005": bool(lo9 > -PRACT and hi9 < PRACT)})
        for c in (S0_2017, HGB):
            rows.append({"periodo": lab, "metodo": c, "escala": "diaria", **lc.metrics(dd[c], rr)})
        for s, g in dd.groupby("station_code"):
            for c in (S0_2017, HGB):
                rows.append({"periodo": lab, "metodo": c, "escala": "diaria", "station_code": s,
                             **lc.metrics(g[c], g.pm)})
        # semanal
        sw, _ = weekly(lab)
        ci = weekly_mae_ci(sw, lab, [(S0_2017, HGB)])
        m, pm = mae_rel(sw, [S0_2017, HGB])
        for r in ci[ci.metrica == "MAE"].itertuples():
            comps.append({"periodo": lab, "metrica": "MAE semanal (puntos de %)", "A": S0_2017, "B": HGB,
                          "n": int(r.n), "n_bloques": int(r.n_bloques),
                          "bloques": "estacion-anio" if lab == "2020-2025" else "estacion-mes",
                          "valor_A": m[S0_2017]["mae_rel_pct"], "valor_B": m[HGB]["mae_rel_pct"],
                          "delta": r.dif_pts, "ic95_lo": r.ic_lo_pts, "ic95_hi": r.ic_hi_pts,
                          "ic90_lo": np.nan, "ic90_hi": np.nan, "tost_equivalente_005": None})
        for c in (S0_2017, HGB):
            rows.append({"periodo": lab, "metodo": c, "escala": "semanal", "n": len(sw), "suma_media_pm_mm": pm,
                         **m[c]})
    return pd.DataFrame(rows), pd.DataFrame(comps)


def e3_interpretation(comps):
    r = comps[(comps.periodo == "2020-2025") & (comps.metrica.str.startswith("RMSE"))].iloc[0]
    if r.ic95_lo > 0 and r.delta > PRACT:
        lectura = "empeora mas de 0,05 (IC95 > 0): limitacion"
    elif r.ic95_lo > 0:
        lectura = "empeora (IC95 > 0) pero menos de 0,05: limitacion pequena"
    elif r.ic95_hi < 0:
        lectura = "mejora (IC95 < 0): hallazgo"
    else:
        lectura = "sin diferencia significativa (IC95 incluye 0)"
    return lectura + ("; equivalente con TOST +-0,05" if r.tost_equivalente_005 else "; TOST +-0,05 no concluye")


# ===================================================================================== E4.1 Ridge semanal
def e4_1():
    sw, src = weekly("2020-2025")
    show = [RIDGE, HGB, IDW, NEAR, AHC, OM]
    m, pm = mae_rel(sw, show)
    tab = pd.DataFrame([{"periodo": "2020-2025", "fuente": c, "n_semanas": len(sw), "suma_media_pm_mm": pm,
                         **m[c]} for c in show])
    ci = weekly_mae_ci(sw, "2020-2025", [(HGB, RIDGE)])
    return tab, ci


# ===================================================================================== E4.2 temporada
def e4_2():
    rows = []
    sub = {}
    for lab in ("2020-2025", "2026"):
        sw, _ = weekly(lab)
        mon = week_month(sw.periodo)
        sub[lab] = (sw, mon)
        groups = [("todo", np.ones(len(sw), bool)), ("abr-sep", mon.between(4, 9).to_numpy())]
        groups += [(q, mon.map(SEASONS).eq(q).to_numpy()) for q in ("DEF", "MAM", "JJA", "SON")]
        groups += [("ene-oct", mon.between(1, 10).to_numpy())]
        for name, msk in groups:
            g = sw[msk]
            if not len(g):
                continue
            m, pm = mae_rel(g, TABLE1)
            for c in TABLE1:
                rows.append({"periodo": lab, "subconjunto": name, "fuente": c, "n_semanas": len(g),
                             "suma_media_pm_mm": pm, "ponderacion": "ninguna", **m[c]})
    # 2026 reponderado con la mezcla de meses (por semanas) de 2020-2025, solo enero-octubre (2026 acaba en octubre)
    s20, m20 = sub["2020-2025"]
    s26, m26 = sub["2026"]
    w = m20[m20.between(1, 10)].value_counts(normalize=True).sort_index()
    for c in TABLE1:
        num = den = 0.0
        for mo, wt in w.items():
            g = s26[(m26 == mo).to_numpy()]
            num += wt * float((g[c] - g["pm"]).abs().mean())
            den += wt * float(g["pm"].mean())
        rows.append({"periodo": "2026", "subconjunto": "ene-oct", "fuente": c, "n_semanas": len(s26),
                     "suma_media_pm_mm": den, "ponderacion": "meses de 2020-2025 (ene-oct)", "mae_mm": num,
                     "mae_rel_pct": 100 * num / den})
    weights = pd.DataFrame({"mes": w.index, "peso_2020_2025": w.values,
                            "peso_2026": m26.value_counts(normalize=True).reindex(w.index).values})
    return pd.DataFrame(rows), weights


# ===================================================================================== E4.3 sin altitud por estacion
def e4_3():
    d3 = pd.read_csv(PRED_033, usecols=["scheme", "fold", "station_code", "date", "en_cohorte", SIN_ALT])
    d3 = d3[(d3.scheme == "F1_loso") & d3.en_cohorte]
    d = pred032_f1().merge(d3[["fold", "station_code", "date", SIN_ALT]], on=["fold", "station_code", "date"],
                           how="left", validate="one_to_one")
    assert d[SIN_ALT].notna().all()
    rows = []
    for s, g in d.groupby("station_code"):
        r = {"station_code": s, "n": len(g)}
        for c in (SIN_ALT, HGB, IDW, NEAR):
            r["rmse|" + c] = rmse(g[c] - g.pm)
        rows.append(r)
    t = pd.DataFrame(rows)
    tot = {"station_code": "global", "n": len(d), **{"rmse|" + c: rmse(d[c] - d.pm) for c in (SIN_ALT, HGB, IDW, NEAR)}}
    wins = []
    for c in (HGB, IDW, NEAR):
        delta = t["rmse|" + SIN_ALT] - t["rmse|" + c]
        t["delta_sin_alt_menos|" + c] = delta
        w, n, p = sign_test(delta)
        wins.append({"A": SIN_ALT, "B": c, "estaciones_gana_A": w, "estaciones": n, "p_signos_bilateral": p})
    # misma comparacion con altitud (HGB-S0) para leer las dos juntas
    for c in (IDW, NEAR):
        delta = t["rmse|" + HGB] - t["rmse|" + c]
        w, n, p = sign_test(delta)
        wins.append({"A": HGB, "B": c, "estaciones_gana_A": w, "estaciones": n, "p_signos_bilateral": p})
    return pd.concat([t, pd.DataFrame([tot])], ignore_index=True), pd.DataFrame(wins)


# ===================================================================================== E4.4 y E4.6 riego (05)
@lru_cache(maxsize=1)
def riego_w():
    units = pd.read_csv(UNITS_05)
    return rep05.error_table(units), units


def e4_4():
    w, _ = riego_w()
    d = w[(w.scheme == "F1_loso") & (w.rain == "siar") & w.valida]
    rows = []
    for (crop, soil), g in d.groupby(["crop", "soil"]):
        for s in rep05.EVAL:
            a = 100 * g["e|" + s].abs()
            i = a.idxmax()
            rows.append({"crop": crop, "soil": soil, "source": s, "n_estacion_anio": len(g),
                         "mediana_abs_pct": float(a.median()), "p90_abs_pct": float(np.percentile(a, 90)),
                         "max_abs_pct": float(a.max()), "max_estacion": g.loc[i, "station_code"],
                         "max_anio": int(g.loc[i, "year"]), "max_e_pct": float(100 * g.loc[i, "e|" + s])})
    return pd.DataFrame(rows)


E4_6_PAIRS = [(HGB, OM), (HGB, NEAR), (HGB, AHC), (HGB, IDW), (MEDIA, HGB)]


def e4_6():
    """IC95 de las diferencias de error absoluto medio del riego de la tabla 3 con el bootstrap del 05 (unidades
    estacion-anio validas, 2.000 replicas, semilla 20261126, mismos remuestreos), F1, lluvia SIAR, los dos suelos."""
    w, units = riego_w()
    with patched(rep05, PAIRS=E4_6_PAIRS):
        summ, prs = rep05.summarize(w, units)
    keep = prs.apply(lambda r: (r.a, r.b) in E4_6_PAIRS, axis=1)
    prs = prs[keep].drop(columns=["b_es_mejor_corregida"])
    prs["n_unidades"] = int(summ.n_unidades.iloc[0])
    return prs.reset_index(drop=True)


# ===================================================================================== E4.5 descomposicion
def decompose(s, col):
    """SS del error semanal = SS(sesgo por estacion) + SS(estacion x temporada) + SS(residuo), exacta."""
    e = (s[col] - s["pm"]).to_numpy()
    st = s["station_code"].to_numpy()
    q = week_month(s.periodo).map(SEASONS).to_numpy()
    df = pd.DataFrame({"e": e, "st": st, "q": q})
    m_st = df.groupby("st")["e"].transform("mean").to_numpy()
    m_sq = df.groupby(["st", "q"])["e"].transform("mean").to_numpy()
    ss = {"total": float(np.sum(e ** 2)), "sesgo_estacion": float(np.sum(m_st ** 2)),
          "estacion_x_temporada": float(np.sum((m_sq - m_st) ** 2)), "residuo": float(np.sum((e - m_sq) ** 2))}
    assert abs(ss["sesgo_estacion"] + ss["estacion_x_temporada"] + ss["residuo"] - ss["total"]) < 1e-6 * ss["total"]
    return ss


def e4_5():
    sw, _ = weekly("2020-2025")
    rows = []
    for c in (HGB, IDW):
        ss = decompose(sw, c)
        for k in ("sesgo_estacion", "estacion_x_temporada", "residuo", "total"):
            rows.append({"periodo": "2020-2025", "fuente": c, "componente": k, "n_semanas": len(sw),
                         "suma_cuadrados_mm2": ss[k], "pct_del_total": 100 * ss[k] / ss["total"],
                         "rms_equivalente_mm": math.sqrt(ss[k] / len(sw))})
    return pd.DataFrame(rows)


# ===================================================================================== E4.7 PM con viento corregido
@lru_cache(maxsize=1)
def wind_ratios():
    """Cociente mensual por estacion SIAR/Open-Meteo en 2004-2019: sum(VelViento) / sum(wind10_mean_ms) con los dias
    en que los dos son finitos y positivos (cociente de medias, mas estable que la media de cocientes diarios)."""
    df = r35.panel()
    d = df[(df.period == "DEV")].copy()
    ok = np.isfinite(d.VelViento) & np.isfinite(d.wind10_mean_ms) & (d.wind10_mean_ms > 0) & (d.VelViento >= 0)
    d = d[ok]
    g = d.groupby(["station_code", "month"])
    k = (g.VelViento.sum() / g.wind10_mean_ms.sum()).rename("k").reset_index()
    k["n_dias"] = g.size().to_numpy()
    return k


def pm_viento(rows, kmonth):
    u2 = rows.wind10_mean_ms.to_numpy() * rows.month.map(kmonth).to_numpy()
    out = np.array([et0_pm(a, b, c, e, u, f, la, al, dt) for a, b, c, e, u, f, la, al, dt in zip(
        rows.tmax_c, rows.tmin_c, rows.rh_max_pct, rows.rh_min_pct, u2, rows.shortwave_sum_mj_m2, rows.lat,
        rows.altitude_m, rows.date)])
    return out, u2


@lru_cache(maxsize=1)
def e4_7_predictions():
    k = wind_ratios()
    test = lc.test_cohort(r35.panel())
    out = []
    for f in f1_folds():
        kk = k[k.station_code.isin(f["train"])].groupby("month").k.mean()      # media de las otras 8 (LOSO)
        assert not set(f["test"]) & set(k[k.station_code.isin(f["train"])].station_code)
        t = test[test.station_code.isin(f["test"])]
        pred, u2 = pm_viento(t, kk)
        out.append(pd.DataFrame({"fold": f["id"], "station_code": t.station_code.to_numpy(),
                                 "date": t.date.to_numpy(), PM_VIENTO: pred, "u2_corregido": u2}))
    return pd.concat(out, ignore_index=True)


def e4_7():
    d, _ = daily_2020_2025()
    ref = d.pm.to_numpy()
    yb, yu = lc.block_index(d.station_code, d.date)
    draws = lc.boot_draws(len(yu))
    sw, _ = weekly("2020-2025")
    m, pm = mae_rel(sw, [PM_VIENTO, OM, AHC, HGB])
    tab = [{"fuente": c, **lc.metrics(d[c], ref), "mae_semanal_mm": m[c]["mae_mm"],
            "mae_semanal_pct": m[c]["mae_rel_pct"]} for c in (PM_VIENTO, OM, AHC, HGB)]
    comps = []
    for b in (OM, AHC, HGB):
        d0, lo, hi = lc.paired_delta_ci(d[PM_VIENTO].to_numpy(), d[b].to_numpy(), ref, yb, draws)
        comps.append({"metrica": "RMSE diario (mm/dia)", "A": PM_VIENTO, "B": b, "delta": d0, "ic95_lo": lo,
                      "ic95_hi": hi})
    ci = weekly_mae_ci(sw, "2020-2025", [(PM_VIENTO, b) for b in (OM, AHC, HGB)])
    for r in ci[ci.metrica == "MAE"].itertuples():
        comps.append({"metrica": "MAE semanal (puntos de %)", "A": r.a, "B": r.b, "delta": r.dif_pts,
                      "ic95_lo": r.ic_lo_pts, "ic95_hi": r.ic_hi_pts})
    k = wind_ratios()
    return pd.DataFrame(tab), pd.DataFrame(comps), k


# ===================================================================================== controles
def controls():
    """Reproduce cifras publicadas con el codigo importado (si no, el informe se para)."""
    out = {}
    e2t, _ = e2()
    pc = pd.read_csv(S032 / "results/paired_ci.csv")
    for hyp, name in (("H1", "H1"), ("H2", "H2")):
        a = pc[(pc.scope == "F1") & (pc.hypothesis == hyp)].iloc[0]
        b = e2t[e2t.comparacion == name].iloc[0]
        out[f"E2_{hyp}_bloques_reproduce_03_2"] = bool(abs(a.ci95_lo - b.ic95_bloques_lo) < 1e-6
                                                      and abs(a.ci95_hi - b.ic95_bloques_hi) < 1e-6)
    # MAE semanal de HGB-S0 y de las fuentes de la tabla 1 en 2020-2025 y 2026 (05.1, error_semanal_mae.csv)
    pub = pd.read_csv(S051 / "results/error_semanal_mae.csv")
    pub = pub[(pub.scheme == "F1_loso") & (pub.periodo == "semana")]
    ok = True
    for lab in ("2020-2025", "2026"):
        sw, _ = weekly(lab)
        m, _ = mae_rel(sw, TABLE1)
        for c in TABLE1:
            src = {v: k for k, v in MAP_2026.items()}.get(c, c) if lab == "2026" else c
            ref = pub[(pub.datos == lab) & (pub.fuente == src)].mae_rel_pct.iloc[0]
            ok &= abs(m[c]["mae_rel_pct"] - ref) < 1e-3
            if lab == "2020-2025":
                ok &= len(sw) == 2719
            else:
                ok &= len(sw) == 353
    out["E4_semanal_reproduce_05_1"] = bool(ok)
    # IC del 05 (HGB-S0 - IDW, cesped, franco-arenoso)
    p05 = pd.read_csv(S05 / "results/paired_ci.csv")
    a = p05[(p05.scheme == "F1_loso") & (p05.rain == "siar") & (p05.subset == "validas") & (p05.crop == "cesped")
            & (p05.soil == "franco_arenoso") & (p05.a == HGB) & (p05.b == IDW)]
    b = e4_6()
    b = b[(b.crop == "cesped") & (b.soil == "franco_arenoso") & (b.a == HGB) & (b.b == IDW)]
    if "metric" in a.columns:
        a = a[a.metric == "R"]
    # el 05 publica 3 decimales: tolerancia de media milesima de punto
    out["E4_6_reproduce_05"] = bool(len(a) == 1 and abs(a.ic_lo.iloc[0] - b.ic_lo.iloc[0]) < 6e-4
                                    and abs(a.ic_hi.iloc[0] - b.ic_hi.iloc[0]) < 6e-4
                                    and abs(a.dif_error_abs_pts.iloc[0] - b.dif_error_abs_pts.iloc[0]) < 6e-4)
    # E4.3: RMSE global sin altitud del 03.3 (0,458573)
    t, _ = e4_3()
    out["E4_3_reproduce_03_3"] = bool(abs(t[t.station_code == "global"]["rmse|" + SIN_ALT].iloc[0] - 0.458573) < 1e-5)
    return out


# ===================================================================================== main
def main():
    RES.mkdir(parents=True, exist_ok=True)
    ctrl = controls()
    if not all(ctrl.values()):
        raise SystemExit(f"algun control no reproduce las cifras publicadas: {ctrl}")
    f = "%.6f"
    e2t, e2s = e2()
    e2t.to_csv(RES / "e2_ic_por_estacion.csv", index=False, float_format=f)
    e2s.to_csv(RES / "e2_deltas_por_estacion.csv", index=False, float_format=f)
    e3m, e3c = e3_report()
    e3m.to_csv(RES / "e3_metricas.csv", index=False, float_format=f)
    e3c.to_csv(RES / "e3_comparaciones.csv", index=False, float_format=f)
    t41, c41 = e4_1()
    t41.to_csv(RES / "e4_1_ridge_semanal.csv", index=False, float_format=f)
    c41.to_csv(RES / "e4_1_ridge_semanal_ic.csv", index=False, float_format=f)
    t42, w42 = e4_2()
    t42.to_csv(RES / "e4_2_temporada.csv", index=False, float_format=f)
    w42.to_csv(RES / "e4_2_pesos_meses.csv", index=False, float_format=f)
    t43, w43 = e4_3()
    t43.to_csv(RES / "e4_3_sin_altitud_por_estacion.csv", index=False, float_format=f)
    w43.to_csv(RES / "e4_3_signos.csv", index=False, float_format=f)
    e4_4().to_csv(RES / "e4_4_peor_finca.csv", index=False, float_format=f)
    e4_5().to_csv(RES / "e4_5_descomposicion.csv", index=False, float_format=f)
    e4_6().to_csv(RES / "e4_6_ic_tabla3.csv", index=False, float_format=f)
    t47, c47, k47 = e4_7()
    t47.to_csv(RES / "e4_7_pm_viento.csv", index=False, float_format=f)
    c47.to_csv(RES / "e4_7_pm_viento_ic.csv", index=False, float_format=f)
    k47.to_csv(RES / "e4_7_coeficientes_viento.csv", index=False, float_format=f)
    interp = {"post_hoc": True, "criterios": "config/thresholds_v8.json",
              "E2": {r.comparacion: {"ic_bloques_bajo_0": bool(r.ic_bloques_bajo_0),
                                     "ic_cluster_bajo_0": bool(r.ic_cluster_bajo_0),
                                     "ic_jackknife_bajo_0": bool(r.ic_jackknife_bajo_0),
                                     "estaciones_gana_HGB": int(r.estaciones_gana_A),
                                     "p_signos": float(r.p_signos_bilateral)} for r in e2t.itertuples()},
              "E3": e3_interpretation(e3c),
              "regla": THR["interpretation_rule"]}
    (RES / "interpretation.json").write_text(json.dumps(interp, indent=2, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
    inputs = [ROOT / "config/thresholds_v8.json", PRED_032, PRED_033, PRED_035, UNITS_05,
              S051 / "results/error_semanal_mae.csv", ROOT / "data/processed/openmeteo_archive.csv",
              ROOT / "data/reference/siar_inputs_2004_2019.csv", ROOT / "data/reference/reference_2026.csv",
              ROOT / "data/reference/siar_inputs_2026.csv"]
    code = [HERE / "run.py", S032 / "loso_common.py", S032 / "loso_models.py", S032 / "run.py",
            S033 / "report.py", S035 / "run.py", S035 / "report.py", S05 / "report.py", S05 / "balance.py",
            S051 / "semanal.py", S051 / "semanal_mae.py", ROOT / "src/openmeteo_et0/pm.py"]
    import sklearn
    man = {"study": "08", "post_hoc": True, "controles": ctrl,
           "entradas_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in inputs},
           "codigo_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in code},
           "celdas_E3": {p.name: sha256(p) for p in sorted(CELLS.glob("*.json.gz"))},
           "salidas_sha256": {p.name: sha256(p) for p in sorted(RES.glob("*.csv"))},
           "bootstrap": {"replicas": REPS, "semilla": SEED},
           "env": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                   "scikit-learn": sklearn.__version__}}
    (RES / "run_manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("controles:", ctrl)
    print(e2t[["comparacion", "delta_rmse", "ic95_bloques_lo", "ic95_bloques_hi", "ic95_cluster_estacion_lo",
               "ic95_cluster_estacion_hi", "ic95_jackknife_lo", "ic95_jackknife_hi", "estaciones_gana_A",
               "p_signos_bilateral"]].to_string(index=False))
    print(e3c.to_string(index=False))
    print("E3:", interp["E3"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["fit", "report"])
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    if a.stage == "fit":
        cmd_fit(a.workers)
    else:
        main()
