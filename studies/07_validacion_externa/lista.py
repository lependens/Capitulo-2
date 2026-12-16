"""Estudio 07, fase 1: lista de estaciones incluidas (antes de calcular ninguna metrica).

Regla (thresholds_v7.json, stations.inclusion y stations.minimum; adenda 4 del 06):
  CLM y MU: la del 06, >= 8 anios con >= 300 dias de PM valida en 2004-2019, >= 3 en 2020-2025, QA distinto de FAIL.
  GAL:      >= 3 anios con >= 300 dias en 2020-2025 y QA distinto de FAIL.
  Universo sin estaciones 'bajo plastico' (nombre del catalogo, sin mayusculas ni tildes).
  Si CLM o MU quedan con menos de 10 incluidas, esa region pasa a descriptiva.

    python studies/07_validacion_externa/lista.py --conteos DIR/conteos_pm_validos.csv --qa DIR/qa_automatico.csv

Lee solo recuentos de dias validos y estados de QA (salida de referencia.py calcular), nunca valores de PM.
Escribe data/estaciones_incluidas.csv, data/conteos_pm_validos.csv, data/qa_automatico.csv y
data/lista.manifest.json con los SHA256.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
REGIONS = ("CLM", "MU", "GAL")
MIN_REGION = 10

_spec = importlib.util.spec_from_file_location("s06_lista", ROOT / "studies" / "06_andalucia_extremadura" / "lista.py")
l06 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(l06)


def bajo_plastico(name):
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return "bajo plastico" in s


def include(catalog, counts, qa):
    status = {r["station_code"]: r["qa_status"] for r in qa}
    out = []
    for st in catalog:
        c, reg = st["station_code"], st["region"]
        if status.get(c) in (None, "FAIL", "AUSENTE") or bajo_plastico(st.get("name")):
            continue
        ndev, ntest = l06.years_ok(counts, c, l06.DEV), l06.years_ok(counts, c, l06.TEST)
        ok = ntest >= l06.MIN_TEST if reg == "GAL" else (ndev >= l06.MIN_DEV and ntest >= l06.MIN_TEST)
        if ok:
            out.append({"station_code": c, "region": reg, "anios_dev_300": ndev, "anios_test_300": ntest,
                        "qa_status": status[c]})
    return sorted(out, key=lambda r: r["station_code"])


def papel(inc):
    n = {reg: sum(r["region"] == reg for r in inc) for reg in REGIONS}
    rol = {reg: ("descriptiva" if reg == "GAL" or n[reg] < MIN_REGION else "confirmatoria") for reg in REGIONS}
    return n, rol


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--conteos", required=True, type=Path)
    ap.add_argument("--qa", required=True, type=Path)
    a = ap.parse_args(argv)
    shutil.copyfile(a.conteos, DATA / "conteos_pm_validos.csv")
    shutil.copyfile(a.qa, DATA / "qa_automatico.csv")
    catalog = l06.read_csv(DATA / "catalogo_descarga.csv")
    excl = sorted(r["station_code"] for r in catalog if bajo_plastico(r.get("name")))
    inc = include(catalog, l06.read_csv(DATA / "conteos_pm_validos.csv"), l06.read_csv(DATA / "qa_automatico.csv"))
    l06.write(DATA / "estaciones_incluidas.csv", inc,
              ["station_code", "region", "anios_dev_300", "anios_test_300", "qa_status"])
    n, rol = papel(inc)
    man = {"regla": "thresholds_v7.json stations.inclusion (CLM y MU: la del 06; GAL: solo 2020-2025) y "
                    "stations.minimum; universo sin estaciones bajo plastico (thresholds_v6_4.json)",
           "excluidas_bajo_plastico": excl, "n_incluidas": n, "papel": rol,
           "sha256": {p: l06.sha256(DATA / p) for p in ("estaciones_incluidas.csv", "conteos_pm_validos.csv",
                                                         "qa_automatico.csv", "catalogo_descarga.csv")}}
    (DATA / "lista.manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(man, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
