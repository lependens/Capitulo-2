"""Estudio 07, fase 1: referencia PM_FAO56_V1 de CLM, Murcia y Galicia con el procedimiento del 06, sin cambios.

Importa studies/06_andalucia_extremadura/referencia.py (build_reference_from_raw.py + siar_science de Capitulo-1,
QA automatico estructural de la adenda 1 del 06, metadatos del catalogo SIAR, viento a 2 m). Lo unico que cambia es
la lista de estaciones (data/catalogo_descarga.csv del 07) y que no hay tramo 2000-2003.

    control-baleares --capitulo1 C1   el mismo camino reproduce reference_2020_2025.csv de Baleares (<= 0,005 mm/dia)
                                      -> results/control_baleares.json
    calcular --capitulo1 C1 --out DIR QA automatico + PM, 2004-01-01..2026-10-31. Escribe en DIR (FUERA del repo)
                                      reference_07.csv, siar_inputs_07.csv, qa_automatico.csv y
                                      conteos_pm_validos.csv. Solo los dos ultimos pasan al repo (lista.py) antes
                                      de publicar la lista; la PM no se mira.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
S06 = ROOT / "studies" / "06_andalucia_extremadura"
CATALOGO = HERE / "data" / "catalogo_descarga.csv"
RESULTS = HERE / "results"


def ref06():
    """referencia.py del 06 (carga build_reference_from_raw y catalogo del 06 al importarse)."""
    spec = importlib.util.spec_from_file_location("s06_referencia", S06 / "referencia.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def codes():
    with open(CATALOGO, newline="", encoding="utf-8") as f:
        return [r["station_code"] for r in csv.DictReader(f)]


def out_dir_fuera_del_repo(out_dir):
    out_dir = Path(out_dir).resolve()
    if out_dir == ROOT or ROOT in out_dir.parents:
        raise SystemExit("--out debe estar fuera del repo: la PM no entra en git hasta publicar la lista")
    return out_dir


def cmd_calcular(c1, raw_subdir, out_dir):
    r = ref06()
    out_dir = out_dir_fuera_del_repo(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    _, _, columns, _ = r.br.load_siar_science(c1)
    cs = codes()
    qa = r.qa_automatico(c1, raw_subdir, cs, columns, r.START, r.END)
    with open(out_dir / "qa_automatico.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["station_code", "qa_status", "problemas", "detalle", "raw_sha256"])
        for c in cs:
            w.writerow([c, qa[c]["status"], qa[c]["problemas"], qa[c]["detalle"], qa[c]["sha256"]])
    ok = [c for c in cs if qa[c]["status"] == "PASS"]
    info = r.build_batched(c1, raw_subdir, r.START, r.END, ok, out_dir, "07", "")
    for kind in ("reference", "siar_inputs"):  # build_batched nombra *_ae.csv (sufijo fijo del 06)
        (out_dir / f"{kind}_ae.csv").replace(out_dir / f"{kind}_07.csv")
    r.valid_counts(out_dir / "reference_07.csv").to_csv(out_dir / "conteos_pm_validos.csv", index=False,
                                                        lineterminator="\n")
    info["qa"] = {c: qa[c]["status"] for c in cs}
    (out_dir / "build_info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"QA: {sum(v['status'] == 'PASS' for v in qa.values())} PASS, "
          f"{sum(v['status'] == 'FAIL' for v in qa.values())} FAIL, "
          f"{sum(v['status'] == 'AUSENTE' for v in qa.values())} sin fichero. Salida en {out_dir}")


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("control-baleares", "calcular"):
        s = sub.add_parser(name)
        s.add_argument("--capitulo1", required=True, type=Path)
        s.add_argument("--raw-subdir", default="datos_siar_v3")
        if name == "calcular":
            s.add_argument("--out", required=True, type=Path)
        else:
            s.add_argument("--out", type=Path, default=RESULTS / "control_baleares.json")
    a = p.parse_args(argv)
    if a.cmd == "control-baleares":
        ref06().cmd_control(a.capitulo1, a.raw_subdir, a.out)
    else:
        cmd_calcular(a.capitulo1, a.raw_subdir, a.out)


if __name__ == "__main__":
    main()
