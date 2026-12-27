"""O1 del estudio 03.5: a que hora publica SIAR el dato diario del dia d y si cambia despues.

Diseno fijado antes de capturar: studies/03_5_confirmacion_2026/O1_DISENO.md.

    capture  --capitulo1 RUTA   una consulta (la lanza cada hora .github/workflows/siar_latencia.yml)
    analyze                     latencia por estacion y dia, revisiones y resumen

El cliente de la API SIAR (token, cuota, reintentos, comprobacion de fechas) se importa de
siar-sync/siar_worker.py de Capitulo-1; aqui no se copia. Solo libreria estandar, para que los
tests corran en CI sin el checkout de Capitulo-1.
"""
import argparse
import csv
import json
import os
import re
import statistics
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "siar_latencia"
OUT = ROOT / "studies" / "03_5_confirmacion_2026" / "results" / "o1"
TZ = ZoneInfo("Europe/Madrid")
STATIONS = ["IB01", "IB02", "IB03", "IB04", "IB05", "IB06", "IB08", "IB10", "IB11"]
HOURLY_BACK = 2          # ventana horaria: hoy-2 .. hoy
SWEEP_FROM, SWEEP_TO = 35, 3   # barrido diario: hoy-35 .. hoy-3
SWEEP_LOCAL_HOUR = 1    # 01-12-2026: de madrugada, antes de que SIAR Sync arranque a las 02:00
COMPLETE_FIELDS = ["TempMax", "TempMin", "TempMedia", "HumedadMedia", "HumedadMax", "HumedadMin",
                   "VelViento", "Radiacion", "EtPMon"]
MAX_ESPERAS_CUOTA = 5   # minutos como mucho esperando la cuota por minuto de SIAR (ver espera_acotada)
CHECK_HOURS = [6, 8, 10, 12]
READ_RULE = dict(hora=8, fraccion=0.90, revision_mm=0.05)
# Anadido el 09-12-2026 para el estudio 03.6 (config/thresholds_v3_6.json), sin mirar ninguna latencia:
# disponibilidad del dia d a la hora HH de d+k (k = 1..7, retraso hasta el lunes del calculo semanal) y efecto
# de las revisiones en la suma semanal. No cambia ninguna columna ni lectura anterior.
LAGS = range(1, 8)
WEEK_REVISION_PCT = 1.0
WEEKDAYS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
STATE_COLS = ["run_id", "inicio_utc", "fin_utc", "hora_local", "estado", "barrido", "detalle",
              "peticiones_dia", "max_peticiones_dia", "registros_dia", "max_registros_dia"]
STATION_COLS = ["run_id", "captura_utc", "estacion", "consulta", "fecha_ini", "fecha_fin",
                "resultado", "n_filas", "detalle"]
BASE_COLS = ["run_id", "captura_utc", "estacion", "consulta", "fecha_civil", "fecha_raw"]


# ------------------------------------------------------------------ utilidades

def utc_now():
    return datetime.now(timezone.utc)


def iso(ts):
    return ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def local_midnight(d):
    """00:00 locales del dia d, en UTC."""
    return datetime.combine(d, time(0), TZ).astimezone(timezone.utc)


def windows(now_utc, sweep_done_today):
    """Consultas de esta ejecucion: [(nombre, inicio, fin)] en fechas civiles de Madrid."""
    today = now_utc.astimezone(TZ).date()
    out = [("horaria", today - timedelta(days=HOURLY_BACK), today)]
    if now_utc.astimezone(TZ).hour >= SWEEP_LOCAL_HOUR and not sweep_done_today:
        out.append(("barrido", today - timedelta(days=SWEEP_FROM), today - timedelta(days=SWEEP_TO)))
    return out


def read_csv(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


PARAMETROS_URL = re.compile(r"(?i)\b(cadena|usuario|password|token|claveapi)=[^&\s\"',)]*")


def limpiar(texto):
    """Quita de un mensaje los valores de los parametros de la URL de SIAR. Todo lo que se escribe o se eleva pasa por aqui."""
    return PARAMETROS_URL.sub(lambda m: m.group(1) + "=***", str(texto))


def append_csv(path, cols, rows):
    if not rows:
        return
    rows = [{k: limpiar(v) if isinstance(v, str) and "=" in v else v for k, v in r.items()} for r in rows]
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="raise")
        if new:
            w.writeheader()
        w.writerows(rows)


def sweep_done(raw, now_utc):
    today = now_utc.astimezone(TZ).date().isoformat()
    for r in read_csv(raw / "estado.csv"):
        if r["barrido"] == "si" and r["estado"] in ("ok", "parcial") and r["hora_local"][:10] == today:
            return True
    return False


def cell(v):
    """Valor tal como llega: vacio para null; JSON para no escalares."""
    if v is None:
        return ""
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False, sort_keys=True)
    return str(v)


def capture_rows(worker, run_id, ts, estacion, consulta, datos):
    cols = [c for c in worker.CANONICAL_COLUMNS if c not in ("Fecha", "Estacion")]
    aliases = getattr(worker, "FIELD_ALIASES", {})
    rows = []
    for raw_row in datos:
        item = dict(raw_row)
        for src, dst in aliases.items():
            if src in item and dst not in item:
                item[dst] = item.pop(src)
        fecha_raw = str(item.get("Fecha"))
        civil = worker._siar_timestamp_to_civil_date(fecha_raw).isoformat()
        row = dict(run_id=run_id, captura_utc=iso(ts), estacion=estacion, consulta=consulta,
                   fecha_civil=civil, fecha_raw=fecha_raw)
        row.update({c: cell(item.get(c)) for c in cols})
        extra = {k: v for k, v in item.items() if k not in cols and k not in ("Fecha", "Estacion")}
        row["extra_json"] = json.dumps(extra, ensure_ascii=False, sort_keys=True) if extra else ""
        rows.append(row)
    return rows


def capture_cols(worker):
    return BASE_COLS + [c for c in worker.CANONICAL_COLUMNS if c not in ("Fecha", "Estacion")] + ["extra_json"]


# ------------------------------------------------------------------ captura

def load_worker(capitulo1):
    sys.path.insert(0, str(Path(capitulo1) / "siar-sync"))
    import siar_worker  # noqa: E402
    siar_worker.esperar_cuota = espera_acotada(siar_worker)
    return siar_worker


def espera_acotada(worker, max_esperas=MAX_ESPERAS_CUOTA):
    """Sustituye a `esperar_cuota` del cliente SIAR solo dentro de la sonda (SIAR Sync no se toca).

    Desde el 14-12-2026 SIAR deja congelado el contador por minuto de ACCESOS: devuelve el de la ultima consulta
    de datos hasta que llega otra. El cliente esperaba a que bajara, sin limite, y la sonda quedaba colgada con el
    cerrojo cogido. Aqui, si tras cambiar de minuto los contadores son identicos, el minuto ya esta libre y se sigue.
    Si cambian (otro cliente consulta) se espera hasta max_esperas minutos; despues se devuelve un error, y las demas
    consultas de la ejecucion tambien, para que termine y quede anotada en estado.csv.
    """
    campos = ("NumAccesosMinutoActual", "RegistrosAcumuladosMinuto", "NumAccesosDiaActual", "RegistrosAcumuladosDia")
    agotada = {"error": f"cuota por minuto sin liberar tras {max_esperas} esperas"}
    estado = {"rendida": False}

    def esperar(token, expected_records=1):
        if estado["rendida"]:
            return dict(agotada)
        previo = None
        for n in range(max_esperas + 1):
            info = worker.obtener_accesos(token)
            if "error_token" in info or "error" in info or "error_rate_limit" in info:
                return info
            v = {k: int(info.get(k) or 0) for k in campos}
            m = {k: int(info.get(k) or 0) for k in
                 ("MaxAccesosMinuto", "MaxRegistrosMinuto", "MaxAccesosDia", "MaxRegistrosDia")}
            if m["MaxAccesosDia"] and v["NumAccesosDiaActual"] >= m["MaxAccesosDia"]:
                raise worker.SiarDailyLimitError("Cuota diaria de peticiones agotada.")
            if m["MaxRegistrosDia"] and v["RegistrosAcumuladosDia"] + expected_records > m["MaxRegistrosDia"]:
                raise worker.SiarDailyLimitError("Cuota diaria de registros insuficiente.")
            llena = (m["MaxAccesosMinuto"] and v["NumAccesosMinutoActual"] >= m["MaxAccesosMinuto"] - 1) or (
                m["MaxRegistrosMinuto"] and v["RegistrosAcumuladosMinuto"] + expected_records >= m["MaxRegistrosMinuto"])
            if not llena or v == previo:
                return info
            previo = v
            if n < max_esperas:
                worker._sleep_until_next_minute()
        estado["rendida"] = True
        return dict(agotada)

    return esperar


class QuotaMessage(Exception):
    pass


def looks_like_token(text):
    t = str(text or "")
    return len(t) >= 20 and not any(ch.isspace() for ch in t) and not any(ch in t for ch in "<>{}")


def credential_diagnostics(worker):
    """Solo longitudes y si hay espacios: nunca los valores."""
    nif, pwd = str(worker.SIAR_NIF or ""), str(worker.SIAR_PASSWORD or "")
    return (f"NIF: {len(nif)} caracteres, espacios al principio o al final: {nif != nif.strip()}; "
            f"contrasena: {len(pwd)} caracteres, espacios al principio o al final: {pwd != pwd.strip()}")


def authenticate(worker, attempts=2):
    """Token + ACCESOS. SIAR puede devolver un mensaje (cuota, credenciales) donde iria el token:
    se distingue para no tratarlo como token. Un token rechazado se pide de nuevo una vez."""
    last = None
    for _ in range(attempts):
        token = worker.obtener_token_siar(worker.SIAR_NIF, worker.SIAR_PASSWORD)  # SiarAuthError -> falla
        if not looks_like_token(token):
            msg = str(token)[:200]
            if worker._message_looks_rate_error(msg):
                raise QuotaMessage(f"obtenerToken: {msg}")
            raise RuntimeError(f"obtenerToken devolvio un mensaje, no un token: {msg!r}. "
                               + credential_diagnostics(worker))
        info = worker.obtener_accesos(token)
        if "error_rate_limit" in info:
            raise QuotaMessage(f"ACCESOS: {info['error_rate_limit']}"[:300])
        if "error_token" not in info and "error" not in info:
            return token, info
        last = info
        if "error_token" not in info:
            break
    raise RuntimeError(f"ACCESOS: {last}. Token de {len(token)} caracteres. " + credential_diagnostics(worker))


def capture(worker, raw=RAW, now=utc_now, stations=STATIONS):
    """Una ejecucion. Devuelve el estado. Solo eleva en errores reales (el workflow falla)."""
    start = now()
    run_id = start.strftime("%Y%m%dT%H%M%SZ")
    state = dict(run_id=run_id, inicio_utc=iso(start), fin_utc="",
                 hora_local=start.astimezone(TZ).strftime("%Y-%m-%d %H:%M"),
                 estado="", barrido="no", detalle="", peticiones_dia="", max_peticiones_dia="",
                 registros_dia="", max_registros_dia="")
    plan = windows(start, sweep_done(raw, start))
    state["barrido"] = "si" if any(n == "barrido" for n, _a, _b in plan) else "no"
    station_rows, data_rows = [], []

    def finish(estado, detalle=""):
        state.update(estado=estado, detalle=limpiar(detalle)[:300], fin_utc=iso(now()))
        append_csv(raw / "estado_estaciones.csv", STATION_COLS, station_rows)
        if data_rows:
            append_csv(raw / "capturas" / f"{start.strftime('%Y-%m-%d')}.csv", capture_cols(worker), data_rows)
        append_csv(raw / "estado.csv", STATE_COLS, [state])
        return estado

    if not worker.SIAR_NIF or not worker.SIAR_PASSWORD:
        # No se escribe nada: sin secrets el workflow no debe llenar main de commits vacios.
        return "sin_credenciales"

    try:
        token, info = authenticate(worker)
    except QuotaMessage as exc:
        return finish("cuota_agotada", str(exc))
    except Exception as exc:
        finish("error", str(exc))
        raise RuntimeError(limpiar(exc)) from None   # sin el original: su texto lleva la URL completa
    state.update(peticiones_dia=info.get("NumAccesosDiaActual", ""),
                 max_peticiones_dia=info.get("MaxAccesosDia", ""),
                 registros_dia=info.get("RegistrosAcumuladosDia", ""),
                 max_registros_dia=info.get("MaxRegistrosDia", ""))
    # Prioridad a la sonda (Josep, 01-12-2026): solo se salta la hora si no queda cuota para ella.
    max_req = int(info.get("MaxAccesosDia") or 0)
    used = int(info.get("NumAccesosDiaActual") or 0)
    max_rec = int(info.get("MaxRegistrosDia") or 0)
    used_rec = int(info.get("RegistrosAcumuladosDia") or 0)

    def shortfall(p):
        needed = 2 * len(stations) * len(p) + 2
        needed_rec = len(stations) * sum((b - a).days + 1 for _n, a, b in p)
        if max_req and max_req - used < needed:
            return f"peticiones: quedan {max_req - used} de {max_req}; hacen falta {needed}"
        if max_rec and max_rec - used_rec < needed_rec:
            return f"registros: quedan {max_rec - used_rec} de {max_rec}; hacen falta {needed_rec}"
        return ""

    falta = shortfall(plan)
    if falta and len(plan) > 1:
        # El barrido nunca quita la hora: si no cabe, se deja para la siguiente ejecucion.
        plan = [w for w in plan if w[0] == "horaria"]
        state["barrido"] = "no"
        state["detalle"] = f"barrido aplazado ({falta})"
        falta = shortfall(plan)
    if falta:
        return finish("cuota_reservada", falta)

    failures = 0
    for consulta, ini, fin in plan:
        for est in stations:
            ts = now()
            row = dict(run_id=run_id, captura_utc=iso(ts), estacion=est, consulta=consulta,
                       fecha_ini=ini.isoformat(), fecha_fin=fin.isoformat(), resultado="", n_filas=0, detalle="")
            try:
                datos = worker.fetch_data_rango(est, ini.isoformat(), fin.isoformat(), token)
                if isinstance(datos, dict) and "error_token" in datos:
                    token = worker.obtener_token_siar(worker.SIAR_NIF, worker.SIAR_PASSWORD)
                    datos = worker.fetch_data_rango(est, ini.isoformat(), fin.isoformat(), token)
                if isinstance(datos, dict) and consulta == "horaria":
                    # SIAR puede rechazar una ventana que incluye hoy: se repite hasta ayer y se anota.
                    ayer = fin - timedelta(days=1)
                    row["fecha_fin"] = ayer.isoformat()
                    row["detalle"] = f"ventana con hoy rechazada: {limpiar(datos)[:150]}"
                    datos = worker.fetch_data_rango(est, ini.isoformat(), ayer.isoformat(), token)
            except worker.SiarDailyLimitError as exc:
                row.update(resultado="error", detalle=f"cuota: {exc}"[:300])
                station_rows.append(row)
                return finish("cuota_agotada", str(exc))
            if isinstance(datos, dict):
                failures += 1
                row.update(resultado="error", detalle=limpiar(row["detalle"] + " | " + str(datos))[:300])
            else:
                row.update(resultado="ok", n_filas=len(datos))
                data_rows.extend(capture_rows(worker, run_id, ts, est, consulta, datos))
            station_rows.append(row)
    total = len(stations) * len(plan)
    if failures == total:
        finish("error", "todas las consultas fallaron")
        raise RuntimeError("SIAR: todas las consultas de la ejecucion fallaron")
    detalle = "; ".join(x for x in (state["detalle"], f"{failures} consultas con error" if failures else "") if x)
    return finish("parcial" if failures else "ok", detalle)


# ------------------------------------------------------------------ analisis

def load_captures(raw=RAW):
    rows = []
    for p in sorted((raw / "capturas").glob("*.csv")):
        rows.extend(read_csv(p))
    return rows


def is_complete(r):
    return all((r.get(c) or "").strip() != "" for c in COMPLETE_FIELDS)


def values_key(r):
    skip = set(BASE_COLS)
    return tuple(sorted((k, v) for k, v in r.items() if k not in skip))


def fnum(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def percentile(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def analyze_day(est, d, queries, obs):
    """queries: consultas correctas de la estacion que cubrian d [(ts, ...)] ordenadas.
    obs: filas capturadas de (est, d) ordenadas por captura. Devuelve dict o None si d no es valido."""
    end_d = local_midnight(d + timedelta(days=1))
    if not queries or queries[0] >= end_d or queries[-1] < end_d + timedelta(hours=12):
        return None
    by_ts = {parse_utc(r["captura_utc"]): r for r in obs}
    first_any = min(by_ts) if by_ts else None
    complete_ts = sorted(t for t, r in by_ts.items() if is_complete(r))
    first_c = complete_ts[0] if complete_ts else None
    before = [q for q in queries if first_c is None or q < first_c]
    lower = before[-1] if before else None
    out = dict(estacion=est, fecha=d.isoformat(),
               primera_aparicion_utc=iso(first_any) if first_any else "",
               primera_completa_utc=iso(first_c) if first_c else "",
               ultima_consulta_sin_dato_utc=iso(lower) if lower else "",
               latencia_h=round((first_c - end_d).total_seconds() / 3600, 3) if first_c else "",
               latencia_min_h=round((lower - end_d).total_seconds() / 3600, 3) if lower else "",
               parcial_antes_de_acabar_el_dia="si" if first_any and first_any < end_d else "no")
    for hh in CHECK_HOURS:
        cut = datetime.combine(d + timedelta(days=1), time(hh), TZ).astimezone(timezone.utc)
        if first_c is not None and first_c <= cut:
            v = "si"
        elif any(q > cut for q in queries) and (first_c is None or any(cut < q < first_c for q in queries)):
            v = "no"
        else:
            v = "sin_determinar"
        out[f"disponible_{hh:02d}h"] = v
    # 03.6: disponible a las HH de d+k. "fuera_de_ventana" si la captura acabo antes de esa hora sin saberse
    # (dia censurado al final de O1): no cuenta en la proporcion de ese retraso.
    for k in LAGS:
        for hh in CHECK_HOURS:
            cut = datetime.combine(d + timedelta(days=k), time(hh), TZ).astimezone(timezone.utc)
            if first_c is not None and first_c <= cut:
                v = "si"
            elif first_c is None and queries[-1] < cut:
                v = "fuera_de_ventana"
            elif first_c is None or any(cut < q < first_c for q in queries):
                v = "no" if any(q > cut for q in queries) else "fuera_de_ventana"
            else:
                v = "sin_determinar"
            out[f"disp_d{k}_{hh:02d}h"] = v
    out["dia_semana"] = WEEKDAYS[d.weekday()]
    if first_c is not None:
        loc = first_c.astimezone(TZ)
        out["dias_tras_d_primera_completa"] = (loc.date() - d).days
        out["hora_local_primera_completa"] = loc.hour
    else:
        out["dias_tras_d_primera_completa"] = out["hora_local_primera_completa"] = ""
    # revisiones desde la primera aparicion completa
    seq = [by_ts[t] for t in sorted(by_ts) if first_c is not None and t >= first_c]
    changes, fields, max_det = 0, set(), 0.0
    for a, b in zip(seq, seq[1:]):
        if values_key(a) != values_key(b):
            changes += 1
            fields |= {k for k in a if k not in BASE_COLS and a.get(k) != b.get(k)}
            ea, eb = fnum(a.get("EtPMon")), fnum(b.get("EtPMon"))
            if ea is not None and eb is not None:
                max_det = max(max_det, abs(eb - ea))
    first_v = fnum(seq[0].get("EtPMon")) if seq else None
    last_v = fnum(seq[-1].get("EtPMon")) if seq else None
    first_last = sorted(k for k in COMPLETE_FIELDS if seq and seq[0].get(k) != seq[-1].get(k))
    out.update(EtPMon_primero=first_v if first_v is not None else "",
               EtPMon_ultimo=last_v if last_v is not None else "",
               delta_EtPMon_primero_ultimo=round(last_v - first_v, 4) if first_v is not None and last_v is not None
               else "", variables_cambiadas_primero_ultimo=";".join(first_last))
    out.update(n_revisiones=changes, variables_revisadas=";".join(sorted(fields)),
               max_abs_delta_EtPMon=round(max_det, 4),
               seguimiento_hasta_utc=iso(max(by_ts)) if by_ts else "")
    return out


def analyze(raw=RAW, out=OUT):
    status = read_csv(raw / "estado_estaciones.csv")
    caps = load_captures(raw)
    queries = {}
    for r in status:
        if r["resultado"] != "ok":
            continue
        ts = parse_utc(r["captura_utc"])
        a, b = date.fromisoformat(r["fecha_ini"]), date.fromisoformat(r["fecha_fin"])
        queries.setdefault(r["estacion"], []).append((ts, a, b))
    obs = {}
    for r in caps:
        obs.setdefault((r["estacion"], r["fecha_civil"]), []).append(r)
    days = []
    for est, qs in sorted(queries.items()):
        qs.sort()
        d_min = min(q[0] for q in qs).astimezone(TZ).date() - timedelta(days=SWEEP_FROM)
        d_max = max(q[0] for q in qs).astimezone(TZ).date()
        d = d_min
        while d <= d_max:
            cover = [t for t, a, b in qs if a <= d <= b]
            o = sorted(obs.get((est, d.isoformat()), []), key=lambda r: r["captura_utc"])
            res = analyze_day(est, d, cover, o)
            if res:
                days.append(res)
            d += timedelta(days=1)
    out.mkdir(parents=True, exist_ok=True)
    if days:
        with open(out / "latencia_por_dia.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(days[0]))
            w.writeheader()
            w.writerows(days)
    summary = summarize(days)
    (out / "o1_resumen.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def summarize(days):
    def block(rows):
        lat = [r["latencia_h"] for r in rows if r["latencia_h"] != ""]
        b = dict(n_dias=len(rows), n_con_dato_completo=len(lat),
                 latencia_mediana_h=statistics.median(lat) if lat else None,
                 latencia_p90_h=percentile(lat, 0.9), latencia_max_h=max(lat) if lat else None,
                 dias_parciales=sum(r["parcial_antes_de_acabar_el_dia"] == "si" for r in rows),
                 dias_con_revision=sum(r["n_revisiones"] > 0 for r in rows),
                 max_abs_delta_EtPMon=max((r["max_abs_delta_EtPMon"] for r in rows), default=None))
        for hh in CHECK_HOURS:
            k = f"disponible_{hh:02d}h"
            b[f"frac_{k}"] = (sum(r[k] == "si" for r in rows) / len(rows)) if rows else None
            b[f"sin_determinar_{hh:02d}h"] = sum(r[k] == "sin_determinar" for r in rows)
        return b
    per, wd = {}, {}
    for r in days:
        per.setdefault(r["estacion"], []).append(r)
        wd.setdefault(r.get("dia_semana", ""), []).append(r)
    glob = block(days)
    reading = None
    if days:
        frac = glob[f"frac_disponible_{READ_RULE['hora']:02d}h"]
        hour90 = next((hh for hh in CHECK_HOURS if glob[f"frac_disponible_{hh:02d}h"] >= READ_RULE["fraccion"]), None)
        reading = dict(
            regla=f">= {READ_RULE['fraccion']:.0%} de estacion-dias completos a las "
                  f"{READ_RULE['hora']:02d}:00 de d+1 -> la media puede servir la ET0 de ayer a primera hora",
            se_cumple=frac >= READ_RULE["fraccion"],
            primera_hora_con_90=hour90,
            recalcular_dias_servidos=bool(glob["max_abs_delta_EtPMon"] and
                                          glob["max_abs_delta_EtPMon"] > READ_RULE["revision_mm"]))
    week = weekly_revisions(days)
    if reading is not None:
        reading["recalcular_semana_si_siar_revisa"] = bool(week["max_abs_pct"] is not None and
                                                          week["max_abs_pct"] > WEEK_REVISION_PCT)
    return dict(diseno="studies/03_5_confirmacion_2026/O1_DISENO.md", global_=glob,
                por_estacion={k: block(v) for k, v in sorted(per.items())},
                por_dia_semana={k: block(wd[k]) for k in WEEKDAYS if k in wd},
                disponible_por_retraso=lag_table(days), hora_primera_completa=hour_histogram(days),
                revision_semanal=week, lectura=reading)


def lag_table(days):
    """03.6: fraccion de estacion-dias disponibles a las HH de d+k, sin los dias fuera de ventana."""
    out = {}
    for k in LAGS:
        for hh in CHECK_HOURS:
            col = f"disp_d{k}_{hh:02d}h"
            vals = [r[col] for r in days if r.get(col, "fuera_de_ventana") != "fuera_de_ventana"]
            out[col] = dict(n=len(vals), frac_si=(sum(v == "si" for v in vals) / len(vals)) if vals else None,
                            sin_determinar=sum(v == "sin_determinar" for v in vals))
    return out


def hour_histogram(days):
    """Cuantos estacion-dias se completan por primera vez en cada (dias tras d, hora local)."""
    h = {}
    for r in days:
        if r.get("hora_local_primera_completa", "") == "":
            continue
        key = f"d+{r['dias_tras_d_primera_completa']} {int(r['hora_local_primera_completa']):02d}h"
        h[key] = h.get(key, 0) + 1
    return dict(sorted(h.items()))


def weekly_revisions(days):
    """Efecto de las revisiones en la suma lunes-domingo de EtPMon: 100 * (ultimo - primero) / ultimo, por
    estacion y semana con los 7 dias completos en O1."""
    by = {}
    for r in days:
        if r.get("EtPMon_primero", "") == "" or r.get("EtPMon_ultimo", "") == "":
            continue
        d = date.fromisoformat(r["fecha"])
        by.setdefault((r["estacion"], d - timedelta(days=d.weekday())), []).append(r)
    pct = []
    for (est, mon), rows in sorted(by.items()):
        if len(rows) == 7:
            first = sum(float(r["EtPMon_primero"]) for r in rows)
            last = sum(float(r["EtPMon_ultimo"]) for r in rows)
            if last > 0:
                pct.append(dict(estacion=est, lunes=mon.isoformat(), pct=round(100 * (last - first) / last, 4)))
    a = [abs(p["pct"]) for p in pct]
    return dict(regla=f"> {WEEK_REVISION_PCT} % -> recalcular la semana pasada cuando SIAR revisa",
                n_semanas=len(pct), semanas_con_cambio=sum(x > 0 for x in a),
                semanas_mas_de_1pct=sum(x > WEEK_REVISION_PCT for x in a),
                max_abs_pct=max(a) if a else None, detalle=[p for p in pct if p["pct"] != 0])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("--capitulo1", required=True, help="checkout de Capitulo-1 (fijado en el workflow)")
    sub.add_parser("analyze")
    a = ap.parse_args(argv)
    if a.cmd == "capture":
        if not os.environ.get("SIAR_NIF") or not os.environ.get("SIAR_PASSWORD"):
            print("sin_credenciales: faltan SIAR_NIF / SIAR_PASSWORD; no se consulta ni se escribe nada")
            return
        print(capture(load_worker(a.capitulo1)))
    else:
        print(json.dumps(analyze()["lectura"], ensure_ascii=False))


if __name__ == "__main__":
    main()
