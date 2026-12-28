"""Estudio 10: segunda cuenta de la parte C, sin usar el codigo de los estudios.

    python studies/10_mas_regiones/verificar_c.py --datos D [--res R]

Solo pandas y numpy. Rehace desde las tablas de D la climatologia propia y la interpolada, el coeficiente mensual de
las 126, la cohorte y las sumas D+1..D+7, y compara por region el MAE semanal de RAW, RAW_AHC, CLIMA, CLIMA_IDW y
MEZCLA con c_interpretation.json. HGB_PL no se reentrena: sus huecos (entradas incompletas) si definen la cohorte, y
su error se recalcula desde D/predicciones_C.csv.gz. Escribe c_verificacion.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
S = HERE.parent
VARS = ["et0_om_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms", "wind10_max_ms", "rh_mean_pct",
        "rh_max_pct", "rh_min_pct"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datos", required=True, type=Path)
    ap.add_argument("--res", type=Path, default=HERE / "results")
    a = ap.parse_args(argv)
    cols = ["station_code", "latitude_deg", "longitude_deg_derived", "region"]
    c = pd.read_csv(HERE / "data/catalogo_parte_C.csv")[cols]
    v = pd.read_csv(S / "06_4_prevision_peninsula/data/estaciones_064.csv")[cols]
    st = pd.concat([c, v]).set_index("station_code")
    ref = pd.read_csv(a.datos / "reference_ae.csv.gz", usecols=["station_code", "date", "ET0_PM_FAO56_V1", "quality_status"])
    ref = ref[ref.station_code.isin(st.index) & ref.quality_status.isin(["PASS", "WARN"]) & (ref.ET0_PM_FAO56_V1 >= 0)
              & (ref.date <= "2026-10-31")].rename(columns={"ET0_PM_FAO56_V1": "pm"})[["station_code", "date", "pm"]]
    ref["f"] = pd.to_datetime(ref.date)
    # climatologia 2004-2019: suma y cuenta por dia del anio, y ventana circular de 15 dias (366 dias)
    h = ref[ref.date.between("2004-01-01", "2019-12-31")]
    g = h.groupby(["station_code", h.f.dt.dayofyear]).pm.agg(["sum", "size"]).reindex(
        pd.MultiIndex.from_product([st.index, range(1, 367)]), fill_value=0)
    s = g["sum"].to_numpy().reshape(len(st), 366)
    n = g["size"].to_numpy().reshape(len(st), 366)
    gira = lambda x: sum(np.roll(x, k, axis=1) for k in range(-7, 8))  # noqa: E731
    with np.errstate(invalid="ignore"):
        cl = gira(s) / gira(n)
    la, lo = np.radians(st.latitude_deg.to_numpy()), np.radians(st.longitude_deg_derived.to_numpy())
    q = np.sin((la[:, None] - la) / 2) ** 2 + np.cos(la)[:, None] * np.cos(la) * np.sin((lo[:, None] - lo) / 2) ** 2
    km = 2 * 6371.0 * np.arcsin(np.sqrt(q))
    np.fill_diagonal(km, np.inf)
    w = km ** -2.0
    hay = np.isfinite(cl).astype(float)
    red = (w @ np.nan_to_num(cl)) / (w @ hay)
    # coeficiente mensual 2017-2019 de las 126: recta por el origen (suma xy / suma x2) por estacion y mes, y media
    om = pd.read_csv(a.datos / "openmeteo_archive.csv.gz", usecols=["station_code", "date"] + VARS)
    om = om[om.station_code.isin(v.station_code) & om.date.between("2017-01-01", "2019-12-31")].dropna()
    om = om.merge(ref[["station_code", "date", "pm"]], on=["station_code", "date"])
    m = om.assign(mes=om.date.str[5:7].astype(int), xy=om.pm * om.et0_om_mm, xx=om.et0_om_mm ** 2)
    m = m.groupby(["station_code", "mes"])[["xy", "xx"]].sum()
    k = (m.xy / m.xx).groupby("mes").mean()
    p = pd.read_csv(a.datos / "openmeteo_previous_runs.csv.gz", usecols=["station_code", "date", "lead_days"] + VARS)
    p = p[p.station_code.isin(c.station_code) & p.lead_days.between(1, 7) & p.date.between("2025-01-01", "2026-10-31")]
    p = p.dropna().merge(ref[["station_code", "date", "pm"]], on=["station_code", "date"])
    f = pd.to_datetime(p.date)
    i, j = st.index.get_indexer(p.station_code), f.dt.dayofyear.to_numpy() - 1
    p = p.assign(emision=f - pd.to_timedelta(p.lead_days, "D"), RAW=p.et0_om_mm, CLIMA=cl[i, j], CLIMA_IDW=red[i, j],
                 RAW_AHC=(p.et0_om_mm * f.dt.month.map(k)).clip(lower=0))
    p["MEZCLA"] = (p.RAW_AHC + p.CLIMA_IDW) / 2
    ms = ["RAW", "RAW_AHC", "CLIMA", "CLIMA_IDW", "MEZCLA"]
    p = p[np.isfinite(p[ms]).all(axis=1)]
    t = p.groupby(["station_code", "emision"])[["pm"] + ms].sum()[p.groupby(["station_code", "emision"]).size() == 7]
    x = pd.read_csv(a.datos / "predicciones_C.csv.gz")
    y = x.groupby(["station_code", "issue_date"])[["pm", "HGB_PL"]].sum()[x.groupby(["station_code", "issue_date"]).size() == 7]
    pub = json.loads((a.res / "c_interpretation.json").read_text(encoding="utf-8"))
    filas, dif = {}, 0.0
    for r in ("CV", "MU", "CLM", "todas"):
        es = lambda z: np.ones(len(z), bool) if r == "todas" else (  # noqa: E731
            z.index.get_level_values(0).map(st.region) == r)
        z, u = t[es(t)], y[es(y)]
        mio = {q_: float(100 * (z[q_] - z.pm).abs().sum() / z.pm.sum()) for q_ in ms}
        mio["HGB_PL"] = float(100 * (u.HGB_PL - u.pm).abs().sum() / u.pm.sum())
        filas[r] = {q_: [mio[q_], pub["mae_semanal_pct"][r][q_]] for q_ in mio}
        dif = max(dif, max(abs(b - c_) for b, c_ in filas[r].values()))
    out = {"semanas": len(t), "semanas_principal": pub["semanas"], "dif_max_pts": dif, "mae_mio_y_principal": filas,
           "coincide": bool(len(t) == pub["semanas"] and dif < 0.01)}
    (a.res / "c_verificacion.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0 if out["coincide"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
