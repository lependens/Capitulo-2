"""Linea de comandos: backfill historico, captura diaria de prevision y construccion de tablas.

Uso (desde la raiz del repo):
    PYTHONPATH=src python -m openmeteo_et0 backfill --product archive --start 2020-01-01 --end 2025-12-31
    PYTHONPATH=src python -m openmeteo_et0 daily-forecast
    PYTHONPATH=src python -m openmeteo_et0 build-processed --product archive
    PYTHONPATH=src python -m openmeteo_et0 verify
"""

import argparse
import sys
import time
from zoneinfo import ZoneInfo
from datetime import date, datetime, timezone

from . import client, normalize, store
from .stations import load_stations


def year_chunks(start: str, end: str):
    s, e = date.fromisoformat(start), date.fromisoformat(end)
    if e < s:
        raise ValueError("end anterior a start")
    out = []
    for y in range(s.year, e.year + 1):
        a = max(s, date(y, 1, 1))
        b = min(e, date(y, 12, 31))
        out.append((a.isoformat(), b.isoformat()))
    return out


def _codes(arg):
    return [c.strip() for c in arg.split(",") if c.strip()] if arg else None


class BudgetExhausted(Exception):
    pass


def run_backfill(product, start, end, codes=None, force=False, models=None,
                 pause=1.0, raw_dir=store.RAW_DIR, fetcher=client.fetch, sleep=time.sleep,
                 stations_csv=None, max_weight=None, hourly_weight=None, clock=time.monotonic):
    """Descarga por estacion y anio. Con max_weight se para (sin error) al agotar el presupuesto de
    llamadas ponderadas de Open-Meteo; con hourly_weight se reparte en el tiempo para no pasar el limite
    por hora. Las estaciones con fecha de alta/baja en el CSV solo piden los anios en que existian."""
    failures = []
    used = 0.0
    t0, used_window = clock(), 0.0
    stations = load_stations(stations_csv, codes=codes) if stations_csv else load_stations(codes=codes)
    try:
        for st in stations:
            for a, b in year_chunks(start, end):
                tag = f"{a}_{b}"
                if (st.active_from and b < st.active_from) or (st.active_to and a > st.active_to):
                    continue  # la estacion no existia ese anio
                if not force and store.already_fetched(product, st.code, tag, raw_dir):
                    print(f"= {product} {st.code} {tag}: ya descargado")
                    continue
                params = client.build_params(product, st, start=a, end=b, models=models)
                url = client.build_url(product, params)
                w = client.call_weight(params)
                if max_weight is not None and used + w > max_weight:
                    raise BudgetExhausted
                if hourly_weight is not None:
                    if clock() - t0 >= 3600:
                        t0, used_window = clock(), 0.0
                    if used_window + w > hourly_weight:
                        wait = 3600 - (clock() - t0) + 5
                        print(f"... limite horario: espera {wait:.0f} s")
                        sleep(wait)
                        t0, used_window = clock(), 0.0
                used += w
                used_window += w
                try:
                    body = fetcher(url)
                    store.save_raw(product, st.code, tag, url, body, raw_dir)
                    print(f"+ {product} {st.code} {tag}: {len(body)} bytes (peso {w:.1f}, acumulado {used:.0f})")
                except Exception as e:  # sigue con el resto y falla al final
                    failures.append(f"{st.code} {tag}: {e}")
                    print(f"! {product} {st.code} {tag}: {e}", file=sys.stderr)
                sleep(pause)
    except BudgetExhausted:
        print(f"Presupuesto agotado ({used:.0f} de {max_weight:g} llamadas ponderadas): sigue en la proxima ejecucion")
    return failures


MADRID = ZoneInfo("Europe/Madrid")


def emission_tag(t_utc):
    """Fecha de emision = fecha LOCAL de Madrid del instante de la peticion (adenda 4.1 del 04; auditoria 12, A1).

    Hasta el 2026-12-31 era la fecha UTC; las 288 capturas anteriores tienen las dos iguales (comprobado en la
    auditoria), asi que el cambio no altera ninguna emision ya guardada.
    """
    return t_utc.astimezone(MADRID).strftime("%Y-%m-%d")


def run_daily_forecast(codes=None, pause=1.0, raw_dir=store.RAW_DIR, fetcher=client.fetch,
                       sleep=time.sleep, now=None):
    """Una captura `forecast` por estacion y dia local de Madrid. La hora y la fecha se toman al hacer cada peticion
    (no una vez al empezar el lote), para que un lote que cruce la medianoche no las mezcle. `now` (tests): instante
    fijo para todas las peticiones."""
    clock = (lambda: now) if now is not None else (lambda: datetime.now(timezone.utc))
    failures = []
    for st in load_stations(codes=codes):
        t = clock()
        tag = emission_tag(t)
        if store.already_fetched("forecast", st.code, tag, raw_dir):
            print(f"= forecast {st.code} {tag}: ya capturado hoy")
            continue
        params = client.build_params("forecast", st)
        url = client.build_url("forecast", params)
        try:
            body = fetcher(url)
            store.save_raw("forecast", st.code, tag, url, body, raw_dir, now=t)
            print(f"+ forecast {st.code} {tag}: {len(body)} bytes")
        except Exception as e:
            failures.append(f"{st.code} {tag}: {e}")
            print(f"! forecast {st.code} {tag}: {e}", file=sys.stderr)
        sleep(pause)
    return failures


def main(argv=None):
    p = argparse.ArgumentParser(prog="openmeteo_et0")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("backfill", help="descarga historica por estacion y anio")
    b.add_argument("--product", choices=["archive", "archive_lluvia", "archive_era5s", "historical_forecast",
                                        "previous_runs", "previous_runs_ifs025"], required=True)
    b.add_argument("--start", required=True)
    b.add_argument("--end", required=True)
    b.add_argument("--stations", help="codigos separados por comas (por defecto, todas)")
    b.add_argument("--models", help="parametro models de Open-Meteo (opcional)")
    b.add_argument("--force", action="store_true", help="vuelve a pedir aunque ya exista (se guarda como captura nueva)")
    b.add_argument("--stations-csv", help="catalogo alternativo (por defecto config/stations.csv)")
    b.add_argument("--raw-dir", help="carpeta de crudos alternativa (por defecto data/raw)")
    b.add_argument("--max-weight", type=float, help="presupuesto de llamadas ponderadas de Open-Meteo en esta ejecucion")
    b.add_argument("--hourly-weight", type=float, help="maximo de llamadas ponderadas por hora")
    b.add_argument("--pause", type=float, default=1.0, help="pausa entre peticiones (s)")

    d = sub.add_parser("daily-forecast", help="captura la prevision de hoy (16 dias)")
    d.add_argument("--stations")

    t = sub.add_parser("build-processed", help="construye data/processed/*.csv desde las respuestas crudas")
    t.add_argument("--product", choices=["archive", "archive_lluvia", "archive_era5s", "historical_forecast", "forecast",
                                     "ecmwf_ifs", "previous_runs", "previous_runs_ifs025"],
                   required=True)
    t.add_argument("--raw-dir", help="carpeta de crudos alternativa")
    t.add_argument("--out-dir", help="carpeta de salida alternativa")

    v = sub.add_parser("verify", help="comprueba hashes de data/raw")
    v.add_argument("--raw-dir", help="carpeta de crudos alternativa")

    a = p.parse_args(argv)
    if a.cmd == "backfill":
        from pathlib import Path
        fails = run_backfill(a.product, a.start, a.end, _codes(a.stations), a.force, a.models, pause=a.pause,
                             raw_dir=Path(a.raw_dir) if a.raw_dir else store.RAW_DIR,
                             stations_csv=Path(a.stations_csv) if a.stations_csv else None,
                             max_weight=a.max_weight, hourly_weight=a.hourly_weight)
    elif a.cmd == "daily-forecast":
        fails = run_daily_forecast(_codes(a.stations))
    elif a.cmd == "build-processed":
        from pathlib import Path
        kw = {}
        if a.raw_dir:
            kw["raw_dir"] = Path(a.raw_dir)
        if a.out_dir:
            kw["out_dir"] = Path(a.out_dir)
        path, n = normalize.build_processed(a.product, **kw)
        print(f"{path}: {n} filas")
        return 0
    else:
        from pathlib import Path
        errs = store.verify(Path(a.raw_dir)) if a.raw_dir else store.verify()
        for e in errs:
            print(e, file=sys.stderr)
        print("OK" if not errs else f"{len(errs)} errores")
        return 1 if errs else 0

    if fails:
        print(f"{len(fails)} descargas fallidas:", *fails, sep="\n  ", file=sys.stderr)
        return 1
    return 0
