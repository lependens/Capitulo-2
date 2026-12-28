"""Lluvia de Open-Meteo (R0) del estudio 05.3: que falta y cuanto se puede pedir hoy. Reutiliza datos064.py del 06.4.

    python studies/05_3_lluvia_peninsula/openmeteo.py turno          # «si» si best_match del 06.4 esta completo y aqui falta algo
    python studies/05_3_lluvia_peninsula/openmeteo.py presupuesto --tope 7000 --por-hora 3000
    python studies/05_3_lluvia_peninsula/openmeteo.py verificar      # SHA256 de cada crudo contra el manifiesto; que falta

La descarga la hace `python -m openmeteo_et0 backfill --product archive_lluvia`, como en el 05.
"""

import argparse
import importlib.util
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RAW = HERE / "data/raw_om"
PRODUCTO = "archive_lluvia"
_spec = importlib.util.spec_from_file_location("datos064_para_053", ROOT / "studies/06_4_prevision_peninsula/datos064.py")
D4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D4)
sys.path.insert(0, str(ROOT / "src"))
# Orden del 2026-12-28 (Josep): best_match del 06.4, lluvia del 05.3, archive y parte C del 10 y, al final,
# ecmwf_ifs025 del 06.4 (solo informativo). Aqui solo se espera a best_match.
DEL_064 = ("previous_runs",)
D4.PERIODOS[PRODUCTO] = ("2020-01-01", "2026-10-31")   # solo en esta copia del modulo


def pendientes(raw=RAW):
    return D4.pendientes(PRODUCTO, raw_dir=raw)


def turno(raw=RAW, raw064=D4.RAWS["om"]):
    """(le toca, trozos que faltan al 06.4, trozos que faltan aqui)."""
    n4 = sum(len(D4.pendientes(p, raw_dir=raw064)) for p in DEL_064)
    n = len(pendientes(raw))
    return n4 == 0 and n > 0, n4, n


def presupuesto(tope, por_hora, now=None, raw=RAW, raw064=D4.RAWS["om"]):
    """Tope diario menos lo gastado hoy por el 06.4 y por este estudio, sin pasar de medianoche (UTC)."""
    now = now or datetime.now(timezone.utc)
    del_064 = D4.gastado_por_dia(raw064).get(now.strftime("%Y-%m-%d"), 0.0)
    return D4.presupuesto(tope - del_064, por_hora, now=now, raw_dir=raw)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="que", required=True)
    sub.add_parser("turno")
    p = sub.add_parser("presupuesto")
    p.add_argument("--tope", type=float, required=True)
    p.add_argument("--por-hora", type=float, required=True)
    sub.add_parser("verificar")
    a = ap.parse_args(argv)
    if a.que == "turno":
        si, n4, n = turno()
        print(f"faltan {n4} trozos del 06.4 y {n} del 05.3", file=sys.stderr)
        print("si" if si else "no")
    elif a.que == "presupuesto":
        print(presupuesto(a.tope, a.por_hora))
    else:
        errs = D4.verificar_nuevos([], RAW) if RAW.exists() else []
        print(*errs, f"faltan {len(pendientes())} trozos; {len(errs)} errores", sep="\n")
        return 1 if errs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
