"""Descarga de AgERA5 v2.0 (Copernicus C3S) como serie por punto, con crudo inmutable, manifiesto y SHA256.

Fuente: Copernicus Climate Change Service (C3S), "Agrometeorological indicators time-series from 1979 to present
derived from reanalysis" (AgERA5 v2.0), Climate Data Store, dataset `sis-agrometeorological-indicators-timeseries`,
licencia CC-BY 4.0, DOI 10.24381/f9c1f09d. Toda salida derivada debe citar esta fuente.

Que hace:
- `fetch`: por punto (y por tramo de anios si --chunk-years > 0) pide al CDS la serie diaria de las variables de
  config/thresholds_v3_4.json en CSV y guarda la respuesta tal cual (zip o csv) con store.save_raw:
  <raw-dir>/agera5/<punto>/<inicio>_<fin>__<sello>.<ext>.gz y una fila en <raw-dir>/manifest.csv. Idempotente: lo
  ya descargado se omite. Para el estudio 06 (cientos de puntos) se usa --points con otro catalogo y --raw-dir fuera
  de git; el manifiesto queda junto a los crudos.
- `build`: une los crudos en una tabla diaria (unidades del proyecto: grados C, MJ m-2, mm, hPa, m/s).
- `latency`: mide el retraso real de publicacion: ultimo dia que ofrece el formulario del CDS y ultimo dia con dato
  en una descarga de prueba de un punto, frente a la fecha de hoy. Se guarda en data/raw/agera5_latency/.

La clave: cdsapi la lee de las variables de entorno CDSAPI_URL y CDSAPI_KEY (en Actions, del secreto CDSAPI_KEY;
en el servidor, de ~/.cdsapirc). Este programa nunca la lee, la escribe ni la imprime.

Requisitos (solo para `fetch` y `latency`): pip install cdsapi.

Uso:
    PYTHONPATH=src python tools/fetch_agera5.py fetch --start 2004-01-01 --end 2026-10-31 [--stations IB01,IB02]
    PYTHONPATH=src python tools/fetch_agera5.py fetch ... --dry-run          # solo muestra las peticiones
    PYTHONPATH=src python tools/fetch_agera5.py build [--out data/processed/agera5.csv]
    PYTHONPATH=src python tools/fetch_agera5.py latency
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import tempfile
import time
import urllib.request
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from openmeteo_et0 import store  # noqa: E402
from openmeteo_et0.stations import STATIONS_CSV, load_stations  # noqa: E402

DATASET = "sis-agrometeorological-indicators-timeseries"
PRODUCT = "agera5"
LATENCY_PRODUCT = "agera5_latency"
DOI = "10.24381/f9c1f09d"
CITATION = ("Copernicus Climate Change Service (C3S): AgERA5 v2.0, Agrometeorological indicators time-series from "
            "1979 to present derived from reanalysis. Climate Data Store, CC-BY 4.0, DOI 10.24381/f9c1f09d")
CATALOGUE = f"https://cds.climate.copernicus.eu/api/catalogue/v1/collections/{DATASET}"

# Nombres de la API (formulario del CDS, consultado 2026-12-01) -> columna del proyecto, conversion de unidades.
# Orden y seleccion: config/thresholds_v3_4.json -> source.variables.
VARIABLES = {
    "reference_evapotranspiration": ("et0_ag_mm", "mm/dia", None),            # mm day-1
    "2m_temperature_24_hour_maximum": ("tmax_ag_c", "C", "K_to_C"),          # K
    "2m_temperature_24_hour_minimum": ("tmin_ag_c", "C", "K_to_C"),          # K
    "vapour_pressure_24_hour_mean": ("vp_ag_hpa", "hPa", None),              # hPa
    "10m_wind_speed_24_hour_mean": ("wind10_ag_ms", "m/s", None),            # m s-1
    "solar_radiation_flux": ("rs_ag_mj_m2", "MJ m-2 dia-1", "J_to_MJ"),      # J m-2 day-1
    "precipitation_flux": ("precip_ag_mm", "mm/dia", None),                  # mm day-1
}
# Producto agera5_hr (estudio 03.4.1, config/thresholds_v3_4_1.json -> source.new_variables): humedad relativa y lo
# necesario para la HR media de 24 h (presion de vapor del producto agera5 y temperatura media de este).
VARIABLES_HR = {
    "derived_2m_relative_humidity_24_hour_maximum": ("rhmax_ag_pct", "%", None),
    "derived_2m_relative_humidity_24_hour_minimum": ("rhmin_ag_pct", "%", None),
    "2m_temperature_24_hour_mean": ("tmean_ag_c", "C", "K_to_C"),                 # K
    "2m_dewpoint_temperature_24_hour_mean": ("tdew_ag_c", "C", "K_to_C"),         # K
    "vapour_pressure_deficit_at_maximum_temperature": ("vpd_tmax_ag_hpa", "hPa", None),
}
# Producto agera5_rh (estudio 03.4.2, config/thresholds_v3_4_2.json -> features.S0H): HR a hora fija local.
# Nombres de la API y columnas comprobados en la fase 0 (data/raw/probe_0342): Relative_Humidity_2m_06h, ...
VARIABLES_RH = {f"2m_relative_humidity_at_{h:02d}_00": (f"rh{h:02d}_ag_pct", "%", None) for h in (6, 9, 12, 15, 18)}
PRODUCTS = {"agera5": VARIABLES, "agera5_hr": VARIABLES_HR, "agera5_rh": VARIABLES_RH}
ALL_VARIABLES = {**VARIABLES, **VARIABLES_HR, **VARIABLES_RH}
OUT_COLS = [v[0] for v in VARIABLES.values()]
PROCESSED = ROOT / "data/processed/agera5.csv"


def processed_path(product):
    return ROOT / f"data/processed/{product}.csv"


# ---------------------------------------------------------------- peticiones
def build_request(lat, lon, start, end, variables=tuple(VARIABLES)):
    """Peticion de serie por punto (formato de los conjuntos *-timeseries del CDS)."""
    return {"variable": list(variables), "location": {"latitude": round(float(lat), 4),
                                                      "longitude": round(float(lon), 4)},
            "date": [f"{start}/{end}"], "data_format": "csv"}


def chunks(start, end, years=0):
    """Tramos [inicio, fin]; years=0 -> un solo tramo con todo el periodo."""
    s, e = date.fromisoformat(start), date.fromisoformat(end)
    if e < s:
        raise ValueError("end anterior a start")
    if years <= 0:
        return [(s.isoformat(), e.isoformat())]
    out, y = [], s.year
    while y <= e.year:
        a = max(s, date(y, 1, 1))
        b = min(e, date(y + years - 1, 12, 31))
        out.append((a.isoformat(), b.isoformat()))
        y += years
    return out


def describe(request):
    """Texto para el manifiesto y los logs: sin clave (la peticion no la contiene)."""
    return f"cds:{DATASET}?" + json.dumps(request, sort_keys=True, separators=(",", ":"))


def sniff_ext(body: bytes):
    if body[:4] == b"PK\x03\x04":
        return "zip"
    if body[:4] in (b"\x89HDF", b"CDF\x01", b"CDF\x02"):
        return "nc"
    return "csv"


def cds_retrieve(request):
    """Descarga con cdsapi y devuelve los bytes. La clave la toma cdsapi del entorno o de ~/.cdsapirc."""
    import cdsapi  # solo aqui: el resto del modulo (y los tests) no lo necesita

    c = cdsapi.Client(quiet=True, progress=False)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "agera5.bin"
        c.retrieve(DATASET, request, str(target))
        return target.read_bytes()


def run_fetch(start, end, codes=None, points=STATIONS_CSV, raw_dir=store.RAW_DIR, chunk_years=0, force=False,
              dry_run=False, retriever=cds_retrieve, pause=1.0, sleep=time.sleep, out=print, product=PRODUCT):
    variables = tuple(PRODUCTS[product])
    failures = []
    for st in load_stations(points, codes=codes):
        for a, b in chunks(start, end, chunk_years):
            tag = f"{a}_{b}"
            req = build_request(st.latitude, st.longitude, a, b, variables)
            if not force and store.already_fetched(product, st.code, tag, raw_dir):
                out(f"= {st.code} {tag}: ya descargado")
                continue
            if dry_run:
                out(f"? {st.code} {tag}: {json.dumps(req)}")
                continue
            try:
                body = retriever(req)
                p = store.save_raw(product, st.code, tag, describe(req), body, raw_dir, ext=sniff_ext(body))
                out(f"+ {st.code} {tag}: {len(body)} bytes -> {p.name}")
            except Exception as e:  # sigue con el resto y falla al final; el mensaje de cdsapi no lleva la clave
                failures.append(f"{st.code} {tag}: {type(e).__name__}: {e}")
                out(f"! {st.code} {tag}: {type(e).__name__}: {e}")
            sleep(pause)
    return failures


# ---------------------------------------------------------------- lectura de la respuesta
def _csv_texts(body: bytes):
    if sniff_ext(body) == "zip":
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            for n in sorted(z.namelist()):
                if n.lower().endswith(".csv"):
                    yield n, z.read(n).decode("utf-8-sig")
    elif sniff_ext(body) == "csv":
        yield "respuesta.csv", body.decode("utf-8-sig")
    else:
        raise ValueError("respuesta en NetCDF: pedir data_format=csv")


DATE_KEYS = ("date", "time", "valid_time", "day")
LAT_KEYS = ("latitude", "lat")
LON_KEYS = ("longitude", "lon")


# Nombres de columna que devuelve el CDS en CSV (comprobado 2026-12-01: valid_time, Wind_Speed_10m_Mean_24h,
# Temperature_Air_2m_Max_24h, Temperature_Air_2m_Min_24h, Precipitation_Flux, ReferenceET_PenmanMonteith_FAO56,
# Solar_Radiation_Flux, Vapour_Pressure_Mean_24h, latitude, longitude), normalizados en minusculas con "_".
ALIASES = {
    "reference_evapotranspiration": ["reference_evapotranspiration", "referenceet_penmanmonteith_fao56", "referenceet", "et0"],
    "2m_temperature_24_hour_maximum": ["temperature_air_2m_max_24h", "t2m_max", "tmax"],
    "2m_temperature_24_hour_minimum": ["temperature_air_2m_min_24h", "t2m_min", "tmin"],
    "vapour_pressure_24_hour_mean": ["vapour_pressure_mean", "vapour_pressure", "vp"],
    "10m_wind_speed_24_hour_mean": ["wind_speed_10m_mean", "ws10_mean", "wind_speed"],
    "solar_radiation_flux": ["solar_radiation_flux", "srf"],
    "precipitation_flux": ["precipitation_flux", "prec", "pr"],
    # producto agera5_hr: nombres previstos por la nomenclatura del CDS (Temperature_Air_2m_Mean_24h, ...)
    "derived_2m_relative_humidity_24_hour_maximum": ["relative_humidity_2m_max_24h", "relative_humidity_2m_max",
                                                     "relative_humidity_max", "rh_max", "rhmax"],
    "derived_2m_relative_humidity_24_hour_minimum": ["relative_humidity_2m_min_24h", "relative_humidity_2m_min",
                                                     "relative_humidity_min", "rh_min", "rhmin"],
    "2m_temperature_24_hour_mean": ["temperature_air_2m_mean_24h", "temperature_air_2m_mean", "t2m_mean", "tmean"],
    "2m_dewpoint_temperature_24_hour_mean": ["dew_point_temperature_2m_mean", "dew_point_temperature",
                                             "dewpoint_temperature", "temperature_dew_point", "dew_point", "dewpoint"],
    "vapour_pressure_deficit_at_maximum_temperature": ["vapour_pressure_deficit_at_maximum_temperature",
                                                       "vapour_pressure_deficit", "vpd"],
    **{f"2m_relative_humidity_at_{h:02d}_00": [f"relative_humidity_2m_{h:02d}h"] for h in (6, 9, 12, 15, 18)},
}


def _norm(s):
    return s.strip().lower().replace("-", "_").replace(" ", "_")


def _match_variable(col, variables=VARIABLES):
    """Columna del CSV -> nombre de la API, solo entre las variables del producto: nombre o alias exacto primero y,
    si no, el nombre o alias mas largo que contenga la columna."""
    c = _norm(col)
    for api in variables:
        if c == api or c in ALIASES.get(api, ()):
            return api
    best = None
    for api in variables:
        for a in (api, *ALIASES.get(api, ())):
            if (a == api or len(a) > 6) and a in c and (best is None or len(a) > best[0]):
                best = (len(a), api)
    return best[1] if best else None


def _var_from_filename(name, variables=VARIABLES):
    api = _match_variable(Path(name).stem, variables)
    return api


def _convert(api, value):
    if value is None or value == "" or value.lower() in ("nan", "--"):
        return None
    v = float(value)
    conv = ALL_VARIABLES[api][2]
    if conv == "K_to_C":
        return v - 273.15
    if conv == "J_to_MJ":
        return v / 1e6
    return v


def parse_response(body: bytes, product=PRODUCT):
    """Devuelve ({fecha: {columna: valor}}, {"grid_lat":..., "grid_lon":...}).

    Admite: un CSV ancho (una columna por variable), varios CSV (uno por variable, con la columna de valor con su
    nombre corto o largo) o CSV largos con columna 'variable' y 'value'. Si una columna de valor no se reconoce y el
    fichero es de una sola variable (por su nombre), se asigna a esa variable. Error si queda algo sin reconocer.
    """
    variables = PRODUCTS[product]
    rows, grid = {}, {}
    for name, text in _csv_texts(body):
        lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
        rd = csv.DictReader(lines)
        cols = rd.fieldnames or []
        low = {c.strip().lower(): c for c in cols}
        dcol = next((low[k] for k in DATE_KEYS if k in low), None)
        if dcol is None:
            raise ValueError(f"{name}: sin columna de fecha ({cols})")
        latc = next((low[k] for k in LAT_KEYS if k in low), None)
        lonc = next((low[k] for k in LON_KEYS if k in low), None)
        long_fmt = "variable" in low and "value" in low
        skip = {dcol, latc, lonc} | {c for c in cols if c.strip().lower() in ("x", "y", "crs", "spatial_ref",
                                                                                "station", "location", "point")}
        value_cols = [c for c in cols if c not in skip]
        file_var = _var_from_filename(name, variables)
        mapping = {}
        if not long_fmt:
            for c in value_cols:
                api = _match_variable(c, variables)
                if api is None and file_var and len(value_cols) == 1:
                    api = file_var
                if api is None:
                    raise ValueError(f"{name}: columna no reconocida {c!r} (columnas {cols})")
                mapping[c] = api
        for r in rd:
            d = r[dcol].strip()[:10]
            if latc and lonc and r.get(latc):
                grid.setdefault("grid_lat", float(r[latc]))
                grid.setdefault("grid_lon", float(r[lonc]))
            out = rows.setdefault(d, {})
            if long_fmt:
                api = _match_variable(r[low["variable"]], variables)
                if api is None:
                    raise ValueError(f"{name}: variable no reconocida {r[low['variable']]!r}")
                out[variables[api][0]] = _convert(api, r[low["value"]])
            else:
                for c, api in mapping.items():
                    out[variables[api][0]] = _convert(api, r[c])
    return rows, grid


def build_table(raw_dir=store.RAW_DIR, out_path=None, product=PRODUCT):
    """Une los crudos (ultima captura por punto y tramo) en una tabla diaria ordenada. Devuelve (ruta, filas)."""
    out_path = out_path or processed_path(product)
    out_cols = [v[0] for v in PRODUCTS[product].values()]
    latest = {}
    for r in store.read_manifest(raw_dir):
        if r["product"] == product:
            k = (r["station_code"], r["tag"])
            if k not in latest or r["fetched_at_utc"] > latest[k]["fetched_at_utc"]:
                latest[k] = r
    table = {}
    for (code, _tag), r in sorted(latest.items()):
        rows, grid = parse_response(store.load_raw(r["file"], raw_dir), product)
        for d, vals in rows.items():
            table[(code, d)] = {**vals, **grid, "fetched_at_utc": r["fetched_at_utc"]}
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["station_code", "date", *out_cols, "grid_lat", "grid_lon", "fetched_at_utc"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for (code, d) in sorted(table):
            v = table[(code, d)]
            w.writerow({"station_code": code, "date": d,
                        **{c: ("" if v.get(c) is None else round(v[c], 6)) for c in fields[2:-1]},
                        "fetched_at_utc": v["fetched_at_utc"]})
    return out_path, len(table)


# ---------------------------------------------------------------- retraso de publicacion
def catalogue_max_end(opener=urllib.request.urlopen):
    """Ultimo dia que ofrece el formulario publico del CDS (sin clave)."""
    with opener(CATALOGUE, timeout=60) as r:
        coll = json.load(r)
    form = next(l["href"] for l in coll["links"] if l.get("rel") == "form")
    with opener(form, timeout=60) as r:
        widgets = json.load(r)
    w = next(w for w in widgets if w.get("name") == "date")
    return w["details"]["maxEnd"]


def run_latency(today=None, code="IB04", points=STATIONS_CSV, raw_dir=store.RAW_DIR, retriever=cds_retrieve,
                max_end_fn=catalogue_max_end, window_days=60, out=print):
    """Pide los ultimos `window_days` dias hasta el maxEnd del formulario (ET0 y Tmax) en un punto y registra el
    ultimo dia con dato. Retraso = hoy - ultimo dia con dato. Guarda crudo y un resumen JSON."""
    today = today or datetime.now(timezone.utc).date()
    max_end = date.fromisoformat(max_end_fn())
    start = date.fromordinal(max_end.toordinal() - window_days)
    st = load_stations(points, codes=[code])[0]
    req = build_request(st.latitude, st.longitude, start.isoformat(), max_end.isoformat(),
                        ("reference_evapotranspiration", "2m_temperature_24_hour_maximum"))
    body = retriever(req)
    tag = f"probe_{today.isoformat()}"
    store.save_raw(LATENCY_PRODUCT, st.code, tag, describe(req), body, raw_dir, ext=sniff_ext(body))
    rows, _ = parse_response(body)
    with_data = sorted(d for d, v in rows.items() if v.get("et0_ag_mm") is not None)
    last = with_data[-1] if with_data else None
    res = {"checked_on_utc": today.isoformat(), "station_code": st.code, "form_max_end": max_end.isoformat(),
           "last_day_with_data": last,
           "lag_days_form": (today - max_end).days,
           "lag_days_data": (today - date.fromisoformat(last)).days if last else None,
           "source": CITATION}
    p = Path(raw_dir) / LATENCY_PRODUCT / f"summary_{today.isoformat()}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    out(json.dumps(res, ensure_ascii=False))
    return res


def _codes(v):
    return [c.strip() for c in v.split(",") if c.strip()] if v else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--start", required=True)
    f.add_argument("--end", required=True)
    f.add_argument("--stations", default="")
    f.add_argument("--points", default=str(STATIONS_CSV), help="CSV con el formato de config/stations.csv")
    f.add_argument("--raw-dir", default=str(store.RAW_DIR), help="fuera de git para el estudio 06")
    f.add_argument("--chunk-years", type=int, default=0, help="0 = todo el periodo en una peticion")
    f.add_argument("--force", action="store_true")
    f.add_argument("--dry-run", action="store_true")
    f.add_argument("--pause", type=float, default=1.0)
    f.add_argument("--product", choices=sorted(PRODUCTS), default=PRODUCT)
    b = sub.add_parser("build")
    b.add_argument("--raw-dir", default=str(store.RAW_DIR))
    b.add_argument("--out", default="", help="por defecto data/processed/<producto>.csv")
    b.add_argument("--product", choices=sorted(PRODUCTS), default=PRODUCT)
    lt = sub.add_parser("latency")
    lt.add_argument("--station", default="IB04")
    lt.add_argument("--raw-dir", default=str(store.RAW_DIR))
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        fails = run_fetch(a.start, a.end, _codes(a.stations), Path(a.points), Path(a.raw_dir), a.chunk_years,
                          a.force, a.dry_run, pause=a.pause, product=a.product)
        if fails:
            print(f"{len(fails)} descargas fallidas:", *fails, sep="\n  ", file=sys.stderr)
            return 1
        return 0
    if a.cmd == "build":
        p, n = build_table(Path(a.raw_dir), Path(a.out) if a.out else None, a.product)
        print(f"{p}: {n} filas")
        return 0
    run_latency(code=a.station, raw_dir=Path(a.raw_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
