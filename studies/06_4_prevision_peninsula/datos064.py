"""Estudio 06.4: estaciones y crudos fuera de git (assets de la release `datos-06-4`).

Los crudos viven en data/raw_ecmwf/ (captura ECMWF abierta, fase B) y data/raw_om/ (previous runs de Open-Meteo,
fase A) dentro del runner y se suben como un .tar por ejecucion a la release; en git solo quedan los manifiestos
(URL, fecha de consulta y SHA256 de cada respuesta) y data/assets.csv (SHA256 de cada .tar). Reutiliza el
empaquetado del 06 (studies/06_andalucia_extremadura/descarga.py) importandolo.

    pendientes --producto P        trozos estacion-anio que faltan de previous runs (0 = completo)
    peso --producto P              llamadas ponderadas de Open-Meteo que faltan (formula de client.call_weight)
    presupuesto --tope N --por-hora H   ponderadas que quedan hoy (dia UTC) sin pasar de N ni de medianoche
    estaciones                     regenera data/estaciones_064.csv (126 de la lista limpia del 06.1)
    lista --fuente ecmwf|om        ficheros crudos presentes (para --antes)
    empaquetar --fuente ecmwf|om --antes LISTA --tar SALIDA --asset NOMBRE
    verificar --fuente ecmwf|om --antes LISTA   hash de los crudos nuevos contra el manifiesto (los de otros dias
                                   no estan en el runner, solo en la release)
    comprobar --dir DIR [--prefijo P]
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
ESTACIONES = DATA / "estaciones_064.csv"
ASSETS = DATA / "assets.csv"
RAWS = {"ecmwf": DATA / "raw_ecmwf", "om": DATA / "raw_om"}
CAT06 = ROOT / "studies/06_andalucia_extremadura/data/catalogo_descarga.csv"
LIMPIEZA = ROOT / "studies/06_1_limpieza_hgb/data/limpieza.csv"
REGIONES = {"Andalucia", "Extremadura"}  # nunca CLM, Murcia, Galicia ni Baleares
# Previous runs (thresholds_estudio_06_4.json, datos.prevision): desde que hay datos hasta el fin de la referencia.
PERIODOS = {"previous_runs": ("2024-01-20", "2026-10-31"), "previous_runs_ifs025": ("2024-03-07", "2026-10-31")}


def _descarga06():
    key = "estudio06_descarga"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, ROOT / "studies/06_andalucia_extremadura/descarga.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


def lista_limpia(limpieza=LIMPIEZA):
    with open(limpieza, newline="", encoding="utf-8") as f:
        return sorted(r["station_code"] for r in csv.DictReader(f) if r["excluida"].strip().lower() != "true")


def trozos(producto, estaciones=ESTACIONES):
    """[(estacion, inicio, fin)] esperados, con la misma regla de altas y bajas que cli.run_backfill."""
    sys.path.insert(0, str(ROOT / "src"))
    from openmeteo_et0 import cli
    from openmeteo_et0.stations import load_stations
    start, end = PERIODOS[producto]
    out = []
    for st in load_stations(estaciones):
        for a, b in cli.year_chunks(start, end):
            if (st.active_from and b < st.active_from) or (st.active_to and a > st.active_to):
                continue
            out.append((st, a, b))
    return out


def pendientes(producto, raw_dir=RAWS["om"], estaciones=ESTACIONES):
    from openmeteo_et0 import store
    done = {(r["station_code"], r["tag"]) for r in store.read_manifest(raw_dir) if r["product"] == producto}
    return [(st, a, b) for st, a, b in trozos(producto, estaciones) if (st.code, f"{a}_{b}") not in done]


def peso(chunks, producto):
    from openmeteo_et0 import client
    return sum(client.call_weight(client.build_params(producto, st, start=a, end=b)) for st, a, b in chunks)


def gastado_por_dia(raw_dir=RAWS["om"]):
    """Llamadas ponderadas por dia UTC de fetched_at_utc, con la misma formula que client.call_weight."""
    from urllib.parse import parse_qs, urlparse
    from openmeteo_et0 import client, store
    out = {}
    for r in store.read_manifest(raw_dir):
        q = {k: v[0] for k, v in parse_qs(urlparse(r["url"]).query).items()}
        day = r["fetched_at_utc"][:10]
        out[day] = out.get(day, 0.0) + client.call_weight(q)
    return out


def presupuesto(tope, por_hora, now=None, raw_dir=RAWS["om"]):
    """Lo que se puede gastar hoy: tope diario menos lo ya gastado hoy, y sin pasar de las 24:00 UTC."""
    from datetime import datetime, timezone
    now = now or datetime.now(timezone.utc)
    usado = gastado_por_dia(raw_dir).get(now.strftime("%Y-%m-%d"), 0.0)
    horas = 24 - now.hour - now.minute / 60 - 0.25  # margen de 15 min
    return max(0, int(min(tope - usado, horas * por_hora * 0.9)))


def verificar_nuevos(before, raw_dir):
    """Errores de los crudos presentes que no estaban en before: sin fila en el manifiesto o con otro hash."""
    import hashlib
    from openmeteo_et0 import store
    filas = {r["file"]: r["sha256_response"] for r in store.read_manifest(raw_dir)}
    errs = []
    for f in _descarga06().present_files(raw_dir):
        if f in set(before):
            continue
        if f not in filas:
            errs.append(f"sin fila en el manifiesto {f}")
        elif hashlib.sha256(store.load_raw(f, raw_dir)).hexdigest() != filas[f]:
            errs.append(f"hash distinto {f}")
    return errs


def build_estaciones(cat=CAT06, limpieza=LIMPIEZA, out=ESTACIONES):
    keep = set(lista_limpia(limpieza))
    with open(cat, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames
        rows = [r for r in rd if r["station_code"] in keep]
    assert {r["region"] for r in rows} <= REGIONES
    assert len(rows) == len(keep), "faltan estaciones de la lista limpia en el catalogo del 06"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["station_code"]))
    return len(rows)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("estaciones")
    pr = sub.add_parser("presupuesto")
    pr.add_argument("--tope", type=float, required=True)
    pr.add_argument("--por-hora", type=float, required=True)
    for name in ("pendientes", "peso"):
        q = sub.add_parser(name)
        q.add_argument("--producto", choices=sorted(PERIODOS), required=True)
    li = sub.add_parser("lista")
    li.add_argument("--fuente", choices=sorted(RAWS), required=True)
    e = sub.add_parser("empaquetar")
    e.add_argument("--fuente", choices=sorted(RAWS), required=True)
    e.add_argument("--antes", required=True)
    e.add_argument("--tar", required=True)
    e.add_argument("--asset", required=True)
    ve = sub.add_parser("verificar")
    ve.add_argument("--fuente", choices=sorted(RAWS), required=True)
    ve.add_argument("--antes", required=True)
    c = sub.add_parser("comprobar")
    c.add_argument("--dir", required=True)
    c.add_argument("--prefijo", default="")
    a = p.parse_args(argv)
    d6 = _descarga06()
    if a.cmd == "estaciones":
        print(build_estaciones())
    elif a.cmd == "presupuesto":
        print(presupuesto(a.tope, a.por_hora))
    elif a.cmd == "pendientes":
        print(len(pendientes(a.producto)))
    elif a.cmd == "peso":
        print(round(peso(pendientes(a.producto), a.producto)))
    elif a.cmd == "lista":
        raw = RAWS[a.fuente]
        print("\n".join(d6.present_files(raw)) if raw.exists() else "")
    elif a.cmd == "verificar":
        before = Path(a.antes).read_text(encoding="utf-8").split() if Path(a.antes).exists() else []
        errs = verificar_nuevos(before, RAWS[a.fuente])
        for x in errs:
            print(x, file=sys.stderr)
        print("OK" if not errs else f"{len(errs)} errores")
        return 1 if errs else 0
    elif a.cmd == "empaquetar":
        before = Path(a.antes).read_text(encoding="utf-8").split() if Path(a.antes).exists() else []
        print(d6.package(before, Path(a.tar), a.asset, raw_dir=RAWS[a.fuente], assets_csv=ASSETS))
    else:
        errs = d6.check_assets(a.dir, assets_csv=ASSETS, prefix=a.prefijo)
        for x in errs:
            print(x, file=sys.stderr)
        return 1 if errs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
