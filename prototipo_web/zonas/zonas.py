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

    python prototipo_web/zonas/zonas.py ficha            # zonas/<zona>.json desde el 07 (una vez)
    python prototipo_web/zonas/zonas.py rejilla ZONA     # datos/rejilla_<zona>.csv (en Actions: red y rasterio)
    python prototipo_web/zonas/zonas.py clima PM07       # datos/clima_<zona>.json (una vez; reference_07.csv)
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

ZONAS = {
    "murcia": {"region_07": "MU", "nombre": "Murcia", "provincias": {"Murcia"}, "bbox": (-2.4, 37.3, -0.6, 38.8)},
    "castilla_la_mancha": {"region_07": "CLM", "nombre": "Castilla-La Mancha",
                           "provincias": {"Albacete", "Ciudad Real", "Cuenca", "Guadalajara", "Toledo"},
                           "bbox": (-5.5, 37.9, -0.8, 41.4)},
}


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


def ruta_rejilla(zona):
    return WEB / "datos" / f"rejilla_{zona}.csv"


def cmd_rejilla(zona):
    """El mismo procedimiento que la rejilla de Andalucia y Extremadura, con otras provincias y estaciones."""
    R = modulo(f"rejilla_{zona}", WEB / "rejilla_peninsula.py")
    f = ficha(zona)
    R.BBOX, R.PROVINCIAS = ZONAS[zona]["bbox"], ZONAS[zona]["provincias"]
    R.OUT, R.OUT_MANIFEST = ruta_rejilla(zona), WEB / "datos" / f"rejilla_{zona}.manifest.json"
    R.FICHA = ruta_ficha(zona)
    R.estaciones = lambda ficha=None: (f["estaciones"], f["dominio"])
    R.cmd_calcular()


def ruta_clima(zona):
    return WEB / "datos" / f"clima_{zona}.json"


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
    elif len(a) == 2 and a[0] == "rejilla" and a[1] in ZONAS:
        cmd_rejilla(a[1])
    elif len(a) == 2 and a[0] == "clima":
        cmd_clima(a[1])
    else:
        raise SystemExit(__doc__)
