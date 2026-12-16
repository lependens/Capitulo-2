"""Estudio 07, fase 0: catalogo de CLM, Murcia y Galicia y crudos de ERA5 (sin PM).

Todo se importa del 06 (catalogo.py, era5.py, descarga.py) y de las herramientas del 03.4.2; aqui solo cambian
las regiones, las rutas y la caja de ERA5.

    catalogo                         de la respuesta Info/ESTACIONES guardada por el 06 (SHA256 031467e7...115d)
                                     a data/catalogo_estaciones.csv, data/catalogo_descarga.csv (prefiltro = 1)
                                     y data/catalogo_estaciones.manifest.json
    era5 fetch|pendientes|cotas|build
    pendientes|lista|empaquetar|comprobar --fuente e5|om   (como descarga.py del 06, rutas del 07)

Galicia: el prefijo C solo cuenta si le siguen digitos. region_of del 06 compara el prefijo alfabetico completo
del codigo ("C01" -> "C"), asi que CA, CC, CO, CR, CS y CU no pueden caer en Galicia.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
S06 = ROOT / "studies" / "06_andalucia_extremadura"
DATA = HERE / "data"
CATALOGO_ALL = DATA / "catalogo_estaciones.csv"
CATALOGO = DATA / "catalogo_descarga.csv"
MANIFEST = DATA / "catalogo_estaciones.manifest.json"
RAW_E5 = DATA / "raw_e5"
RAW_OM = DATA / "raw_om"
RAWS = {"e5": RAW_E5, "om": RAW_OM}
ASSETS = DATA / "assets.csv"
COTAS = DATA / "cotas_era5.json"
OUT_E5 = DATA / "era5_h_d.csv.gz"

REGIONS = {"CLM": ["AB", "CR", "CU", "GU", "TO"], "MU": ["MU"], "GAL": ["C", "LU", "OR", "PO"]}
PREFILTER_N = {"CLM": 41, "MU": 38, "GAL": 4}   # thresholds_v7.json, stations.regions.*.prefilter_n


def _load(name, path):
    spec = importlib.util.spec_from_file_location(f"s06_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cat06 = _load("catalogo", S06 / "catalogo.py")
des06 = _load("descarga", S06 / "descarga.py")


def _era5():
    """era5.py del 06 se carga solo al usarlo: importa numpy y pandas (agg_hourly), que el CI de tests no tiene."""
    global e506
    if e506 is None:
        e506 = _load("era5", S06 / "era5.py")
    return e506


e506 = None


def build_catalog(body):
    """Filas del catalogo con las regiones del 07 y el prefiltro del 06 (sin tocar el modulo del 06)."""
    saved = cat06.REGIONS
    try:
        cat06.REGIONS = REGIONS
        return cat06.build_rows(body)
    finally:
        cat06.REGIONS = saved


def cmd_catalogo():
    body, meta = cat06.load_raw()
    rows = build_catalog(body)
    DATA.mkdir(parents=True, exist_ok=True)
    cat06.write_csv(CATALOGO_ALL, rows)
    cat06.write_csv(CATALOGO, [r for r in rows if r["prefiltro"] == 1])
    n = collections.Counter((r["region"], r["prefiltro"]) for r in rows)
    pre = {reg: n[(reg, 1)] for reg in REGIONS}
    if pre != PREFILTER_N:
        raise SystemExit(f"el prefiltro no reproduce el JSON congelado: {pre} != {PREFILTER_N}")
    man = {"source": cat06.RAW.relative_to(ROOT).as_posix(), "sha256_response": meta["sha256_response"],
           "csv": CATALOGO_ALL.relative_to(ROOT).as_posix(), "sha256_csv": des06.sha256_file(CATALOGO_ALL),
           "csv_descarga": CATALOGO.relative_to(ROOT).as_posix(), "sha256_csv_descarga": des06.sha256_file(CATALOGO),
           "regions": REGIONS, "prefiltro": {"last_install": cat06.LAST_INSTALL.isoformat(),
                                             "first_baja": cat06.FIRST_BAJA.isoformat()},
           "n": {f"{reg}_prefiltro{p}": c for (reg, p), c in sorted(n.items())}}
    MANIFEST.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(man["n"], indent=2))


def area(catalog=CATALOGO, margin=0.3):
    """Caja N, O, S, E de las estaciones con una celda de margen (para el campo invariante)."""
    from openmeteo_et0.stations import load_stations
    st = load_stations(catalog)
    la, lo = [s.latitude for s in st], [s.longitude for s in st]
    r = lambda v: round(v, 1)  # noqa: E731
    return [r(max(la) + margin), r(min(lo) - margin), r(min(la) - margin), r(max(lo) + margin)]


def cmd_cotas():
    import cdsapi
    import xarray as xr
    c = cdsapi.Client(quiet=True, progress=False)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / "z.nc"
        req = {"product_type": ["reanalysis"], "variable": ["geopotential", "land_sea_mask"], "year": ["2020"],
               "month": ["01"], "day": ["01"], "time": ["00:00"], "area": area(), "data_format": "netcdf",
               "download_format": "unarchived"}
        c.retrieve("reanalysis-era5-single-levels", req, str(t))
        body = t.read_bytes()
        with gzip.GzipFile(DATA / "era5_invariantes_07.nc.gz", "wb", mtime=0) as g:
            g.write(body)
        res = {"study": "07 (fase 0)", "AREA": req["area"], "peticion": req,
               "sha256_nc": hashlib.sha256(body).hexdigest(),
               "era5": _era5().cotas_from_dataset(xr.open_dataset(t), _era5().cells(RAW_E5))}
    COTAS.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"cotas de {len(res['era5'])} celdas")


def cmd_era5_build():
    path, n = _era5().ah.build_table(e506.PRODUCT, raw_dir=RAW_E5, out_path=OUT_E5, points=CATALOGO,
                                  cotas=e506.ah.load_cotas(e506.PRODUCT, COTAS))
    print(f"{path}: {n} filas")


def cmd_terreno():
    """terreno.py del 06 sin cambios (Copernicus DEM GLO-30 + costa de Natural Earth), con las rutas del 07. Sin PM."""
    t = _load("terreno", S06 / "terreno.py")
    t.HERE, t.CATALOGO = HERE, CATALOGO
    t.OUT, t.OUT_MANIFEST = DATA / "terreno.csv", DATA / "terreno.manifest.json"
    t.cmd_calcular()


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("catalogo")
    sub.add_parser("terreno")
    e = sub.add_parser("era5")
    e.add_argument("accion", choices=["fetch", "pendientes", "cotas", "build"])
    e.add_argument("--workers", type=int, default=4)
    e.add_argument("--max-minutes", type=float)
    for name in ("pendientes", "lista"):
        s = sub.add_parser(name)
        s.add_argument("--fuente", choices=list(RAWS), default="om")
    k = sub.add_parser("empaquetar")
    k.add_argument("--fuente", choices=list(RAWS), default="om")
    k.add_argument("--antes", required=True)
    k.add_argument("--tar", required=True)
    k.add_argument("--asset", required=True)
    c = sub.add_parser("comprobar")
    c.add_argument("--dir", required=True)
    c.add_argument("--prefijo", default="")
    a = p.parse_args(argv)

    if a.cmd == "catalogo":
        cmd_catalogo()
    elif a.cmd == "terreno":
        cmd_terreno()
    elif a.cmd == "era5":
        _era5()
        if a.accion == "fetch":
            fails = e506.fetch(raw_dir=RAW_E5, catalog=CATALOGO, workers=a.workers, max_minutes=a.max_minutes)
            if fails:
                print(f"{len(fails)} fallidas: se reintentan en la proxima ejecucion", file=sys.stderr)
        elif a.accion == "pendientes":
            print(len(e506.pending(RAW_E5, CATALOGO)))
        elif a.accion == "cotas":
            cmd_cotas()
        else:
            cmd_era5_build()
    elif a.cmd == "pendientes":
        _era5()
        print(len(e506.pending(RAW_E5, CATALOGO)) if a.fuente == "e5"
              else len(des06.pending(RAW_OM, CATALOGO)))
    elif a.cmd == "lista":
        raw = RAWS[a.fuente]
        print("\n".join(des06.present_files(raw)) if raw.exists() else "")
    elif a.cmd == "empaquetar":
        before = Path(a.antes).read_text(encoding="utf-8").split() if Path(a.antes).exists() else []
        print(des06.package(before, Path(a.tar), a.asset, raw_dir=RAWS[a.fuente], assets_csv=ASSETS))
    else:
        errs = des06.check_assets(a.dir, assets_csv=ASSETS, prefix=a.prefijo)
        for x in errs:
            print(x, file=sys.stderr)
        return 1 if errs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
