"""Estudio 10, fase 1: referencia PM_FAO56_V1 de las candidatas con el procedimiento del 06 y el 07, sin cambios.

    python studies/10_mas_regiones/referencia.py control-baleares --capitulo1 C1    -> results/control_baleares.json
    python studies/10_mas_regiones/referencia.py calcular --capitulo1 C1 --out DIR   (DIR FUERA del repo)

Es el referencia.py del 07 con otra lista de estaciones. Escribe en DIR reference_10.csv y siar_inputs_10.csv, que NO
se abren hasta que la lista este en main con su SHA256, y qa_automatico.csv y conteos_pm_validos.csv, que son lo unico
que lee lista.py. Por pantalla solo salen recuentos de QA.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import datos  # noqa: E402

r07 = datos._load("e10_referencia07", datos.S07 / "referencia.py")


def calcular(c1, raw_subdir, out):
    antes = r07.CATALOGO
    try:
        r07.CATALOGO = datos.CANDIDATAS
        r07.cmd_calcular(c1, raw_subdir, out)
    finally:
        r07.CATALOGO = antes
    for k in ("reference", "siar_inputs"):          # el 07 pone su sufijo
        (Path(out) / f"{k}_07.csv").replace(Path(out) / f"{k}_10.csv")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["control-baleares", "calcular"])
    ap.add_argument("--capitulo1", required=True, type=Path)
    ap.add_argument("--raw-subdir", default="datos_siar_v3")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "control-baleares":
        r07.ref06().cmd_control(a.capitulo1, a.raw_subdir, a.out or HERE / "results/control_baleares.json")
    elif a.out is None:
        ap.error("calcular necesita --out")
    else:
        calcular(a.capitulo1, a.raw_subdir, a.out)


if __name__ == "__main__":
    main()
