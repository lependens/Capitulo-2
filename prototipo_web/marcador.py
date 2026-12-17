"""Prototipo web, fase 1c: marcador «¿Como acertamos?». DESCRIPTIVO: pocas semanas; la evaluacion formal de la
prevision es la fase B del estudio 04 (config/thresholds_v4.json, congelado). Solo biblioteca estandar.

Solo en las 9 estaciones SIAR (los puntos IBxx del registro, en su posicion y altitud). Verdad: la ET0 que publica
SIAR (EtPMon), de la sonda O1 (verdad.py). Una semana (lunes-domingo) se puntua en una estacion solo si la verdad tiene los 7 dias; un
metodo se puntua solo si tiene los 7 valores.

Metodos (suma de la semana W que empieza el lunes M):
  a_lunes      prevision del lunes: emision M, los 7 dias con ET0 prevista x AHC.
  b_miercoles  actualizada el miercoles: emision M+2, lunes y martes estimados (HGB-S0) + 5 dias previstos.
  c_viernes    actualizada el viernes: emision M+4, 4 estimados + 3 previstos.
  d_clima      climatologia: media diaria de PM_FAO56_V1 de la estacion en cada semana ISO, 2004-2019.
  e_pasada     «como la semana pasada»: la ET0 estimada (HGB-S0) de W-1 en la emision del lunes M.
  f_estimada   estimacion de W con HGB-S0 hecha despues (emision M+7, los 7 dias pasados).
Error: MAE de la suma semanal entre estaciones (mm) y en % = MAE / suma real media de esas estaciones.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import registro as R  # noqa: E402
import verdad as V  # noqa: E402

ESTACIONES = ["IB01", "IB02", "IB03", "IB04", "IB05", "IB06", "IB08", "IB10", "IB11"]
METODOS = ["a_lunes", "b_miercoles", "c_viernes", "d_clima", "e_pasada", "f_estimada"]
OUT = HERE / "site" / "data" / "marcador.json"


def campo_est(entrada, est):
    """La estimacion sin la propia estacion (eL) si la emision la tiene; si no (antes del 2026-12-12), la servida."""
    return "eL" if entrada and est in entrada["puntos"] and "eL" in entrada["puntos"][est] else "e"


def cargar_ahc_sin(ruta=None):
    """{estacion: {mes: coef}} (semanal.py ahc-sin); {} si no existe."""
    import json
    from pathlib import Path
    ruta = Path(ruta) if ruta else Path(__file__).resolve().parent / "datos" / "ahc_sin_estacion.json"
    if not ruta.exists():
        return {}
    return {s: {int(k): v for k, v in m.items()} for s, m in json.loads(ruta.read_text(encoding="utf-8"))["ahc"].items()}


def ensamblar_sin(entrada, est, M, ahc_sin):
    """Como R.ensamblar, pero los dias previstos con la prevision cruda (o) x el AHC de las otras estaciones.
    Que un dia es previsto lo decide la fecha (>= emision), no que haya valor servido. Si la estacion no esta en la
    tabla, la prevision servida (p); si falta o o el mes, None (la semana no se puntua)."""
    em = date.fromisoformat(entrada["emision"])
    vals = []
    for d in R.dias(M):
        if d >= em and est in ahc_sin:
            o, _ = R.valor(entrada, est, d, campo_est(entrada, est), "o")
            k = ahc_sin[est].get(d.month)
            vals.append(round(o * k, 3) if o is not None and k is not None else None)
        else:
            vals.append(R.valor(entrada, est, d, campo_est(entrada, est), "p")[0])
    return vals


def sin_propia_desde(reg: dict):
    fechas = [k for k, v in reg.items() if any("eL" in p for p in v["puntos"].values())]
    return min(fechas).isoformat() if fechas else None


def predicciones(reg: dict, clim: dict, est: str, M: date, ahc_sin=None):
    """{metodo: valores[7] o None} para la semana que empieza en M."""
    out = {}
    for m, off in (("a_lunes", 0), ("b_miercoles", 2), ("c_viernes", 4)):
        e = reg.get(M + timedelta(days=off))
        out[m] = (ensamblar_sin(e, est, M, ahc_sin) if ahc_sin else R.ensamblar(e, est, M, campo_est(e, est))[0]) \
            if e and est in e["puntos"] else None
    out["d_clima"] = [clim[est][d.isocalendar()[1]] for d in R.dias(M)] if est in clim else None
    e = reg.get(M)
    out["e_pasada"] = list(e["puntos"][est][campo_est(e, est)]) if e and est in e["puntos"] else None
    e = reg.get(M + timedelta(days=7))
    out["f_estimada"] = list(e["puntos"][est][campo_est(e, est)]) if e and est in e["puntos"] else None
    return out


def _resumen(pares):
    """pares: [(pred, real)] -> {n, mae_mm, real_media_mm, pct}"""
    if not pares:
        return {"n": 0, "mae_mm": None, "real_media_mm": None, "pct": None}
    mae = sum(abs(p - r) for p, r in pares) / len(pares)
    rm = sum(r for _, r in pares) / len(pares)
    return {"n": len(pares), "mae_mm": round(mae, 3), "real_media_mm": round(rm, 3),
            "pct": round(100 * mae / rm, 2) if rm > 0 else None}


def calcular(reg: dict, verdad: dict, clim: dict, hoy: date, estaciones=ESTACIONES, ahc_sin=None):
    if not reg:
        return {"semanas": [], "acumulado": {}, "ajuste_mitad_semana": None}
    primera = R.lunes(min(reg))
    ultima = R.lunes(hoy) - timedelta(days=7)   # ultima semana cerrada (su domingo ya ha pasado)
    semanas, acum, trios = [], {m: [] for m in METODOS}, []
    M = primera
    while M <= ultima:
        fila = {"lunes": M.isoformat(), "domingo": (M + timedelta(days=6)).isoformat(), "estaciones": {},
                "sin_verdad_completa": []}
        pares = {m: [] for m in METODOS}
        for s in estaciones:
            real, _, fuentes = V.semana(verdad, s, R.dias(M))
            if not V.completa(real):
                fila["sin_verdad_completa"].append(s)
                continue
            r = sum(real)
            pred = predicciones(reg, clim, s, M, ahc_sin)
            det = {"real_mm": round(r, 3), "fuentes": fuentes}
            for m in METODOS:
                v = R.suma(pred[m]) if pred[m] is not None else None
                det[m] = round(v, 3) if v is not None else None
                if v is not None:
                    pares[m].append((v, r))
                    acum[m].append((v, r))
            if all(det[m] is not None for m in ("a_lunes", "b_miercoles", "c_viernes")):
                trios.append((det["a_lunes"], det["b_miercoles"], det["c_viernes"], r))
            fila["estaciones"][s] = det
        fila["metodos"] = {m: _resumen(pares[m]) for m in METODOS}
        semanas.append(fila)
        M += timedelta(days=7)
    ajuste = None
    if trios:
        ajuste = {"n": len(trios), **{k: _resumen([(t[i], t[3]) for t in trios])
                                      for i, k in enumerate(("a_lunes", "b_miercoles", "c_viernes"))}}
    return {"semanas": semanas, "acumulado": {m: _resumen(acum[m]) for m in METODOS}, "ajuste_mitad_semana": ajuste}


def main(hoy: date, reg_dir=R.REG_DIR, out=OUT, clim=None, capturas=V.CAPTURAS, ahc_sin_ruta=None):
    reg = R.cargar(reg_dir)
    desde = (R.lunes(min(reg)) - timedelta(days=7)) if reg else hoy
    ver = V.cargar(ESTACIONES, desde, capturas)
    if clim is None:
        sys.path.insert(0, str(HERE))
        import semanal
        clim = semanal.climatologia_iso()
    ahc_sin = cargar_ahc_sin(ahc_sin_ruta)
    res = calcular(reg, ver, clim, hoy, ahc_sin=ahc_sin)
    fuentes = sorted({v["fuente"] for v in ver.values()})
    doc = {"generado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "hoy": hoy.isoformat(),
           "aviso": "Descriptivo, pocas semanas; la evaluacion formal es el estudio 04 (fase B, config/thresholds_v4.json).",
           "verdad": {"que": "ET0 que publica SIAR (EtPMon) en las 9 estaciones", "fuentes_usadas": fuentes,
                      "regla": "ultima captura de cada estacion y fecha civil", "ultimo_dia": max((k[1] for k in ver), default=None)},
           "metodos": METODOS, "registro_desde": min(reg).isoformat() if reg else None,
           "sin_propia_estacion_desde": sin_propia_desde(reg),
           "prevision_ahc_sin_estacion": bool(ahc_sin),
           **res}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({"semanas": len(res["semanas"]), "acumulado": res["acumulado"],
                      "verdad_ultimo_dia": doc["verdad"]["ultimo_dia"]}, ensure_ascii=False))
    return doc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", default="")
    a = ap.parse_args()
    sys.path.insert(0, str(HERE.parent / "src"))
    import semanal as S
    main(date.fromisoformat(a.fecha) if a.fecha else S.hoy_local())
