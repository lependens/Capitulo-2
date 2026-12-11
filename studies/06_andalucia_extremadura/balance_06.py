"""Estudio 06, informativo del plan: balance hidrico del 05 sobre las estaciones de Andalucia y Extremadura.

Reutiliza sin cambios el modelo del 05 (studies/05_balance_hidrico/balance.py: load_config, kc_series, water_balance,
annual, _fill_nearest, _haversine; config/thresholds_v5.json: cultivos y suelos) y su metrica (report.py del 05:
e = R_fuente / R_PM - 1 por estacion-anio; validas si los dias fuera de cohorte son <= 36; IC por bootstrap de
unidades estacion-anio, semilla 20261126, 2.000 replicas). Riego corregido por almacenamiento (R), lluvia de la
propia estacion SIAR (Precipitacion de datos_siar_v3), suelo franco-arenoso (el del analisis principal del 05).

Diferencias declaradas: ET0 de las predicciones LOSO r = 0 del 06 (TEST 2020-2025); fuera de la cohorte todas las
fuentes usan la PM de la estacion (o la de la mas cercana con dato), como en el 05. Fuentes: PM, OM_crudo, PM_vecina,
OM_AHC, IDW, HGB_S0, HGB_S2, media, media_S2 y HGB_S0_SIN_ALT (post hoc del 2026-12-08).

    python studies/06_andalucia_extremadura/balance_06.py --pred predictions.csv.gz --pm DIR_PM --capitulo1 C1
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RES = HERE / "results"
_spec = importlib.util.spec_from_file_location("estudio05_balance", ROOT / "studies/05_balance_hidrico/balance.py")
B = importlib.util.module_from_spec(_spec)
sys.modules["estudio05_balance"] = B
_spec.loader.exec_module(B)
SEED, NBOOT, MAX_MISSING = 20261126, 2000, 36   # los del report.py del 05
SOIL = "franco_arenoso"
SOURCES = ["PM", "OM_crudo", "PM_vecina", "OM_AHC", "IDW", "HGB_S0", "HGB_S2", "media", "media_S2", "HGB_S0_SIN_ALT"]
START, END = date(2020, 1, 1), date(2025, 12, 31)


def days():
    return [START + timedelta(d) for d in range((END - START).days + 1)]


def inputs(pred, pm_dir, c1):
    p = pd.read_csv(pred)
    p = p[(p.r == 0) & (p.period == "TEST") & p.core.astype(bool)]
    p = p[np.isfinite(p[SOURCES[1:]]).all(axis=1)]
    ref = pd.concat(pd.read_csv(Path(pm_dir) / f) for f in ("reference_ae.csv.gz",) if (Path(pm_dir) / f).exists()) \
        if (Path(pm_dir) / "reference_ae.csv.gz").exists() else pd.read_csv(Path(pm_dir) / "reference_ae.csv")
    cal = pd.Index([d.isoformat() for d in days()], name="date")
    pm_w = ref.pivot(index="date", columns="station_code", values="ET0_PM_FAO56_V1").reindex(cal)
    cat = pd.read_csv(HERE / "data/catalogo_descarga.csv").set_index("station_code")
    st = sorted(set(p.station_code))
    rain = {}
    for s in st:
        r = pd.read_csv(Path(c1) / "datos_siar_v3" / f"{s}_datos_completos.csv", usecols=["Fecha", "Precipitacion"])
        r["date"] = pd.to_datetime(r.Fecha, errors="coerce").dt.strftime("%Y-%m-%d")
        rain[s] = r.dropna(subset=["date"]).drop_duplicates("date").set_index("date").Precipitacion
    rain_w = pd.DataFrame(rain).reindex(cal)
    pos = {s: (cat.loc[s, "latitude_deg"], cat.loc[s, "longitude_deg_derived"]) for s in st}
    order = {s: sorted((o for o in st if o != s), key=lambda o: B._haversine(pos[s], pos[o])) for s in st}
    return p, pm_w, rain_w, order, cal


def run(pred, pm_dir, c1):
    cfg, crops, soils = B.load_config()
    p, pm_w, rain_w, order, cal = inputs(pred, pm_dir, c1)
    dd = days()
    rows = []
    for s, g in p.groupby("station_code"):
        g = g.set_index("date").reindex(cal)
        coh = g["pm"].notna()
        fill = B._fill_nearest(pm_w, s, order[s])
        rr = B._fill_nearest(rain_w, s, order[s]).fillna(0.0).tolist()
        series = {src: (g["pm"] if src == "PM" else g[src]).where(coh).fillna(fill).fillna(0.0).tolist()
                  for src in SOURCES}
        year = pd.Series(cal.str[:4].astype(int), index=cal)
        miss = (~coh).groupby(year).sum()
        soil = soils[SOIL]
        for cname, crop in crops.items():
            kc, act, ini = B.kc_series(crop, dd)
            taw = soil["agua_disponible_mm_por_m"] * crop["Zr_m"]
            raw = crop["p"] * taw
            for src in SOURCES:
                res = B.annual(dd, B.water_balance(series[src], rr, kc, act, ini, taw, raw), act)
                for y, r in res.items():
                    rows.append({"station_code": s, "year": y, "crop": cname, "source": src, "R": r["R"],
                                 "I": r["I"], "dias_fuera_cohorte": int(miss[y])})
    return pd.DataFrame(rows)


def summarize(units):
    w = units.pivot_table(index=["crop", "station_code", "year"], columns="source", values="R").reset_index()
    miss = units[units.source == "PM"].set_index(["crop", "station_code", "year"]).dias_fuera_cohorte
    w["valida"] = miss.reindex(pd.MultiIndex.from_frame(w[["crop", "station_code", "year"]])).to_numpy() <= MAX_MISSING
    w = w[w.valida & (w.PM > 0)]
    out = []
    for crop, g in w.groupby("crop"):
        g = g.sort_values(["station_code", "year"])
        idx = np.random.default_rng(SEED).integers(0, len(g), size=(NBOOT, len(g)))
        for s in SOURCES[1:]:
            e = (g[s] / g.PM - 1).to_numpy()
            mae_b = np.abs(e)[idx].mean(1)
            tot = g.groupby("station_code")[[s, "PM"]].sum()
            est = tot[s] / tot.PM - 1
            out.append({"crop": crop, "source": s, "n_unidades": len(g), "R_PM_mm_anio": float(g.PM.mean()),
                        "sesgo_pct": 100 * float(e.mean()), "error_abs_medio_pct": 100 * float(np.abs(e).mean()),
                        "error_abs_ic95": [100 * float(np.percentile(mae_b, 2.5)), 100 * float(np.percentile(mae_b, 97.5))],
                        "p90_abs_pct": 100 * float(np.percentile(np.abs(e), 90)),
                        "peor_estacion": est.abs().idxmax(), "peor_estacion_pct": 100 * float(est[est.abs().idxmax()])})
    return pd.DataFrame(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True)
    ap.add_argument("--pm", required=True)
    ap.add_argument("--capitulo1", required=True)
    a = ap.parse_args(argv)
    units = run(a.pred, a.pm, a.capitulo1)
    RES.mkdir(exist_ok=True)
    units.to_csv(RES / "balance_06_unidades.csv.gz", index=False, float_format="%.3f")
    summ = summarize(units)
    summ.to_csv(RES / "balance_06_resumen.csv", index=False, float_format="%.3f")
    print(summ.pivot(index="source", columns="crop", values="error_abs_medio_pct").round(1).to_string())
    print(summ.pivot(index="source", columns="crop", values="sesgo_pct").round(1).to_string())


if __name__ == "__main__":
    main()
