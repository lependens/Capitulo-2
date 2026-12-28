"""Estudio 10, fase 1: catalogo de la Comunitat Valenciana (y de las AB y CU que faltan para la parte B). Sin PM.

    python studies/10_mas_regiones/datos.py catalogo

Sale de la respuesta Info/ESTACIONES que guardo el 06 (SHA256 en su .meta.json). Importa el catalogo.py y el
descarga.py del 06 a traves del datos.py del 07; aqui solo cambian las provincias y las fechas del prefiltro.

El prefiltro es una condicion necesaria de la regla de inclusion, no la regla:
  parte A (A, CS, V): 3 anios con >= 300 dias en 2020-2025 -> alta <= 2023-03-07 y sin baja o baja >= 2022-10-27.
  parte B (AB, CU): 300 dias en 2022 -> alta <= 2022-03-07 y la misma baja. Solo las que el 07 no calculo.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
S07 = ROOT / "studies/07_validacion_externa"
CATALOGO_ALL = DATA / "catalogo_estaciones.csv"      # las 81 de A, CS y V
CANDIDATAS = DATA / "catalogo_candidatas.csv"        # prefiltro = 1, mas las AB y CU de la parte B
MANIFEST = DATA / "catalogo_estaciones.manifest.json"
REGION_A = {"CV": ["A", "CS", "V"]}
REGION_B = {"CLM": ["AB", "CU"]}
FECHAS_A = (date(2023, 3, 7), date(2022, 10, 27))    # (alta maxima, baja minima)
FECHAS_B = (date(2022, 3, 7), date(2022, 10, 27))
N_CV = 81                                            # recuento del README, antes de ejecutar


def _load(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


d07 = _load("e10_datos07", S07 / "datos.py")
cat06 = d07.cat06


def filas(body, regiones, fechas):
    """build_rows del 06 con otras provincias y otras fechas de prefiltro (se restauran al salir)."""
    antes = cat06.REGIONS, cat06.LAST_INSTALL, cat06.FIRST_BAJA
    try:
        cat06.REGIONS, cat06.LAST_INSTALL, cat06.FIRST_BAJA = regiones, *fechas
        return cat06.build_rows(body)
    finally:
        cat06.REGIONS, cat06.LAST_INSTALL, cat06.FIRST_BAJA = antes


def leer(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def cmd_catalogo():
    body, meta = cat06.load_raw()
    cv = filas(body, REGION_A, FECHAS_A)
    if len(cv) != N_CV:
        raise SystemExit(f"se esperaban {N_CV} estaciones de A, CS y V y salen {len(cv)}")
    ya07 = {r["station_code"] for r in leer(d07.CATALOGO)}
    b = [r for r in filas(body, REGION_B, FECHAS_B) if r["prefiltro"] and r["station_code"] not in ya07]
    cand = [r for r in cv if r["prefiltro"]] + b
    cat06.write_csv(CATALOGO_ALL, cv)
    cat06.write_csv(CANDIDATAS, cand)
    sha = d07.des06.sha256_file
    man = {"source": cat06.RAW.relative_to(ROOT).as_posix(), "sha256_response": meta["sha256_response"],
           "regiones": {**REGION_A, "parte_B_sin_calcular_en_el_07": REGION_B["CLM"]},
           "prefiltro_A": [x.isoformat() for x in FECHAS_A], "prefiltro_B": [x.isoformat() for x in FECHAS_B],
           "n": {"CV": len(cv), "CV_candidatas": sum(r["prefiltro"] for r in cv), "AB_CU_extra": len(b)},
           "sha256": {p.name: sha(p) for p in (CATALOGO_ALL, CANDIDATAS)}}
    MANIFEST.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(man["n"], indent=2), [r["station_code"] for r in b])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["catalogo"])
    ap.parse_args()
    cmd_catalogo()
