"""AgERA5 v2.0 en serie por punto (CDS de Copernicus, licencia CC-BY 4.0, DOI 10.24381/f9c1f09d).

Estudios 03.4 (Baleares) y 06 (Andalucia y Extremadura). Dataset `sis-agrometeorological-indicators-timeseries`.
El proceso del CDS (api/retrieve/v1/processes/sis-agrometeorological-indicators-timeseries, consultado el
2026-12-01 y guardado en studies/06_andalucia_extremadura/data/agera5_cds/) solo admite `variable`, `area`
[N, O, S, E] y `data_format` (csv | netcdf) en su esquema, pero la ejecucion exige ademas `date` con un rango
"aaaa-mm-dd/aaaa-mm-dd" (respuesta del CDS a la sonda del 2026-12-01). Hay UNA peticion por estacion con todo
el periodo del estudio.

    python tools/fetch_agera5.py fetch [--stations-csv C] [--raw-dir D] [--stations IB01,IB02] [--workers N]
                                       [--max-minutes M] [--area-mode location|celda|punto]
    Modo por defecto `location`: la celda de 0,1 grados mas cercana (sonda del 2026-12-01: 'punto' falla con
    ArcoDataLakeNoDataError; 'celda' y 'location' devuelven la misma celda y serie 2004-01-01..2026-10-31).
    python tools/fetch_agera5.py sonda --stations-csv C --station X   (prueba de una estacion: resumen, sin guardar)

La respuesta se guarda byte a byte (gzip determinista) con URL de la peticion, fecha y SHA256 en el manifiesto
de store.save_raw (producto `agera5`). La clave del CDS se lee de la variable de entorno CDSAPI_KEY (secreto de
GitHub); nunca se escribe en el repo ni en los logs.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import store  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

DATASET = "sis-agrometeorological-indicators-timeseries"
CDS_URL = "https://cds.climate.copernicus.eu/api"
PRODUCT = "agera5"
# Nombres exactos del proceso del CDS para las variables de thresholds_v3_4.json (source.variables).
VARIABLES = [
    "reference_evapotranspiration",
    "2m_temperature_24_hour_maximum",
    "2m_temperature_24_hour_minimum",
    "vapour_pressure_24_hour_mean",
    "10m_wind_speed_24_hour_mean",
    "solar_radiation_flux",
    "precipitation_flux",
]
HALF_CELL = 0.05  # rejilla de 0,1 grados
DATE_RANGE = "2004-01-01/2026-10-31"


def area_for(st, mode="punto"):  # noqa: C901
    """[N, O, S, E]. 'punto': area degenerada en la estacion (la celda que la contiene);
    'celda': caja de 0,1 grados centrada en la estacion."""
    lat, lon = round(st.latitude, 4), round(st.longitude, 4)
    if mode == "punto":
        return [lat, lon, lat, lon]
    if mode == "celda":
        return [round(lat + HALF_CELL, 4), round(lon - HALF_CELL, 4), round(lat - HALF_CELL, 4),
                round(lon + HALF_CELL, 4)]
    raise ValueError(mode)


def build_request(st, mode="punto", date_range=DATE_RANGE):
    if mode == "location":
        geo = {"location": {"latitude": round(st.latitude, 4), "longitude": round(st.longitude, 4)}}
    else:
        geo = {"area": area_for(st, mode)}
    return {"variable": list(VARIABLES), **geo, "date": date_range, "data_format": "csv"}


def request_tag(req):
    """Identificador legible y estable de la peticion para el manifiesto (sin clave)."""
    return f"{DATASET}?" + json.dumps(req, sort_keys=True, separators=(",", ":"))


def retrieve_bytes(req, client=None):
    if client is None:
        import cdsapi  # solo en Actions o en el servidor
        if not os.environ.get("CDSAPI_KEY"):
            raise RuntimeError("falta CDSAPI_KEY")
        client = cdsapi.Client(url=os.environ.get("CDSAPI_URL", CDS_URL), key=os.environ["CDSAPI_KEY"],
                               quiet=True, progress=False)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        target = Path(td) / "respuesta"
        client.retrieve(DATASET, req, str(target))
        return target.read_bytes()


def ext_of(body: bytes):
    return "zip" if body[:2] == b"PK" else ("nc" if body[:3] == b"CDF" or body[:4] == b"\x89HDF" else "csv")


def csv_members(body: bytes):
    """Lista (nombre, texto) de los CSV de la respuesta (puede venir en zip)."""
    if ext_of(body) == "zip":
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            return [(n, z.read(n).decode("utf-8", "replace")) for n in z.namelist() if n.lower().endswith(".csv")]
    return [("respuesta.csv", body.decode("utf-8", "replace"))]


def fetch(stations, raw_dir, mode="location", client=None, retrieve=retrieve_bytes, force=False, workers=1,
          max_minutes=None, clock=None):
    """Una peticion por estacion; con workers > 1 las peticiones esperan en la cola del CDS en paralelo (el guardado
    es secuencial). Con max_minutes no se envian peticiones nuevas pasado ese tiempo (las ya enviadas terminan)."""
    import time as _t
    from concurrent.futures import ThreadPoolExecutor, as_completed
    clock = clock or _t.monotonic
    t0 = clock()
    tag = f"serie_{mode}"
    todo = [st for st in stations if force or not store.already_fetched(PRODUCT, st.code, tag, raw_dir)]
    print(f"{len(stations) - len(todo)} ya descargadas, {len(todo)} pendientes")
    failures = []

    def one(st):
        if max_minutes is not None and clock() - t0 > max_minutes * 60:
            return st, None, "sin tiempo"
        req = build_request(st, mode)
        try:
            return st, req, retrieve(req, client) if client is not None else retrieve(req)
        except Exception as e:  # noqa: BLE001  sigue con el resto
            return st, req, e

    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        for fut in as_completed([ex.submit(one, st) for st in todo]):
            st, req, res = fut.result()
            if res == "sin tiempo":
                continue
            if isinstance(res, Exception):
                failures.append(f"{st.code}: {str(res)[:300]}")
                print(f"! {PRODUCT} {st.code}: {str(res)[:300]}", file=sys.stderr)
                continue
            store.save_raw(PRODUCT, st.code, tag, request_tag(req), res, raw_dir, ext=ext_of(res))
            print(f"+ {PRODUCT} {st.code}: {len(res)} bytes")
    return failures


def summarize(body: bytes):
    out = {"bytes": len(body), "formato": ext_of(body), "ficheros": []}
    for name, text in csv_members(body):
        lines = text.splitlines()
        out["ficheros"].append({"nombre": name, "lineas": len(lines), "cabecera": lines[:3],
                                "ultimas": lines[-2:]})
    return out


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--stations-csv")
    f.add_argument("--raw-dir", default=str(store.RAW_DIR))
    f.add_argument("--stations")
    f.add_argument("--area-mode", default="location", choices=["punto", "celda", "location"])
    f.add_argument("--force", action="store_true")
    f.add_argument("--workers", type=int, default=1)
    f.add_argument("--max-minutes", type=float)
    s = sub.add_parser("sonda")
    s.add_argument("--stations-csv")
    s.add_argument("--station", required=True)
    s.add_argument("--out", required=True)
    a = p.parse_args(argv)
    csvp = Path(a.stations_csv) if a.stations_csv else None
    if a.cmd == "fetch":
        codes = [c for c in (a.stations or "").split(",") if c] or None
        sts = load_stations(csvp, codes=codes) if csvp else load_stations(codes=codes)
        fails = fetch(sts, Path(a.raw_dir), a.area_mode, force=a.force, workers=a.workers,
                      max_minutes=a.max_minutes)
        if fails:
            print(f"{len(fails)} fallidas (se reintentan en la proxima ejecucion)", file=sys.stderr)
        return 0
    st = (load_stations(csvp, codes=[a.station]) if csvp else load_stations(codes=[a.station]))[0]
    res = {}
    for mode in ("punto", "celda", "location"):
        req = build_request(st, mode)
        try:
            res[mode] = {"peticion": req, **summarize(retrieve_bytes(req))}
        except Exception as e:  # noqa: BLE001
            res[mode] = {"peticion": req, "error": str(e)[:600]}
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1, ensure_ascii=False)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
