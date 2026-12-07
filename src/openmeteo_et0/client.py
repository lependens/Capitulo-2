"""Cliente minimo de Open-Meteo (solo libreria estandar).

Se guardan las respuestas originales tal como llegan; no se interpretan aqui.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request

TIMEZONE = "Europe/Madrid"
USER_AGENT = "Capitulo-2-research/0.1 (non-commercial scientific use; github.com/lependens/Capitulo-2)"

# Variables diarias con nombre confirmado en la documentacion de Open-Meteo.
DAILY_VARS = [
    "et0_fao_evapotranspiration",
    "temperature_2m_max",
    "temperature_2m_min",
    "shortwave_radiation_sum",
    "wind_speed_10m_max",
]
# La humedad diaria no tiene nombre confirmado: se baja horaria y se agrega en normalize.py.
HOURLY_VARS = ["relative_humidity_2m", "wind_speed_10m"]
# Estudio 04 (previous runs): variables horarias que se agregan a diario por horizonte.
PREV_HOURLY = ["et0_fao_evapotranspiration", "temperature_2m", "relative_humidity_2m", "wind_speed_10m",
               "shortwave_radiation", "precipitation"]

PRODUCTS = {
    # Reanalisis (ERA5 y similares): serie homogenea para el test retrospectivo.
    "archive": {
        "url": "https://archive-api.open-meteo.com/v1/archive",
        "daily": DAILY_VARS,
        "hourly": HOURLY_VARS,
        "uses_dates": True,
    },
    # Solo lluvia del reanalisis (estudio 05, variante de lluvia): misma API y ubicacion que "archive", carpeta propia
    # para no tocar las respuestas ya guardadas de "archive".
    "archive_lluvia": {
        "url": "https://archive-api.open-meteo.com/v1/archive",
        "daily": ["precipitation_sum"],
        "hourly": [],
        "uses_dates": True,
    },
    # Estudio 03.4.2 (diagnostico OM_ERA5): la misma peticion que "archive" con models=era5_seamless (ERA5-Land
    # donde exista y ERA5 si no) y la temperatura y el punto de rocio horarios. Carpeta propia; "archive" no se toca.
    "archive_era5s": {
        "url": "https://archive-api.open-meteo.com/v1/archive",
        "daily": DAILY_VARS,
        "hourly": HOURLY_VARS + ["temperature_2m", "dew_point_2m"],
        "uses_dates": True,
        "models": "era5_seamless",
    },
    # Salidas de modelos operativos archivadas (datos desde 2022, segun la documentacion).
    "historical_forecast": {
        "url": "https://historical-forecast-api.open-meteo.com/v1/forecast",
        "daily": DAILY_VARS,
        "hourly": HOURLY_VARS,
        "uses_dates": True,
    },
    # Estudio 04: previsiones por horizonte (Previous Runs API, desde 2024-01). Cada variable horaria con sufijo
    # _previous_dayN es la serie continua de lo previsto N dias antes; la agregacion diaria se hace en normalize.py.
    # La version sin sufijo es la costura de pasadas recientes (horizonte ~0). Solo investigacion (API no comercial).
    "previous_runs": {
        "url": "https://previous-runs-api.open-meteo.com/v1/forecast",
        "daily": [],
        "hourly": [f"{v}{s}" for v in PREV_HOURLY for s in [""] + [f"_previous_day{n}" for n in range(1, 8)]],
        "uses_dates": True,
    },
    # El mismo producto fijando el modelo ECMWF IFS 0,25 grados (el de la captura propia con licencia comercial).
    "previous_runs_ifs025": {
        "url": "https://previous-runs-api.open-meteo.com/v1/forecast",
        "daily": [],
        "hourly": [f"{v}{s}" for v in PREV_HOURLY for s in [""] + [f"_previous_day{n}" for n in range(1, 8)]],
        "uses_dates": True,
        "models": "ecmwf_ifs025",
    },
    # Prevision actual: se guarda una captura diaria (no se puede reconstruir despues).
    # Desde 2026-12-08 la captura pide tambien HR y viento horarios (inputs S0 del HGB del estudio 04, igual que
    # previous runs); las capturas anteriores solo tienen las diarias.
    "forecast": {
        "url": "https://api.open-meteo.com/v1/forecast",
        "daily": DAILY_VARS,
        "hourly": HOURLY_VARS,
        "uses_dates": False,
    },
}


def build_params(product, station, start=None, end=None, models=None, forecast_days=16, past_days=1):
    spec = PRODUCTS[product]
    params = {
        "latitude": f"{station.latitude:.4f}",
        "longitude": f"{station.longitude:.4f}",
        "elevation": f"{station.altitude_m:g}",
        "timezone": TIMEZONE,
        "wind_speed_unit": "ms",
    }
    if spec["daily"]:
        params["daily"] = ",".join(spec["daily"])
    if spec["hourly"]:
        params["hourly"] = ",".join(spec["hourly"])
    if spec["uses_dates"]:
        if not (start and end):
            raise ValueError(f"El producto {product} necesita start y end")
        params["start_date"] = start
        params["end_date"] = end
    else:
        params["forecast_days"] = str(forecast_days)
        params["past_days"] = str(past_days)
    models = models or spec.get("models")
    if models:
        params["models"] = models
    return params


def call_weight(params):
    """Peso de una peticion en el limite gratuito de Open-Meteo (formula publicada por Open-Meteo:
    localizaciones x dias/14 x variables/10, minimo 1). Es una cota conservadora para repartir la descarga."""
    from datetime import date as _d
    nvars = len([v for v in params.get("daily", "").split(",") if v]) + \
        len([v for v in params.get("hourly", "").split(",") if v])
    if "start_date" in params:
        days = (_d.fromisoformat(params["end_date"]) - _d.fromisoformat(params["start_date"])).days + 1
    else:
        days = int(params.get("forecast_days", 7)) + int(params.get("past_days", 0))
    return max(1.0, max(1.0, days / 14) * max(1.0, nvars / 10))


def build_url(product, params):
    return PRODUCTS[product]["url"] + "?" + urllib.parse.urlencode(params, safe=",")


def fetch(url, retries=4, backoff=5.0, timeout=90, sleep=time.sleep):
    """GET con reintentos en 429/5xx y errores de red. Devuelve los bytes de la respuesta."""
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read()
            check_body(body)
            return body
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (429, 500, 502, 503, 504):
                detail = e.read()[:300].decode("utf-8", "replace")
                raise RuntimeError(f"HTTP {e.code} en {url}: {detail}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
        if attempt < retries:
            sleep(backoff * (2**attempt))
    raise RuntimeError(f"Fallo tras {retries + 1} intentos en {url}: {last}")


def check_body(body):
    """Open-Meteo puede devolver 200 con {"error": true, "reason": ...}."""
    data = json.loads(body)
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError(f"Open-Meteo devolvio error: {data.get('reason')}")
