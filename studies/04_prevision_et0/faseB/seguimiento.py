"""Estudio 04, fase B: seguimiento semanal DESCRIPTIVO (thresholds_v4, regla de interpretacion punto 6).

Cada lunes, el error de la suma de la semana cerrada (lunes a domingo anteriores) de la prevision emitida el lunes de
esa semana (L = 0..6), con el HGB por horizonte final (`best_match`) y con la ET0 cruda de Open-Meteo. No evalua
hipotesis, no calcula intervalos y no cambia nada de los criterios: el veredicto es con el anio completo (2027-11-30).

Verdad: PM_FAO56_V1 cuando data/reference la tenga; mientras tanto, la ET0 que publica SIAR (EtPMon) de la sonda O1
del servidor (data/raw/siar_latencia/capturas), marcada en la salida. Si falta algun dia, la semana queda pendiente y
se recalcula el lunes siguiente.

Uso (raiz del repo, PYTHONPATH=src): python studies/04_prevision_et0/faseB/seguimiento.py [--hasta AAAA-MM-DD]
Escribe results/seguimiento/semanas.json (todas las semanas desde la primera del test) y semanas.csv.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import prevision04 as p4  # noqa: E402

PRIMER_LUNES = date(2026, 12, 14)   # primera semana entera con fechas objetivo >= 2026-12-09 (adenda 4.1)
OUT = HERE.parent / "results" / "seguimiento"


def semanas_cerradas(hoy):
    """Lunes de las semanas ya terminadas (el domingo es anterior a hoy)."""
    M = PRIMER_LUNES
    while M + timedelta(days=6) < hoy:
        yield M
        M += timedelta(days=7)


def main(hoy, out=OUT):
    mods = p4.cargar_modelos()
    res = [p4.acierto_semana(M, mods) for M in semanas_cerradas(hoy)]
    out.mkdir(parents=True, exist_ok=True)
    (out / "semanas.json").write_text(json.dumps({"aviso": p4.AVISO, "semanas": res}, ensure_ascii=False, indent=1)
                                      + "\n", encoding="utf-8")
    with open(out / "semanas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["semana", "estacion", "estado", "suma_real_mm", "suma_hgb_mm", "error_hgb_mm",
                    "suma_open_meteo_mm", "error_open_meteo_mm", "fuente_real", "hora_captura_utc"])
        for s in res:
            for st, e in s["estaciones"].items():
                w.writerow([s["semana"], st, e["estado"], e.get("suma_real_mm"), e.get("suma_hgb_mm"),
                            e.get("error_hgb_mm"), e.get("suma_open_meteo_mm"), e.get("error_open_meteo_mm"),
                            "|".join(e["fuente_real"]), e["hora_captura_utc"]])
    for s in res:
        print(s["semana"], s["n_cerradas"], "estaciones cerradas", s.get("mae_hgb_pct"), s.get("mae_open_meteo_pct"))
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hasta", default=None, help="fecha de hoy (por defecto, la del sistema)")
    a = ap.parse_args()
    main(date.fromisoformat(a.hasta) if a.hasta else date.today())
