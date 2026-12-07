"""Prototipo web, fase 1c: la verdad del marcador y los datos SIAR de las estaciones. Solo biblioteca estandar.

Es la ET0 que publica SIAR (EtPMon) y su lluvia (Precipitacion), por estacion y dia. Fuente (PROMPT_FASE_1C.md,
corregido el 2026-12-08): la sonda de latencia O1 del servidor de casa, que desde el 1 de diciembre guarda cada hora
los registros diarios de las estaciones de Baleares en data/raw/siar_latencia/capturas/AAAA-MM-DD.csv. Por cada
estacion y fecha civil se usa la ULTIMA captura con EtPMon. Un valor vale si es un numero finito >= 0.
(Los datos SIAR de Capitulo-1 no se usan: no se actualizan solos.)
"""
from __future__ import annotations

import csv
import math
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CAPTURAS = ROOT / "data" / "raw" / "siar_latencia" / "capturas"
FUENTE_CAP = "SIAR (MAPA), API; sonda O1 del servidor (data/raw/siar_latencia/capturas)"


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and v >= 0 else None


def leer_capturas(directorio, estaciones, desde: date | None = None):
    """La captura mas reciente de cada (estacion, dia) con EtPMon valida."""
    best = {}
    d0 = Path(directorio)
    if not d0.exists():
        return {}
    for p in sorted(d0.glob("????-??-??.csv")):
        if desde and p.stem < desde.isoformat():   # el fichero es del dia de captura, siempre >= dia de los datos
            continue
        with open(p, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                s, d = r.get("estacion"), (r.get("fecha_civil") or "")[:10]
                if s not in estaciones or (desde and d < desde.isoformat()):
                    continue
                et0 = _num(r.get("EtPMon"))
                if et0 is None:
                    continue
                k = (s, d)
                if k not in best or r["captura_utc"] >= best[k]["_t"]:
                    best[k] = {"et0": et0, "lluvia": _num(r.get("Precipitacion")), "fuente": FUENTE_CAP,
                               "_t": r["captura_utc"]}
    for v in best.values():
        v.pop("_t")
    return best


def cargar(estaciones, desde: date | None = None, capturas=CAPTURAS):
    return leer_capturas(capturas, estaciones, desde)


def semana(verdad: dict, estacion: str, dias_obj):
    """(et0[7], lluvia[7], fuentes) de una estacion; None en los dias que faltan."""
    et0, ll, fu = [], [], set()
    for d in dias_obj:
        v = verdad.get((estacion, d.isoformat()))
        et0.append(v["et0"] if v else None)
        ll.append(v["lluvia"] if v else None)
        if v:
            fu.add(v["fuente"])
    return et0, ll, sorted(fu)


def completa(vals):
    return len(vals) == 7 and all(v is not None for v in vals)
