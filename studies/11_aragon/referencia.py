"""Estudio 11, fase 1: referencia PM_FAO56_V1 de las candidatas con el procedimiento del 06 y el 07, sin cambios.

    python studies/11_aragon/referencia.py control-baleares --capitulo1 C1     -> results/control_baleares.json
    python studies/11_aragon/referencia.py calcular --capitulo1 C1 --out DIR    (DIR FUERA del repo)
    python studies/11_aragon/referencia.py horas-00 --capitulo1 C1 --pm DIR     -> results/control_horas_00.json

Es el referencia.py del 07 con otra lista de estaciones. Escribe en DIR reference_11.csv y siar_inputs_11.csv, que NO
se abren hasta que la lista este en main con su SHA256, y qa_automatico.csv y conteos_pm_validos.csv, que son lo unico
que lee lista.py. Por pantalla solo salen recuentos.

horas-00: la web nueva de SiAR deja en blanco las horas de las 00:00. Cuenta, en 2020-2025, los dias-estacion con
alguna columna Hor* vacia y cuantos de ellos se quedan sin PM valida, frente a los demas. Solo cuentas: del CSV de la
PM se usa unicamente si hay valor valido o no.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
import importlib.util  # noqa: E402


def _datos():
    spec = importlib.util.spec_from_file_location("e11_datos", HERE / "datos.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["e11_datos"] = mod
    spec.loader.exec_module(mod)
    return mod


datos = sys.modules.get("e11_datos") or _datos()
r07 = datos._load("e11_referencia07", datos.d07.HERE / "referencia.py")
HORAS = ("HorMinTempMax", "HorMinTempMin", "HorMinHumMax", "HorMinHumMin", "HorMinVelMax")
PERIODO = ("2020-01-01", "2025-12-31")


def calcular(c1, raw_subdir, out):
    antes = r07.CATALOGO
    try:
        r07.CATALOGO = datos.CANDIDATAS
        r07.cmd_calcular(c1, raw_subdir, out)
    finally:
        r07.CATALOGO = antes
    for k in ("reference", "siar_inputs"):          # el 07 pone su sufijo
        (Path(out) / f"{k}_07.csv").replace(Path(out) / f"{k}_11.csv")


def contar_horas(crudos, validos):
    """crudos: filas con Fecha, Estacion y Hor*; validos: conjunto de (estacion, fecha) con PM valida."""
    n = {"con_hora_vacia": [0, 0], "sin_hora_vacia": [0, 0]}     # [dias, sin PM valida]
    vacias = dict.fromkeys(HORAS, 0)
    for r in crudos:
        dia = r["Fecha"][:10]
        if not PERIODO[0] <= dia <= PERIODO[1]:
            continue
        v = [h for h in HORAS if not r[h].strip()]
        for h in v:
            vacias[h] += 1
        k = n["con_hora_vacia" if v else "sin_hora_vacia"]
        k[0] += 1
        k[1] += (r["Estacion"], dia) not in validos
    return {"periodo": list(PERIODO), "celdas_vacias_por_columna": vacias,
            **{k: {"dias_estacion": d, "sin_pm_valida": s, "pct_sin_pm_valida": round(100 * s / d, 3) if d else None}
               for k, (d, s) in n.items()}}


def pm_validos(reference_csv):
    """(estacion, fecha) con PM valida, como valid_counts del 06. No devuelve valores."""
    out = set()
    with open(reference_csv, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            x = r["ET0_PM_FAO56_V1"]
            if x and math.isfinite(float(x)) and float(x) >= 0 and r["quality_status"] in ("PASS", "WARN"):
                out.add((r["station_code"], r["date"]))
    return out


def cmd_horas(c1, raw_subdir, pm, out):
    def crudos():
        for s in datos.leer(datos.CANDIDATAS):
            p = Path(c1) / raw_subdir / f"{s['station_code']}_datos_completos.csv"
            if p.exists():
                with open(p, newline="", encoding="utf-8-sig") as f:
                    yield from csv.DictReader(f)
    res = contar_horas(crudos(), pm_validos(Path(pm) / "reference_11.csv"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["control-baleares", "calcular", "horas-00"])
    ap.add_argument("--capitulo1", required=True, type=Path)
    ap.add_argument("--raw-subdir", default="datos_siar_v3")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--pm", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "control-baleares":
        r07.ref06().cmd_control(a.capitulo1, a.raw_subdir, a.out or HERE / "results/control_baleares.json")
    elif a.cmd == "horas-00":
        if a.pm is None:
            ap.error("horas-00 necesita --pm")
        cmd_horas(a.capitulo1, a.raw_subdir, a.pm, a.out or HERE / "results/control_horas_00.json")
    elif a.out is None:
        ap.error("calcular necesita --out")
    else:
        calcular(a.capitulo1, a.raw_subdir, a.out)


if __name__ == "__main__":
    main()
