"""Estudio 10, fase 1: listas de estaciones, publicadas ANTES de calcular o mirar ninguna ET0 de la C. Valenciana.

    python studies/10_mas_regiones/lista.py --conteos DIR/conteos_pm_validos.csv --qa DIR/qa_automatico.csv

Reglas de thresholds_v10.json (stations y parte_B.universe), literales:
  parte A  CV: >= 3 anios con >= 300 dias de PM valida en 2020-2025, QA distinto de FAIL, sin las 'bajo plastico'.
  parte B  A, V, CS, AB y CU con >= 300 dias de PM valida en 2022 (QA distinto de FAIL, sin las 'bajo plastico').
  parte C  las incluidas de la CV y las del 07 en CLM y MU con >= 8 anios de >= 300 dias en 2004-2019.
Lee solo recuentos de dias validos y estados de QA (los del 10 y los publicados por el 07), nunca valores de PM.
Escribe en data/: estaciones_incluidas.csv, estaciones_parte_B.csv, estaciones_parte_C.csv, catalogo_descarga.csv (lo
que se pide a Open-Meteo para A y B), conteos_pm_validos.csv, qa_automatico.csv y lista.manifest.json (SHA256).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import datos  # noqa: E402

DATA = HERE / "data"
D07 = datos.S07 / "data"
l07 = datos._load("e10_lista07", datos.S07 / "lista.py")
l06 = l07.l06
MIN_CV = 20
CAMPOS = ["station_code", "region", "anios_dev_300", "anios_test_300", "qa_status"]
BAJO_CUBIERTA = re.compile(r"malla|invernadero|plastic", re.I)   # solo para avisar: la regla dice 'bajo plastico'


def _estado(qa):
    return {r["station_code"]: r["qa_status"] for r in qa}


def _sirve(st, estado):
    return estado.get(st["station_code"]) not in (None, "FAIL", "AUSENTE") and not l07.bajo_plastico(st.get("name"))


def _fila(st, conteos, estado):
    c = st["station_code"]
    return {"station_code": c, "region": st["region"], "anios_dev_300": l06.years_ok(conteos, c, l06.DEV),
            "anios_test_300": l06.years_ok(conteos, c, l06.TEST), "qa_status": estado[c]}


def parte_a(cat, conteos, qa):
    e = _estado(qa)
    f = [_fila(s, conteos, e) for s in cat if s["region"] == "CV" and _sirve(s, e)]
    return sorted((r for r in f if r["anios_test_300"] >= l06.MIN_TEST), key=lambda r: r["station_code"])


def prefijo(code):
    return "".join(ch for ch in code if ch.isalpha())


def parte_b(cat, conteos, qa):
    e = _estado(qa)
    n = {r["station_code"]: int(r["dias_pm_validos"]) for r in conteos if int(r["year"]) == 2022}
    return sorted(({"station_code": s["station_code"], "region": s["region"], "dias_2022": n[s["station_code"]]}
                   for s in cat if prefijo(s["station_code"]) in {"A", "V", "CS", "AB", "CU"} and _sirve(s, e)
                   and n.get(s["station_code"], 0) >= l06.MIN_DAYS), key=lambda r: r["station_code"])


def parte_c(inc_cv, inc07):
    f = list(inc_cv) + [r for r in inc07 if r["region"] in ("CLM", "MU")]
    return sorted(({k: r[k] for k in CAMPOS} for r in f if int(r["anios_dev_300"]) >= l06.MIN_DEV),
                  key=lambda r: r["station_code"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--conteos", required=True, type=Path)
    ap.add_argument("--qa", required=True, type=Path)
    a = ap.parse_args(argv)
    shutil.copyfile(a.conteos, DATA / "conteos_pm_validos.csv")
    shutil.copyfile(a.qa, DATA / "qa_automatico.csv")
    cat, cat07 = datos.leer(datos.CANDIDATAS), datos.leer(D07 / "catalogo_descarga.csv")
    con, qa = datos.leer(DATA / "conteos_pm_validos.csv"), datos.leer(DATA / "qa_automatico.csv")
    con07, qa07 = datos.leer(D07 / "conteos_pm_validos.csv"), datos.leer(D07 / "qa_automatico.csv")
    inc = parte_a(cat, con, qa)
    b = parte_b(cat + cat07, con + con07, qa + qa07)
    c = parte_c(inc, datos.leer(D07 / "estaciones_incluidas.csv"))
    l06.write(DATA / "estaciones_incluidas.csv", inc, CAMPOS)
    l06.write(DATA / "estaciones_parte_B.csv", b, ["station_code", "region", "dias_2022"])
    l06.write(DATA / "estaciones_parte_C.csv", c, CAMPOS)
    pedir = {r["station_code"] for r in inc} | {r["station_code"] for r in b if r["region"] == "CV"}
    datos.cat06.write_csv(DATA / "catalogo_descarga.csv", [s for s in cat if s["station_code"] in pedir])
    codigos = {r["station_code"] for r in inc}
    n = lambda rows, reg: sum(r["region"] == reg for r in rows)  # noqa: E731
    man = {"regla": "thresholds_v10.json, stations y parte_B.universe, sin cambios",
           "n_incluidas_CV": len(inc), "papel_parte_A": "confirmatoria" if len(inc) >= MIN_CV else "descriptiva",
           "n_parte_B": {r: n(b, r) for r in ("CV", "CLM")}, "n_parte_C": {r: n(c, r) for r in ("CV", "MU", "CLM")},
           "n_descarga": len(pedir),
           "candidatas_no_incluidas": sorted(r["station_code"] for r in cat if r["station_code"] not in codigos),
           "aviso_bajo_malla_o_invernadero_incluidas": sorted(
               r["station_code"] for r in cat if r["station_code"] in codigos and BAJO_CUBIERTA.search(r["name"])),
           "sha256": {p: l06.sha256(DATA / p) for p in (
               "estaciones_incluidas.csv", "estaciones_parte_B.csv", "estaciones_parte_C.csv", "catalogo_descarga.csv",
               "catalogo_candidatas.csv", "conteos_pm_validos.csv", "qa_automatico.csv")}}
    (DATA / "lista.manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(man, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
