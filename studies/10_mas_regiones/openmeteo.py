"""Descargas de Open-Meteo del estudio 10: a quien le toca y cuanto se puede pedir hoy. Reutiliza datos064.py del 06.4.

    python studies/10_mas_regiones/openmeteo.py turno          producto que toca (archive, previous_runs) o nada
    python studies/10_mas_regiones/openmeteo.py delante-del-ifs         trozos que van antes que ecmwf_ifs025 del 06.4
    python studies/10_mas_regiones/openmeteo.py args --producto P       opciones del backfill
    python studies/10_mas_regiones/openmeteo.py peso --producto P       llamadas ponderadas que faltan
    python studies/10_mas_regiones/openmeteo.py presupuesto --tope 6500 --por-hora 3000
    python studies/10_mas_regiones/openmeteo.py lista
    python studies/10_mas_regiones/openmeteo.py verificar --antes L
    python studies/10_mas_regiones/openmeteo.py empaquetar --antes L --tar T --asset N
    python studies/10_mas_regiones/openmeteo.py comprobar --dir D       SHA256 de los .tar de la release

Turno (orden del 2026-12-28, Josep: lluvia del 05.3, archive de aqui, parte C si esta autorizada
y, al final, ecmwf_ifs025 del 06.4, que es solo informativo):
  - nada mientras al 06.4 (best_match) o al 05.3 (lluvia) les quede algun trozo;
  - primero archive (partes A y B: 2020-01-01..2026-10-31 en data/catalogo_descarga.csv);
  - previous_runs (parte C: 2024-01-20..2026-10-31 en las 118 de data/estaciones_parte_C.csv) solo si existe
    data/parte_C_autorizada.json, que se anade a mano cuando la fase A del 06.4 este cerrada y su regla haya elegido
    metodo (regla C4).
Presupuesto: tope de 6.500 ponderadas por dia UTC entre 06.4, 05.3 y 10. Con la web (~1.660) no se pasa de 9.000.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
RAW = DATA / "raw_om"
RAW_15 = HERE.parent / "15_modelos_por_zonas/data/raw_om"
ASSETS = DATA / "assets_openmeteo.csv"      # assets.csv es de la captura de ECMWF
AUTORIZADA = DATA / "parte_C_autorizada.json"
CATALOGO_C = DATA / "catalogo_parte_C.csv"
CATALOGOS = {"archive": DATA / "catalogo_descarga.csv", "previous_runs": CATALOGO_C}
PERIODOS = {"archive": ("2020-01-01", "2026-10-31"), "previous_runs": ("2024-01-20", "2026-10-31")}


def _load(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


O53 = _load("e10_openmeteo053", ROOT / "studies/05_3_lluvia_peninsula/openmeteo.py")   # carga su propio datos064
D4 = _load("e10_datos064", ROOT / "studies/06_4_prevision_peninsula/datos064.py")
D4.PERIODOS = PERIODOS                                          # solo en esta copia del modulo
d6 = D4._descarga06()
IFS = "previous_runs_ifs025"


def cmd_catalogo_c():
    """data/catalogo_parte_C.csv: metadatos de las estaciones de la parte C (formato de load_stations)."""
    quiero = {r["station_code"] for r in _leer(DATA / "estaciones_parte_C.csv")}
    filas = _leer(DATA / "catalogo_descarga.csv") + _leer(ROOT / "studies/07_validacion_externa/data/catalogo_descarga.csv")
    filas = sorted((r for r in filas if r["station_code"] in quiero), key=lambda r: r["station_code"])
    if {r["station_code"] for r in filas} != quiero:
        raise SystemExit("faltan estaciones de la parte C en los catalogos")
    with open(CATALOGO_C, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    print(len(filas))


def _leer(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pendientes(producto, raw=RAW):
    return D4.pendientes(producto, raw_dir=raw, estaciones=CATALOGOS[producto])


def de_otros(raw064=None, raw053=None):
    """Trozos que les faltan al 06.4 y al 05.3."""
    raw064 = raw064 or O53.D4.RAWS["om"]
    return (sum(len(O53.D4.pendientes(p, raw_dir=raw064)) for p in O53.DEL_064),
            len(O53.pendientes(raw053 or O53.RAW)))


def turno(raw=RAW, raw064=None, raw053=None, autorizada=AUTORIZADA):
    n4, n53 = de_otros(raw064, raw053)
    if n4 or n53:
        return "", f"faltan {n4} trozos del 06.4 y {n53} del 05.3: no se gasta su cuota"
    n = len(pendientes("archive", raw))
    if n:
        return "archive", f"partes A y B: faltan {n} trozos"
    if not Path(autorizada).exists():
        return "", "archive completo; la parte C espera a que cierre la fase A del 06.4"
    n = len(pendientes("previous_runs", raw))
    return ("previous_runs", f"parte C: faltan {n} trozos") if n else ("", "todo descargado")


def delante_del_ifs(raw=RAW, raw064=None, raw053=None, autorizada=AUTORIZADA):
    """Trozos que se descargan antes que ecmwf_ifs025 del 06.4: lluvia del 05.3, archive y, autorizada, la parte C."""
    c = len(pendientes("previous_runs", raw)) if Path(autorizada).exists() else 0
    return sum(de_otros(raw064, raw053)) + len(pendientes("archive", raw)) + c


def presupuesto(tope, por_hora, now=None, raw=RAW, raw064=None, raw053=None, raw15=None):
    """Tope diario menos lo gastado hoy por el 06.4, el 05.3, el 15 y este estudio, sin pasar de medianoche (UTC)."""
    now = now or datetime.now(timezone.utc)
    dia = now.strftime("%Y-%m-%d")
    otros = sum(D4.gastado_por_dia(x).get(dia, 0.0) for x in (raw064 or O53.D4.RAWS["om"], raw053 or O53.RAW, raw15 or RAW_15))   # 15: adenda 2
    return D4.presupuesto(tope - otros, por_hora, now=now, raw_dir=raw)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("turno", "delante-del-ifs", "lista", "catalogo-c"):
        sub.add_parser(n)
    for n in ("args", "peso", "pendientes"):
        sub.add_parser(n).add_argument("--producto", choices=list(PERIODOS), required=True)
    p = sub.add_parser("presupuesto")
    p.add_argument("--tope", type=float, required=True)
    p.add_argument("--por-hora", type=float, required=True)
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
        s, f = PERIODOS[a.producto]
        print(f"--product {a.producto} --start {s} --end {f} "
              f"--stations-csv {CATALOGOS[a.producto].relative_to(ROOT).as_posix()}")
    elif a.cmd == "peso":
        print(round(D4.peso(pendientes(a.producto), a.producto)))
    elif a.cmd == "pendientes":
        print(len(pendientes(a.producto)))
    elif a.cmd == "presupuesto":
        print(presupuesto(a.tope, a.por_hora))
    elif a.cmd == "lista":
        print("\n".join(d6.present_files(RAW)) if RAW.exists() else "")
    elif a.cmd == "catalogo-c":
        cmd_catalogo_c()
    elif a.cmd == "empaquetar":
        print(d6.package(antes, Path(a.tar), a.asset, raw_dir=RAW, assets_csv=ASSETS))
    else:
        errs = D4.verificar_nuevos(antes, RAW) if a.cmd == "verificar" else d6.check_assets(a.dir, assets_csv=ASSETS)
        print(*errs, f"{len(errs)} errores", sep="\n")
        return 1 if errs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
