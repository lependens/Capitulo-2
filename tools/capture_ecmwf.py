"""Captura de la prevision de ECMWF (datos abiertos, IFS 0.25 grados) en los puntos de las estaciones.

Por que: es una fuente con licencia CC-BY-4.0 (uso comercial permitido citando a ECMWF), a diferencia
de la API gratuita de Open-Meteo. La serie de previsiones tal como se emitieron no se puede
reconstruir despues, y el estudio 04 la necesita.

Que guarda: por estacion y emision, los 4 puntos de rejilla mas cercanos (valor, lat, lon, distancia)
de cada variable y paso, en data/raw/ecmwf_ifs/<estacion>/<fecha>_<hora>z__<sello>.json.gz, con el mismo
manifiesto que el resto de capturas. No se guardan los campos globales (centenares de MB).

Requisitos (solo en el workflow, no en el nucleo del paquete): ecmwf-opendata y eccodes.

Uso:
    PYTHONPATH=src python tools/capture_ecmwf.py            # ultima emision disponible (00z o 12z)
    PYTHONPATH=src python tools/capture_ecmwf.py --time 0   # ultima emision de las 00z
    # estudio 06.4: 126 estaciones de Andalucia y Extremadura, crudos fuera de git (release datos-06-4)
    PYTHONPATH=src python tools/capture_ecmwf.py --stations-csv studies/06_4_prevision_peninsula/data/estaciones_064.csv \
        --raw-dir studies/06_4_prevision_peninsula/data/raw_ecmwf
    # ademas de la ultima emision, la anterior si falta y salio hace 24 h o menos (varios intentos al dia)
    PYTHONPATH=src python tools/capture_ecmwf.py --max-edad-h 24 --reintentos 3
"""

import argparse
import json
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openmeteo_et0 import store  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

PRODUCT = "ecmwf_ifs"
SOURCE = "ecmwf"
# Variables instantaneas y acumuladas de la emision HRES de datos abiertos.
# 2t, 2d: temperatura y punto de rocio a 2 m (K); 10u, 10v: viento a 10 m (m/s);
# ssrd: radiacion solar descendente acumulada desde el paso 0 (J/m2); tp: precipitacion acumulada (m).
PARAMS = ["2t", "2d", "10u", "10v", "ssrd", "tp"]
# Cada 3 h hasta 144 h y cada 6 h hasta 240 h.
STEPS = list(range(0, 145, 3)) + list(range(150, 241, 6))
LICENSE_NOTE = "Fuente: ECMWF, datos abiertos en tiempo real, licencia CC-BY-4.0"


def empty_payload(station):
    return {"station_code": station.code, "latitude": station.latitude, "longitude": station.longitude, "fields": {}}


def add_points(payload, name, step, points):
    """Anade los vecinos de rejilla de una variable y un paso. points: dicts con lat, lon, value, distance."""
    payload["fields"].setdefault(name, {})[str(step)] = [
        {"lat": p["lat"], "lon": p["lon"], "value": p["value"], "distance_km": p["distance"]} for p in points
    ]


def emisiones_pendientes(latest, now, max_edad_h, done, codes):
    """Emisiones 00z/12z ya publicadas (<= latest), de max_edad_h horas o menos, a las que les falta alguna estacion.

    Primero la mas antigua, que es la que antes deja de contar. La edad se mide desde la hora nominal. Lo que ya esta
    en el manifiesto (done: pares estacion, etiqueta) no se vuelve a pedir.
    """
    out, run = [], latest
    while now - run <= timedelta(hours=max_edad_h):
        if any((c, tag_of(run)) not in done for c in codes):
            out.append(run)
        run -= timedelta(hours=12)
    return out[::-1]


def tag_of(run):
    return f"{run:%Y-%m-%d}_{run:%H}z"


def _retrieve(client, run, target, req, reintentos, pausa=60):
    """Descarga una emision; si la conexion se corta, empieza de nuevo hasta agotar los reintentos."""
    for i in range(reintentos + 1):
        try:
            return client.retrieve(date=run.strftime("%Y-%m-%d"), time=run.hour, target=str(target),
                                   **{k: v for k, v in req.items() if k != "time"})
        except Exception as e:  # noqa: BLE001 - cortes de red de varias bibliotecas (requests, multiurl)
            if i == reintentos:
                raise
            print(f"! {tag_of(run)}: {type(e).__name__}; reintento {i + 1} de {reintentos}", file=sys.stderr)
            time.sleep(pausa)


def _nearest(gid, lat, lon):
    import eccodes

    res = eccodes.codes_grib_find_nearest(gid, lat, lon, is_lsm=False, npoints=4)
    return [{"lat": r.lat, "lon": r.lon, "value": r.value, "distance": r.distance} for r in res]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--time", type=int, choices=[0, 12], default=None, help="hora de la emision (0 o 12); por defecto la ultima")
    ap.add_argument("--stations", nargs="*", default=None)
    ap.add_argument("--resol", choices=["0p25", "0p1"], default="0p25",
                    help="rejilla: 0p25 (serie historica) o 0p1 (desde el 20-10-2026, misma prevision de ~9 km, L26)")
    ap.add_argument("--stations-csv", type=Path, default=None, help="catalogo de estaciones (por defecto config/stations.csv)")
    ap.add_argument("--raw-dir", type=Path, default=store.RAW_DIR, help="directorio de crudos y manifiesto")
    ap.add_argument("--max-edad-h", type=float, default=None,
                    help="ademas de la ultima, las emisiones 00z/12z que falten con esta edad como mucho (h)")
    ap.add_argument("--reintentos", type=int, default=0, help="reintentos de la descarga si se corta la conexion")
    a = ap.parse_args(argv)

    from ecmwf.opendata import Client

    product = PRODUCT if a.resol == "0p25" else f"{PRODUCT}_0p1"
    grid = "0.25deg" if a.resol == "0p25" else "0.1deg"
    client = Client(source=SOURCE, resol=a.resol)
    req = dict(type="fc", stream="oper", step=STEPS, param=PARAMS)
    if a.time is not None:
        req["time"] = a.time
    latest = client.latest(**{k: v for k, v in req.items() if k in ("type", "stream", "time", "param", "step")})
    stations = load_stations(a.stations_csv, codes=a.stations) if a.stations_csv else load_stations(codes=a.stations)
    done = {(r["station_code"], r["tag"]) for r in store.read_manifest(a.raw_dir) if r["product"] == product}
    if a.max_edad_h is None:
        runs = [latest] if any((s.code, tag_of(latest)) not in done for s in stations) else []
    else:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        runs = emisiones_pendientes(latest.replace(tzinfo=None), now, a.max_edad_h, done, [s.code for s in stations])
    if not runs:
        print(f"= {tag_of(latest)}: ya capturada")
        return 0

    fails = 0
    for run in runs:  # cada emision es independiente: si una falla, se intenta la otra
        try:
            fails += _capture_run(client, run, req, stations, done, product, grid, a)
        except Exception as e:  # noqa: BLE001
            if len(runs) == 1:
                raise
            print(f"! {tag_of(run)}: {type(e).__name__}: {e}", file=sys.stderr)
            fails += 1
    return 1 if fails else 0


def _capture_run(client, run, req, stations, done, product, grid, a):
    """Descarga y guarda una emision en todas las estaciones. Devuelve cuantas estaciones quedaron sin campos."""
    tag = tag_of(run)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "fc.grib2"
        _retrieve(client, run, target, req, a.reintentos)
        fields = _collect(target, stations)

    url = f"ecmwf-opendata source={SOURCE} resol={a.resol} stream=oper type=fc run={tag} params={','.join(PARAMS)}"
    fails = 0
    for code, payload in fields.items():
        if (code, tag) in done:  # ya guardada en una ejecucion anterior que se corto
            continue
        payload.update({"run": tag, "license": LICENSE_NOTE, "grid": grid, "params": PARAMS})
        if not payload["fields"]:
            print(f"! {code} {tag}: sin campos", file=sys.stderr)
            fails += 1
            continue
        body = json.dumps(payload, sort_keys=True).encode("utf-8")
        store.save_raw(product, code, tag, url, body, raw_dir=a.raw_dir)
        print(f"+ {product} {code} {tag}: {len(body)} bytes")
    return fails


def _collect(path, stations):
    """Lee el GRIB una vez y extrae los vecinos de cada estacion antes de liberar cada mensaje."""
    import eccodes

    out = {s.code: empty_payload(s) for s in stations}
    with open(path, "rb") as f:
        while True:
            gid = eccodes.codes_grib_new_from_file(f)
            if gid is None:
                break
            try:
                name = eccodes.codes_get(gid, "shortName")
                step = int(eccodes.codes_get(gid, "step"))
                for s in stations:
                    add_points(out[s.code], name, step, _nearest(gid, s.latitude, s.longitude))
            finally:
                eccodes.codes_release(gid)
    return out


if __name__ == "__main__":
    sys.exit(main())
