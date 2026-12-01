"""Descarga horaria por punto de ERA5-Land y ERA5 (series temporales del CDS de Copernicus) para el estudio 03.4.2.

Fuentes (CC-BY, uso comercial permitido con atribucion):
- ERA5-Land hourly time-series (reanalysis-era5-land-timeseries), 0,1 grados.
- ERA5 hourly time-series on single levels (reanalysis-era5-single-levels-timeseries), 0,25 grados.
Atribucion: "ECMWF Reanalysis data (ERA5 / ERA5-Land), (c) ECMWF, retrieved via the Copernicus Climate Data Store.
Licensed under CC-BY-4.0."

Uso:
    PYTHONPATH=src python tools/fetch_era5_hourly.py fetch --product era5land_h --start 2003-12-31 --end 2026-10-31 \
        [--stations IB01,IB02] [--raw-dir DIR] [--chunk-years 0] [--dry-run]

Formato comprobado en la fase 0 (2026-12-01, data/raw/probe_0342): ERA5-Land devuelve un zip con un CSV por grupo
de variables; ERA5, un zip con un CSV. Columnas valid_time (UTC), u10, v10, d2m, t2m (K), ssrd (J m-2 en la hora que
acaba en valid_time; no acumulado desde las 00), tp (m), latitude, longitude.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from openmeteo_et0 import store  # noqa: E402
from openmeteo_et0.stations import STATIONS_CSV, load_stations  # noqa: E402

import fetch_agera5 as fa  # noqa: E402  (chunks, describe, sniff_ext)

PRODUCTS = {
    "era5land_h": "reanalysis-era5-land-timeseries",
    "era5_h": "reanalysis-era5-single-levels-timeseries",
}
VARIABLES = ["2m_temperature", "2m_dewpoint_temperature", "10m_u_component_of_wind", "10m_v_component_of_wind",
             "surface_solar_radiation_downwards", "total_precipitation"]
COLS = ["t2m", "d2m", "u10", "v10", "ssrd", "tp"]
CITATION = ("ECMWF Reanalysis data (ERA5 / ERA5-Land), (c) ECMWF, retrieved via the Copernicus Climate Data Store "
            "(C3S). Licensed under CC-BY-4.0")


def build_request(lat, lon, start, end):
    return {"variable": list(VARIABLES), "location": {"latitude": lat, "longitude": lon},
            "date": [f"{start}/{end}"], "data_format": "csv"}


def cds_retrieve(dataset, request):
    import cdsapi
    c = cdsapi.Client(quiet=True, progress=False)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / "x.bin"
        c.retrieve(dataset, request, str(t))
        return t.read_bytes()


def run_fetch(product, start, end, codes=None, points=STATIONS_CSV, raw_dir=store.RAW_DIR, chunk_years=0,
              force=False, dry_run=False, retriever=None, pause=1.0, sleep=time.sleep, out=print):
    ds = PRODUCTS[product]
    retriever = retriever or (lambda req: cds_retrieve(ds, req))
    failures = []
    for st in load_stations(points, codes=codes):
        for a, b in fa.chunks(start, end, chunk_years):
            tag = f"{a}_{b}"
            if not force and store.already_fetched(product, st.code, tag, raw_dir):
                out(f"= {st.code} {tag}: ya descargado")
                continue
            req = build_request(st.latitude, st.longitude, a, b)
            if dry_run:
                out(f"? {st.code} {tag}: {json.dumps(req)}")
                continue
            try:
                t0 = time.time()
                body = retriever(req)
                p = store.save_raw(product, st.code, tag, f"cds:{ds} " + json.dumps(req, sort_keys=True), body,
                                   raw_dir, ext=fa.sniff_ext(body))
                out(f"+ {st.code} {tag}: {len(body)} bytes en {time.time() - t0:.0f} s -> {p.name}")
            except Exception as e:  # el mensaje de cdsapi no lleva la clave
                failures.append(f"{st.code} {tag}: {type(e).__name__}: {e}")
                out(f"! {st.code} {tag}: {type(e).__name__}: {e}")
            sleep(pause)
    return failures


def _texts(body: bytes):
    if body[:4] == b"PK\x03\x04":
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            for n in sorted(z.namelist()):
                if n.lower().endswith(".csv"):
                    yield n, z.read(n).decode("utf-8-sig")
    else:
        yield "respuesta.csv", body.decode("utf-8-sig")


def parse_hourly(body: bytes):
    """-> ({'YYYY-MM-DD HH:MM:SS' (UTC): {t2m, d2m, u10, v10, ssrd, tp}}, {'grid_lat', 'grid_lon'})."""
    rows, grid = {}, {}
    for name, text in _texts(body):
        rd = csv.DictReader(ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#"))
        cols = [c for c in (rd.fieldnames or []) if c in COLS]
        if "valid_time" not in (rd.fieldnames or []):
            raise ValueError(f"{name}: sin valid_time ({rd.fieldnames})")
        unknown = set(rd.fieldnames) - set(COLS) - {"valid_time", "latitude", "longitude"}
        if unknown:
            raise ValueError(f"{name}: columnas no previstas {sorted(unknown)}")
        for r in rd:
            o = rows.setdefault(r["valid_time"][:19], {})
            for c in cols:
                o[c] = float(r[c]) if r[c] not in ("", "nan", "NaN") else None
            if r.get("latitude"):
                grid.setdefault("grid_lat", round(float(r["latitude"]), 4))
                grid.setdefault("grid_lon", round(float(r["longitude"]), 4))
    return rows, grid


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--product", choices=sorted(PRODUCTS), required=True)
    f.add_argument("--start", required=True)
    f.add_argument("--end", required=True)
    f.add_argument("--stations", default="")
    f.add_argument("--points", default=str(STATIONS_CSV))
    f.add_argument("--raw-dir", default=str(store.RAW_DIR))
    f.add_argument("--chunk-years", type=int, default=0)
    f.add_argument("--force", action="store_true")
    f.add_argument("--dry-run", action="store_true")
    f.add_argument("--pause", type=float, default=1.0)
    a = ap.parse_args(argv)
    codes = [c.strip() for c in a.stations.split(",") if c.strip()] or None
    fails = run_fetch(a.product, a.start, a.end, codes, Path(a.points), Path(a.raw_dir), a.chunk_years, a.force,
                      a.dry_run, pause=a.pause)
    if fails:
        print(f"{len(fails)} descargas fallidas:", *fails, sep="\n  ", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
