"""Estudio 03.4.2: (1) que cota usa Open-Meteo para la correccion de altitud de su `era5` en cada estacion (se compara
su temperatura horaria de 2022 con la del CDS sin corregir: cota implicita = altitud - desfase/0,0065); (2) celda de
tierra de ERA5-Land mas cercana a IB11 (la suya es mar). Se ejecuta en Actions (probe_0342, script=celdas).
Escribe data/raw/probe_0342/celdas_om.json y, para IB11, el crudo de ERA5-Land en el manifiesto de la release
(producto era5land_h, misma etiqueta; gana la captura mas reciente al construir la tabla).
Fuentes: Copernicus C3S / ECMWF (CC-BY 4.0); Open-Meteo (CC BY 4.0).
"""
from __future__ import annotations

import gzip
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
from openmeteo_et0.client import fetch  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

OUT = ROOT / "data/raw/probe_0342"


def main():
    res = {"openmeteo_era5_2022": {}}
    for s in load_stations():
        url = ("https://archive-api.open-meteo.com/v1/archive?" f"latitude={s.latitude:.4f}&longitude={s.longitude:.4f}"
               f"&elevation={s.altitude_m:g}&timezone=Europe%2FMadrid&start_date=2022-01-01&end_date=2022-12-31"
               "&hourly=temperature_2m&models=era5")
        try:
            body = fetch(url)
            with gzip.GzipFile(OUT / f"om_{s.code}_2022_era5_T.gz", "wb", mtime=0) as g:
                g.write(body)
            d = json.loads(body)
            res["openmeteo_era5_2022"][s.code] = {"grid": [d.get("latitude"), d.get("longitude")]}
        except Exception as e:
            res["openmeteo_era5_2022"][s.code] = {"error": str(e)[:200]}
    # IB11 en ERA5-Land: celdas candidatas por distancia; la primera con datos
    import fetch_era5_hourly as fe
    from openmeteo_et0 import store
    s11 = [s for s in load_stations() if s.code == "IB11"][0]
    cands = sorted(((round(38.5 + 0.1 * i, 1), round(1.2 + 0.1 * j, 1)) for i in range(5) for j in range(5)),
                   key=lambda c: math.hypot((c[0] - s11.latitude) * 111.2,
                                            (c[1] - s11.longitude) * 111.2 * math.cos(math.radians(c[0]))))
    tried = []
    for la, lo in cands[:8]:
        req = {"variable": ["2m_temperature"], "location": {"latitude": la, "longitude": lo},
               "date": ["2022-07-01/2022-07-01"], "data_format": "csv"}
        try:
            rows, grid = fe.parse_hourly(fe.cds_retrieve(fe.PRODUCTS["era5land_h"], req))
            ok = any(v.get("t2m") is not None for v in rows.values())
        except Exception as e:
            ok, grid = False, {"error": str(e)[:120]}
        dist = math.hypot((la - s11.latitude) * 111.2, (lo - s11.longitude) * 111.2 * math.cos(math.radians(la)))
        tried.append({"celda": [la, lo], "km": round(dist, 1), "con_datos": ok, "grid": grid})
        if ok:
            full = fe.build_request(la, lo, "2003-12-31", "2026-10-31")
            body = fe.cds_retrieve(fe.PRODUCTS["era5land_h"], full)
            raw = Path(sys.argv[1]) if len(sys.argv) > 1 else store.RAW_DIR
            store.save_raw("era5land_h", "IB11", "2003-12-31_2026-10-31",
                           f"cds:{fe.PRODUCTS['era5land_h']} celda de tierra mas cercana " + json.dumps(full,
                                                                                                    sort_keys=True),
                           body, raw, ext="zip" if body[:4] == b"PK\x03\x04" else "csv")
            res["IB11_era5land"] = {"celda": [la, lo], "km": round(dist, 1)}
            break
    res["IB11_candidatas"] = tried
    (OUT / "celdas_om.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
