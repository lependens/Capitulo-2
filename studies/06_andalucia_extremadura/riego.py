"""Estudio 06, adenda 3 (I3): entorno regado de cada estacion desde Sentinel-2 L2A. Sin PM.

Definicion congelada en config/thresholds_v6_3.json (I3_entorno_regado):
  compuesto por pixel de 10 m = mediana del NDVI (B08 - B04) / (B08 + B04) en las escenas de julio y agosto de 2018
  y 2019 con nube de escena < 20 %, enmascarando con la SCL las clases 0, 1, 3, 8, 9, 10 y 11; como mucho 8 escenas
  por anio, las de menos nube. Variables: ndvi_verano_{1,5}km (media del compuesto en el circulo) y
  frac_verde_{1,5}km (fraccion de pixeles validos con NDVI >= 0,4).

Detalles de implementacion (fijados aqui, antes de calcular ninguna PM):
  - Catalogo STAC publico de Microsoft Planetary Computer, coleccion sentinel-2-l2a; las URL se firman con
    `planetary_computer` (acceso anonimo).
  - Solo se combinan escenas en la proyeccion UTM mas frecuente para la estacion (una misma rejilla de 10 m).
  - Ventana de 5,2 km alrededor de la estacion en esa rejilla; SCL (20 m) remuestreada al vecino mas proximo.
  - Escenas con linea base de procesado >= 04.00 (no deberia haber en 2018-2019): se resta el desplazamiento 1000.

    python studies/06_andalucia_extremadura/riego.py calcular [--workers 8]

Fuente: contiene datos modificados de Copernicus Sentinel (2018-2019).
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import io
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
CATALOGO = DATA / "catalogo_descarga.csv"
OUT = DATA / "riego.csv"
OUT_MANIFEST = DATA / "riego.manifest.json"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
COLLECTION = "sentinel-2-l2a"
YEARS = (2018, 2019)
MAX_CLOUD = 20
MAX_PER_YEAR = 8
BAD_SCL = (0, 1, 3, 8, 9, 10, 11)
GREEN = 0.4
RADII_KM = (1, 5)
HALF_M = 5200
RES = 10
FIELDS = ["station_code", "ndvi_verano_1km", "ndvi_verano_5km", "frac_verde_1km", "frac_verde_5km",
          "n_escenas", "epsg", "pix_validos_5km"]
ATTRIB = "Contiene datos modificados de Copernicus Sentinel (2018-2019), via Microsoft Planetary Computer"


# ---------------------------------------------------------------- funciones puras (con tests)
def ndvi(b04, b08, scl, offset=0):
    import numpy as np
    r = b04.astype("float32") - offset
    n = b08.astype("float32") - offset
    bad = (b04 == 0) | (b08 == 0) | np.isin(scl, BAD_SCL) | ((n + r) <= 0)
    out = (n - r) / np.where((n + r) > 0, n + r, 1)
    out[bad] = np.nan
    return out


def composite(stack):
    import numpy as np
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmedian(np.stack(stack), axis=0)


def circle_stats(comp, cx, cy, res=RES):
    """comp: compuesto (fila 0 = norte); (cx, cy): columna y fila del pixel de la estacion."""
    import numpy as np
    yy, xx = np.indices(comp.shape)
    d = np.hypot((xx - cx) * res, (yy - cy) * res)
    out = {}
    for r in RADII_KM:
        m = (d <= r * 1000) & np.isfinite(comp)
        v = comp[m]
        out[f"ndvi_verano_{r}km"] = float(v.mean()) if v.size else float("nan")
        out[f"frac_verde_{r}km"] = float((v >= GREEN).mean()) if v.size else float("nan")
        if r == RADII_KM[-1]:
            out["pix_validos_5km"] = int(v.size)
    return out


def pick_items(items):
    """items: lista de dicts {id, epsg, cloud, year}. Devuelve (epsg, elegidas): la UTM mas frecuente y, por anio,
    las MAX_PER_YEAR de menos nube."""
    if not items:
        return None, []
    epsg = collections.Counter(i["epsg"] for i in items).most_common(1)[0][0]
    out = []
    for y in YEARS:
        cand = sorted((i for i in items if i["epsg"] == epsg and i["year"] == y), key=lambda i: (i["cloud"], i["id"]))
        out += cand[:MAX_PER_YEAR]
    return epsg, out


# ---------------------------------------------------------------- E/S
def _epsg(item):
    p = item.properties
    return int(p.get("proj:epsg") or str(p.get("proj:code", "EPSG:0")).split(":")[-1])


def station_descriptors(st, catalog):
    import numpy as np
    import planetary_computer as pc
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.warp import transform
    from rasterio.windows import from_bounds
    lat, lon = float(st["latitude_deg"]), float(st["longitude_deg_derived"])
    found = []
    for y in YEARS:
        s = catalog.search(collections=[COLLECTION], intersects={"type": "Point", "coordinates": [lon, lat]},
                           datetime=f"{y}-07-01/{y}-08-31", query={"eo:cloud_cover": {"lt": MAX_CLOUD}})
        for it in s.items():
            found.append({"id": it.id, "epsg": _epsg(it), "cloud": float(it.properties["eo:cloud_cover"]),
                          "year": y, "item": it})
    epsg, chosen = pick_items(found)
    if not chosen:
        return {"station_code": st["station_code"], "n_escenas": 0, "epsg": None}, []
    (x,), (yv,) = transform("EPSG:4326", f"EPSG:{epsg}", [lon], [lat])
    x0, y0 = math.floor(x / RES) * RES, math.floor(yv / RES) * RES
    # pixel de la estacion: [x0, x0 + 10] x [y0, y0 + 10]; ventana de HALF_M a cada lado -> estacion en el centro
    bounds = (x0 - HALF_M, y0 - HALF_M, x0 + RES + HALF_M, y0 + RES + HALF_M)
    n = int(round((bounds[2] - bounds[0]) / RES))
    stack, used = [], []
    for c in chosen:
        it = pc.sign(c["item"])
        off = 1000 if float(it.properties.get("s2:processing_baseline", "0") or 0) >= 4.0 else 0
        arrs = {}
        for band in ("B04", "B08", "SCL"):
            with rasterio.open(it.assets[band].href) as src:
                w = from_bounds(*bounds, transform=src.transform)
                arrs[band] = src.read(1, window=w, out_shape=(n, n), boundless=True, fill_value=0,
                                      resampling=Resampling.nearest)
        stack.append(ndvi(arrs["B04"], arrs["B08"], arrs["SCL"], off))
        used.append(c["id"])
    comp = composite(stack)
    cx = cy = int(round(HALF_M / RES))
    out = {"station_code": st["station_code"], **circle_stats(comp, cx, cy), "n_escenas": len(used), "epsg": epsg}
    return out, used


def cmd_calcular(workers):
    from concurrent.futures import ThreadPoolExecutor
    import pystac_client
    with open(CATALOGO, newline="", encoding="utf-8") as f:
        stations = list(csv.DictReader(f))
    catalog = pystac_client.Client.open(STAC)

    def one(st):
        for attempt in range(3):
            try:
                return station_descriptors(st, catalog)
            except Exception as e:  # noqa: BLE001  red: reintento
                err = f"{type(e).__name__}: {str(e)[:200]}"
        return {"station_code": st["station_code"], "n_escenas": 0, "epsg": None, "error": err}, []

    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, stations))
    rows = [r for r, _ in res]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for r in sorted(rows, key=lambda r: r["station_code"]):
        w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})
    OUT.write_text(buf.getvalue(), encoding="utf-8")
    man = {"definicion": "config/thresholds_v6_3.json I3_entorno_regado; detalles en el docstring de riego.py",
           "fuente": f"{STAC} coleccion {COLLECTION}", "atribucion": ATTRIB,
           "parametros": {"anios": YEARS, "meses": [7, 8], "nube_max": MAX_CLOUD, "max_por_anio": MAX_PER_YEAR,
                          "scl_excluidas": BAD_SCL, "umbral_verde": GREEN, "radios_km": RADII_KM},
           "escenas": {r["station_code"]: u for r, u in res},
           "errores": {r["station_code"]: r["error"] for r in rows if "error" in r},
           "csv": OUT.relative_to(ROOT).as_posix(), "sha256_csv": hashlib.sha256(OUT.read_bytes()).hexdigest(),
           "catalogo_sha256": hashlib.sha256(CATALOGO.read_bytes()).hexdigest(), "n": len(rows),
           "n_sin_escenas": sum(1 for r in rows if not r.get("n_escenas"))}
    OUT_MANIFEST.write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(rows)} estaciones, {man['n_sin_escenas']} sin escenas, errores: {len(man['errores'])}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("calcular")
    c.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    cmd_calcular(a.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
