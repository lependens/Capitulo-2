"""Estudio 11: segunda cuenta de la cifra principal, sin usar el codigo de calculo de los estudios.

    python studies/11_aragon/verificar.py --work W [--res R]

Solo pandas, numpy y el fichero de M*, mas ra() y km() del verificar.py del 10 (que tampoco usa codigo de estudios).
Rehace desde las tablas de W/data las entradas de M*, la IDW, la cohorte y las sumas semanales, y compara el MAE semanal
de OM, MSTAR, IDW y MEDIA, los dias de la cohorte y el MAE por estacion con a_interpretation.json y
a_metrics_by_station.csv. Escribe a_verificacion.json.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
S = HERE.parent
METODOS = ["OM", "MSTAR", "IDW", "MEDIA"]

spec = importlib.util.spec_from_file_location("e11_verificar10", S / "10_mas_regiones/verificar.py")
v10 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v10)


def lista(estudio):
    return set(pd.read_csv(S / estudio / "data/estaciones_incluidas.csv").station_code)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--res", type=Path, default=HERE / "results")
    a = ap.parse_args(argv)
    d = a.work / "data"
    ar = sorted(lista("11_aragon"))
    pool = sorted((lista("06_andalucia_extremadura") - {"J01"}) | lista("07_validacion_externa")
                  | lista("10_mas_regiones") | set(ar))
    st = pd.read_csv(d / "estaciones.csv").drop_duplicates("station_code").set_index("station_code")
    xy = {s: (st.latitude_deg[s], st.longitude_deg_derived[s]) for s in pool}
    pm = pd.read_csv(d / "reference_ae.csv", usecols=["station_code", "date", "ET0_PM_FAO56_V1", "quality_status"])
    pm = pm[pm.date.between("2020-01-01", "2025-12-31") & pm.station_code.isin(pool) & (pm.ET0_PM_FAO56_V1 >= 0)
            & pm.quality_status.isin(["PASS", "WARN"])]
    P = pm.pivot(index="date", columns="station_code", values="ET0_PM_FAO56_V1")
    om = pd.read_csv(d / "openmeteo_archive.csv", usecols=["station_code", "date"] + v10.VARS).set_index("station_code")
    modelo = joblib.load(S / "06_1_limpieza_hgb/modelo/m_estrella.joblib")
    filas, n_dias = [], 0
    for s in ar:
        x = om.loc[[s]].set_index("date").reindex(P.index)
        doy = pd.to_datetime(x.index).dayofyear.to_numpy()
        X = np.column_stack([x[v10.VARS].to_numpy(float), np.sin(2 * np.pi * doy / 365.25),
                             np.cos(2 * np.pi * doy / 365.25), v10.ra(xy[s][0], doy)])
        otras = [t for t in P.columns if t != s]
        w = np.array([v10.km(xy[s], xy[t]) ** -2.0 for t in otras])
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
        inicio = t.index - pd.to_timedelta(t.index.weekday, unit="D")
        g = t.groupby(inicio)
        sem = g.sum()[g.size() == 7]
        filas.append({"station_code": s, "pm": sem.pm.sum(), **{m: (sem[m] - sem.pm).abs().sum() for m in METODOS}})
    f = pd.DataFrame(filas).set_index("station_code")
    ref = json.loads((a.res / "a_interpretation.json").read_text(encoding="utf-8"))
    est = pd.read_csv(a.res / "a_metrics_by_station.csv").pivot(index="station_code", columns="method",
                                                                values="mae_sem_pct")
    mio = {m: 100 * f[m].sum() / f.pm.sum() for m in METODOS}
    dif_est = max(float((100 * f[m] / f.pm - est[m]).abs().max()) for m in METODOS)
    out = {"n_dias": n_dias, "n_dias_principal": ref["n_dias"], "mae_semanal_pct": mio,
           "mae_semanal_pct_principal": {m: ref["mae_semanal_pct"][m] for m in METODOS},
           "dif_max_pts": max(abs(mio[m] - ref["mae_semanal_pct"][m]) for m in METODOS),
           "dif_max_por_estacion_pts": dif_est}
    out["coincide"] = bool(n_dias == ref["n_dias"] and out["dif_max_pts"] < 0.01 and dif_est < 0.05)
    (a.res / "a_verificacion.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0 if out["coincide"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
