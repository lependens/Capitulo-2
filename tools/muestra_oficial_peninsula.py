"""Muestra de estaciones de Andalucia y Extremadura para la captura oficial (SIAR y AEMET), solo con geografia.

Se elige antes de mirar ningun error y no se cambia despues (captura informativa; no toca criterios del 04 ni del 06.4).

Regla (fijada el 2026-12-28):
1. Partida: las 126 estaciones del 06.4 (studies/06_4_prevision_peninsula/data/estaciones_064.csv) que tienen
   formulario en la pagina de necesidades hidricas de SIAR (desplegable guardado el 27-11-2026) y no estan dadas de baja.
2. Zona de cada estacion:
   - costa: a 20 km o menos del mar (mascara tierra-mar GLOBE, paquete global-land-mask, rejilla de 1 km);
   - valle: el resto, a 300 m de altitud o menos (Guadalquivir, Guadiana y vegas bajas);
   - interior: el resto.
3. Dos estaciones por provincia (10 provincias, 20 en total). Orden de cada provincia: barajado con semilla fija
   20261228. En dos rondas, por provincia en orden alfabetico, se toma la primera estacion de la zona menos
   representada hasta ese momento entre las zonas que tiene la provincia y no tomadas ya en ella si hay otra.
4. Reservas: las dos siguientes de cada provincia en el mismo orden. Una estacion se sustituye solo si SIAR o AEMET
   no dan prevision para ella (no por su error), por la primera reserva de su provincia y misma zona, o la primera.

    python tools/muestra_oficial_peninsula.py   # escribe config/forecast_oficial_peninsula_muestra.csv
"""
import csv
import json
import math
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGO = ROOT / "studies/06_4_prevision_peninsula/data/estaciones_064.csv"
EXPLORACION = ROOT / "data/raw/exploracion_oficial/2026-11-27_2158.json"
SALIDA = ROOT / "config/forecast_oficial_peninsula_muestra.csv"
SEMILLA, POR_PROVINCIA, N_RESERVAS = 20261228, 2, 2
COSTA_KM, VALLE_M = 20.0, 300.0
PROVINCIAS = {"4": "Almería", "6": "Badajoz", "10": "Cáceres", "11": "Cádiz", "14": "Córdoba", "18": "Granada",
              "21": "Huelva", "23": "Jaén", "29": "Málaga", "41": "Sevilla"}


def km_al_mar(lat, lon, maximo=40):
    from global_land_mask import globe
    best = math.inf
    for dy in range(-maximo, maximo + 1):
        for dx in range(-maximo, maximo + 1):
            d = math.hypot(dx, dy)
            if d >= best or d > maximo:
                continue
            la = lat + dy / 110.57
            lo = lon + dx / (111.32 * math.cos(math.radians(lat)))
            if not globe.is_land(la, lo):
                best = d
    return best


def formularios():
    opts = json.loads(EXPLORACION.read_text(encoding="utf-8"))["exploracion"]["siar_selects"]["idEstacion"]
    return {o["text"].split(" - ")[0]: o["value"] for o in opts if " - " in o["text"]}


def zona(km, alt):
    return "costa" if km <= COSTA_KM else ("valle" if alt <= VALLE_M else "interior")


def main():
    form = formularios()
    filas = []
    for r in csv.DictReader(open(CATALOGO, newline="", encoding="utf-8")):
        if r["station_code"] not in form or r["fecha_baja"].strip():
            continue
        lat, lon, alt = float(r["latitude_deg"]), float(r["longitude_deg_derived"]), float(r["altitude_m"])
        km = km_al_mar(lat, lon)
        prov = form[r["station_code"]].split("_")[1]
        filas.append({"station_code": r["station_code"], "nombre": r["name"], "provincia_siar": prov,
                      "provincia": PROVINCIAS[prov], "termino": r["termino"], "latitude": lat, "longitude": lon,
                      "altitude_m": alt, "km_al_mar": "" if math.isinf(km) else round(km, 1),
                      "zona": zona(km, alt), "siar_station_form_id": form[r["station_code"]]})
    rng = random.Random(SEMILLA)
    orden = {}
    for p in sorted({f["provincia"] for f in filas}):
        lista = sorted((f for f in filas if f["provincia"] == p), key=lambda f: f["station_code"])
        rng.shuffle(lista)
        orden[p] = lista
    elegidas, total = {p: [] for p in orden}, Counter()
    for _ronda in range(POR_PROVINCIA):
        for p, lista in orden.items():
            libres = [f for f in lista if f not in elegidas[p]]
            zonas = {f["zona"] for f in libres}
            nuevas = zonas - {f["zona"] for f in elegidas[p]} or zonas
            z = min(sorted(nuevas), key=lambda z: total[z])
            f = next(f for f in libres if f["zona"] == z)
            elegidas[p].append(f)
            total[z] += 1
    out = []
    for p, lista in orden.items():
        reservas = [f for f in lista if f not in elegidas[p]][:N_RESERVAS]
        out += [dict(f, papel="muestra") for f in elegidas[p]] + [dict(f, papel="reserva") for f in reservas]
    campos = ["papel", "station_code", "nombre", "provincia", "provincia_siar", "zona", "km_al_mar", "altitude_m",
              "latitude", "longitude", "termino", "siar_station_form_id"]
    with open(SALIDA, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    m = [f for f in out if f["papel"] == "muestra"]
    print(len(filas), "candidatas;", len(m), "en la muestra:", dict(Counter(f["zona"] for f in m)),
          "| candidatas por zona:", dict(Counter(f["zona"] for f in filas)))


if __name__ == "__main__":
    main()
