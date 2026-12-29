"""Estudio 12, fase 0: donde esta cada estacion de MeteoGalicia y, si hay muestra, cuales son utiles. Sin valores.

    python studies/12_galicia/situar.py --concellos municipalities.json --costa ne_10m_coastline.geojson

Entradas de fuera del repo (el SHA256 queda en data/manifiesto.json):
  concellos  es-atlas 0.6.0 (npm), limites municipales del IGN, simplificados: ~200 m de paso
  costa      Natural Earth 1:10m v5.1.2, la misma de terreno.py (06 y 07): las rias salen simplificadas

Definiciones de «dia completo», «ano con datos» y «util»: INVENTARIO.md, punto 2 (fijadas antes de recoger nada).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import utm  # noqa: E402

_s = importlib.util.spec_from_file_location("terreno06", ROOT / "studies/06_andalucia_extremadura/terreno.py")
terreno = importlib.util.module_from_spec(_s)
_s.loader.exec_module(terreno)

SIAR = ("C01", "C02", "LU01", "LU02")
CATALOGO = ROOT / "studies/07_validacion_externa/data/catalogo_descarga.csv"
MARGEN_KM = 1.0
ALT_MAX = 800
TRAMOS_ALT = ((200, "<200"), (400, "200-399"), (600, "400-599"), (800, "600-799"), (1e9, ">=800"))
TRAMOS_COSTA = ((10, "cerca (<10 km)"), (30, "intermedia (10-30)"), (1e9, "lejos (>30)"))
OTRAS = ("TA_MAX_1.5m", "TA_MIN_1.5m", "HR_MAX_1.5m", "HR_MIN_1.5m", "IRD_SUM_1.5m")
VIENTO = ("VV_AVG_2m", "VV_AVG_10m")
ANOS_ENTRENA, ANOS_EXAMEN = range(2017, 2020), range(2020, 2026)


def tramo(v, tramos):
    return next(n for lim, n in tramos if v < lim)


def nombre(s):
    """Nombre de concello comparable: sin tildes, sin articulo y en minusculas."""
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower().strip()
    s = re.sub(r"^(.*), (a|o|as|os|la|el)$", r"\2 \1", s)
    return re.sub(r"[^a-z]", "", re.sub(r"^(a|o|as|os|la|el) ", "", s))


# ---------------------------------------------------------------- limites municipales (TopoJSON)

def concellos_de(topo):
    """{codigo INE: (nombre, [anillos])} de las cuatro provincias gallegas; anillo = [(lon, lat), ...]."""
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    arcos = {}

    def arco(i):
        k = ~i if i < 0 else i
        if k not in arcos:
            x = y = 0
            pts = []
            for dx, dy in topo["arcs"][k]:
                x, y = x + dx, y + dy
                pts.append((x * sx + tx, y * sy + ty))
            arcos[k] = pts
        return arcos[k][::-1] if i < 0 else arcos[k]

    out = {}
    for g in topo["objects"]["municipalities"]["geometries"]:
        cod = str(g.get("id", ""))
        if cod[:2] not in ("15", "27", "32", "36") or not g.get("arcs"):
            continue
        pols = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"]
        anillos = []
        for pol in pols:
            for an in pol:
                pts = []
                for i in an:
                    a = arco(i)
                    pts += a[1:] if pts else a
                anillos.append(pts)
        nom, previos = g["properties"]["name"], out.get(cod, (None, []))[1]
        out[cod] = (nom, previos + anillos)
    return out


def dentro(lat, lon, anillos):
    """Regla par-impar sobre todos los anillos (los huecos restan)."""
    c = False
    for an in anillos:
        for (x1, y1), (x2, y2) in zip(an, an[1:]):
            if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                c = not c
    return c


def comprobar_concello(lat, lon, dicho, concellos):
    """(resultado, concello del mapa): «dentro», «limite» (a 1 km o menos), «fuera» o «sin mapa»."""
    en = next((n for n, an in concellos.values() if dentro(lat, lon, an)), "")
    suyo = [an for n, an in concellos.values() if nombre(n) == nombre(dicho)]
    if en and nombre(en) == nombre(dicho):
        return "dentro", en
    if not suyo:
        return "sin mapa", en
    d = min(terreno.coast_distance_km(lat, lon, an) for an in suyo)
    return ("limite" if d <= MARGEN_KM else f"fuera ({d:.1f} km)"), en


# ---------------------------------------------------------------- que mide cada una

def viento_de(f):
    """Altura del viento con dato: '2', '10', '2+10' o ''."""
    return "+".join(p[7:-1] for p in VIENTO if f.get(p) and not f[p].startswith("9"))


def dia_completo(f, codigos):
    return all(f.get(p) in codigos for p in OTRAS) and any(f.get(p) in codigos for p in VIENTO)


def anos(filas, codigos, minimo):
    n = {}
    for f in filas:
        if dia_completo(f, codigos):
            n[int(f["fecha"][:4])] = n.get(int(f["fecha"][:4]), 0) + 1
    return {a for a, k in n.items() if k >= minimo}


def util(altitud, con_datos):
    return bool(altitud < ALT_MAX and len(con_datos & set(ANOS_ENTRENA)) >= 2 and len(con_datos & set(ANOS_EXAMEN)) >= 3)


VARIANTES = {"util": (("1", "5"), 1), "util_3de4": (("1", "5"), 3), "util_4de4": (("1", "5"), 4),
             "util_codigos_0_2": (("0", "1", "2", "5"), 1)}


# ---------------------------------------------------------------- principal

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--concellos", required=True)
    ap.add_argument("--costa", required=True)
    a = ap.parse_args(argv)
    crudo_c, crudo_n = Path(a.concellos).read_bytes(), Path(a.costa).read_bytes()
    concellos = concellos_de(json.loads(crudo_c))
    costa = terreno.coast_lines(crudo_n, (-10.5, 41.0, -6.0, 44.5))
    lista = json.loads((DATA / "lista_estaciones.json").read_text(encoding="utf-8"))
    with gzip.open(DATA / "muestra.csv.gz", "rt", encoding="utf-8") as fh:
        muestra = list(csv.DictReader(fh))
    por_est = {}
    for f in muestra:
        por_est.setdefault(str(f["idEstacion"]), []).append(f)

    out = []
    for e in lista["estaciones"]:
        lat, lon, alt = float(e["lat"]), float(e["lon"]), float(e["altitude"])
        u = utm.a_grados(float(e["utmx"]), float(e["utmy"]), 29)
        km = terreno.coast_distance_km(lat, lon, costa)
        ok, en = comprobar_concello(lat, lon, e["concello"], concellos)
        fila = {"idEstacion": e["idEstacion"], "estacion": e["estacion"], "concello": e["concello"],
                "provincia": e["provincia"], "rede": e["rede"], "lat": lat, "lon": lon, "altitud_m": alt,
                "tramo_altitud": tramo(alt, TRAMOS_ALT), "costa_km": round(km, 1), "tramo_costa": tramo(km, TRAMOS_COSTA),
                "grados_frente_a_utm_km": round(utm.distancia_km(lat, lon, *u), 2),
                "concello_comprobado": ok, "concello_del_mapa": en, "entorno": "sin dato"}
        fs = por_est.get(str(e["idEstacion"]), [])
        if muestra:
            fila["viento_m"] = "+".join(h for h in ("2", "10") if any(h in viento_de(f).split("+") for f in fs))
            for v, (cods, minimo) in VARIANTES.items():
                con = anos(fs, cods, minimo)
                fila[v] = int(util(alt, con))
                if v == "util":
                    fila["anos_con_datos"] = " ".join(map(str, sorted(con)))
        out.append(fila)
    out.sort(key=lambda f: int(f["idEstacion"]))
    guardar(DATA / "estaciones_meteogalicia.csv", out)

    with open(CATALOGO, encoding="utf-8") as fh:
        siar = {f["station_code"]: f for f in csv.DictReader(fh) if f["station_code"] in SIAR}
    cerca = []
    for c in SIAR:
        s = siar[c]
        la, lo, al = float(s["latitude_deg"]), float(s["longitude_deg_derived"]), float(s["altitude_m"])
        d = sorted(
            ((utm.distancia_km(la, lo, f["lat"], f["lon"]), f["idEstacion"], f) for f in out), key=lambda x: x[:2])
        for i, (km, _, f) in enumerate(d[:3], 1):
            cerca.append({"siar": c, "siar_nombre": s["name"], "siar_altitud_m": al, "orden": i,
                          "idEstacion": f["idEstacion"], "estacion": f["estacion"], "distancia_km": round(km, 1),
                          "altitud_m": f["altitud_m"], "diferencia_altitud_m": round(f["altitud_m"] - al, 0)})
    guardar(DATA / "vecinas_siar.csv", cerca)

    ficheros = ["lista_estaciones.json", "muestra.csv.gz", "peticiones.json", "diagnostico.json", "intentos.csv",
                "latencia.csv", "estaciones_meteogalicia.csv", "vecinas_siar.csv",
                "boletines_peticiones.json", "boletines_tapados.json.gz", "boletines.csv", "boletines_estaciones.csv"]
    (DATA / "manifiesto.json").write_text(json.dumps({
        "fuente": "MeteoGalicia, Conselleria de Medio Ambiente e Cambio Climatico, Xunta de Galicia",
        "licencia": "CC BY-SA 4.0 (tambien estos ficheros derivados)",
        "consulta_de_la_lista_utc": lista["consulta_utc"],
        "entradas_externas": {
            "concellos": {"origen": "npm es-atlas 0.6.0, es/municipalities.json (limites del IGN)", "sha256": sha(crudo_c)},
            "costa": {"origen": terreno.COAST_URL, "sha256": sha(crudo_n)}},
        "ficheros": {f: sha((DATA / f).read_bytes()) for f in ficheros if (DATA / f).exists()}},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out, cerca


def sha(b):
    return hashlib.sha256(b).hexdigest()


def guardar(ruta, filas):
    with open(ruta, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, list(filas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)


if __name__ == "__main__":
    main()
