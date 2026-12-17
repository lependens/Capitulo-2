"""Estudio 07.1 (post hoc, 2026-12-17): M* transferido frente a M* entrenado en la region.
Reglas en config/thresholds_estudio_07_1.json (congeladas). Sin ANN.

    python studies/07_1_local_sin_altitud/run.py conteos --work W   # antes de ajustar: estaciones que entrenan
    python studies/07_1_local_sin_altitud/run.py fit --work W [--workers N]
    python studies/07_1_local_sin_altitud/run.py report --work W

W es el directorio de trabajo del 07 (FUERA del repo), creado con
`studies/07_validacion_externa/referencia.py calcular` y `studies/07_validacion_externa/run.py preparar`.
Todo lo demas se importa del run.py del 07 (cohorte, semanas, weekly_ci, sens, resumen) y, a traves de el, del 06.

Decisiones de implementacion (fijadas antes de ver ningun resultado del 07.1):
  F1 cohorte: la E1 del 07 sin cambios. Necesita las predicciones HGB_S0_T y HGB_S0_L, que el 07 no publico
     (solo publico metricas): se repiten esos ajustes (1 + 73) con el codigo del 07 y se comprueba que
     reproducen results/metrics.csv del 07.
  F2 MSTAR_L: filas de DESARROLLO >= 2017-01-01 de las otras estaciones incluidas de la misma region; MSTAR_L_2004:
     todo DESARROLLO (2004-2019). Columnas HGB_S0_SIN_ALT del 06 (= entradas de la ficha de M*, se comprueba).
     No se limpia la referencia: la limpieza del 06.1 (fuera J01) era de Andalucia y Extremadura.
  F3 signos: todas las diferencias son a - b como en el JSON. En Q1 = MSTAR_T - MSTAR_L, «gana MSTAR_L» es
     delta > 0 (IC95 > 0) y «gana MSTAR_T» es delta < 0 (IC95 < 0). El «IC95 < 0» que el JSON escribe en los dos
     casos se lee como «el IC95 de la diferencia queda del lado del que gana».
  F4 orden de lectura de Q1: el del JSON (primero equivalencia con el IC90 de bloques). Solido = IC95 de bloques y
     jerarquico del mismo lado de 0. Si sale «equivalentes» se dice ademas si el IC90 jerarquico tambien cabe en el
     margen (en el 07, H7.1 de CLM pasaba con bloques y no con la estacion como unidad).
  F5 Q2b, ANADIDA y declarada antes de calcular (informativa, no esta en el JSON): MSTAR_L_2004 - HGB_S0_L. Q2
     cambia dos cosas a la vez (altitud y periodo: HGB_S0_L entreno con 2004-2019); Q2b solo quita la altitud.
     La regla de Q2 se aplica a Q2, literal.
  F6 Galicia: solo descriptiva, sin veredicto.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent
RES = HERE / "results"
THR = json.loads((ROOT / "config/thresholds_estudio_07_1.json").read_text(encoding="utf-8"))


def _load07():
    if "e071_r07" in sys.modules:
        return sys.modules["e071_r07"]
    spec = importlib.util.spec_from_file_location("e071_r07", STUDIES / "07_validacion_externa/run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["e071_r07"] = mod
    spec.loader.exec_module(mod)
    return mod


R7 = _load07()
MODEL = "HGB_S0_SIN_ALT"
ARMS = {"MSTAR_L": "2017-01-01", "MSTAR_L_2004": "2004-01-01"}
REGIONS = R7.REGIONS
CONFIRM = R7.CONFIRM
TABLE = ["MSTAR_T", "MSTAR_L", "MSTAR_L_2004", "HGB_S0_L", "HGB_S0_T", "IDW", "OM_AHC_T", "PM_VIENTO_T",
         "media_MSTAR_L", "media_MSTAR_T", "OM_crudo"]
PAIRS = {"Q1": ("MSTAR_T", "MSTAR_L"), "Q2": ("MSTAR_L", "HGB_S0_L"), "Q3": ("MSTAR_L", "MSTAR_L_2004"),
         "Q2b_anadida": ("MSTAR_L_2004", "HGB_S0_L"),
         "info_MSTAR_L_vs_IDW": ("MSTAR_L", "IDW"), "info_MSTAR_L_vs_OM_AHC_T": ("MSTAR_L", "OM_AHC_T"),
         "info_media_MSTAR_L_vs_IDW": ("media_MSTAR_L", "IDW"),
         "info_media_MSTAR_L_vs_media_MSTAR_T": ("media_MSTAR_L", "media_MSTAR_T")}


# ------------------------------------------------------------------------------------------------ ajuste
def train_local(r, reg_stations, s, start):
    """Filas de las otras estaciones de la region, DESARROLLO desde `start`, con la PM valida y entradas finitas."""
    tr, X = r.train_rows(MODEL, [x for x in reg_stations if x != s])
    keep = (tr.date >= start).to_numpy()
    tr, X = tr[keep], X[keep]
    assert s not in set(tr.station_code), "estacion evaluada en el entrenamiento"
    assert tr.date.max() <= "2019-12-31", "filas de TEST en el entrenamiento"
    return tr, X


def cell(work, arm, reg, s):
    return Path(work) / "cells071" / f"{arm}__{reg}__{s}.csv.gz"


def fit_local(work, arm, reg, s):
    r = R7.r06(work)
    p = cell(work, arm, reg, s)
    if p.exists():
        return p.name
    _, inc07 = R7.lists(work)
    tr, X = train_local(r, inc07[reg], s, ARMS[arm])
    ev = R7.eval_frame(r, [s])
    Xe = r.features(MODEL, ev)
    ok = np.isfinite(Xe).all(1)
    pred = np.full(len(ev), np.nan)
    pred[ok], _ = r.lm.clip_negative(
        r.fit_predict(r.selection()["hgb_params"], X, tr["ET0_PM_FAO56_V1"].to_numpy(), Xe[ok]))
    p.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"station_code": ev.station_code.to_numpy(), "date": ev.date.to_numpy(), "pred": pred}) \
        .to_csv(p, index=False, float_format="%.6f")
    return p.name


def _job(a):
    work, kind, x, reg, s = a
    if kind == "07":                       # F1: los ajustes del 07 que hacen falta, con su propio codigo
        return R7.fit_job(work, x, reg, s)
    return fit_local(work, x, reg, s)


def jobs(work):
    _, inc07 = R7.lists(work)
    out = [(work, "07", "T", "HGB_S0_T", None)]
    for reg, sts in inc07.items():
        for s in sts:
            out += [(work, "07", "L", reg, s)] + [(work, "071", a, reg, s) for a in ARMS]
    return out


def done(j):
    work, kind, x, reg, s = j
    return (R7.job_path(work, x, reg, s) if kind == "07" else cell(work, x, reg, s)).exists()


def check_recipe(r):
    ficha = json.loads((R7.S061 / "modelo/ficha.json").read_text(encoding="utf-8"))
    assert r.feature_names(MODEL) == ficha["entradas"], "las entradas no son las de M*"
    hp = {k: ficha["hiperparametros"][k] for k in ("learning_rate", "max_leaf_nodes")}
    assert r.selection()["hgb_params"] == hp, "los hiperparametros no son los de M*"


def cmd_fit(work, workers):
    r = R7.r06(work)
    check_recipe(r)
    todo = [j for j in jobs(work) if not done(j)]
    print(f"trabajos: {len(jobs(work))}, pendientes: {len(todo)}", flush=True)
    r.panel()
    with ProcessPoolExecutor(workers) as ex:
        for i, name in enumerate(ex.map(_job, todo), 1):
            print(i, name, flush=True)


# ------------------------------------------------------------------------------------------------ conteos
def cmd_conteos(work):
    r = R7.r06(work)
    check_recipe(r)
    _, inc07 = R7.lists(work)
    rows = []
    for reg, sts in inc07.items():
        tr, _ = r.train_rows(MODEL, sts)
        for arm, start in ARMS.items():
            t = tr[tr.date >= start]
            n = t.groupby("station_code").size()
            rows.append({"region": reg, "brazo": arm, "desde": start, "hasta": "2019-12-31",
                         "estaciones_incluidas": len(sts), "estaciones_con_filas": int(len(n)),
                         "entrenan_por_ajuste_min": min(int(len(n)) - (s in n.index) for s in sts),
                         "entrenan_por_ajuste_max": max(int(len(n)) - (s in n.index) for s in sts),
                         "filas": int(len(t)), "dias_por_estacion_min": int(n.min()),
                         "dias_por_estacion_mediana": float(n.median()),
                         "sin_filas": " ".join(sorted(set(sts) - set(n.index)))})
    RES.mkdir(exist_ok=True)
    out = pd.DataFrame(rows)
    out.to_csv(RES / "conteos_entrenamiento.csv", index=False)
    print(out.to_string())


# ------------------------------------------------------------------------------------------------ predicciones
def predictions(work):
    r = R7.r06(work)
    inc06, inc07 = R7.lists(work)
    allinc = inc06 + sum(inc07.values(), [])
    df = r.panel()
    ev = R7.eval_frame(r, sum(inc07.values(), [])).reset_index(drop=True)
    nt = r.net(ev, allinc)
    p = pd.DataFrame({"station_code": ev.station_code, "date": ev.date, "period": ev.period, "region": ev.region,
                      "pm": ev.ET0_PM_FAO56_V1, "target_ok": ev.target_ok, "altitude_m": ev.altitude_m,
                      "n_pool": nt.n_pool.to_numpy(), "IDW": nt.IDW_PM.to_numpy(), "OM_crudo": ev.et0_om_mm})
    p["s0_ok"] = np.isfinite(r.features("HGB_S0", ev)).all(1)
    key = p.station_code + "|" + p.date

    def put(col, paths):
        c = pd.concat([pd.read_csv(x) for x in paths], ignore_index=True)
        p[col] = key.map(pd.Series(c.pred.to_numpy(), index=c.station_code + "|" + c.date))
    put("HGB_S0_T", [R7.job_path(work, "T", "HGB_S0_T", None)])
    put("HGB_S0_L", [R7.job_path(work, "L", reg, s) for reg, sts in inc07.items() for s in sts])
    for a in ARMS:
        put(a, [cell(work, a, reg, s) for reg, sts in inc07.items() for s in sts])
    p["MSTAR_T"] = R7.m_star(r, ev)
    dev = df[(df.period == "DEV") & df.target_ok & np.isfinite(df.et0_om_mm) & df.station_code.isin(allinc)]
    cbs = r.lc.ahc_by_station(dev, "et0_om_mm", "monthly")
    p["OM_AHC_T"] = r.lc.apply_ahc(ev, "et0_om_mm", r.lc.mean_coefs(cbs, inc06), "monthly")
    k = R7.pm_viento(r, ev, None)
    kT = k[k.station_code.isin(inc06)].groupby("month").k.mean()
    p["PM_VIENTO_T"] = np.nan
    for _, g in ev.groupby("station_code"):
        p.loc[g.index, "PM_VIENTO_T"] = np.clip(r.m08.pm_viento(g, kT)[0], 0, None)
    p["media_T"] = 0.5 * p.HGB_S0_T + 0.5 * p.IDW
    p["media_MSTAR_L"] = 0.5 * p.MSTAR_L + 0.5 * p.IDW
    p["media_MSTAR_T"] = 0.5 * p.MSTAR_T + 0.5 * p.IDW
    return p


# ------------------------------------------------------------------------------------------------ lectura
def side(ic):
    return -1 if ic[1] < 0 else 1 if ic[0] > 0 else 0


def solid(c):
    """Lado (-1, 0, +1) en que coinciden el IC95 de bloques y el jerarquico."""
    a, b = side(c["ic95"]), side(c["jerarquico"]["ic95"])
    return a if a == b else 0


def read_q1(c):
    """Regla literal del JSON (F3, F4)."""
    if c["tost_equivalente"]:
        return "equivalentes"
    s = solid(c)
    return "gana el local" if s > 0 else "gana el transferido" if s < 0 else "sin diferencia concluyente"


def read_q2(c):
    return "quitar la altitud tambien mejora entrenando en la propia region" if solid(c) < 0 else "no se cumple"


def compare(r, d, w, a, b, mg):
    c = R7.weekly_ci(r, w, a, b, mg)
    h = R7.sens(r, d, w, a, b)["jerarquico_rmse_semanal"]
    c["jerarquico"] = h
    c["solido"] = bool(solid(c) != 0)
    c["jerarquico_ic90_dentro_del_margen"] = bool(h["ic90"][0] > -mg and h["ic90"][1] < mg)
    c["mae_semanal_pts"] = r.weekly_mae_delta_ci(d, a, b)
    return c


def check_07(metrics):
    """F1: los metodos compartidos deben reproducir las metricas publicadas del 07."""
    pub = pd.read_csv(STUDIES / "07_validacion_externa/results/metrics.csv")
    ren = {"MSTAR_T": "M_estrella", "media_MSTAR_T": "media_M_estrella"}
    rows = []
    for _, x in metrics[metrics.periodo == "TEST"].iterrows():
        q = pub[(pub.region == x.region) & (pub.periodo == "TEST") & (pub.method == ren.get(x.method, x.method))]
        if len(q):
            q = q.iloc[0]
            rows.append({"region": x.region, "method": x.method, "n_iguales": bool(q.n_dias == x.n_dias),
                         "dif_rmse_sem_pct": float(x.rmse_sem_pct - q.rmse_sem_pct),
                         "dif_rmse_dia": float(x.rmse_dia - q.rmse_dia)})
    return pd.DataFrame(rows)


def cmd_report(work):
    r = R7.r06(work)
    RES.mkdir(exist_ok=True)
    p = predictions(work)
    out = {"estudio": "07.1", "tipo": THR["tipo"], "regiones": {}}
    metrics, st, alt = [], [], []
    for per, lab in (("TEST", "TEST"), ("C26", "2026")):
        t = R7.cohort(p, per)
        for reg in REGIONS:
            d = t[t.region == reg].reset_index(drop=True)
            assert np.isfinite(d[TABLE].to_numpy(float)).all(), "metodo con huecos en la cohorte"
            w = R7.weekly(d, TABLE)
            metrics += [{"region": reg, "periodo": lab, **x} for x in R7.summary(d, w, TABLE)]
            if per != "TEST":
                continue
            mpm = float(w.pm.mean())
            mg = R7.MARGIN * mpm
            q = {k: compare(r, d, w, a, b, mg) for k, (a, b) in PAIRS.items()}
            h = {"n_dias": int(len(d)), "n_estaciones": int(d.station_code.nunique()), "semanas": int(len(w)),
                 "et0_semanal_media_mm": mpm, "margen_mm_sem": mg, "comparaciones": q}
            h["lectura"] = ({"Q1": read_q1(q["Q1"]), "Q2": read_q2(q["Q2"])} if reg in CONFIRM
                            else "descriptiva, sin veredicto")
            out["regiones"][reg] = h
            for s, x in d.groupby("station_code"):
                wx = R7.weekly(x, TABLE)
                st += [{"region": reg, "station_code": s, "altitude_m": float(x.altitude_m.iloc[0]), **y}
                       for y in R7.summary(x, wx, TABLE)]
            b = pd.cut(d.altitude_m, R7.ALT_BANDS, labels=R7.ALT_LABELS, right=False).astype(str)
            for v, g in d.groupby(b):
                alt += [{"region": reg, "banda_altitud": v, **y} for y in R7.summary(g, R7.weekly(g, TABLE), TABLE)]
    metrics = pd.DataFrame(metrics)
    chk = check_07(metrics)
    out["reproduce_07"] = {"comparados": int(len(chk)), "n_iguales": bool(chk.n_iguales.all()),
                           "max_dif_abs_rmse_sem_pct": float(chk.dif_rmse_sem_pct.abs().max()),
                           "max_dif_abs_rmse_dia": float(chk.dif_rmse_dia.abs().max())}
    metrics.to_csv(RES / "metrics.csv", index=False, float_format="%.6f")
    pd.DataFrame(st).to_csv(RES / "metrics_by_station.csv", index=False, float_format="%.6f")
    pd.DataFrame(alt).to_csv(RES / "metrics_altitud.csv", index=False, float_format="%.6f")
    R7.jdump(out, RES / "interpretation.json")
    print(json.dumps(out["reproduce_07"]))
    print(chk.to_string())


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("conteos", "fit", "report"):
        s = sub.add_parser(n)
        s.add_argument("--work", required=True, type=Path)
        if n == "fit":
            s.add_argument("--workers", type=int, default=2)
    a = ap.parse_args(argv)
    work = a.work.resolve()
    if work == ROOT or ROOT in work.parents:
        raise SystemExit("--work debe estar fuera del repo")
    R7.r06(work)
    if a.cmd == "conteos":
        cmd_conteos(work)
    elif a.cmd == "fit":
        cmd_fit(work, a.workers)
    else:
        cmd_report(work)


if __name__ == "__main__":
    main()
