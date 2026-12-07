"""Estudio 06, fase 3: lista de estaciones incluidas y subconjunto de 40 para la curva de radio (antes de entrenar).

Regla (thresholds_v6.json, stations.inclusion, con el QA de la adenda thresholds_v6_1.json):
  >= 8 anios con >= 300 dias de PM valida en DESARROLLO 2004-2019, >= 3 anios con >= 300 dias en TEST 2020-2025
  y QA de estacion distinto de FAIL.
Subconjunto (stations.radius_subset): 40 estaciones al azar entre las incluidas, semilla 20261201, estratificadas por
region en proporcion a su numero (redondeo al entero mas cercano para Andalucia; Extremadura el resto). Dentro de
cada region se ordenan los codigos y se usa numpy.random.default_rng(semilla).choice sin reemplazo, primero
Andalucia y luego Extremadura con el mismo generador.

    python studies/06_andalucia_extremadura/lista.py --conteos DIR/conteos_pm_validos.csv --qa DIR/qa_automatico.csv

Lee solo recuentos de dias validos y estados de QA (salida de referencia.py calcular), nunca valores de PM.
Escribe data/estaciones_incluidas.csv, data/subconjunto_radio.csv, data/conteos_pm_validos.csv,
data/qa_automatico.csv y data/lista.manifest.json con los SHA256.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
SEED = 20261201
N_SUBSET = 40
DEV = (2004, 2019)
TEST = (2020, 2025)
MIN_DAYS, MIN_DEV, MIN_TEST = 300, 8, 3


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def years_ok(counts, code, span):
    return sum(1 for r in counts if r["station_code"] == code and span[0] <= int(r["year"]) <= span[1]
               and int(r["dias_pm_validos"]) >= MIN_DAYS)


def include(catalog, counts, qa):
    status = {r["station_code"]: r["qa_status"] for r in qa}
    out = []
    for st in catalog:
        c = st["station_code"]
        if status.get(c) in (None, "FAIL", "AUSENTE"):
            continue
        ndev, ntest = years_ok(counts, c, DEV), years_ok(counts, c, TEST)
        if ndev >= MIN_DEV and ntest >= MIN_TEST:
            out.append({"station_code": c, "region": st["region"], "anios_dev_300": ndev, "anios_test_300": ntest,
                        "qa_status": status[c]})
    return sorted(out, key=lambda r: r["station_code"])


def radius_subset(included, n=N_SUBSET, seed=SEED):
    import numpy as np
    rng = np.random.default_rng(seed)
    by = {reg: sorted(r["station_code"] for r in included if r["region"] == reg) for reg in ("Andalucia", "Extremadura")}
    total = sum(len(v) for v in by.values())
    if total < n:
        raise ValueError(f"solo {total} incluidas, menos de {n}")
    n_and = int(round(n * len(by["Andalucia"]) / total))
    n_and = min(n_and, len(by["Andalucia"]))
    alloc = {"Andalucia": n_and, "Extremadura": n - n_and}
    if alloc["Extremadura"] > len(by["Extremadura"]):
        raise ValueError("no hay bastantes estaciones de Extremadura para la asignacion proporcional")
    chosen = []
    for reg in ("Andalucia", "Extremadura"):
        pick = rng.choice(len(by[reg]), size=alloc[reg], replace=False)
        chosen += [{"station_code": by[reg][i], "region": reg} for i in sorted(pick)]
    return chosen, alloc


def write(path, rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    Path(path).write_text(buf.getvalue(), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--conteos", required=True, type=Path)
    ap.add_argument("--qa", required=True, type=Path)
    a = ap.parse_args(argv)
    shutil.copyfile(a.conteos, DATA / "conteos_pm_validos.csv")
    shutil.copyfile(a.qa, DATA / "qa_automatico.csv")
    catalog = read_csv(DATA / "catalogo_descarga.csv")
    inc = include(catalog, read_csv(DATA / "conteos_pm_validos.csv"), read_csv(DATA / "qa_automatico.csv"))
    excl = set(json.loads((DATA / "catalogo_estaciones.manifest.json").read_text())["excluidas_adenda_4_bajo_plastico"])
    assert not excl & {r["station_code"] for r in inc}, "estacion bajo plastico en la lista (adenda 4)"
    write(DATA / "estaciones_incluidas.csv", inc,
          ["station_code", "region", "anios_dev_300", "anios_test_300", "qa_status"])
    sub, alloc = radius_subset(inc)
    write(DATA / "subconjunto_radio.csv", sub, ["station_code", "region"])
    man = {"regla": "thresholds_v6.json stations.inclusion + QA de thresholds_v6_1.json; universo sin las estaciones "
                    "bajo plastico (thresholds_v6_4.json)", "excluidas_adenda_4": sorted(excl),
           "semilla": SEED, "n_subconjunto": N_SUBSET, "asignacion": alloc,
           "n_incluidas": {reg: sum(r["region"] == reg for r in inc) for reg in ("Andalucia", "Extremadura")},
           "sha256": {p: sha256(DATA / p) for p in ("estaciones_incluidas.csv", "subconjunto_radio.csv",
                                                     "conteos_pm_validos.csv", "qa_automatico.csv",
                                                     "catalogo_descarga.csv")}}
    (DATA / "lista.manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(man, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
