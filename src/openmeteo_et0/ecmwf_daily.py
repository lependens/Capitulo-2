"""De la captura ECMWF (pasos de 3-6 h, 4 vecinos de rejilla) a valores diarios en hora local y ET0 PM.

Decisiones (estudio 04, fase A; ver studies/04_prevision_et0/README.md):
- Interpolacion espacial: media ponderada por inverso de la distancia al cuadrado de los 4 vecinos (si un vecino
  esta a menos de 1 m, su valor). No se corrige la altitud de la rejilla (la corrige el modelo aprendido).
- Dia local Europe/Madrid [00:00, 24:00). Variables instantaneas (2t, 2d, 10u, 10v): pasos cuya hora valida cae en
  el dia. Tmax y Tmin son el maximo y el minimo de esos pasos (8 con pasos de 3 h, 4 con pasos de 6 h): el extremo
  real puede caer entre pasos, asi que el rango diurno sale algo estrecho.
- HR de cada paso desde T y Td (Magnus FAO-56: 100 e0(Td)/e0(T)); HRmax y HRmin de los pasos; HR media.
- Viento a 10 m = sqrt(u^2 + v^2) en cada paso; media diaria (a 2 m con FAO-56 ec. 47, x 0,748) y maximo de los
  pasos (adenda 4.1: input del HGB; sale menor que el maximo horario de Open-Meteo).
- Acumuladas (ssrd en J/m2, tp en m, acumuladas desde el paso 0): valor del dia = A(24:00 local) - A(00:00 local),
  con A interpolada linealmente en el tiempo entre pasos. Rs en MJ m-2 dia-1, lluvia en mm.
- Un dia solo se da si su intervalo completo esta dentro de [paso 0, ultimo paso] y tiene al menos 4 pasos
  instantaneos.
- Horizonte L = fecha local prevista - fecha de la emision (fecha UTC de la pasada).
- ET0 con pm.et0_pm (lat y altitud de la estacion).
"""

import math
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import pm

LOCAL = ZoneInfo("Europe/Madrid")
INST = ("2t", "2d", "10u", "10v")
ACC = ("ssrd", "tp")
DAILY_FIELDS = [
    "station_code", "run", "issue_date", "run_hour", "date", "lead_days", "n_steps",
    "tmax_c", "tmin_c", "rh_max_pct", "rh_min_pct", "rh_mean_pct", "wind10_mean_ms", "wind10_max_ms", "u2_ms",
    "rs_mj_m2", "precip_mm", "et0_pm_mm", "fetched_at_utc", "fuente", "recuperada",
]
RECUPERADA_H = 24  # adenda 4.2: una captura hecha >= 24 h despues de la hora de la pasada cuenta como recuperada


def idw(points, power=2.0):
    """Media ponderada por 1/d^p de los vecinos (dicts con value y distance_km)."""
    pts = [p for p in points if p.get("value") is not None]
    if not pts:
        return None
    for p in pts:
        if p["distance_km"] < 1e-3:
            return float(p["value"])
    w = [1.0 / p["distance_km"] ** power for p in pts]
    return sum(wi * p["value"] for wi, p in zip(w, pts)) / sum(w)


def run_time(tag):
    """'2026-11-27_00z' -> datetime UTC."""
    d, h = tag.split("_")
    return datetime.fromisoformat(d).replace(hour=int(h.rstrip("z")), tzinfo=timezone.utc)


def series(payload):
    """{variable: {paso_h: valor interpolado}}."""
    out = {}
    for name, steps in payload["fields"].items():
        out[name] = {int(s): idw(pts) for s, pts in steps.items()}
    return out


def _acc_at(acc, t_h):
    """Acumulada en el instante t_h (horas desde la pasada), interpolando linealmente entre pasos."""
    steps = sorted(s for s, v in acc.items() if v is not None)
    if not steps or t_h < steps[0] or t_h > steps[-1]:
        return None
    for a, b in zip(steps, steps[1:]):
        if a <= t_h <= b:
            if b == a:
                return acc[a]
            f = (t_h - a) / (b - a)
            return acc[a] + f * (acc[b] - acc[a])
    return acc[steps[-1]] if t_h == steps[-1] else None


def daily_from_payload(payload, lat, alt_m):
    """Lista de dicts diarios (sin claves de procedencia) de una captura de una estacion."""
    run = run_time(payload["run"])
    s = series(payload)
    if any(v not in s for v in INST + ACC):
        raise ValueError(f"faltan variables en la captura: {sorted(set(INST + ACC) - set(s))}")
    steps = sorted(set(s["2t"]) & set(s["2d"]) & set(s["10u"]) & set(s["10v"]))
    last = max(steps)
    by_day = {}
    for st in steps:
        loc = (run + timedelta(hours=st)).astimezone(LOCAL)
        by_day.setdefault(loc.date(), []).append(st)
    out = []
    for d, sts in sorted(by_day.items()):
        start = datetime(d.year, d.month, d.day, tzinfo=LOCAL).astimezone(timezone.utc)
        end = (datetime(d.year, d.month, d.day, tzinfo=LOCAL) + timedelta(days=1)).astimezone(timezone.utc)
        # dias de 23 o 25 h en los cambios de hora: los limites se calculan en UTC y la diferencia es real
        t0, t1 = (start - run).total_seconds() / 3600, (end - run).total_seconds() / 3600
        if t0 < 0 or t1 > last or len(sts) < 4:
            continue
        T = [s["2t"][k] - 273.15 for k in sts]
        Td = [s["2d"][k] - 273.15 for k in sts]
        rh = [min(100.0, 100 * pm.e0(td) / pm.e0(t)) for t, td in zip(T, Td)]
        w10 = [math.hypot(s["10u"][k], s["10v"][k]) for k in sts]
        a0, a1 = _acc_at(s["ssrd"], t0), _acc_at(s["ssrd"], t1)
        p0, p1 = _acc_at(s["tp"], t0), _acc_at(s["tp"], t1)
        if None in (a0, a1, p0, p1):
            continue
        rs = max(0.0, (a1 - a0) / 1e6)
        rec = {
            "date": d.isoformat(), "lead_days": (d - run.date()).days, "n_steps": len(sts),
            "tmax_c": max(T), "tmin_c": min(T), "rh_max_pct": max(rh), "rh_min_pct": min(rh),
            "rh_mean_pct": sum(rh) / len(rh), "wind10_mean_ms": sum(w10) / len(w10), "wind10_max_ms": max(w10),
            "u2_ms": sum(w10) / len(w10) * pm.WIND_10M_TO_2M, "rs_mj_m2": rs,
            "precip_mm": max(0.0, (p1 - p0) * 1000),
        }
        rec["et0_pm_mm"] = pm.et0_pm(rec["tmax_c"], rec["tmin_c"], rec["rh_max_pct"], rec["rh_min_pct"],
                                     rec["u2_ms"], rs, lat, alt_m, rec["date"])
        out.append({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rec.items()})
    return out


def fuente_captura(query):
    """Origen declarado en la consulta del manifiesto ('source=ecmwf', 'source=aws', ...)."""
    for tok in (query or "").split():
        if tok.startswith("source="):
            return tok.split("=", 1)[1]
    return ""


def build_ecmwf_daily(raw_dir, stations):
    """Tabla diaria de las capturas ecmwf_ifs del manifiesto. stations: {codigo: Station}.

    Adenda 4.2: si una pasada de una estacion se capturo varias veces, vale la PRIMERA captura valida (por
    fetched_at_utc); las demas se ignoran. Cada fila lleva la fuente (servidor de ECMWF o replica) y si es una
    emision recuperada (fuente distinta de ECMWF o captura >= 24 h despues de la hora de la pasada).
    """
    import json
    from . import store

    rows, seen = [], set()
    man = sorted((r for r in store.read_manifest(raw_dir) if r["product"] == "ecmwf_ifs"),
                 key=lambda r: r["fetched_at_utc"])
    for r in man:
        st = stations[r["station_code"]]
        key = (st.code, r["tag"])
        if key in seen:
            continue
        # Auditoria 12, A3: una captura que no se puede procesar (fichero ilegible, JSON roto, variables o pasos
        # que faltan) o que no da NINGUN dia no cuenta como la primera valida: no se marca vista y la siguiente
        # captura de la misma pasada tiene su oportunidad. Que hacer con una captura parcial (algun dia, pero no
        # los 7 horizontes) es una cuestion de protocolo pendiente (ver studies/04_prevision_et0/README.md).
        try:
            payload = json.loads(store.load_raw(r["file"], raw_dir))
            if payload.get("run") != r["tag"]:
                raise ValueError(f"run {payload.get('run')} distinto del tag {r['tag']}")
            recs = daily_from_payload(payload, st.latitude, st.altitude_m)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
        if not recs:
            continue
        seen.add(key)
        run = run_time(payload["run"])
        fuente = fuente_captura(r.get("url", ""))
        fetched = datetime.fromisoformat(r["fetched_at_utc"].replace("Z", "+00:00"))
        recuperada = fuente not in ("", "ecmwf") or (fetched - run).total_seconds() >= RECUPERADA_H * 3600
        for rec in recs:
            rows.append({"station_code": st.code, "run": payload["run"], "issue_date": run.date().isoformat(),
                         "run_hour": run.hour, "fetched_at_utc": r["fetched_at_utc"], "fuente": fuente or "ecmwf",
                         "recuperada": int(recuperada), **rec})
    rows.sort(key=lambda x: (x["station_code"], x["run"], x["date"]))
    return rows
