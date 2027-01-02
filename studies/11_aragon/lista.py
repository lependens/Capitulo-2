"""Estudio 11, fase 1: lista de estaciones, publicada ANTES de calcular o mirar ninguna ET0 de Aragon.

    python studies/11_aragon/lista.py --conteos DIR/conteos_pm_validos.csv --qa DIR/qa_automatico.csv --build DIR/build_info.json

Regla de thresholds_v11.json (stations.inclusion), literal: al menos 3 anios con >= 300 dias de PM valida en 2020-2025,
QA distinto de FAIL y sin las 'bajo plastico'. Con menos de 20 estaciones el estudio pasa a descriptivo. Usa las
funciones de lista.py del 10. Lee solo recuentos de dias validos y estados de QA, nunca valores de PM.
Escribe en data/: estaciones_incluidas.csv, catalogo_descarga.csv (lo que se pide a Open-Meteo), conteos_pm_validos.csv,
qa_automatico.csv y lista.manifest.json (SHA256 y commit de Capitulo-1). El manifiesto lleva tambien el SHA256 de la PM
y de las entradas SIAR, que se quedan fuera del repo: run.py comprueba que usa las mismas.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _datos():
    spec = importlib.util.spec_from_file_location("e11_datos", HERE / "datos.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["e11_datos"] = mod
    spec.loader.exec_module(mod)
    return mod


datos = sys.modules.get("e11_datos") or _datos()
l10 = datos._load("e11_lista10", datos.S10 / "lista.py")
l06, cat06 = l10.l06, datos.cat06
DATA = HERE / "data"
MIN_ARA = 20
BAJA_PEDIDA_APARTE = "HU11"


def incluidas(cat, conteos, qa):
    e = l10._estado(qa)
    f = [l10._fila(s, conteos, e) for s in cat if l10._sirve(s, e)]
    return sorted((r for r in f if r["anios_test_300"] >= l06.MIN_TEST), key=lambda r: r["station_code"])


def motivos(cat, conteos, qa):
    """Por que no entra cada candidata."""
    e = l10._estado(qa)
    dentro = {r["station_code"] for r in incluidas(cat, conteos, qa)}
    out = {}
    for s in cat:
        c = s["station_code"]
        if c not in dentro:
            out[c] = ("bajo plastico" if l10.l07.bajo_plastico(s.get("name"))
                      else f"QA {e.get(c, 'AUSENTE')}" if not l10._sirve(s, e)
                      else f"{l06.years_ok(conteos, c, l06.TEST)} anios con >= {l06.MIN_DAYS} dias en 2020-2025")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--conteos", required=True, type=Path)
    ap.add_argument("--qa", required=True, type=Path)
    ap.add_argument("--build", required=True, type=Path, help="build_info.json de referencia.py (commit de Capitulo-1)")
    a = ap.parse_args(argv)
    shutil.copyfile(a.conteos, DATA / "conteos_pm_validos.csv")
    shutil.copyfile(a.qa, DATA / "qa_automatico.csv")
    cat = datos.leer(datos.CANDIDATAS)
    con, qa = datos.leer(DATA / "conteos_pm_validos.csv"), datos.leer(DATA / "qa_automatico.csv")
    inc = incluidas(cat, con, qa)
    l06.write(DATA / "estaciones_incluidas.csv", inc, l10.CAMPOS)
    codigos = {r["station_code"] for r in inc}
    cat06.write_csv(DATA / "catalogo_descarga.csv", [s for s in cat if s["station_code"] in codigos])
    info = json.loads(a.build.read_text(encoding="utf-8"))
    man = {"regla": "thresholds_v11.json, stations.inclusion, sin cambios",
           "capitulo1_commit": info["capitulo1_git_sha"], "raw_subdir": info["raw_subdir"],
           "siar_science_version": info["siar_science_version"],
           "pm_fuera_del_repo": {n: l06.sha256(a.build.parent / n) for n in ("reference_11.csv", "siar_inputs_11.csv")},
           "n_candidatas": len(cat), "n_incluidas": len(inc),
           "papel": "confirmatoria" if len(inc) >= MIN_ARA else "descriptiva",
           "HU11_en_datos": any(r["station_code"] == BAJA_PEDIDA_APARTE and r["qa_status"] != "AUSENTE" for r in qa),
           "HU11_incluida": BAJA_PEDIDA_APARTE in codigos,
           "candidatas_no_incluidas": motivos(cat, con, qa),
           "sha256": {p: l06.sha256(DATA / p) for p in (
               "estaciones_incluidas.csv", "catalogo_descarga.csv", "catalogo_candidatas.csv",
               "conteos_pm_validos.csv", "qa_automatico.csv")}}
    (DATA / "lista.manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(man, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
