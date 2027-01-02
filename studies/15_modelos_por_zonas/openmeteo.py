"""Estudio 15, adenda 2 (thresholds_v15_2.json): Open-Meteo archive 2017-2019 de las 56 de la C. Valenciana.

    python studies/15_modelos_por_zonas/openmeteo.py catalogo        data/catalogo_descarga_cv.csv (del 10)
    python studies/15_modelos_por_zonas/openmeteo.py args            opciones del backfill
    python studies/15_modelos_por_zonas/openmeteo.py pendientes      trozos estacion-anio que faltan
    python studies/15_modelos_por_zonas/openmeteo.py presupuesto     llamadas ponderadas que se pueden pedir ahora
    python studies/15_modelos_por_zonas/openmeteo.py lista | verificar --antes L | empaquetar --antes L --tar T --asset N
    python studies/15_modelos_por_zonas/openmeteo.py comprobar --dir D      SHA256 de los .tar de datos-15-om
    python studies/15_modelos_por_zonas/openmeteo.py modelo --dir10 D10     mismo modelo de datos que el 10

La peticion es la del 10 (client.build_params "archive" con su catalogo); solo cambian las fechas. Se quitan del
catalogo las fechas de alta y baja: hacen falta los tres anios de las 56, y es reanalisis.
Cupo: 9.000 ponderadas por dia UTC entre TODO (web ~1.660, mas lo que conste en cualquier manifiesto de hoy), 2.000 por
hora y 3.500 de esta descarga por dia. Los estudios 10 y 11 descuentan lo de aqui (openmeteo.py del 10).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
RAW = DATA / "raw_om"
ASSETS = DATA / "assets_openmeteo.csv"
CATALOGO = DATA / "catalogo_descarga_cv.csv"
CATALOGO_10 = ROOT / "studies/10_mas_regiones/data/catalogo_descarga.csv"
PRODUCTO = "archive"
PERIODO = ("2017-01-01", "2019-12-31")
TOPE_DIA, WEB, POR_HORA, TOPE_PROPIO = 9000, 1660, 2000, 3500


def _load(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


def _d4():
    """Copia propia de datos064.py del 06.4, con las fechas de esta descarga."""
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    d4 = _load("e15_datos064", ROOT / "studies/06_4_prevision_peninsula/datos064.py")
    d4.PERIODOS = {PRODUCTO: PERIODO}
    return d4


def filas_catalogo(origen=CATALOGO_10):
    with open(origen, newline="", encoding="utf-8") as f:
        return [{**r, "fecha_instalacion": "", "fecha_baja": ""} for r in csv.DictReader(f)]


def cmd_catalogo():
    filas = filas_catalogo()
    DATA.mkdir(exist_ok=True)
    with open(CATALOGO, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    print(len(filas))


def pendientes(raw=RAW):
    return _d4().pendientes(PRODUCTO, raw_dir=raw, estaciones=CATALOGO)


def manifiestos(root=ROOT):
    """Todas las carpetas de crudos con manifiesto: descargas de estudios y capturas."""
    return sorted({p.parent for g in ("data/raw*/manifest.csv", "studies/*/data/raw*/manifest.csv")
                   for p in root.glob(g)})


def presupuesto(now=None, raw=RAW, otros=None):
    d4 = _d4()
    now = now or datetime.now(timezone.utc)
    dia = now.strftime("%Y-%m-%d")
    otros = [d for d in (manifiestos() if otros is None else otros) if Path(d).resolve() != Path(raw).resolve()]
    ajeno = WEB + sum(_gasto(d, dia) for d in otros)
    tope = min(TOPE_DIA - ajeno, TOPE_PROPIO)                  # d4.presupuesto resta lo de hoy de raw
    return d4.presupuesto(tope, POR_HORA, now=now, raw_dir=raw)


def _gasto(raw, dia):
    """Ponderadas de Open-Meteo pedidas ese dia (UTC) segun el manifiesto de una carpeta."""
    sys.path.insert(0, str(ROOT / "src"))
    from openmeteo_et0 import client, store
    total = 0.0
    for r in store.read_manifest(Path(raw)):
        u = urlparse(r.get("url", ""))
        if r.get("fetched_at_utc", "")[:10] == dia and (u.hostname or "").endswith("open-meteo.com"):
            total += client.call_weight({k: v[0] for k, v in parse_qs(u.query).items()})
    return total


def respuestas(raw):
    """{estacion: (parametros sin fechas, metadatos de la respuesta)} de la primera peticion archive de cada una."""
    sys.path.insert(0, str(ROOT / "src"))
    from openmeteo_et0 import store
    out = {}
    for r in store.read_manifest(Path(raw)):
        if r["product"] != PRODUCTO or r["station_code"] in out:
            continue
        q = {k: v[0] for k, v in parse_qs(urlparse(r["url"]).query).items() if k not in ("start_date", "end_date")}
        ficheros = sorted((Path(raw) / PRODUCTO / r["station_code"]).glob(f"{r['tag']}*.gz"))
        d = json.loads(gzip.decompress(ficheros[-1].read_bytes()))
        meta = {k: d.get(k) for k in ("latitude", "longitude", "elevation", "timezone", "utc_offset_seconds",
                                      "daily_units", "hourly_units")}
        out[r["station_code"]] = (q, meta)
    return out


def comparar_modelo(nuevas, del10):
    """Diferencias entre las dos tandas, estacion a estacion."""
    difs = []
    for s, (q, meta) in sorted(nuevas.items()):
        if s not in del10:
            difs.append(f"{s}: el 10 no la tiene")
            continue
        q10, meta10 = del10[s]
        difs += [f"{s}: parametro {k}" for k in sorted(set(q) | set(q10)) if q.get(k) != q10.get(k)]
        difs += [f"{s}: respuesta {k}: {meta[k]} frente a {meta10.get(k)}" for k in meta if meta[k] != meta10.get(k)]
    return difs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("catalogo", "args", "pendientes", "presupuesto", "lista"):
        sub.add_parser(n)
    sub.add_parser("verificar").add_argument("--antes", required=True)
    e = sub.add_parser("empaquetar")
    for x in ("--antes", "--tar", "--asset"):
        e.add_argument(x, required=True)
    sub.add_parser("comprobar").add_argument("--dir", required=True)
    m = sub.add_parser("modelo")
    m.add_argument("--dir10", required=True, help="crudos del 10 extraidos de datos-10-om, con su manifest.csv")
    m.add_argument("--dir15", default=str(RAW))
    a = ap.parse_args(argv)
    antes = Path(a.antes).read_text(encoding="utf-8").split() if getattr(a, "antes", None) else []
    if a.cmd == "catalogo":
        cmd_catalogo()
    elif a.cmd == "args":
        print(f"--product {PRODUCTO} --start {PERIODO[0]} --end {PERIODO[1]} "
              f"--stations-csv {CATALOGO.relative_to(ROOT).as_posix()}")
    elif a.cmd == "pendientes":
        print(len(pendientes()))
    elif a.cmd == "presupuesto":
        print(presupuesto())
    elif a.cmd == "lista":
        print("\n".join(_d4()._descarga06().present_files(RAW)) if RAW.exists() else "")
    elif a.cmd == "empaquetar":
        print(_d4()._descarga06().package(antes, Path(a.tar), a.asset, raw_dir=RAW, assets_csv=ASSETS))
    elif a.cmd == "modelo":
        nuevas, del10 = respuestas(a.dir15), respuestas(a.dir10)
        difs = comparar_modelo(nuevas, del10)
        print(*difs, f"{len(nuevas)} estaciones comparadas, {len(difs)} diferencias", sep="\n")
        return 1 if difs or len(nuevas) != 56 else 0
    else:
        d4 = _d4()
        errs = d4.verificar_nuevos(antes, RAW) if a.cmd == "verificar" else \
            d4._descarga06().check_assets(a.dir, assets_csv=ASSETS)
        print(*errs, f"{len(errs)} errores", sep="\n")
        return 1 if errs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
