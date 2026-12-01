"""Estudio 06, fase 4: descriptores de terreno (feature set TERRENO de thresholds_v6.json), sin PM.

Fuente: Copernicus DEM GLO-30 (COG publico en s3://copernicus-dem-30m, Registry of Open Data de AWS).
Licencia: "Licence for the use of the Copernicus WorldDEM-30" (gratuita, mundial, uso comercial permitido) con
atribucion obligatoria: "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under
COPERNICUS by the European Union and ESA; all rights reserved", y si se modifica: "produced using Copernicus
WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the
European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by
delegation do not incur any liability for any use of the Copernicus WorldDEM-30."
Costa: Natural Earth 1:10m coastline v5.1.2 (dominio publico).

Descriptores por estacion (fijados antes de ver ninguna PM; ver README):
  alt_rel_m     altitud del catalogo SIAR - media del DEM en la caja de 0,1 x 0,1 grados centrada en la estacion
                (resolucion de AgERA5 y ERA5-Land; Open-Meteo no devuelve su celda porque se le pasa la altitud)
  pendiente_deg pendiente (metodo de Horn, 3 x 3 pixeles) en el pixel de la estacion
  orient_sin, orient_cos   orientacion de la ladera (rumbo desde el norte, horario); 0 y 0 si es llana (< 0,5 grados)
  tpi_1km, tpi_5km, tpi_20km   DEM en la estacion - media del DEM en el circulo de 1, 5 y 20 km
  log1p_costa_km  log(1 + distancia a la linea de costa en km)

    python studies/06_andalucia_extremadura/terreno.py calcular   (en Actions: necesita red, numpy y rasterio)
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
CATALOGO = DATA / "catalogo_descarga.csv"
OUT = DATA / "terreno.csv"
OUT_MANIFEST = DATA / "terreno.manifest.json"
DEM_BASE = "https://copernicus-dem-30m.s3.amazonaws.com"
COAST_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_10m_coastline.geojson"
TPI_KM = (1, 5, 20)
CELL_DEG = 0.1
FLAT_DEG = 0.5
R_EARTH_KM = 6371.0088
FIELDS = ["station_code", "altitude_m", "dem_m", "alt_rel_m", "pendiente_deg", "orient_sin", "orient_cos",
          "tpi_1km", "tpi_5km", "tpi_20km", "costa_km", "log1p_costa_km"]


# ---------------------------------------------------------------- geometria (sin dependencias)

def tile_name(lat_floor, lon_floor):
    ns = "N" if lat_floor >= 0 else "S"
    ew = "E" if lon_floor >= 0 else "W"
    return f"Copernicus_DSM_COG_10_{ns}{abs(lat_floor):02d}_00_{ew}{abs(lon_floor):03d}_00_DEM"


def tiles_for(lat, lon, margin_km=25.0):
    dlat = margin_km / 111.0
    dlon = margin_km / (111.0 * math.cos(math.radians(lat)))
    out = set()
    for la in range(math.floor(lat - dlat), math.floor(lat + dlat) + 1):
        for lo in range(math.floor(lon - dlon), math.floor(lon + dlon) + 1):
            out.add((la, lo))
    return sorted(out)


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_EARTH_KM * math.asin(math.sqrt(a))


def point_segment_km(lat, lon, a, b):
    """Distancia de (lat, lon) al segmento a-b en proyeccion equirrectangular local (error despreciable a < 300 km)."""
    k = math.cos(math.radians(lat))
    ax, ay = (a[0] - lon) * k, a[1] - lat
    bx, by = (b[0] - lon) * k, b[1] - lat
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / L))
    px, py = ax + t * dx, ay + t * dy
    return math.hypot(px, py) * math.pi / 180 * R_EARTH_KM


def coast_distance_km(lat, lon, lines):
    """lines: lista de polilineas [(lon, lat), ...]."""
    best = float("inf")
    for line in lines:
        for a, b in zip(line[:-1], line[1:]):
            d = point_segment_km(lat, lon, a, b)
            if d < best:
                best = d
    return best


def coast_lines(geojson_bytes, bbox=(-14.0, 30.0, 6.0, 46.0)):
    gj = json.loads(geojson_bytes)
    w, s, e, n = bbox
    out = []
    for f in gj["features"]:
        g = f["geometry"]
        parts = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        for line in parts:
            if any(w <= x <= e and s <= y <= n for x, y in line):
                out.append([(float(x), float(y)) for x, y in line])
    return out


# ---------------------------------------------------------------- descriptores sobre una rejilla (numpy)

def horn(z, dx_m, dy_m):
    """Pendiente (grados) y orientacion (rumbo, rad) en el centro de una ventana 3 x 3 (fila 0 = norte)."""
    import numpy as np
    z = np.asarray(z, dtype=float)
    dzdx = ((z[0, 2] + 2 * z[1, 2] + z[2, 2]) - (z[0, 0] + 2 * z[1, 0] + z[2, 0])) / (8 * dx_m)   # hacia el este
    dzdy = ((z[0, 0] + 2 * z[0, 1] + z[0, 2]) - (z[2, 0] + 2 * z[2, 1] + z[2, 2])) / (8 * dy_m)   # hacia el norte
    slope = math.degrees(math.atan(math.hypot(dzdx, dzdy)))
    aspect = math.atan2(-dzdx, -dzdy) % (2 * math.pi)  # direccion hacia la que baja la ladera, desde el norte
    return slope, aspect


def descriptors(dem, lat0, lon0, res_lat, res_lon, lat, lon, altitude_m, nodata=None):
    """dem: matriz (fila 0 = norte) con esquina superior izquierda en (lat0, lon0) y paso res_lat, res_lon grados.
    Devuelve el diccionario de descriptores salvo la costa."""
    import numpy as np
    z = np.asarray(dem, dtype=float)
    if nodata is not None:
        z = np.where(z == nodata, np.nan, z)
    i = int((lat0 - lat) / res_lat)
    j = int((lon - lon0) / res_lon)
    if not (1 <= i < z.shape[0] - 1 and 1 <= j < z.shape[1] - 1):
        raise ValueError("la estacion cae fuera de la ventana del DEM")
    rows = lat0 - (np.arange(z.shape[0]) + 0.5) * res_lat
    cols = lon0 + (np.arange(z.shape[1]) + 0.5) * res_lon
    dy_m = res_lat * math.pi / 180 * R_EARTH_KM * 1000
    dx_m = res_lon * math.pi / 180 * R_EARTH_KM * 1000 * math.cos(math.radians(lat))
    slope, aspect = horn(z[i - 1:i + 2, j - 1:j + 2], dx_m, dy_m)
    flat = slope < FLAT_DEG
    zs = float(z[i, j])
    yy = (rows[:, None] - lat) * math.pi / 180 * R_EARTH_KM
    xx = (cols[None, :] - lon) * math.pi / 180 * R_EARTH_KM * math.cos(math.radians(lat))
    dist = np.hypot(yy, xx)
    out = {"dem_m": zs, "pendiente_deg": slope,
           "orient_sin": 0.0 if flat else math.sin(aspect), "orient_cos": 0.0 if flat else math.cos(aspect)}
    for r in TPI_KM:
        m = dist <= r
        if dist.max() < r:
            raise ValueError("ventana del DEM menor que el radio del TPI")
        out[f"tpi_{r}km"] = zs - float(np.nanmean(z[m]))
    cell = (np.abs(rows[:, None] - lat) <= CELL_DEG / 2) & (np.abs(cols[None, :] - lon) <= CELL_DEG / 2)
    out["alt_rel_m"] = float(altitude_m) - float(np.nanmean(z[cell]))
    return out


# ---------------------------------------------------------------- E/S (Actions)

def download(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Capitulo-2-research/0.1"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def window(tiles_dir, lat, lon, half_km=22.0):
    """Mosaico del DEM alrededor de la estacion (rasterio.merge) en grados."""
    import rasterio
    from rasterio.merge import merge
    dlat = half_km / 111.0
    dlon = half_km / (111.0 * math.cos(math.radians(lat)))
    srcs = [rasterio.open(tiles_dir / f"{tile_name(la, lo)}.tif") for la, lo in tiles_for(lat, lon)
            if (tiles_dir / f"{tile_name(la, lo)}.tif").exists()]
    try:
        arr, tr = merge(srcs, bounds=(lon - dlon, lat - dlat, lon + dlon, lat + dlat), nodata=-32767.0)
        return arr[0], tr.f, tr.c, -tr.e, tr.a, -32767.0
    finally:
        for s in srcs:
            s.close()


def cmd_calcular():
    with open(CATALOGO, newline="", encoding="utf-8") as f:
        stations = list(csv.DictReader(f))
    tiles_dir = HERE / "_dem"
    tiles_dir.mkdir(exist_ok=True)
    needed = sorted({t for s in stations for t in tiles_for(float(s["latitude_deg"]), float(s["longitude_deg_derived"]))})
    tile_sha = {}
    for la, lo in needed:
        name = tile_name(la, lo)
        url = f"{DEM_BASE}/{name}/{name}.tif"
        try:
            b = download(url)
        except Exception as e:  # noqa: BLE001  mar abierto: el tile no existe
            tile_sha[name] = {"url": url, "sha256": None, "nota": f"no disponible ({str(e)[:80]}): mar"}
            continue
        (tiles_dir / f"{name}.tif").write_bytes(b)
        tile_sha[name] = {"url": url, "sha256": sha256(b), "bytes": len(b)}
        print(f"tile {name}: {len(b)} bytes")
    coast = download(COAST_URL)
    lines = coast_lines(coast)
    rows = []
    for s in stations:
        lat, lon, alt = float(s["latitude_deg"]), float(s["longitude_deg_derived"]), float(s["altitude_m"])
        z, lat0, lon0, rlat, rlon, nod = window(tiles_dir, lat, lon)
        d = descriptors(z, lat0, lon0, rlat, rlon, lat, lon, alt, nodata=nod)
        ck = coast_distance_km(lat, lon, lines)
        rows.append({"station_code": s["station_code"], "altitude_m": alt, **{k: round(v, 6) for k, v in d.items()},
                     "costa_km": round(ck, 4), "log1p_costa_km": round(math.log1p(ck), 6)})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    OUT.write_text(buf.getvalue(), encoding="utf-8")
    man = {"dem": "Copernicus DEM GLO-30 (COG, s3://copernicus-dem-30m)",
           "licencia_dem": "Licence for the use of the Copernicus WorldDEM-30 (gratuita, mundial, permite uso comercial; "
                           "atribucion obligatoria, ver docstring de terreno.py)",
           "atribucion": "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space "
                         "GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved",
           "tiles": tile_sha, "costa": {"url": COAST_URL, "sha256": sha256(coast), "licencia": "dominio publico"},
           "parametros": {"tpi_km": TPI_KM, "celda_deg": CELL_DEG, "llano_deg": FLAT_DEG, "pendiente": "Horn 3x3"},
           "catalogo_sha256": sha256(CATALOGO.read_bytes()), "csv": OUT.relative_to(ROOT).as_posix(),
           "sha256_csv": sha256(OUT.read_bytes()), "n": len(rows)}
    OUT_MANIFEST.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(rows)} estaciones -> {OUT}")


if __name__ == "__main__":
    if sys.argv[1:] != ["calcular"]:
        raise SystemExit(__doc__)
    cmd_calcular()
