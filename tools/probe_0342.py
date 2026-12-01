"""Fase 0 del estudio 03.4.2 (config/thresholds_v3_4_2.json -> phases[0]): verificacion sin ajustar modelos.

(a) CDS: lista de variables del formulario de ERA5-Land timeseries, ERA5 timeseries y AgERA5 timeseries, y una
    peticion minima (IB01, 3 dias) de cada una con las variables previstas, para ver nombres de columna y unidades.
(b) Open-Meteo: 2 estaciones x 2 anios (2010 y 2022) con la peticion por defecto (sin `models`, como el crudo
    actual) y con cada modelo explicito, para saber que modelo da `best_match` en cada periodo.

Se ejecuta en GitHub Actions (workflow probe_0342). Escribe data/raw/probe_0342/ (respuestas crudas comprimidas y
summary.json). La clave del CDS la lee cdsapi del entorno; no se escribe en ningun fichero.
Fuentes: Copernicus C3S (ERA5, ERA5-Land, AgERA5 v2.0 DOI 10.24381/f9c1f09d), CC-BY; Open-Meteo (datos CC BY 4.0).
"""
from __future__ import annotations

import gzip
import io
import json
import math
import sys
import tempfile
import traceback
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from openmeteo_et0.client import USER_AGENT, fetch  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

OUT = ROOT / "data/raw/probe_0342"
CDS = "https://cds.climate.copernicus.eu/api/catalogue/v1/collections/"
DATASETS = {
    "era5_land": "reanalysis-era5-land-timeseries",
    "era5": "reanalysis-era5-single-levels-timeseries",
    "agera5": "sis-agrometeorological-indicators-timeseries",
}
WANTED = ["2m_temperature", "2m_dewpoint_temperature", "10m_u_component_of_wind", "10m_v_component_of_wind",
          "surface_solar_radiation_downwards", "total_precipitation"]
OM_URL = "https://archive-api.open-meteo.com/v1/archive"
OM_MODELS = ["", "best_match", "ecmwf_ifs", "ecmwf_ifs_analysis_long_window", "era5_seamless", "era5", "era5_land"]
OM_DAILY = ["et0_fao_evapotranspiration", "temperature_2m_max", "temperature_2m_min", "shortwave_radiation_sum",
            "wind_speed_10m_max", "wind_speed_10m_mean"]
OM_HOURLY = ["temperature_2m", "dew_point_2m", "relative_humidity_2m", "wind_speed_10m", "shortwave_radiation"]


def _get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def _save(name, body: bytes):
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(OUT / f"{name}.gz", "wb", mtime=0) as g:
        g.write(body)


def form_variables(dataset):
    coll = _get_json(CDS + dataset)
    form = next(l["href"] for l in coll["links"] if l.get("rel") == "form")
    widgets = _get_json(form)
    w = next((w for w in widgets if w.get("name") == "variable"), None)
    if w is None:
        return {}
    det = w.get("details", {})
    vals = det.get("values") or [v for g in det.get("groups", []) for v in g.get("values", [])]
    labels = det.get("labels", {})
    return {v: labels.get(v, v) for v in vals}


def cds_probe(summary):
    import cdsapi
    c = cdsapi.Client(quiet=True, progress=False)
    st = load_stations(codes=["IB01"])[0]
    for key, ds in DATASETS.items():
        res = summary.setdefault("cds", {}).setdefault(key, {"dataset": ds})
        try:
            fv = form_variables(ds)
            res["form_variables"] = fv
            if key == "agera5":
                req_vars = sorted(v for v in fv if "relative_humidity" in v and ("h_" in v or "_at_" in v
                                  or any(h in v for h in ("06h", "09h", "12h", "15h", "18h"))))
            else:
                req_vars = [v for v in WANTED if v in fv]
            res["requested"] = req_vars
            res["missing"] = [v for v in WANTED if v not in fv] if key != "agera5" else []
            if not req_vars:
                res["error"] = "ninguna variable prevista en el formulario"
                continue
            req = {"variable": req_vars, "location": {"latitude": st.latitude, "longitude": st.longitude},
                   "date": ["2024-07-01/2024-07-03"], "data_format": "csv"}
            with tempfile.TemporaryDirectory() as tmp:
                t = Path(tmp) / "x.bin"
                c.retrieve(ds, req, str(t))
                body = t.read_bytes()
            _save(f"cds_{key}_IB01_20240701", body)
            res["bytes"] = len(body)
            if body[:4] == b"PK\x03\x04":
                import zipfile
                z = zipfile.ZipFile(io.BytesIO(body))
                res["zip_members"] = z.namelist()
                res["head"] = {n: z.read(n).decode("utf-8", "replace").splitlines()[:4] for n in z.namelist()[:8]}
            else:
                res["head"] = body.decode("utf-8", "replace").splitlines()[:5]
        except Exception as e:  # el mensaje de cdsapi no lleva la clave
            res["error"] = f"{type(e).__name__}: {e}"
            traceback.print_exc()


def _rmse(a, b):
    p = [(x - y) ** 2 for x, y in zip(a, b) if x is not None and y is not None]
    return round(math.sqrt(sum(p) / len(p)), 4) if p else None


def om_probe(summary):
    out = summary.setdefault("open_meteo", {})
    for st in load_stations(codes=["IB01", "IB04"]):
        for year in ("2010", "2022"):
            res = out.setdefault(f"{st.code}_{year}", {})
            data = {}
            for m in OM_MODELS:
                p = {"latitude": f"{st.latitude:.4f}", "longitude": f"{st.longitude:.4f}",
                     "elevation": f"{st.altitude_m:g}", "timezone": "Europe/Madrid", "wind_speed_unit": "ms",
                     "daily": ",".join(OM_DAILY), "hourly": ",".join(OM_HOURLY),
                     "start_date": f"{year}-01-01", "end_date": f"{year}-12-31"}
                if m:
                    p["models"] = m
                url = OM_URL + "?" + urllib.parse.urlencode(p, safe=",")
                name = m or "sin_models"
                try:
                    body = fetch(url)
                    _save(f"om_{st.code}_{year}_{name}", body)
                    d = json.loads(body)
                    data[name] = d
                    res[name] = {"grid_lat": d.get("latitude"), "grid_lon": d.get("longitude"),
                                 "elevation": d.get("elevation"),
                                 "daily_keys": sorted(d.get("daily", {})), "hourly_keys": sorted(d.get("hourly", {}))}
                except Exception as e:
                    res[name] = {"error": f"{type(e).__name__}: {e}"[:300]}
            ref = data.get("sin_models")
            if not ref:
                continue
            for name, d in data.items():
                cmp = {}
                for v in ("et0_fao_evapotranspiration", "temperature_2m_max", "shortwave_radiation_sum"):
                    a, b = ref["daily"].get(v), d.get("daily", {}).get(v)
                    if a and b:
                        cmp[v] = _rmse(a, b)
                res[name]["rmse_frente_a_sin_models"] = cmp


def main():
    summary = {"study": "03.4.2", "phase": 0}
    for part in (om_probe, cds_probe):
        try:
            part(summary)
        except Exception as e:
            summary.setdefault("errors", []).append(f"{part.__name__}: {type(e).__name__}: {e}")
            traceback.print_exc()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # resumen legible
    for k, v in summary.get("open_meteo", {}).items():
        for m, r in v.items():
            print(k, m, r.get("grid_lat"), r.get("grid_lon"), r.get("rmse_frente_a_sin_models"), r.get("error", ""))
    for k, v in summary.get("cds", {}).items():
        print(k, "pedidas", v.get("requested"), "faltan", v.get("missing"), v.get("error", ""))
        print(json.dumps(v.get("head"), ensure_ascii=False)[:800])
    return 0


if __name__ == "__main__":
    sys.exit(main())
