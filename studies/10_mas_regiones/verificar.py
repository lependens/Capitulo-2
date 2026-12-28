"""Estudio 10: segunda cuenta de las cifras principales de la parte A, sin usar el codigo de los estudios.

    python studies/10_mas_regiones/verificar.py --work W [--res R]

Solo pandas, numpy y el fichero de M*. Rehace desde las tablas de W/data la radiacion Ra, las entradas de M*, la IDW,
la cohorte y las sumas semanales, y compara el MAE semanal de OM, MSTAR, IDW y MEDIA, los dias de la cohorte y el
MAE por estacion con a_interpretation.json y a_metrics_by_station.csv. Escribe a_verificacion.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
S = HERE.parent
VARS = ["et0_om_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms", "wind10_max_ms", "rh_mean_pct",
        "rh_max_pct", "rh_min_pct"]


def ra(lat_deg, doy):
    """FAO-56, ecuaciones 21 a 25."""
    fi = np.radians(lat_deg)
    dr = 1 + 0.033 * np.cos(2 * np.pi * doy / 365)
    de = 0.409 * np.sin(2 * np.pi * doy / 365 - 1.39)
    ws = np.arccos(-np.tan(fi) * np.tan(de))
    return 24 * 60 / np.pi * 0.0820 * dr * (ws * np.sin(fi) * np.sin(de) + np.cos(fi) * np.cos(de) * np.sin(ws))


def km(a, b):
    la, lo, lb, lp = (np.radians(x) for x in (a[0], a[1], b[0], b[1]))
    h = np.sin((lb - la) / 2) ** 2 + np.cos(la) * np.cos(lb) * np.sin((lp - lo) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(h))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--res", type=Path, default=HERE / "results")
    a = ap.parse_args(argv)
    d = a.work / "data"
    cv = list(pd.read_csv(HERE / "data/estaciones_incluidas.csv").station_code)
    pool = set(pd.read_csv(S / "06_andalucia_extremadura/data/estaciones_incluidas.csv").station_code) - {"J01"}
    pool |= set(pd.read_csv(S / "07_validacion_externa/data/estaciones_incluidas.csv").station_code) | set(cv)
    st = pd.read_csv(d / "estaciones.csv").set_index("station_code")
    xy = {s: (st.latitude_deg[s], st.longitude_deg_derived[s]) for s in pool}
    pm = pd.read_csv(d / "reference_ae.csv", usecols=["station_code", "date", "ET0_PM_FAO56_V1", "quality_status"])
    pm = pm[pm.date.between("2020-01-01", "2025-12-31") & pm.station_code.isin(pool) & (pm.ET0_PM_FAO56_V1 >= 0)
            & pm.quality_status.isin(["PASS", "WARN"])]
    P = pm.pivot(index="date", columns="station_code", values="ET0_PM_FAO56_V1")
    om = pd.read_csv(d / "openmeteo_archive.csv", usecols=["station_code", "date"] + VARS).set_index("station_code")
    modelo = joblib.load(S / "06_1_limpieza_hgb/modelo/m_estrella.joblib")
    filas, n_dias = [], 0
    for s in cv:
        x = om.loc[s].set_index("date").reindex(P.index)
        doy = pd.to_datetime(x.index).dayofyear.to_numpy()
        X = np.column_stack([x[VARS].to_numpy(float), np.sin(2 * np.pi * doy / 365.25),
                             np.cos(2 * np.pi * doy / 365.25), ra(xy[s][0], doy)])
        otras = [t for t in P.columns if t != s]
        w = np.array([km(xy[s], xy[t]) ** -2.0 for t in otras])
        v = P[otras].to_numpy(float)
        hay = ~np.isnan(v)
        idw = np.nansum(v * w, axis=1) / (hay * w).sum(1)
        fin = np.isfinite(X).all(1)
        ms = np.full(len(X), np.nan)
        ms[fin] = np.maximum(modelo.predict(X[fin]), 0)
        t = pd.DataFrame({"pm": P[s].to_numpy(float), "OM": X[:, 0], "MSTAR": ms, "IDW": idw,
                          "MEDIA": (ms + idw) / 2}, index=pd.to_datetime(P.index))
        t = t[np.isfinite(t).all(axis=1)]
        n_dias += len(t)
        lunes = t.index - pd.to_timedelta(t.index.weekday, unit="D")
        g = t.groupby(lunes)
        sem = g.sum()[g.size() == 7]
        filas.append({"station_code": s, "pm": sem.pm.sum(),
                      **{m: (sem[m] - sem.pm).abs().sum() for m in ("OM", "MSTAR", "IDW", "MEDIA")}})
    f = pd.DataFrame(filas).set_index("station_code")
    ref = json.loads((a.res / "a_interpretation.json").read_text(encoding="utf-8"))
    est = pd.read_csv(a.res / "a_metrics_by_station.csv").pivot(index="station_code", columns="method",
                                                               values="mae_sem_pct")
    ms_ = ["OM", "MSTAR", "IDW", "MEDIA"]
    mio = {m: 100 * f[m].sum() / f.pm.sum() for m in ms_}
    dif_est = max(float((100 * f[m] / f.pm - est[m]).abs().max()) for m in ms_)
    out = {"n_dias": n_dias, "n_dias_principal": ref["n_dias"], "mae_semanal_pct": mio,
           "mae_semanal_pct_principal": {m: ref["mae_semanal_pct"][m] for m in ms_},
           "dif_max_pts": max(abs(mio[m] - ref["mae_semanal_pct"][m]) for m in ms_),
           "dif_max_por_estacion_pts": dif_est}
    out["coincide"] = bool(n_dias == ref["n_dias"] and out["dif_max_pts"] < 0.01 and dif_est < 0.05)
    (a.res / "a_verificacion.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0 if out["coincide"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
