"""Prototipo web, fase 1: rejilla de puntos de tierra de Baleares cada 0,05 grados.

Por punto: altitud del Copernicus DEM GLO-30 (el mismo del estudio 06, studies/06_andalucia_extremadura/terreno.py),
estacion SIAR mas cercana y su distancia, y la marca de dominio del modelo de servicio (altitud dentro del rango de
las estaciones de entrenamiento, prototipo_web/modelo/ficha.json).

Tierra: punto dentro de los poligonos de tierra de Natural Earth 1:10m (land + minor islands, v5.1.2, dominio
publico) y con altitud del DEM > 0 en su pixel (el DEM vale 0 en el mar).

    python prototipo_web/rejilla.py calcular     (en Actions: necesita red, numpy y rasterio)
Escribe prototipo_web/datos/rejilla.csv y rejilla.manifest.json.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import io
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "datos" / "rejilla.csv"
OUT_MANIFEST = HERE / "datos" / "rejilla.manifest.json"
FICHA = HERE / "modelo" / "ficha.json"
STATIONS_CSV = ROOT / "config" / "stations.csv"
BALEARES = ["IB01", "IB02", "IB03", "IB04", "IB05", "IB06", "IB08", "IB10", "IB11"]
STEP = 0.05
BBOX = (1.10, 38.60, 4.40, 40.15)  # oeste, sur, este, norte (con margen sobre Baleares)
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/"
LAND_URLS = [NE + "ne_10m_land.geojson", NE + "ne_10m_minor_islands.geojson"]
FIELDS = ["punto_id", "lat", "lon", "altitud_m", "estacion_cercana", "dist_estacion_km", "dominio"]


def _terreno():
    """terreno.py del 06 (tiles, descarga y distancia), importado sin tocarlo."""
    key = "estudio06_terreno"
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, ROOT / "studies/06_andalucia_extremadura/terreno.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- geometria (sin dependencias)

def grid_points(bbox=BBOX, step=STEP):
    """Nodos multiplos exactos de step dentro de la caja (lat, lon redondeados a 2 decimales)."""
    w, s, e, n = bbox
    i0, i1 = math.ceil(round(s / step, 6)), math.floor(round(n / step, 6))
    j0, j1 = math.ceil(round(w / step, 6)), math.floor(round(e / step, 6))
    return [(round(i * step, 2), round(j * step, 2)) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)]


def point_in_ring(lon, lat, ring):
    """Regla par-impar (ray casting). ring: [(lon, lat), ...]."""
    inside = False
    n = len(ring)
    for k in range(n):
        x1, y1 = ring[k]
        x2, y2 = ring[(k + 1) % n]
        if (y1 > lat) != (y2 > lat):
            x = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
            if x > lon:
                inside = not inside
    return inside


def point_in_polygon(lon, lat, polygon):
    """polygon: [anillo exterior, huecos...]."""
    if not point_in_ring(lon, lat, polygon[0]):
        return False
    return not any(point_in_ring(lon, lat, h) for h in polygon[1:])


def land_polygons(geojson_bytes, bbox=BBOX):
    """Poligonos (lista de anillos) que tocan la caja."""
    w, s, e, n = bbox
    out = []
    for f in json.loads(geojson_bytes)["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"] if g["type"] == "MultiPolygon" else []
        for p in polys:
            ext = p[0]
            if any(w <= x <= e and s <= y <= n for x, y in ext):
                out.append([[(float(x), float(y)) for x, y in ring] for ring in p])
    return out


def on_land(lat, lon, polygons):
    return any(point_in_polygon(lon, lat, p) for p in polygons)


def load_stations(path=STATIONS_CSV, codes=BALEARES):
    with open(path, newline="", encoding="utf-8") as f:
        rows = {r["station_code"]: r for r in csv.DictReader(f)}
    return [{"code": c, "lat": float(rows[c]["latitude_deg"]), "lon": float(rows[c]["longitude_deg_derived"]),
             "alt": float(rows[c]["altitude_m"]), "name": rows[c]["name"]} for c in codes]


def nearest_station(lat, lon, stations):
    hv = _terreno().haversine_km
    d, code = min((hv(lat, lon, s["lat"], s["lon"]), s["code"]) for s in stations)
    return code, d


def domain_flag(alt, alt_min, alt_max):
    if alt < alt_min:
        return "fuera_bajo"
    if alt > alt_max:
        return "fuera_alto"
    return "dentro"


def altitude_range(ficha_path=FICHA):
    a = json.loads(Path(ficha_path).read_text(encoding="utf-8"))["dominio"]["altitud_m"]
    return a["min"], a["max"]


# ---------------------------------------------------------------- E/S (Actions)

def cmd_calcular():
    import rasterio

    t = _terreno()
    tiles_dir = HERE / "_dem"
    tiles_dir.mkdir(exist_ok=True)
    w, s, e, n = BBOX
    needed = [(la, lo) for la in range(math.floor(s), math.floor(n) + 1) for lo in range(math.floor(w), math.floor(e) + 1)]
    tile_sha, srcs = {}, {}
    for la, lo in needed:
        name = t.tile_name(la, lo)
        url = f"{t.DEM_BASE}/{name}/{name}.tif"
        try:
            b = t.download(url)
        except Exception as ex:  # noqa: BLE001  mar abierto: el tile no existe
            tile_sha[name] = {"url": url, "sha256": None, "nota": f"no disponible ({str(ex)[:80]}): mar"}
            continue
        (tiles_dir / f"{name}.tif").write_bytes(b)
        tile_sha[name] = {"url": url, "sha256": t.sha256(b), "bytes": len(b)}
        srcs[(la, lo)] = rasterio.open(tiles_dir / f"{name}.tif")
        print(f"tile {name}: {len(b)} bytes")
    land_sha, polys = {}, []
    for url in LAND_URLS:
        b = t.download(url)
        land_sha[url] = t.sha256(b)
        polys += land_polygons(b)
    stations = load_stations()
    amin, amax = altitude_range()
    rows, dropped = [], {"mar_poligono": 0, "sin_tile": 0, "dem_no_positivo": 0}
    for lat, lon in grid_points():
        if not on_land(lat, lon, polys):
            dropped["mar_poligono"] += 1
            continue
        # latitud entera (39,00; 40,00): el nodo cae en el borde inferior del tile N39/N40; se lee en el de abajo
        src = srcs.get((math.floor(lat - 1e-9), math.floor(lon)))
        if src is None:
            dropped["sin_tile"] += 1
            continue
        z = float(next(src.sample([(lon, lat)]))[0])
        if not z > 0 or (src.nodata is not None and z == src.nodata):
            dropped["dem_no_positivo"] += 1
            continue
        code, d = nearest_station(lat, lon, stations)
        rows.append({"punto_id": f"P{lat:.2f}_{lon:.2f}", "lat": f"{lat:.2f}", "lon": f"{lon:.2f}",
                     "altitud_m": round(z, 1), "estacion_cercana": code, "dist_estacion_km": round(d, 2),
                     "dominio": domain_flag(z, amin, amax)})
    for src in srcs.values():
        src.close()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    wr = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
    OUT.write_text(buf.getvalue(), encoding="utf-8")
    dom = {k: sum(r["dominio"] == k for r in rows) for k in ("dentro", "fuera_bajo", "fuera_alto")}
    man = {"rejilla": {"paso_grados": STEP, "caja": BBOX, "nodos": len(grid_points()), "puntos_tierra": len(rows),
                       "descartados": dropped, "dominio": dom, "rango_altitud_m": [amin, amax]},
           "altitud": "pixel del Copernicus DEM GLO-30 en el nodo (rasterio sample, sin interpolar)",
           "dem": "Copernicus DEM GLO-30 (COG, s3://copernicus-dem-30m), como el estudio 06",
           "atribucion_dem": "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and "
                             "Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights "
                             "reserved",
           "tiles": tile_sha, "tierra": {"fuentes": land_sha, "licencia": "Natural Earth, dominio publico"},
           "estaciones": "config/stations.csv (9 de Baleares), distancia haversine",
           "ficha_sha256": hashlib.sha256(FICHA.read_bytes()).hexdigest(),
           "csv": OUT.relative_to(ROOT).as_posix(), "sha256_csv": hashlib.sha256(OUT.read_bytes()).hexdigest()}
    OUT_MANIFEST.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(man["rejilla"], ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1:] != ["calcular"]:
        raise SystemExit(__doc__)
    cmd_calcular()
