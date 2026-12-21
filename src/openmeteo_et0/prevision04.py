"""Estudio 04, fase B: prevision de ET0 a D+0..D+7 con los HGB por horizonte, y «como acerto la prevision».

Funciones para el prototipo web y para el seguimiento semanal DESCRIPTIVO (thresholds_v4 regla 6: publicar el
error de las semanas cerradas no cambia metodos, margen ni regla; el veredicto es con el anio completo, 2027-11-30).

    from openmeteo_et0 import prevision04 as p4
    mods = p4.cargar_modelos()                                   # HGB finales (9 estaciones), con SHA256 verificado
    filas = p4.filas_captura("2026-12-14")                       # captura Open-Meteo de ese dia, L = 0..7
    pred = p4.predecir(filas, mods)                              # {(estacion, fecha): ET0 mm}
    a = p4.acierto_semana("2026-12-14", mods)                    # dict listo para JSON

Semana = lunes M a domingo M+6. Emision = la captura `forecast` del lunes M (la primera del dia), L = 0..6
(adenda 4.1). Verdad: PM_FAO56_V1 de data/reference si cubre los 7 dias; si no, la ET0 que publica SIAR (EtPMon) de
la sonda O1 (data/raw/siar_latencia/capturas), marcada como tal; si falta algun dia, la semana queda «pendiente».
Necesita numpy, pandas, scikit-learn 1.9.1 y joblib.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELOS = ROOT / "studies/04_prevision_et0/faseB/modelos"
FORECAST_CSV = ROOT / "data/processed/openmeteo_forecast.csv"
# reference_2020_2025, reference_2026 (ene-oct), reference_2026_11, reference_2026_12, ... (las nuevas entran solas)
REFERENCIA = [ROOT / "data/reference/reference_2020_2025.csv"] + sorted((ROOT / "data/reference").glob("reference_2026*.csv"))
CAPTURAS_SIAR = ROOT / "data/raw/siar_latencia/capturas"
ESTACIONES = ["IB01", "IB02", "IB03", "IB04", "IB05", "IB06", "IB08", "IB10", "IB11"]
FC_COLS = ["et0_om_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2", "wind10_mean_ms", "wind10_max_ms",
           "rh_mean_pct", "rh_max_pct", "rh_min_pct"]
AVISO = ("Seguimiento descriptivo de la fase B del estudio 04: no es el veredicto (se da con el anio completo, "
         "2027-11-30).")


# ---------------------------------------------------------------- modelos
def cargar_modelos(producto="previous_runs", modelo="final", dir_modelos=MODELOS):
    """{L: modelo} verificando el SHA256 del manifiesto."""
    import joblib
    man = json.loads((Path(dir_modelos) / "manifest.json").read_text(encoding="utf-8"))
    out = {}
    for r in man["models"]:
        if r["product"] != producto or r["model"] != modelo:
            continue
        p = Path(dir_modelos) / producto / f"L{r['lead']}" / f"{modelo}.joblib"
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if h != r["sha256"]:
            raise ValueError(f"SHA256 distinto en {p}")
        out[int(r["lead"])] = joblib.load(p)
    if not out:
        raise FileNotFoundError(f"no hay modelos {producto}/{modelo}")
    return out


def _estaciones():
    with open(ROOT / "config/stations.csv", newline="", encoding="utf-8") as f:
        return {r["station_code"]: r for r in csv.DictReader(f)}


def _ra(lat_deg, doy):
    """Radiacion extraterrestre FAO-56 (MJ m-2 dia-1), como loso_common.ra_fao56."""
    phi = math.radians(lat_deg)
    dr = 1 + 0.033 * math.cos(2 * math.pi * doy / 365)
    delta = 0.409 * math.sin(2 * math.pi * doy / 365 - 1.39)
    ws = math.acos(max(-1.0, min(1.0, -math.tan(phi) * math.tan(delta))))
    return 24 * 60 / math.pi * 0.0820 * dr * (ws * math.sin(phi) * math.sin(delta)
                                              + math.cos(phi) * math.cos(delta) * math.sin(ws))


def vector(fila, est):
    """Entradas en el orden del entrenamiento: FC_COLS + sin, cos, Ra, altitud. None si falta alguna."""
    vals = []
    for c in FC_COLS:
        try:
            v = float(fila[c])
        except (KeyError, TypeError, ValueError):
            return None
        if not math.isfinite(v):
            return None
        vals.append(v)
    d = date.fromisoformat(fila["date"])
    doy = d.timetuple().tm_yday
    ang = 2 * math.pi * doy / 365.25
    lat = float(est["latitude"] if "latitude" in est else est["latitude_deg"])
    alt = float(est["altitude_m"])
    return vals + [math.sin(ang), math.cos(ang), _ra(lat, doy), alt]


def predecir(filas, modelos):
    """{(estacion, fecha): ET0 prevista (mm, >= 0)} para las filas con modelo de su L y entradas completas."""
    import numpy as np
    st = _estaciones()
    by_lead = {}
    for f in filas:
        L = int(f["lead_days"])
        if L not in modelos or f["station_code"] not in st:
            continue
        v = vector(f, st[f["station_code"]])
        if v is not None:
            by_lead.setdefault(L, []).append(((f["station_code"], f["date"]), v))
    out = {}
    for L, items in by_lead.items():
        y = modelos[L].predict(np.array([v for _, v in items], dtype=float))
        for (k, _), val in zip(items, y):
            out[k] = max(0.0, float(val))
    return out


# ---------------------------------------------------------------- capturas
def filas_captura(emision, forecast_csv=FORECAST_CSV, leads=range(0, 8)):
    """Filas de la captura Open-Meteo de la fecha `emision` (la primera del dia, por fetched_at_utc), L en leads."""
    emision = str(emision)
    with open(forecast_csv, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["issue_date"] == emision and int(r["lead_days"]) in leads]
    first = {}
    for r in rows:
        k = r["station_code"]
        first[k] = min(first.get(k, r["fetched_at_utc"]), r["fetched_at_utc"])
    return [r for r in rows if r["fetched_at_utc"] == first[r["station_code"]]]


# ---------------------------------------------------------------- verdad
def verdad(desde, hasta, referencia=REFERENCIA, capturas=CAPTURAS_SIAR):
    """{(estacion, fecha): (ET0, fuente)}. PM_FAO56_V1 si esta; si no, EtPMon publicada por SIAR (sonda O1)."""
    desde, hasta = str(desde), str(hasta)
    out = {}
    cap = Path(capturas)
    if cap.exists():
        best = {}
        for p in sorted(cap.glob("????-??-??.csv")):
            if p.stem < desde:
                continue
            with open(p, newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    d = (r.get("fecha_civil") or "")[:10]
                    if not (desde <= d <= hasta) or r.get("estacion") not in ESTACIONES:
                        continue
                    try:
                        v = float(r.get("EtPMon"))
                    except (TypeError, ValueError):
                        continue
                    if not (math.isfinite(v) and v >= 0):
                        continue
                    k = (r["estacion"], d)
                    if k not in best or r["captura_utc"] >= best[k][1]:
                        best[k] = (v, r["captura_utc"])
        out.update({k: (v, "SIAR EtPMon (sonda O1)") for k, (v, _) in best.items()})
    for p in referencia:
        if not Path(p).exists():
            continue
        with open(p, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if desde <= r["date"] <= hasta:
                    try:
                        v = float(r["ET0_PM_FAO56_V1"])
                    except (TypeError, ValueError):
                        continue
                    if math.isfinite(v) and v >= 0:
                        out[(r["station_code"], r["date"])] = (v, "PM_FAO56_V1")
    return out


# ---------------------------------------------------------------- acierto
def acierto_semana(lunes, modelos, forecast_csv=FORECAST_CSV, verdad_fn=verdad):
    """Error de la suma semanal (lunes a domingo) de la prevision emitida el lunes. Dict listo para JSON."""
    M = date.fromisoformat(str(lunes))
    if M.weekday() != 0:
        raise ValueError(f"{M} no es lunes")
    dias = [(M + timedelta(days=i)).isoformat() for i in range(7)]
    filas = filas_captura(M.isoformat(), forecast_csv, leads=range(0, 7))
    hgb = predecir(filas, modelos)
    raw = {(f["station_code"], f["date"]): float(f["et0_om_mm"]) for f in filas if f["et0_om_mm"] not in ("", None)}
    hora = {f["station_code"]: f["fetched_at_utc"] for f in filas}
    ver = verdad_fn(dias[0], dias[-1])
    est_out, err_h, err_r, sum_v = {}, [], [], []
    for s in ESTACIONES:
        v = [ver.get((s, d)) for d in dias]
        h = [hgb.get((s, d)) for d in dias]
        r = [raw.get((s, d)) for d in dias]
        e = {"hora_captura_utc": hora.get(s), "dias": dias,
             "prevision_hgb": [None if x is None else round(x, 3) for x in h],
             "prevision_open_meteo": r, "real": [None if x is None else round(x[0], 3) for x in v],
             "fuente_real": sorted({x[1] for x in v if x})}
        if None in h:
            e["estado"] = "sin_prevision"
        elif None in v:
            e["estado"] = "pendiente"
        else:
            sv, sh, sr = sum(x[0] for x in v), sum(h), (sum(r) if None not in r else None)
            e.update({"estado": "cerrada", "suma_real_mm": round(sv, 2), "suma_hgb_mm": round(sh, 2),
                      "error_hgb_mm": round(sh - sv, 2), "error_hgb_pct": round(100 * (sh - sv) / sv, 1)})
            err_h.append(abs(sh - sv))
            sum_v.append(sv)
            if sr is not None:
                e.update({"suma_open_meteo_mm": round(sr, 2), "error_open_meteo_mm": round(sr - sv, 2)})
                err_r.append(abs(sr - sv))
        est_out[s] = e
    res = {"semana": dias[0], "emision": M.isoformat(), "aviso": AVISO, "estaciones": est_out,
           "n_cerradas": len(err_h)}
    if err_h:
        res["mae_hgb_mm"] = round(sum(err_h) / len(err_h), 2)
        res["mae_hgb_pct"] = round(100 * sum(err_h) / sum(sum_v), 1)
        if len(err_r) == len(err_h):
            res["mae_open_meteo_mm"] = round(sum(err_r) / len(err_r), 2)
            res["mae_open_meteo_pct"] = round(100 * sum(err_r) / sum(sum_v), 1)
    return res
