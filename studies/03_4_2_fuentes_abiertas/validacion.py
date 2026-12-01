"""Estudio 03.4.2, fase 1: validacion del procesado propio de ERA5 / ERA5-Land antes de ajustar ningun modelo.

config/thresholds_v3_4_2.json -> aggregation.validation_before_use y fase0_2026-12-01.validacion_del_procesado:
ERA5_CDS frente al modelo `era5` de Open-Meteo (todas las variables y la ET0) y ERA5L_CDS frente al modelo
`era5_land` de Open-Meteo (Tmax, Tmin y HR), con las respuestas de la fase 0 (IB01 e IB04, 2010 y 2022).
Umbral: RMSE diario <= 0,1 en sus unidades (ET0 <= 0,10 mm/dia); HR <= 0,5 % (aclaracion B, 2026-12-01). Escribe results/validacion_procesado.csv.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROBE = ROOT / "data/raw/probe_0342"
THR = 0.10
THR_RH = 0.5     # aclaracion B (2026-12-01): Open-Meteo da la HR en % entero; el redondeo solo ya da RMSE ~0,29


def om_daily(code, year, model):
    d = json.load(gzip.open(PROBE / f"om_{code}_{year}_{model}.gz", "rt"))
    day = pd.DataFrame(d["daily"]).rename(columns={"time": "date"})
    h = pd.DataFrame(d["hourly"])
    h["date"] = h.time.str[:10]
    g = h.groupby("date")
    hd = pd.DataFrame({"rh_max_pct": g.relative_humidity_2m.max(), "rh_min_pct": g.relative_humidity_2m.min(),
                       "rh_mean_pct": g.relative_humidity_2m.mean(), "wind10_mean_h": g.wind_speed_10m.mean()})
    out = day.merge(hd.reset_index(), on="date", how="left")
    return out.rename(columns={"et0_fao_evapotranspiration": "et0_mm", "temperature_2m_max": "tmax_c",
                               "temperature_2m_min": "tmin_c", "shortwave_radiation_sum": "shortwave_sum_mj_m2",
                               "wind_speed_10m_max": "wind10_max_ms", "wind_speed_10m_mean": "wind10_mean_ms"})


def main():
    rows = []
    pairs = [("era5_h", "era5", ["et0_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms",
                                  "wind10_max_ms", "rh_max_pct", "rh_min_pct", "rh_mean_pct"]),
             ("era5land_h", "era5_land", ["tmax_c", "tmin_c", "rh_max_pct", "rh_min_pct", "rh_mean_pct"])]
    for prod, model, vars_ in pairs:
        ours = pd.read_csv(ROOT / f"data/processed/{prod}_d.csv.gz")
        for code in ("IB01", "IB04"):
            for year in ("2010", "2022"):
                om = om_daily(code, year, model)
                if "wind10_mean_ms" not in om or om["wind10_mean_ms"].isna().all():
                    om["wind10_mean_ms"] = om.get("wind10_mean_h")
                m = ours[(ours.station_code == code) & ours.date.str.startswith(year)].merge(
                    om, on="date", suffixes=("", "_om"))
                for v in vars_:
                    a, b = m[v].to_numpy(float), m[f"{v}_om"].to_numpy(float)
                    ok = np.isfinite(a) & np.isfinite(b)
                    if not ok.any():
                        continue
                    e = a[ok] - b[ok]
                    rows.append({"producto": prod, "modelo_open_meteo": model, "estacion": code, "anio": year,
                                 "variable": v, "n": int(ok.sum()), "sesgo": float(e.mean()),
                                 "rmse": float(np.sqrt((e ** 2).mean())), "r": float(np.corrcoef(a[ok], b[ok])[0, 1]),
                                 "umbral": THR_RH if v.startswith("rh_") else THR,
                                 "pasa": bool(np.sqrt((e ** 2).mean()) <= (THR_RH if v.startswith("rh_") else THR))})
    t = pd.DataFrame(rows)
    (HERE / "results").mkdir(parents=True, exist_ok=True)
    t.to_csv(HERE / "results/validacion_procesado.csv", index=False, float_format="%.4f")
    print(t.groupby(["producto", "variable"]).agg(rmse=("rmse", "max"), sesgo=("sesgo", "mean"), r=("r", "min"),
                                                  pasa=("pasa", "all")).round(3).to_string())
    return 0 if t.pasa.all() else 1


if __name__ == "__main__":
    sys.exit(main())
