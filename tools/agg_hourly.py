"""Agregacion diaria de series horarias de ERA5 / ERA5-Land con la convencion de Open-Meteo (estudio 03.4.2).

Criterios: config/thresholds_v3_4_2.json -> aggregation.
- Dia de Open-Meteo (UTC+1 fijo, sin horario de verano; ver TZ): marcas locales 00..23, salvo Tmax y Tmin, con 01..24
  (ver daily_from_hourly); el valor de cada hora es el de la hora que acaba en la marca (como `shortwave_radiation` de Open-Meteo y `ssrd` de ERA5). La
  HR a hora fija es la instantanea de la marca 06, 09, 12, 15 o 18 h.
- Temperatura y punto de rocio llevados de la cota de la celda a la de la estacion con -6,5 K/km, como Open-Meteo
  (aclaracion A del 2026-12-01; cotas en data/raw/probe_0342/cotas.json).
- tmax/tmin: maximo/minimo horario; viento medio y maximo: del modulo horario sqrt(u^2+v^2) a 10 m.
- HR horaria = 100 * e0(Td) / e0(T) (FAO-56 ec. 11); max, min y media de las horas del dia; HR a 06, 09, 12, 15, 18 h.
- Radiacion: suma de ssrd (J m-2 por hora) -> MJ m-2 dia-1.
- ET0: FAO-56 horaria (ec. 53) sumada en el dia; Rn con albedo 0,23, Rso = (0,75 + 2e-5 z) Ra horaria (ec. 28 y 37),
  Rnl horaria (ec. 39 con sigma horaria) con Rs/Rso de la ultima hora con sol suficiente (FAO-56: de 2-3 h antes de
  la puesta) de noche; G = 0,1 Rn de dia y 0,5 Rn de noche; viento a 2 m con la ec. 47.

Uso:
    PYTHONPATH=src python tools/agg_hourly.py build --product era5land_h [--raw-dir DIR] [--out data/processed/X.csv]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from openmeteo_et0 import store  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

# Dia de Open-Meteo: con timezone=Europe/Madrid su archivo devuelve 8760 horas con UTC+1 FIJO, sin horario de verano
# (comprobado en la fase 1 con data/raw/probe_0342: con UTC+1 fijo el viento horario de su `era5` coincide con el del
# CDS con RMSE 0,015 m/s; con la hora oficial de Madrid, 0,60). "Etc/GMT-1" es UTC+1 todo el anio.
TZ = "Etc/GMT-1"
FIX_HOURS = (6, 9, 12, 15, 18)
OUT_COLS = ["et0_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms", "wind10_max_ms", "rh_max_pct",
            "rh_min_pct", "rh_mean_pct", "precip_mm"] + [f"rh{h:02d}_pct" for h in FIX_HOURS] + ["n_hours"]
GSC = 0.0820                 # MJ m-2 min-1
SIGMA_H = 4.903e-9 / 24      # MJ K-4 m-2 h-1
LAPSE = 0.0065               # K/m: correccion de altitud de la temperatura, como Open-Meteo (aclaracion A)
COTAS = ROOT / "data/raw/probe_0342/cotas.json"
COTA_KEY = {"era5_h": "era5", "era5land_h": "era5land"}


def load_cotas(product, path=COTAS):
    """Cota (m) de la celda de cada estacion, del geopotencial de ERA5 o la orografia de ERA5-Land."""
    import json
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    # como Open-Meteo (comprobado en las 9 estaciones con su `era5` de 2022, data/raw/probe_0342/celdas_om.json):
    # en celdas de ERA5 con mas mar que tierra (fraccion de tierra < 0,5) usa cota 0; si no, el geopotencial (+-2 m)
    return {k: (0.0 if v.get("tierra", 1.0) < 0.5 else v["cota_m"]) for k, v in d[COTA_KEY[product]].items()}


def altitude_correction(h, z_cell, z_station):
    """Temperatura y punto de rocio de la cota de la celda a la de la estacion (-6,5 K/km): misma correccion que
    aplica Open-Meteo al pasarle `elevation`. Desplazar los dos por igual mantiene la HR casi igual."""
    dt = -LAPSE * (z_station - z_cell)
    h = h.copy()
    h["t2m"] = h["t2m"] + dt
    h["d2m"] = h["d2m"] + dt
    return h


def e0(t_c):
    t_c = np.asarray(t_c, dtype=float)
    return 0.6108 * np.exp(17.27 * t_c / (t_c + 237.3))


def ra_hourly(times_utc_end, lat_deg, lon_deg):
    """Ra (MJ m-2 h-1) de la hora que acaba en times_utc_end (FAO-56 ec. 28, 31-34; hora solar desde UTC)."""
    t = pd.DatetimeIndex(times_utc_end)
    mid = t - pd.Timedelta(minutes=30)
    j = mid.dayofyear.to_numpy()
    b = 2 * np.pi * (j - 81) / 364
    sc = 0.1645 * np.sin(2 * b) - 0.1255 * np.cos(b) - 0.025 * np.sin(b)
    hours = mid.hour.to_numpy() + mid.minute.to_numpy() / 60.0
    solar = hours + lon_deg / 15.0 + sc
    w = np.pi / 12 * (solar - 12)
    w1, w2 = w - np.pi / 24, w + np.pi / 24
    phi = np.radians(lat_deg)
    dr = 1 + 0.033 * np.cos(2 * np.pi / 365 * j)
    dec = 0.409 * np.sin(2 * np.pi / 365 * j - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(dec), -1, 1))
    w1c, w2c = np.clip(w1, -ws, ws), np.clip(w2, -ws, ws)
    ra = 12 * 60 / np.pi * GSC * dr * ((w2c - w1c) * np.sin(phi) * np.sin(dec)
                                       + np.cos(phi) * np.cos(dec) * (np.sin(w2c) - np.sin(w1c)))
    return np.maximum(ra, 0.0)


def et0_hourly(t_c, td_c, u10, rs_mj, ra, alt_m):
    """ET0 FAO-56 horaria (mm h-1), ec. 53. Entradas en arrays horarios ordenados en el tiempo."""
    t_c, td_c, u10, rs_mj, ra = (np.asarray(x, dtype=float) for x in (t_c, td_c, u10, rs_mj, ra))
    p = 101.3 * ((293 - 0.0065 * alt_m) / 293) ** 5.26
    gamma = 0.000665 * p
    es, ea = e0(t_c), e0(td_c)
    delta = 4098 * es / (t_c + 237.3) ** 2
    u2 = u10 * 4.87 / np.log(67.8 * 10 - 5.42)
    rso = (0.75 + 2e-5 * alt_m) * ra
    day = rso > 0.05
    ratio = pd.Series(np.where(day, np.clip(rs_mj / np.where(day, rso, 1), 0.25, 1.0), np.nan)).ffill()
    ratio = ratio.fillna(0.7).to_numpy()
    rns = 0.77 * rs_mj
    rnl = SIGMA_H * (t_c + 273.16) ** 4 * (0.34 - 0.14 * np.sqrt(np.maximum(ea, 0))) * (1.35 * ratio - 0.35)
    rn = rns - rnl
    g = np.where(ra > 0, 0.1 * rn, 0.5 * rn)
    et0 = (0.408 * delta * (rn - g) + gamma * 37 / (t_c + 273) * u2 * (es - ea)) / (delta + gamma * (1 + 0.34 * u2))
    return np.maximum(et0, 0.0)


def daily_from_hourly(h: pd.DataFrame, lat, lon, alt):
    """h: indice UTC (fin de hora) y columnas t2m, d2m (K), u10, v10 (m/s), ssrd (J m-2), tp (m).
    Devuelve una tabla diaria (indice fecha local) con OUT_COLS."""
    h = h.sort_index()
    t = h["t2m"].to_numpy() - 273.15
    td = h["d2m"].to_numpy() - 273.15
    ws = np.hypot(h["u10"].to_numpy(), h["v10"].to_numpy())
    rs = h["ssrd"].to_numpy() / 1e6
    ra = ra_hourly(h.index, lat, lon)
    rh = np.minimum(100 * e0(td) / e0(t), 100.0)
    et = et0_hourly(t, td, ws, rs, ra, alt)
    loc = h.index.tz_localize("UTC").tz_convert(TZ)
    # Ventanas de Open-Meteo (comprobadas en la validacion con su `era5`): viento, HR, radiacion, lluvia y ET0 con las
    # marcas locales 00..23; Tmax y Tmin con las marcas 01..24 (horas que acaban en el dia): su Tmin diaria coincide
    # asi con RMSE 0,07 y con 00..23 con 0,16 (probablemente usa los extremos horarios de ERA5, que no estan en la
    # serie temporal del CDS).
    df = pd.DataFrame({"date": loc.strftime("%Y-%m-%d"), "date_end": (loc - pd.Timedelta(hours=1)).strftime("%Y-%m-%d"),
                       "hour": loc.hour, "t": t, "rh": rh, "ws": ws, "rs": rs, "et": et, "tp": h["tp"].to_numpy() * 1000})
    g = df.groupby("date")
    ge = df.groupby("date_end")
    out = pd.DataFrame({
        "et0_mm": g.et.sum(), "tmax_c": ge.t.max(), "tmin_c": ge.t.min(), "shortwave_sum_mj_m2": g.rs.sum(),
        "wind10_mean_ms": g.ws.mean(), "wind10_max_ms": g.ws.max(), "rh_max_pct": g.rh.max(),
        "rh_min_pct": g.rh.min(), "rh_mean_pct": g.rh.mean(), "precip_mm": g.tp.sum(), "n_hours": g.t.count()})
    fix = df[df.hour.isin(FIX_HOURS)].pivot_table(index="date", columns="hour", values="rh", aggfunc="first")
    for hh in FIX_HOURS:
        out[f"rh{hh:02d}_pct"] = fix[hh] if hh in fix else np.nan
    return out[OUT_COLS]


def expected_hours(dates):
    """Horas del dia local en TZ (24 con UTC+1 fijo; 23 o 25 en los cambios de hora si TZ tuviera horario de verano)."""
    d0 = pd.to_datetime(pd.Index(dates)).tz_localize(TZ)
    d1 = (pd.to_datetime(pd.Index(dates)) + pd.Timedelta(days=1)).tz_localize(TZ)
    return ((d1 - d0) / pd.Timedelta(hours=1)).to_numpy().astype(int)


def hourly_frame(rows: dict) -> pd.DataFrame:
    h = pd.DataFrame.from_dict(rows, orient="index")
    h.index = pd.to_datetime(h.index)
    return h


def build_table(product, raw_dir=store.RAW_DIR, out_path=None, points=None, cotas=None):
    import fetch_era5_hourly as fe
    out_path = Path(out_path or ROOT / f"data/processed/{product}_d.csv.gz")
    st = {s.code: s for s in (load_stations(points) if points else load_stations())}
    cotas = load_cotas(product) if cotas is None else cotas
    latest = {}
    for r in store.read_manifest(raw_dir):
        if r["product"] == product:
            k = (r["station_code"], r["tag"])
            if k not in latest or r["fetched_at_utc"] > latest[k]["fetched_at_utc"]:
                latest[k] = r
    parts = []
    by_station = {}
    for (code, _tag), r in sorted(latest.items()):
        rows, grid = fe.parse_hourly(store.load_raw(r["file"], raw_dir))
        by_station.setdefault(code, [{}, grid, r["fetched_at_utc"]])[0].update(rows)
    for code, (rows, grid, fetched) in sorted(by_station.items()):
        s = st[code]
        h = hourly_frame(rows)
        if h[["t2m", "d2m", "u10", "v10", "ssrd"]].isna().all().any():
            print(f"{code}: celda sin datos (p. ej. mar en ERA5-Land, {grid}); se omite")
            continue
        h = altitude_correction(h.astype(float), cotas[code], s.altitude_m)
        d = daily_from_hourly(h, s.latitude, s.longitude, s.altitude_m)
        d = d[d.n_hours == expected_hours(d.index)].copy()   # dias completos (23 o 25 h en los cambios de hora)
        d.insert(0, "station_code", code)
        d["grid_lat"], d["grid_lon"], d["fetched_at_utc"] = grid.get("grid_lat"), grid.get("grid_lon"), fetched
        d["cota_celda_m"] = cotas[code]
        parts.append(d.reset_index().rename(columns={"index": "date"}))
    tab = pd.concat(parts, ignore_index=True).sort_values(["station_code", "date"])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tab.to_csv(out_path, index=False, float_format="%.5f")
    return out_path, len(tab)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--product", required=True)
    b.add_argument("--raw-dir", default=str(store.RAW_DIR))
    b.add_argument("--out", default="")
    a = ap.parse_args(argv)
    p, n = build_table(a.product, Path(a.raw_dir), a.out or None)
    print(f"{p}: {n} filas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
