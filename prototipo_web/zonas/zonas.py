"""Zonas nuevas del prototipo web: Murcia y Castilla-La Mancha (preparadas el 2026-12-28; NO activas).

Mismo modelo que Andalucia y Extremadura: 0,5 x M* + 0,5 x IDW de la EtPMon SIAR del dia, sin reentrenar (07 y 07.1).
- Error de la ET0 semanal (MAE, TEST 2020-2025, media_M_estrella del 07): Murcia 8,2 %, Castilla-La Mancha 9,0 %.
- IDW con las estaciones de la zona Y las de las otras (Andalucia, Extremadura, Murcia y Castilla-La Mancha): asi se
  midio en el 07 (decision E2: incluidas del 06 y del 07 salvo la evaluada). Con solo las de la zona, la cifra
  publicada no corresponderia. Galicia, que tambien estaba, queda a mas de 350 km y no se captura.
- Prevision (Open-Meteo x AHC mensual de Andalucia y Extremadura) y lluvia (Open-Meteo): sin error conocido.
- Dominio: las altitudes de las estaciones con las que se midio el error en CADA zona. Por encima o por debajo, sin
  error conocido (fuera_alto, fuera_bajo), tambien cerca de una estacion.
- M* no ha visto ninguna estacion de estas zonas: en el marcador, «sin la estacion» es el propio M* y la IDW sin ella.

NUEVAS (2027-01-02, APAGADAS): C. Valenciana y Aragon. Estaciones, solo por metadatos (catalogo de la captura del 10):
C. Valenciana, las activas de la lista publicada del 10; Aragon, las candidatas activas de thresholds_v11.json (la lista
final del 11 puede quedarse en menos). La receta es 0,5 x M* + 0,5 x IDW con las redes de «red».
- C. Valenciana: «comprobada» por el estudio 10, parte A (regla A1: media_MSTAR, 8,3 % semanal, 2020-2025, 56 estaciones),
  con media historica 2004-2019. Prevision y lluvia, sin error conocido. Apagada: solo detras de Murcia y CLM.
- Aragon: error SIN MEDIR (estudio 11): ninguna cifra, ni media historica, ni ninguna ET0 de sus estaciones.

    python prototipo_web/zonas/zonas.py ficha            # zonas/<zona>.json desde el 07 (una vez)
    python prototipo_web/zonas/zonas.py ficha-nuevas     # las de C. Valenciana y Aragon (solo metadatos)
    python prototipo_web/zonas/zonas.py rejilla ZONA     # datos/rejilla_<zona>.csv (en Actions: red y rasterio)
    python prototipo_web/zonas/zonas.py clima PM07       # datos/clima_<zona>.json (una vez; reference_07.csv)
    python prototipo_web/zonas/zonas.py clima-cv PM10    # la de la C. Valenciana (una vez; reference_10.csv)
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEB = HERE.parent
ROOT = WEB.parent
D07 = ROOT / "studies" / "07_validacion_externa"
FICHA_AE = WEB / "modelo_peninsula" / "ficha.json"
D10 = ROOT / "studies" / "10_mas_regiones" / "data"

ZONAS = {
    "murcia": {"region_07": "MU", "nombre": "Murcia", "provincias": {"Murcia"}, "bbox": (-2.4, 37.3, -0.6, 38.8)},
    "castilla_la_mancha": {"region_07": "CLM", "nombre": "Castilla-La Mancha",
                           "provincias": {"Albacete", "Ciudad Real", "Cuenca", "Guadalajara", "Toledo"},
                           "bbox": (-5.5, 37.9, -0.8, 41.4)},
}
# Apagadas: solo se calculan con su variable a «si» (semanal_zonas.encendidas). «red»: estaciones que entran en la IDW,
# ademas de las de Andalucia y Extremadura (las redes de thresholds_v10 y v11).
NUEVAS = {
    "comunitat_valenciana": {"nombre": "Comunitat Valenciana", "prefijos": ("A", "CS", "V"), "variable": "CV_ACTIVA",
                             "estudio": "10", "despues_de": "MURCIA_CLM_ACTIVA",
                             "provincias": {"Alicante", "Castellón", "Valencia"},
                             "bbox": (-1.6, 37.8, 0.6, 40.8),
                             "red": ("murcia", "castilla_la_mancha", "comunitat_valenciana")},
    "aragon": {"nombre": "Aragón", "prefijos": ("HU", "TE", "Z"), "variable": "ARAGON_ACTIVA",
               "estudio": "11", "provincias": {"Huesca", "Teruel", "Zaragoza"}, "bbox": (-2.2, 39.8, 0.8, 43.0),
               "red": ("murcia", "castilla_la_mancha", "comunitat_valenciana", "aragon")},
}
TODAS = {**ZONAS, **NUEVAS}


def modulo(clave, path):
    """Copia nueva de un modulo con nombre propio: se le cambian las rutas sin tocar el de Andalucia y Extremadura."""
    if clave in sys.modules:
        return sys.modules[clave]
    spec = importlib.util.spec_from_file_location(clave, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[clave] = mod
    spec.loader.exec_module(mod)
    return mod


def ruta_ficha(zona):
    return HERE / f"{zona}.json"


def ficha(zona):
    return json.loads(ruta_ficha(zona).read_text(encoding="utf-8"))


def _csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def cmd_ficha():
    ae = json.loads(FICHA_AE.read_text(encoding="utf-8"))
    cat = {r["station_code"]: r for r in _csv(D07 / "data/catalogo_estaciones.csv")}
    met = _csv(D07 / "results/metrics.csv")
    for zona, z in ZONAS.items():
        est = {}
        for r in _csv(D07 / "data/estaciones_incluidas.csv"):
            if r["region"] == z["region_07"]:
                c = cat[r["station_code"]]
                est[r["station_code"]] = {"lat": float(c["latitude_deg"]), "lon": float(c["longitude_deg_derived"]),
                                          "alt": float(c["altitude_m"]), "nombre": c["name"], "baja": c["fecha_baja"].strip()}
        m = next(r for r in met if r["region"] == z["region_07"] and r["periodo"] == "TEST" and r["method"] == "media_M_estrella")
        activas = {c: {**{k: v[k] for k in ("lat", "lon", "alt", "nombre")}, "grupo": 0} for c, v in est.items() if not v["baja"]}
        alt = [v["alt"] for v in est.values()]
        doc = {
            "que": f"{z['nombre']}: M* del 06.1 sin reentrenar + IDW; estaciones y error del estudio 07",
            "zona": zona, "nombre": z["nombre"], "m_estrella": ae["m_estrella"], "entorno": ae["entorno"],
            "ahc_mensual": {**ae["ahc_mensual"], "nota": "de Andalucia y Extremadura, transferido: no ha visto estas estaciones"},
            "error_et0": {"valor_pct": round(float(m["mae_sem_pct"]), 1), "metrica": "MAE de la suma semanal, % de la ET0 semanal media",
                          "metodo": "media_M_estrella", "periodo": "2020-2025", "estudio": "07", "estaciones": int(m["n_estaciones"]),
                          "mae_sem_pct": float(m["mae_sem_pct"])},
            "dominio": {"altitud_min_m": min(alt), "altitud_max_m": max(alt), "radio_comprobado_km": 0,
                        "estaciones_sobre_800_m": sorted(c for c, v in est.items() if v["alt"] > 800),
                        "regla": "altitudes de las estaciones con las que se midio el error en la zona; fuera, sin error conocido"},
            "grupos": {"metodo": "ninguno: M* no ha visto estas estaciones", "por_estacion": {c: 0 for c in activas}},
            "estaciones_de_baja": {c: v["baja"] for c, v in est.items() if v["baja"]},
            "estaciones": activas,
        }
        ruta_ficha(zona).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(zona, len(activas), "estaciones activas,", doc["error_et0"]["valor_pct"], "%,", doc["dominio"]["altitud_min_m"], "-", doc["dominio"]["altitud_max_m"], "m")


def estaciones_nuevas(zona):
    """Estaciones activas de una zona nueva, solo con metadatos (sitio, altitud, alta y baja): ningun dato."""
    z = NUEVAS[zona]
    filas = [r for r in _csv(D10 / "estaciones_captura.csv")
             if r["station_code"].rstrip("0123456789") in z["prefijos"] and not r["fecha_baja"].strip()]
    if zona == "comunitat_valenciana":
        lista = {r["station_code"] for r in _csv(D10 / "estaciones_incluidas.csv") if r["region"] == "CV"}
        filas = [r for r in filas if r["station_code"] in lista]
    else:                                                       # regla de candidatas del 11: alta hasta 2023-03-07
        filas = [r for r in filas if r["fecha_instalacion"] <= "2023-03-07"]
    return {r["station_code"]: {"lat": float(r["latitude_deg"]), "lon": float(r["longitude_deg_derived"]),
                                "alt": float(r["altitude_m"]), "nombre": r["name"], "grupo": 0}
            for r in sorted(filas, key=lambda r: r["station_code"])}


def error_del_10():
    """El error que publica el estudio 10, parte A, para la C. Valenciana. Se para si la regla no fuera la que se sirve."""
    j = json.loads((D10.parent / "results/a_interpretation.json").read_text(encoding="utf-8"))
    r = j["regla"]
    if (r["estado"], r["metodo_servido"]) != ("comprobada", "MEDIA"):
        raise SystemExit(f"el 10 dice {r['estado']} con {r['metodo_servido']}: revisar la receta antes de poner cifra")
    return {"valor_pct": round(r["mae_semanal_pct_servido"], 1), "metrica": "MAE de la suma semanal, % de la ET0 semanal media",
            "metodo": "media_MSTAR", "periodo": "2020-2025", "estudio": "10", "estaciones": j["n_estaciones"],
            "mae_sem_pct": r["mae_semanal_pct_servido"]}


def cmd_ficha_nuevas():
    ae = json.loads(FICHA_AE.read_text(encoding="utf-8"))
    for zona, z in NUEVAS.items():
        est = estaciones_nuevas(zona)
        alt = [v["alt"] for v in est.values()]
        err = error_del_10() if z["estudio"] == "10" else None
        como = f"error medido en el estudio {z['estudio']}" if err else f"error sin medir (estudio {z['estudio']})"
        doc = {
            "que": f"{z['nombre']}: M* del 06.1 sin reentrenar + IDW; APAGADA, {como}",
            "zona": zona, "nombre": z["nombre"], "m_estrella": ae["m_estrella"], "entorno": ae["entorno"],
            "ahc_mensual": {**ae["ahc_mensual"], "nota": "de Andalucia y Extremadura, transferido: no ha visto estas estaciones"},
            "error_et0": err,
            "dominio": {"altitud_min_m": min(alt), "altitud_max_m": max(alt), "radio_comprobado_km": 0,
                        "estaciones_sobre_800_m": sorted(c for c, v in est.items() if v["alt"] > 800),
                        "regla": "altitudes de las estaciones de la zona; " + ("fuera, sin error conocido" if err else
                                                                              "el error no se ha medido en ningun punto")},
            "grupos": {"metodo": "ninguno: M* no ha visto estas estaciones", "por_estacion": {c: 0 for c in est}},
            "estaciones": est,
        }
        ruta_ficha(zona).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(zona, len(est), "estaciones,", min(alt), "-", max(alt), "m")


def ruta_rejilla(zona):
    return WEB / "datos" / f"rejilla_{zona}.csv"


def cmd_rejilla(zona):
    """El mismo procedimiento que la rejilla de Andalucia y Extremadura, con otras provincias y estaciones."""
    R = modulo(f"rejilla_{zona}", WEB / "rejilla_peninsula.py")
    f = ficha(zona)
    R.BBOX, R.PROVINCIAS = TODAS[zona]["bbox"], TODAS[zona]["provincias"]
    R.OUT, R.OUT_MANIFEST = ruta_rejilla(zona), WEB / "datos" / f"rejilla_{zona}.manifest.json"
    R.FICHA = ruta_ficha(zona)
    R.estaciones = lambda ficha=None: (f["estaciones"], f["dominio"])
    R.cmd_calcular()


def ruta_clima(zona):
    return WEB / "datos" / f"clima_{zona}.json"


def cmd_clima_cv(pm10):
    """Lo mismo para la C. Valenciana, con la PM del 10 (referencia.py calcular, fuera del repo)."""
    sys.path.insert(0, str(ROOT / "src"))
    S = modulo("prototipo_semanal", WEB / "semanal.py")
    ref = Path(pm10) / "reference_10.csv"
    clim = S.climatologia_iso(ref)
    zona = "comunitat_valenciana"
    c = {s: clim[s] for s in ficha(zona)["estaciones"]}
    ruta_clima(zona).write_text(json.dumps(
        {"que": "media diaria de ET0_PM_FAO56_V1 por semana ISO, 2004-2019 (10, referencia.py calcular)",
         "sha256_referencia": hashlib.sha256(ref.read_bytes()).hexdigest(), "clima": c}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(zona, len(c), "estaciones con media historica")


def cmd_clima(pm07):
    """Media diaria por semana ISO 2004-2019 de la PM del 07 (referencia.py calcular, fuera del repo)."""
    sys.path.insert(0, str(ROOT / "src"))
    S = modulo("prototipo_semanal", WEB / "semanal.py")
    ref = Path(pm07) / "reference_07.csv"
    clim = S.climatologia_iso(ref)
    for zona in ZONAS:
        c = {s: clim[s] for s in ficha(zona)["estaciones"]}
        ruta_clima(zona).write_text(json.dumps(
            {"que": "media diaria de ET0_PM_FAO56_V1 por semana ISO, 2004-2019 (07, referencia.py calcular)",
             "sha256_referencia": hashlib.sha256(ref.read_bytes()).hexdigest(), "clima": c}, ensure_ascii=False) + "\n", encoding="utf-8")
        print(zona, len(c), "estaciones con media historica")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["ficha"]:
        cmd_ficha()
    elif a == ["ficha-nuevas"]:
        cmd_ficha_nuevas()
    elif len(a) == 2 and a[0] == "rejilla" and a[1] in TODAS:
        cmd_rejilla(a[1])
    elif len(a) == 2 and a[0] == "clima":
        cmd_clima(a[1])
    elif len(a) == 2 and a[0] == "clima-cv":
        cmd_clima_cv(a[1])
    else:
        raise SystemExit(__doc__)
