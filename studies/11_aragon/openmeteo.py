"""Descarga de Open-Meteo del estudio 11: a quien le toca y cuanto se puede pedir hoy. Reutiliza openmeteo.py del 10.

    python studies/11_aragon/openmeteo.py turno                 'archive' si toca, o nada
    python studies/11_aragon/openmeteo.py delante-del-ifs       trozos que van antes que ecmwf_ifs025 del 06.4
    python studies/11_aragon/openmeteo.py args                  opciones del backfill
    python studies/11_aragon/openmeteo.py peso                  llamadas ponderadas que faltan
    python studies/11_aragon/openmeteo.py pendientes            trozos estacion-anio que faltan
    python studies/11_aragon/openmeteo.py presupuesto [--tope N] [--por-hora H]
    python studies/11_aragon/openmeteo.py lista | verificar --antes L | empaquetar --antes L --tar T --asset N
    python studies/11_aragon/openmeteo.py comprobar --dir D     SHA256 de los .tar de la release datos-11-om

Cola (thresholds_v11 y README): lluvia del 05.3 -> 10 A y B -> 10 C -> 11 -> ecmwf_ifs025 del 06.4. Aqui no se pide
nada mientras quede un trozo de los de delante, este o no autorizada la parte C.
Presupuesto: el tope y el ritmo por hora vigentes en .github/workflows/estudio10_openmeteo.yml, menos lo gastado hoy
(dia UTC) por el 06.4, el 05.3, el 10 y este estudio. El 06.4 usa este mismo fichero para ecmwf_ifs025, con su tope:
asi espera al 11 y tambien descuenta lo que haya gastado.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
RAW = DATA / "raw_om"
ASSETS = DATA / "assets_openmeteo.csv"
CATALOGO = DATA / "catalogo_descarga.csv"
WORKFLOW_10 = ROOT / ".github/workflows/estudio10_openmeteo.yml"
PRODUCTO = "archive"


def _load(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


O10 = _load("e11_openmeteo10", ROOT / "studies/10_mas_regiones/openmeteo.py")
D4, d6 = O10.D4, O10.d6
PERIODO = O10.PERIODOS[PRODUCTO]                      # el mismo que el 10: 2020-01-01..2026-10-31


def pendientes(raw=RAW):
    return D4.pendientes(PRODUCTO, raw_dir=raw, estaciones=CATALOGO)


def de_delante(raw10=None, raw064=None, raw053=None):
    """Trozos que van antes que el 11: 06.4 (best_match), 05.3 y las partes A, B y C del 10."""
    raw10 = raw10 or O10.RAW
    return (sum(O10.de_otros(raw064, raw053))
            + sum(len(O10.pendientes(p, raw10)) for p in ("archive", "previous_runs")))


def turno(raw=RAW, **delante):
    n = de_delante(**delante)
    if n:
        return "", f"antes van {n} trozos del 06.4, el 05.3 y el 10: no se gasta su cuota"
    n = len(pendientes(raw))
    return (PRODUCTO, f"faltan {n} trozos") if n else ("", "todo descargado")


def delante_del_ifs(raw=RAW, raw10=None, raw064=None, raw053=None, autorizada=None):
    """Lo que ecmwf_ifs025 del 06.4 espera: lo de antes (regla del 10) y, ademas, este estudio."""
    antes = O10.delante_del_ifs(raw10 or O10.RAW, raw064, raw053, autorizada or O10.AUTORIZADA)
    return antes + len(pendientes(raw))


def vigente(nombre, workflow=WORKFLOW_10):
    """TOPE o POR_HORA tal como estan hoy en el workflow del 10."""
    m = re.search(rf'^\s*{nombre}:\s*"(\d+)"', Path(workflow).read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit(f"no encuentro {nombre} en {Path(workflow).name}")
    return float(m.group(1))


def presupuesto(tope=None, por_hora=None, now=None, raw=RAW, raw10=None, raw064=None, raw053=None, raw15=None):
    now = now or datetime.now(timezone.utc)
    tope = vigente("TOPE") if tope is None else tope
    por_hora = vigente("POR_HORA") if por_hora is None else por_hora
    mio = D4.gastado_por_dia(raw).get(now.strftime("%Y-%m-%d"), 0.0)
    return O10.presupuesto(tope - mio, por_hora, now=now, raw=raw10 or O10.RAW, raw064=raw064, raw053=raw053, raw15=raw15)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("turno", "delante-del-ifs", "args", "peso", "pendientes", "lista"):
        sub.add_parser(n)
    p = sub.add_parser("presupuesto")
    p.add_argument("--tope", type=float)
    p.add_argument("--por-hora", type=float)
    sub.add_parser("verificar").add_argument("--antes", required=True)
    e = sub.add_parser("empaquetar")
    for x in ("--antes", "--tar", "--asset"):
        e.add_argument(x, required=True)
    sub.add_parser("comprobar").add_argument("--dir", required=True)
    a = ap.parse_args(argv)
    antes = Path(a.antes).read_text(encoding="utf-8").split() if getattr(a, "antes", None) else []
    if a.cmd == "turno":
        prod, por_que = turno()
        print(por_que, file=sys.stderr)
        print(prod)
    elif a.cmd == "delante-del-ifs":
        print(delante_del_ifs())
    elif a.cmd == "args":
        print(f"--product {PRODUCTO} --start {PERIODO[0]} --end {PERIODO[1]} "
              f"--stations-csv {CATALOGO.relative_to(ROOT).as_posix()}")
    elif a.cmd == "peso":
        print(round(D4.peso(pendientes(), PRODUCTO)))
    elif a.cmd == "pendientes":
        print(len(pendientes()))
    elif a.cmd == "presupuesto":
        print(presupuesto(a.tope, a.por_hora))
    elif a.cmd == "lista":
        print("\n".join(d6.present_files(RAW)) if RAW.exists() else "")
    elif a.cmd == "empaquetar":
        print(d6.package(antes, Path(a.tar), a.asset, raw_dir=RAW, assets_csv=ASSETS))
    else:
        errs = D4.verificar_nuevos(antes, RAW) if a.cmd == "verificar" else d6.check_assets(a.dir, assets_csv=ASSETS)
        print(*errs, f"{len(errs)} errores", sep="\n")
        return 1 if errs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
