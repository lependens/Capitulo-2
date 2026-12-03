"""Estudio 04, fase A, tarea 1: inventario de los productos historicos de prevision de Open-Meteo.

Pide ventanas cortas (7 dias) en los 9 puntos y cuenta, por producto, modelo, variable y horizonte, la fraccion de
horas con valor. No guarda crudos (es una sonda); el informe JSON va a la salida indicada.

Productos sondeados:
- previous runs (previous-runs-api): variables horarias con sufijo _previous_dayN (N = 1..7), y la version diaria con
  sufijo si la API la acepta.
- historical_forecast: diaria y horaria (sin horizonte: costura de las primeras horas de cada pasada).
- single runs (single-runs-api): una pasada concreta de ECMWF IFS (run=AAAA-MM-DDT00:00).

El workflow estudio04-probe guarda el informe en inventario.json (en esta carpeta).

Uso: PYTHONPATH=src python studies/04_prevision_et0/inventario/probe_openmeteo.py salida.json
"""
import json
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from openmeteo_et0 import client  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

PREV = "https://previous-runs-api.open-meteo.com/v1/forecast"
HIST = "https://historical-forecast-api.open-meteo.com/v1/forecast"
SINGLE = "https://single-runs-api.open-meteo.com/v1/forecast"
HVARS = ["et0_fao_evapotranspiration", "temperature_2m", "relative_humidity_2m", "dew_point_2m",
         "wind_speed_10m", "shortwave_radiation", "precipitation"]
MODELS = ["best_match", "ecmwf_ifs025", "ecmwf_ifs", "icon_seamless", "meteofrance_seamless"]
WINDOWS = [("2023-07-01", "2023-07-03"), ("2024-01-10", "2024-01-12"), ("2024-07-01", "2024-07-03"),
           ("2025-07-01", "2025-07-03")]


def get(url, params):
    full = url + "?" + urllib.parse.urlencode(params, safe=",")
    try:
        body = client.fetch(full, retries=1, backoff=3, timeout=40)
        print("ok ", url.split("//")[1][:12], params.get("models"), params.get("start_date") or params.get("run"), flush=True)
        return json.loads(body), None
    except Exception as e:  # la sonda registra el error y sigue
        print("ERR", url.split("//")[1][:12], params.get("models"), str(e)[:150], flush=True)
        return None, str(e)[:300]


def frac(values):
    if not values:
        return 0.0
    return round(sum(v is not None for v in values) / len(values), 3)


def base(st, start, end):
    return {"latitude": f"{st.latitude:.4f}", "longitude": f"{st.longitude:.4f}", "elevation": f"{st.altitude_m:g}",
            "timezone": client.TIMEZONE, "wind_speed_unit": "ms", "start_date": start, "end_date": end}


def main(out):
    def dump():
        Path(out).write_text(json.dumps(rep, indent=1), encoding="utf-8")

    stations = load_stations()
    rep = {"previous_runs_hourly": [], "previous_runs_daily": [], "historical_forecast": [], "single_runs": [],
           "points": {}}
    # 1) previous runs: un punto (IB01) y todos los modelos x ventanas; despues los 9 puntos con best_match e ifs025
    hv = [f"{v}_previous_day{n}" for v in HVARS for n in range(1, 8)] + HVARS
    for model in MODELS:
        for a, b in WINDOWS:
            p = base(stations[0], a, b) | {"hourly": ",".join(hv), "models": model}
            d, err = get(PREV, p)
            row = {"model": model, "start": a, "station": stations[0].code, "error": err}
            if d:
                h = d.get("hourly", {})
                row["frac"] = {k: frac(h.get(k)) for k in hv}
                row["elevation"] = d.get("elevation")
            rep["previous_runs_hourly"].append(row)
            time.sleep(0.5)
    for st in stations:
        for model in ("best_match", "ecmwf_ifs025"):
            p = base(st, "2025-07-01", "2025-07-03") | {"hourly": ",".join(hv), "models": model}
            d, err = get(PREV, p)
            rep["points"].setdefault(st.code, {})[model] = (
                {"error": err} if not d else
                {"lat": d.get("latitude"), "lon": d.get("longitude"), "elevation": d.get("elevation"),
                 "frac_min": min(frac(d["hourly"].get(k)) for k in hv)})
            time.sleep(0.5)
    dump()
    # 2) previous runs diaria con sufijo (puede no existir)
    dv = ["et0_fao_evapotranspiration_previous_day1", "temperature_2m_max_previous_day1",
          "shortwave_radiation_sum_previous_day1"]
    for model in ("best_match", "ecmwf_ifs025"):
        d, err = get(PREV, base(stations[0], "2025-07-01", "2025-07-07") | {"daily": ",".join(dv), "models": model})
        rep["previous_runs_daily"].append({"model": model, "error": err,
                                           "frac": {k: frac(d.get("daily", {}).get(k)) for k in dv} if d else None})
    dump()
    # 3) historical_forecast: desde cuando hay datos por modelo
    for model in MODELS:
        for a, b in WINDOWS:
            d, err = get(HIST, base(stations[0], a, b) | {"daily": ",".join(client.DAILY_VARS),
                                                           "hourly": "relative_humidity_2m,dew_point_2m",
                                                           "models": model})
            rep["historical_forecast"].append({"model": model, "start": a, "error": err,
                                               "frac": ({k: frac(v) for k, v in d.get("daily", {}).items() if k != "time"}
                                                        | {k: frac(v) for k, v in d.get("hourly", {}).items() if k != "time"})
                                               if d else None})
            time.sleep(0.5)
    dump()
    # 4) single runs: ECMWF IFS, una pasada 00z en 2024 y 2025
    for model in ("ecmwf_ifs025", "ecmwf_ifs"):
        for run in ("2024-02-15T00:00", "2024-04-15T00:00", "2025-07-01T00:00"):
            p = {k: v for k, v in base(stations[0], "x", "x").items() if k not in ("start_date", "end_date")}
            p |= {"run": run, "models": model, "forecast_days": "8", "daily": ",".join(client.DAILY_VARS),
                  "hourly": "relative_humidity_2m,dew_point_2m"}
            d, err = get(SINGLE, p)
            rep["single_runs"].append({"model": model, "run": run, "error": err,
                                       "days": (d.get("daily", {}).get("time") if d else None),
                                       "frac": ({k: frac(v) for k, v in d.get("daily", {}).items() if k != "time"}
                                                if d else None)})
            time.sleep(0.5)
    dump()
    print(json.dumps({k: len(v) for k, v in rep.items()}))


if __name__ == "__main__":
    main(sys.argv[1])
