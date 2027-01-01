"""Prototipo web, fase 1c: registro de previsiones emitidas (historico del marcador). Solo biblioteca estandar.

Cada dia de ejecucion E (fecha local de Europe/Madrid) se guarda UNA vez prototipo_web/site/data/registro/E.json:
    {"emision": E, "dias_est": [E-7 .. E-1], "dias_prev": [E .. E+6], ...,
     "puntos": {id: {"e": ET0 estimada HGB-S0 de los dias pasados, "oe": Open-Meteo cruda de esos dias,
                     "l": lluvia de Open-Meteo de esos dias,
                     "p": ET0 prevista x AHC de E..E+6, "o": ET0 prevista cruda, "h": HGB-S0 sobre la prevision}}}
No se sobrescribe ni se borra nunca (si ya existe, se deja). El indice registro/indice.json lista las emisiones.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
REG_DIR = HERE / "site" / "data" / "registro"
INDICE = "indice.json"


def lunes(d: date) -> date:
    return d - timedelta(days=d.weekday())


def dias(desde: date, n: int = 7):
    return [desde + timedelta(days=i) for i in range(n)]


def escribir(entrada: dict, reg_dir: Path = REG_DIR) -> bool:
    """Guarda la emision si no existe todavia. Devuelve True si la ha escrito. Actualiza el indice."""
    reg_dir.mkdir(parents=True, exist_ok=True)
    path = reg_dir / f"{entrada['emision']}.json"
    escrita = False
    if not path.exists():
        path.write_text(json.dumps(entrada, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        escrita = True
    reconstruir_indice(reg_dir)
    return escrita


def reconstruir_indice(reg_dir: Path = REG_DIR):
    filas = []
    for p in sorted(reg_dir.glob("????-??-??.json")):
        b = p.read_bytes()
        d = json.loads(b)
        filas.append({"emision": d["emision"], "fichero": p.name, "puntos": len(d["puntos"]),
                      "estaciones": sorted(k for k in d["puntos"] if k.startswith("IB")),
                      "sha256": hashlib.sha256(b).hexdigest()})
    (reg_dir / INDICE).write_text(json.dumps(filas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return filas


def cargar(reg_dir: Path = REG_DIR) -> dict:
    """{fecha de emision (date): entrada}"""
    out = {}
    for p in sorted(Path(reg_dir).glob("????-??-??.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out[date.fromisoformat(d["emision"])] = d
    return out


def valor(entrada: dict, punto: str, dia: date, campo_est="e", campo_prev="p"):
    """Valor de una emision para un dia: estimado si el dia es anterior a la emision, previsto si no. None si falta."""
    pt = entrada["puntos"].get(punto)
    if pt is None:
        return None, None
    e = date.fromisoformat(entrada["emision"])
    k = (dia - e).days
    if -7 <= k < 0:
        serie, tipo, i = pt.get(campo_est), "est", k + 7
    elif 0 <= k < 7:
        serie, tipo, i = pt.get(campo_prev), "prev", k
    else:
        return None, None
    v = serie[i] if serie else None
    return v, (tipo if v is not None else None)


def ensamblar(entrada: dict, punto: str, semana: date, campo_est: str = "e"):
    """Semana lunes-domingo vista desde una emision: los dias ya pasados con la ET0 estimada y los que faltan con la
    prevista x AHC. Devuelve (valores[7], tipos[7])."""
    vals, tipos = [], []
    for d in dias(semana):
        v, t = valor(entrada, punto, d, campo_est)
        vals.append(v)
        tipos.append(t)
    return vals, tipos


def despues(emision: date, semana: date):
    """Dias posteriores al domingo de esa semana que ya cubre la prevision de la emision (hoy + 6): ninguno el lunes, seis el domingo."""
    return dias(semana + timedelta(days=7), (emision - semana).days)


def ultima_estimacion(registro: dict, punto: str, dias_obj, campo="e"):
    """Para cada dia, la estimacion (dia pasado) de la emision mas reciente que lo cubre."""
    out = []
    for d in dias_obj:
        v = None
        for e in sorted(registro, reverse=True):
            k = (d - e).days
            if -7 <= k < 0 and punto in registro[e]["puntos"]:
                s = registro[e]["puntos"][punto].get(campo)
                if s and s[k + 7] is not None:
                    v = s[k + 7]
                    break
        out.append(v)
    return out


def origen(registro: dict, estaciones, dias_obj):
    """De que sale la ET0 de cada dia, igual para toda la region (la IDW usa todas las estaciones con dato de ese dia):
    "E" media de modelo y estaciones, "M" solo modelo (ninguna estacion tenia dato al calcularla), "P" prevision.
    Como ultima_estimacion, manda la emision mas reciente con ese dia. None si no hay valor o no se guardo la IDW."""
    out = []
    for d in dias_obj:
        o = None
        for e in sorted(registro, reverse=True):
            k = (d - e).days
            pts = [registro[e]["puntos"][s] for s in estaciones if s in registro[e]["puntos"]]
            if 0 <= k < 7 and any(p.get("p") and p["p"][k] is not None for p in pts):
                o = "P"
            elif -7 <= k < 0 and any(p.get("e") and p["e"][k + 7] is not None for p in pts):
                con = [p["eI"][k + 7] for p in pts if p.get("eI")]
                o = None if not con else "E" if any(v is not None for v in con) else "M"
            else:
                continue
            break
        out.append(o)
    return out


def suma(vals, n=7):
    """Total de una semana: solo con exactamente n valores numericos (una serie incompleta no da total)."""
    if not isinstance(vals, (list, tuple)) or len(vals) != n:
        return None
    if any(v is None or isinstance(v, bool) or not isinstance(v, (int, float)) or v != v for v in vals):
        return None
    return sum(vals)
