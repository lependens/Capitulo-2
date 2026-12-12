"""SIAR diario de Andalucia y Extremadura para el prototipo web (IDW y marcador de la peninsula).

Se ejecuta en el servidor de casa una vez al dia, de madrugada (02:30 local, antes de que SIAR Sync gaste la cuota),
con el mismo cliente, credenciales y formato que la sonda O1 (tools/siar_latency_server.py y siar_latency_probe.py),
SIN tocar SIAR Sync:
  - diaria: hoy-3 .. hoy-1 de las 126 estaciones de entrenamiento de M* (06.1, sin J01): ~380 registros, 126 peticiones;
  - los domingos, ademas, un barrido hoy-35 .. hoy-4 (~4.000 registros) para recoger revisiones de SIAR. Si no cabe, se
    aplaza al domingo siguiente;
  - nunca pide si despues quedarian menos de MARGEN registros o peticiones (el margen de Josep para SIAR Sync).
Salida: data/raw/siar_peninsula/capturas/AAAA-MM-DD.csv (columnas de la sonda O1) y estado.csv; commit y push.

    python3 tools/siar_peninsula.py              # en el servidor (cron 02:30)
    python3 tools/siar_peninsula.py --no-push    # prueba sin subir
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import siar_latency_probe as probe  # noqa: E402
import siar_latency_server as server  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW_REL = "data/raw/siar_peninsula"
FICHA_MSTAR = ROOT / "studies/06_1_limpieza_hgb/modelo/ficha.json"
DIAS_ATRAS = (3, 1)          # hoy-3 .. hoy-1
BARRIDO = (35, 4)            # hoy-35 .. hoy-4, los domingos
MARGEN = 1000
ESTADO_COLS = ["run_id", "inicio_utc", "fin_utc", "hora_local", "estado", "barrido", "detalle",
               "peticiones_dia", "max_peticiones_dia", "registros_dia", "max_registros_dia", "consultas_ok", "filas"]


def estaciones():
    """Las 126 estaciones de entrenamiento de M* (06.1), que ya excluye J01."""
    return sorted(json.loads(FICHA_MSTAR.read_text(encoding="utf-8"))["entrenamiento"]["estaciones"])


def plan(hoy, barrido_hecho_esta_semana):
    out = [("diaria", hoy - timedelta(days=DIAS_ATRAS[0]), hoy - timedelta(days=DIAS_ATRAS[1]))]
    if hoy.weekday() == 6 and not barrido_hecho_esta_semana:
        out.append(("barrido", hoy - timedelta(days=BARRIDO[0]), hoy - timedelta(days=BARRIDO[1])))
    return out


def necesidad(p, n_est):
    """(peticiones, registros) que gasta un plan."""
    return n_est * len(p) + 2, n_est * sum((b - a).days + 1 for _n, a, b in p)


def cabe(p, n_est, info, margen=MARGEN):
    max_req, used = int(info.get("MaxAccesosDia") or 0), int(info.get("NumAccesosDiaActual") or 0)
    max_rec, used_rec = int(info.get("MaxRegistrosDia") or 0), int(info.get("RegistrosAcumuladosDia") or 0)
    req, rec = necesidad(p, n_est)
    if max_req and max_req - used - req < margen // 10:
        return f"peticiones: quedan {max_req - used}, hacen falta {req} y el margen"
    if max_rec and max_rec - used_rec - rec < margen:
        return f"registros: quedan {max_rec - used_rec}, hacen falta {rec} y {margen} de margen"
    return ""


def barrido_hecho(raw, hoy):
    lunes = hoy - timedelta(days=hoy.weekday())
    for r in probe.read_csv(raw / "estado.csv"):
        if r.get("barrido") == "si" and r.get("estado") in ("ok", "parcial") and r["hora_local"][:10] >= lunes.isoformat():
            return True
    return False


def capturar(worker, raw, now=probe.utc_now, ests=None):
    ests = ests or estaciones()
    start = now()
    hoy = start.astimezone(probe.TZ).date()
    run_id = start.strftime("%Y%m%dT%H%M%SZ")
    st = dict(run_id=run_id, inicio_utc=probe.iso(start), fin_utc="", hora_local=start.astimezone(probe.TZ).strftime("%Y-%m-%d %H:%M"),
              estado="", barrido="no", detalle="", peticiones_dia="", max_peticiones_dia="", registros_dia="",
              max_registros_dia="", consultas_ok=0, filas=0)
    filas = []

    def fin(estado, detalle=""):
        st.update(estado=estado, detalle=detalle[:300], fin_utc=probe.iso(now()), filas=len(filas))
        if filas:
            probe.append_csv(raw / "capturas" / f"{start.strftime('%Y-%m-%d')}.csv", probe.capture_cols(worker), filas)
        probe.append_csv(raw / "estado.csv", ESTADO_COLS, [st])
        return estado

    if not worker.SIAR_NIF or not worker.SIAR_PASSWORD:
        return "sin_credenciales"
    try:
        token, info = probe.authenticate(worker)
    except probe.QuotaMessage as exc:
        return fin("cuota_agotada", str(exc))
    st.update(peticiones_dia=info.get("NumAccesosDiaActual", ""), max_peticiones_dia=info.get("MaxAccesosDia", ""),
              registros_dia=info.get("RegistrosAcumuladosDia", ""), max_registros_dia=info.get("MaxRegistrosDia", ""))
    p = plan(hoy, barrido_hecho(raw, hoy))
    falta = cabe(p, len(ests), info)
    if falta and len(p) > 1:
        p = p[:1]
        st["detalle"] = f"barrido aplazado ({falta})"
        falta = cabe(p, len(ests), info)
    if falta:
        return fin("cuota_reservada", falta)
    st["barrido"] = "si" if len(p) > 1 else "no"
    fallos = 0
    for consulta, ini, fn in p:
        for est in ests:
            ts = now()
            try:
                datos = worker.fetch_data_rango(est, ini.isoformat(), fn.isoformat(), token)
                if isinstance(datos, dict) and "error_token" in datos:
                    token = worker.obtener_token_siar(worker.SIAR_NIF, worker.SIAR_PASSWORD)
                    datos = worker.fetch_data_rango(est, ini.isoformat(), fn.isoformat(), token)
            except worker.SiarDailyLimitError as exc:
                return fin("cuota_agotada", f"{est}: {exc}")
            if isinstance(datos, dict):
                fallos += 1
                continue
            st["consultas_ok"] += 1
            filas.extend(probe.capture_rows(worker, run_id, ts, est, consulta, datos))
    if fallos == len(ests) * len(p):
        fin("error", "todas las consultas fallaron")
        raise RuntimeError("SIAR: todas las consultas fallaron")
    return fin("parcial" if fallos else "ok", "; ".join(x for x in (st["detalle"], f"{fallos} consultas con error" if fallos else "") if x))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=str(server.REPO))
    ap.add_argument("--env-file", default=server.ENV_FILE)
    ap.add_argument("--capitulo1", default=server.CAPITULO1)
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args(argv)
    server.check_worker(a.capitulo1)
    os.environ.update(server.load_credentials(a.env_file))
    if not a.no_push:
        server.git(a.repo, "pull", "--rebase", "-q")
    estado = capturar(probe.load_worker(a.capitulo1), Path(a.repo) / RAW_REL)
    print(estado)
    ok = True if a.no_push else server.publish(a.repo, raw_rel=RAW_REL, stamp=probe.utc_now().strftime("%Y-%m-%d-%H%M") + " peninsula")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
