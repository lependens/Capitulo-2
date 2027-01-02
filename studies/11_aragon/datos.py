"""Estudio 11, fase 1: catalogo de Aragon (HU, TE y Z). Sin PM.

    python studies/11_aragon/datos.py catalogo

Sale de la respuesta Info/ESTACIONES que guardo el 06 (SHA256 en su .meta.json). Importa filas() del datos.py del 10
(build_rows del 06 con otras provincias y la correccion grados/UTM); aqui solo cambian las provincias.

Prefiltro por fechas (condicion necesaria de la regla de inclusion, no la regla): alta <= 2023-03-07 y sin baja o baja
>= 2022-10-27. El codigo de Zaragoza es Z seguido de digitos: region_of compara el prefijo alfabetico completo.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
S10 = ROOT / "studies/10_mas_regiones"
DATA = HERE / "data"
CATALOGO_ALL = DATA / "catalogo_estaciones.csv"      # todas las HU, TE y Z del catalogo
CANDIDATAS = DATA / "catalogo_candidatas.csv"        # prefiltro = 1
MANIFEST = DATA / "catalogo_estaciones.manifest.json"
REGIONS = {"ARA": ["HU", "TE", "Z"]}
N_CANDIDATAS = 48                                    # thresholds_v11.json, stations.candidatas


def _load(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


d10 = _load("e11_datos10", S10 / "datos.py")
cat06, d07, leer = d10.cat06, d10.d07, d10.leer


def cmd_catalogo():
    body, meta = cat06.load_raw()
    corregidas = {}
    filas = d10.filas(body, REGIONS, d10.FECHAS_A, corregidas)
    cand = [r for r in filas if r["prefiltro"]]
    if len(cand) != N_CANDIDATAS:
        raise SystemExit(f"se esperaban {N_CANDIDATAS} candidatas y salen {len(cand)}")
    DATA.mkdir(parents=True, exist_ok=True)
    cat06.write_csv(CATALOGO_ALL, filas)
    cat06.write_csv(CANDIDATAS, cand)
    man = {"source": cat06.RAW.relative_to(ROOT).as_posix(), "sha256_response": meta["sha256_response"],
           "regiones": REGIONS, "prefiltro": [x.isoformat() for x in d10.FECHAS_A],
           "n": {"catalogo": len(filas), "candidatas": len(cand)},
           "fuera_por_fechas": sorted(r["station_code"] for r in filas if not r["prefiltro"]),
           "coordenadas_de_las_UTM": corregidas,
           "sha256": {p.name: d07.des06.sha256_file(p) for p in (CATALOGO_ALL, CANDIDATAS)}}
    MANIFEST.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(man, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["catalogo"])
    ap.parse_args()
    cmd_catalogo()
