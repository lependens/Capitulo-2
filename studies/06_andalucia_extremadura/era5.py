"""Estudio 06, adenda 3 (I1): ERA5 horario del CDS para las estaciones de catalogo_descarga.csv. Sin PM.

Reutiliza sin cambios tools/fetch_era5_hourly.py (peticion y lectura), tools/agg_hourly.py (agregado diario,
correccion de altitud) y la lectura de celdas de tools/probe_0342_cotas.py (03.4.2).

    fetch [--workers N] [--max-minutes M]   una peticion por estacion (2003-12-31..2026-10-31) a data/raw_e5/
    cotas                                   geopotencial y mascara tierra-mar invariantes de ERA5 en la caja de
                                            Andalucia y Extremadura -> data/cotas_era5.json (formato de agg_hourly)
    build                                   tabla diaria data/era5_h_d.csv.gz

Fuente: ECMWF Reanalysis data (ERA5), (c) ECMWF, retrieved via the Copernicus Climate Data Store. CC-BY-4.0.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
from openmeteo_et0 import store  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

import agg_hourly as ah  # noqa: E402
import fetch_era5_hourly as fe  # noqa: E402

DATA = HERE / "data"
RAW = DATA / "raw_e5"
CATALOGO = DATA / "catalogo_descarga.csv"
COTAS = DATA / "cotas_era5.json"
OUT = DATA / "era5_h_d.csv.gz"
PRODUCT = "era5_h"
START, END = "2003-12-31", "2026-10-31"   # como el 03.4.2: el dia local 2004-01-01 empieza el 31 a las 23 UTC
AREA = [40.7, -7.7, 35.8, -1.4]           # N, O, S, E (las 130 estaciones con margen de una celda)
G = 9.80665


def pending(raw_dir=RAW, catalog=CATALOGO):
    tag = f"{START}_{END}"
    done = {r["station_code"] for r in store.read_manifest(raw_dir) if r["product"] == PRODUCT and r["tag"] == tag}
    return [s for s in load_stations(catalog) if s.code not in done]


def fetch(raw_dir=RAW, catalog=CATALOGO, workers=4, max_minutes=None, retriever=None, clock=time.monotonic):
    """Como fe.run_fetch (misma peticion y misma descripcion en el manifiesto), con varias peticiones en la cola."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    ds = fe.PRODUCTS[PRODUCT]
    retriever = retriever or (lambda req: fe.cds_retrieve(ds, req))
    todo, t0, fails = pending(raw_dir, catalog), clock(), []
    print(f"ERA5: {len(todo)} estaciones pendientes")

    def one(st):
        if max_minutes is not None and clock() - t0 > max_minutes * 60:
            return st, None, None
        req = fe.build_request(st.latitude, st.longitude, START, END)
        try:
            return st, req, retriever(req)
        except Exception as e:  # noqa: BLE001  el mensaje de cdsapi no lleva la clave
            return st, req, e

    with ThreadPoolExecutor(max(1, workers)) as ex:
        for fu in as_completed([ex.submit(one, s) for s in todo]):
            st, req, res = fu.result()
            if req is None:
                continue
            if isinstance(res, Exception):
                fails.append(f"{st.code}: {type(res).__name__}: {str(res)[:200]}")
                print(f"! {st.code}: {type(res).__name__}: {str(res)[:200]}", file=sys.stderr)
                continue
            p = store.save_raw(PRODUCT, st.code, f"{START}_{END}", f"cds:{ds} " + json.dumps(req, sort_keys=True),
                               res, raw_dir, ext=fe.fa.sniff_ext(res))
            print(f"+ {st.code}: {len(res)} bytes -> {p.name}")
    return fails


def cells(raw_dir=RAW):
    """Celda (lat, lon) de cada estacion segun la propia respuesta del CDS."""
    out = {}
    for r in store.read_manifest(raw_dir):
        if r["product"] == PRODUCT:
            _, grid = fe.parse_hourly(store.load_raw(r["file"], raw_dir))
            out[r["station_code"]] = [grid["grid_lat"], grid["grid_lon"]]
    return out


def cotas_from_dataset(ds, cell_map):
    import probe_0342_cotas as pc
    out = {}
    for code, (la, lo) in sorted(cell_map.items()):
        z, gla, glo = pc.nearest(ds, "z", la, lo)
        m, _, _ = pc.nearest(ds, "lsm", la, lo)
        out[code] = {"cota_m": round(z / G, 2), "celda": [gla, glo], "tierra": round(m, 3)}
    return out


def cmd_cotas(raw_dir=RAW):
    import cdsapi
    import xarray as xr
    c = cdsapi.Client(quiet=True, progress=False)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / "z.nc"
        req = {"product_type": ["reanalysis"], "variable": ["geopotential", "land_sea_mask"], "year": ["2020"],
               "month": ["01"], "day": ["01"], "time": ["00:00"], "area": AREA, "data_format": "netcdf",
               "download_format": "unarchived"}
        c.retrieve("reanalysis-era5-single-levels", req, str(t))
        body = t.read_bytes()
        with gzip.GzipFile(DATA / "era5_invariantes_ae.nc.gz", "wb", mtime=0) as g:
            g.write(body)
        res = {"study": "06 (adenda 3, I1)", "AREA": AREA, "peticion": req,
               "sha256_nc": __import__("hashlib").sha256(body).hexdigest(),
               "era5": cotas_from_dataset(xr.open_dataset(t), cells(raw_dir))}
    COTAS.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"cotas de {len(res['era5'])} celdas")


def cmd_build(raw_dir=RAW):
    path, n = ah.build_table(PRODUCT, raw_dir=raw_dir, out_path=OUT, points=CATALOGO,
                             cotas=ah.load_cotas(PRODUCT, COTAS))
    print(f"{path}: {n} filas")


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--workers", type=int, default=4)
    f.add_argument("--max-minutes", type=float)
    sub.add_parser("pendientes")
    sub.add_parser("cotas")
    sub.add_parser("build")
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        fails = fetch(workers=a.workers, max_minutes=a.max_minutes)
        if fails:
            print(f"{len(fails)} fallidas: se reintentan en la proxima ejecucion", file=sys.stderr)
    elif a.cmd == "pendientes":
        print(len(pending()))
    elif a.cmd == "cotas":
        cmd_cotas()
    else:
        cmd_build()
    return 0


if __name__ == "__main__":
    sys.exit(main())
