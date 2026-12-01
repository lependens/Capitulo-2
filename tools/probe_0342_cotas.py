"""Estudio 03.4.2, aclaraciones A y C (aprobadas por Josep el 2026-12-01): cota de las celdas de ERA5 y ERA5-Land y
celda de tierra de ERA5-Land para IB11. Se ejecuta en GitHub Actions (workflow probe_0342, script=cotas).

- ERA5: geopotencial invariante (reanalysis-era5-single-levels, 2020-01-01 00 UTC) en la caja de Baleares.
- ERA5-Land: fichero estatico de orografia de ECMWF (geo_1279l4_0.1x0.1.grib2_v4_unpack.nc, documentacion de
  ERA5-Land en Confluence); si no se puede bajar, se anota.
- Open-Meteo era5_land / era5 / era5_seamless en IB11: que celda devuelve.
Escribe data/raw/probe_0342/cotas.json (y los ficheros originales comprimidos).
Fuentes: Copernicus C3S / ECMWF (CC-BY 4.0); Open-Meteo (CC BY 4.0).
"""
from __future__ import annotations

import gzip
import json
import sys
import tempfile
import traceback
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0.client import USER_AGENT, fetch  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

OUT = ROOT / "data/raw/probe_0342"
G = 9.80665
AREA = [40.3, 1.0, 38.4, 4.6]          # N, O, S, E
LAND_URL = ("https://confluence.ecmwf.int/download/attachments/140385202/geo_1279l4_0.1x0.1.grib2_v4_unpack.nc")


def _save(name, body):
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(OUT / f"{name}.gz", "wb", mtime=0) as g:
        g.write(body)


def nearest(ds, var, lat, lon):
    import numpy as np
    la = ds["latitude"].values
    lo = ds["longitude"].values
    lo = np.where(lo > 180, lo - 360, lo)
    i, j = int(np.abs(la - lat).argmin()), int(np.abs(lo - lon).argmin())
    v = ds[var].values
    v = v.reshape(v.shape[-2:]) if v.ndim > 2 else v
    return float(v[i, j]), float(la[i]), float(lo[j])


def main():
    import xarray as xr
    res = {"study": "03.4.2", "AREA": AREA}
    st = load_stations()
    # celdas usadas (manifiesto de la release y tablas): las coordenadas de celda de cada producto
    cells = json.loads((OUT / "celdas.json").read_text())   # celdas de las tablas diarias (fase 1)
    res["celdas"] = cells
    # ERA5
    try:
        import cdsapi
        c = cdsapi.Client(quiet=True, progress=False)
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp) / "z.nc"
            c.retrieve("reanalysis-era5-single-levels", {
                "product_type": ["reanalysis"], "variable": ["geopotential", "land_sea_mask"], "year": ["2020"],
                "month": ["01"], "day": ["01"], "time": ["00:00"], "area": AREA, "data_format": "netcdf",
                "download_format": "unarchived"}, str(t))
            body = t.read_bytes()
            _save("era5_geopotencial.nc", body)
            ds = xr.open_dataset(t)
            out = {}
            for code, (la, lo) in cells.get("era5_h", {}).items():
                z, gla, glo = nearest(ds, "z", la, lo)
                m, _, _ = nearest(ds, "lsm", la, lo)
                out[code] = {"cota_m": round(z / G, 2), "celda": [gla, glo], "tierra": round(m, 3)}
            res["era5"] = out
    except Exception as e:
        res["era5_error"] = f"{type(e).__name__}: {e}"
        traceback.print_exc()
    # ERA5-Land: orografia estatica y mascara (busca tambien la celda de tierra mas cercana a IB11)
    try:
        req = urllib.request.Request(LAND_URL, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp) / "geo.nc"
            t.write_bytes(body)
            ds = xr.open_dataset(t)
            res["era5land_variables_fichero"] = list(ds.data_vars)
            var = "z" if "z" in ds else list(ds.data_vars)[0]
            sub = ds.sel(latitude=slice(AREA[0], AREA[2])) if ds.latitude[0] > ds.latitude[-1] else \
                ds.sel(latitude=slice(AREA[2], AREA[0]))
            lon = sub.longitude.values
            if lon.max() > 180:
                sub = sub.sel(longitude=slice(AREA[1] % 360, AREA[3] % 360))
            sub.to_netcdf(Path(tmp) / "sub.nc")
            _save("era5land_orografia_baleares.nc", (Path(tmp) / "sub.nc").read_bytes())
            out = {}
            for code, (la, lo) in cells.get("era5land_h", {}).items():
                z, gla, glo = nearest(sub, var, la, lo)
                out[code] = {"cota_m": round(z / G, 2), "celda": [gla, glo]}
            res["era5land"] = out
    except Exception as e:
        res["era5land_error"] = f"{type(e).__name__}: {e}"
        traceback.print_exc()
    # Open-Meteo en IB11
    s11 = [s for s in st if s.code == "IB11"][0]
    res["openmeteo_IB11"] = {}
    for m in ("era5_land", "era5", "era5_seamless"):
        url = ("https://archive-api.open-meteo.com/v1/archive?" f"latitude={s11.latitude:.4f}&longitude="
               f"{s11.longitude:.4f}&elevation={s11.altitude_m:g}&timezone=Europe%2FMadrid&start_date=2022-07-01"
               f"&end_date=2022-07-02&hourly=temperature_2m&models={m}")
        try:
            d = json.loads(fetch(url))
            res["openmeteo_IB11"][m] = {"grid_lat": d.get("latitude"), "grid_lon": d.get("longitude"),
                                        "t": d["hourly"]["temperature_2m"][:3]}
        except Exception as e:
            res["openmeteo_IB11"][m] = {"error": str(e)[:200]}
    (OUT / "cotas.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
