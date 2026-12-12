"""Prototipo web, peninsula (experimental): rejilla de 0,1 grados en Andalucia y Extremadura.

0,1 grados es la resolucion del ECMWF IFS que sirve Open-Meteo (~9 km): mas fino no aporta (director, 2026-12-11).
Por punto: altitud del Copernicus DEM GLO-30 (terreno.py del 06, como rejilla.py de Baleares), estacion SIAR mas
cercana de las 126 de M* y su distancia, y la marca de dominio (modelo_peninsula/ficha.json):
  dentro      altitud dentro del rango de las estaciones de entrenamiento (y <= 800 m)
  sobre_800   dentro del rango pero por encima de 800 m: se muestra el error con la nota «comprobado con solo 7 estaciones»
  alto_cerca  por encima de la estacion mas alta, pero a menos de 100 km de alguna: como sobre_800
  fuera_alto  por encima de la estacion mas alta y a mas de 100 km de cualquiera: sin error conocido (amarillo)
  fuera_bajo  por debajo de la estacion de entrenamiento mas baja (1 m): naranja (director, 2026-12-12). Los nodos con
              DEM <= 0 que caen en tierra (Natural Earth 1:10m land: costa, marismas) se quedan con altitud 0 y en
              naranja; los que caen en agua, fuera.
Region: provincias de Andalucia y Extremadura de Natural Earth 1:10m admin-1 (v5.1.2, dominio publico).

    python prototipo_web/rejilla_peninsula.py calcular   (en Actions: red, numpy y rasterio)
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rejilla as RB  # noqa: E402

OUT = HERE / "datos" / "rejilla_peninsula.csv"
OUT_MANIFEST = HERE / "datos" / "rejilla_peninsula.manifest.json"
FICHA = HERE / "modelo_peninsula" / "ficha.json"
STEP = 0.1
BBOX = (-7.6, 35.9, -1.5, 40.5)
ADMIN1 = RB.NE + "ne_10m_admin_1_states_provinces.geojson"
PROVINCIAS = {"Almería", "Cádiz", "Córdoba", "Granada", "Huelva", "Jaén", "Málaga", "Sevilla", "Badajoz", "Cáceres"}
FIELDS = ["punto_id", "lat", "lon", "altitud_m", "estacion_cercana", "dist_estacion_km", "dominio", "provincia"]


def provincias(geojson_bytes):
    """{provincia: [poligonos]} de Espana."""
    out = {}
    for f in json.loads(geojson_bytes)["features"]:
        pr = f["properties"]
        if pr.get("adm0_a3") != "ESP" or pr.get("name") not in PROVINCIAS:
            continue
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        out[pr["name"]] = [[[(float(x), float(y)) for x, y in ring] for ring in p] for p in polys]
    return out


def dominio(alt, dist_km, ficha_dom):
    amin, amax = ficha_dom["altitud_min_m"], ficha_dom["altitud_max_m"]
    if alt < amin:
        return "fuera_bajo"
    if alt > amax:
        return "alto_cerca" if dist_km <= ficha_dom["radio_comprobado_km"] else "fuera_alto"
    if alt > 800:
        return "sobre_800"
    return "dentro"


def estaciones(ficha=FICHA):
    f = json.loads(Path(ficha).read_text(encoding="utf-8"))
    return f["estaciones"], f["dominio"]


def mas_cercana(lat, lon, est):
    return min(((RB._terreno().haversine_km(lat, lon, v["lat"], v["lon"]), k) for k, v in est.items()))


def cmd_calcular():
    import rasterio

    t = RB._terreno()
    est, dom = estaciones()
    tiles_dir = HERE / "_dem"
    tiles_dir.mkdir(exist_ok=True)
    w, s, e, n = BBOX
    b = t.download(ADMIN1)
    provs = provincias(b)
    tierra = []
    for url in RB.LAND_URLS:
        tierra += RB.land_polygons(t.download(url), BBOX)
    assert set(provs) == PROVINCIAS, f"faltan provincias: {PROVINCIAS - set(provs)}"
    srcs, tile_sha = {}, {}
    rows, descartados = [], {"fuera_region": 0, "sin_tile": 0, "dem_no_positivo_agua": 0}
    dem_cero_tierra = 0
    for lat, lon in RB.grid_points(BBOX, STEP):
        prov = next((k for k, ps in provs.items() if any(RB.point_in_polygon(lon, lat, p) for p in ps)), None)
        if prov is None:
            descartados["fuera_region"] += 1
            continue
        # un nodo en latitud entera (37,0) cae en el borde inferior del tile N37, fuera de sus pixeles: se lee en el
        # tile de abajo (N36), cuyo borde superior si lo contiene
        key = (math.floor(lat - 1e-9), math.floor(lon))
        if key not in srcs:
            name = t.tile_name(*key)
            url = f"{t.DEM_BASE}/{name}/{name}.tif"
            try:
                tb = t.download(url)
                (tiles_dir / f"{name}.tif").write_bytes(tb)
                srcs[key] = rasterio.open(tiles_dir / f"{name}.tif")
                tile_sha[name] = {"url": url, "sha256": t.sha256(tb), "bytes": len(tb)}
            except Exception as ex:  # noqa: BLE001
                srcs[key] = None
                tile_sha[name] = {"url": url, "sha256": None, "nota": str(ex)[:80]}
        src = srcs[key]
        if src is None:
            descartados["sin_tile"] += 1
            continue
        z = float(next(src.sample([(lon, lat)]))[0])
        if not z > 0:
            if not RB.on_land(lat, lon, tierra):
                descartados["dem_no_positivo_agua"] += 1
                continue
            z = 0.0
            dem_cero_tierra += 1
        d, code = mas_cercana(lat, lon, est)
        rows.append({"punto_id": f"P{lat:.1f}_{lon:.1f}", "lat": f"{lat:.1f}", "lon": f"{lon:.1f}",
                     "altitud_m": round(z, 1), "estacion_cercana": code, "dist_estacion_km": round(d, 2),
                     "dominio": dominio(z, d, dom), "provincia": prov})
    for src in srcs.values():
        if src is not None:
            src.close()
    buf = io.StringIO()
    wr = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
    OUT.write_text(buf.getvalue(), encoding="utf-8")
    cuenta = {k: sum(r["dominio"] == k for r in rows) for k in ("dentro", "sobre_800", "alto_cerca", "fuera_alto", "fuera_bajo")}
    man = {"rejilla": {"paso_grados": STEP, "caja": BBOX, "puntos": len(rows), "descartados": descartados, "dem_no_positivo_en_tierra_altitud_0": dem_cero_tierra,
                       "dominio": cuenta, "por_provincia": {p: sum(r["provincia"] == p for r in rows) for p in sorted(PROVINCIAS)}},
           "dem": "Copernicus DEM GLO-30 (pixel en el nodo), como rejilla.py", "tiles": tile_sha,
           "region": {"fuente": ADMIN1, "sha256": t.sha256(b), "licencia": "Natural Earth, dominio publico"},
           "ficha_sha256": hashlib.sha256(FICHA.read_bytes()).hexdigest(),
           "sha256_csv": hashlib.sha256(OUT.read_bytes()).hexdigest()}
    OUT_MANIFEST.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(man["rejilla"], ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1:] != ["calcular"]:
        raise SystemExit(__doc__)
    cmd_calcular()
