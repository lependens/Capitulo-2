"""Estudio 12, antes de la fase 1: a que hora publica MeteoGalicia el dato de ayer y cuantas veces falla. SIN VALORES.

    python studies/12_galicia/publicacion.py vigilar   # en Actions: espera a cada hora de consulta y anota
    python studies/12_galicia/publicacion.py origen    # en Actions, una vez: desde cuando hay datos de 19061 a 19064
    python studies/12_galicia/publicacion.py resumen   # tabla por dia y recuento de fallos

Reglas, fijadas el 31-12-2026 antes de la primera consulta:
- 7 dias, del 1 al 7 de enero de 2027 (UTC), 8 consultas al dia (HORAS). Una peticion por consulta y, solo si falla,
  otra al minuto. Como mucho, 16 al dia.
- Cada peticion pide a la vez ANTEAYER y AYER. Anteayer es el control: si viene anteayer y no ayer, ayer no estaba
  publicado; si no viene ninguno, es un fallo del servicio y no dice nada de la publicacion.
- «Completa» = temperatura, humedad, radiacion y viento con valor y con codigo distinto de 9 (recoger.recuento).
- «Publicado» = ayer tiene al menos el 95 % de las estaciones completas de anteayer.
- Se para del todo al primer 401, 403 o 429 y a los 5 fallos seguidos de conexion (data/parada_publicacion.json).

El cron de GitHub llega horas tarde y se salta disparos. Por eso cada ejecucion espera a la hora exacta, dura como mucho
5 h 15 min y lanza la siguiente; el cron queda solo de respaldo.
"""
from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
_s = importlib.util.spec_from_file_location("recoger12p", HERE / "recoger.py")
recoger = importlib.util.module_from_spec(_s)
_s.loader.exec_module(recoger)

UTC = dt.timezone.utc
DIAS = [dt.date(2027, 1, d) for d in range(1, 8)]
HORAS = ("00:30", "02:30", "04:30", "06:30", "08:30", "10:30", "13:30", "16:30")  # UTC; peninsular, una mas
TARDE = dt.timedelta(minutes=50)  # pasado este retraso, la consulta se da por perdida
DURACION = dt.timedelta(hours=5, minutes=15)
RUTA, PARADA = DATA / "publicacion.csv", DATA / "parada_publicacion.json"
CAMPOS = ["prevista_utc", "consulta_utc", "intento", "estado", "fecha_del_dato", "n_estaciones", "n_completas",
          "codigos", "control_n_estaciones", "control_n_completas"]
CUATRO = ("19061", "19062", "19063", "19064")


def previstas():
    return [dt.datetime.combine(d, dt.time.fromisoformat(h), UTC) for d in DIAS for h in HORAS]


def leer():
    if not RUTA.exists():
        return []
    with open(RUTA, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def siguiente(ahora, hechas):
    """La proxima consulta por hacer (puede ser una que acaba de pasar), o None si ya no queda ninguna."""
    return next((p for p in previstas() if p.isoformat() not in hechas and ahora - p <= TARDE), None)


def clasificar(respuesta, ayer):
    """Estado y recuentos de una respuesta. No sale ningun valor."""
    if respuesta is None:
        return {"estado": "fallo: sin respuesta"}
    f = recoger.filas(respuesta)
    a, c = recoger.recuento(f, ayer), recoger.recuento(f, ayer - dt.timedelta(days=1))
    if a["n_estaciones"]:
        estado = "ayer disponible"
    elif c["n_estaciones"]:
        estado = "ayer no publicado"
    else:
        estado = "fallo: otra fecha" if f else "fallo: vacia"
    return {"estado": estado, **a, "control_n_estaciones": c["n_estaciones"], "control_n_completas": c["n_completas"]}


def pedir(cliente, desde, hasta, **mas):
    return cliente.pedir("datosDiariosEstacionsMeteo.action", "listDatosDiarios", **mas,
                         dataIni=desde.strftime("%d/%m/%Y"), dataFin=hasta.strftime("%d/%m/%Y"), request_locale="gl")


def anotar(fila):
    nuevo = not RUTA.exists()
    with open(RUTA, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, CAMPOS, restval="", lineterminator="\n")
        if nuevo:
            w.writeheader()
        w.writerow(fila)
    print(fila, flush=True)


def vigilar(reloj=lambda: dt.datetime.now(UTC), dormir=time.sleep, cliente=None):
    cliente = cliente or recoger.Cliente(parada=PARADA)
    fin = reloj() + DURACION
    try:
        while not cliente.parada.exists():
            p = siguiente(reloj(), {f["prevista_utc"] for f in leer()})
            if p is None:
                return
            if p > fin:
                dormir(max(0, (fin - reloj()).total_seconds()))
                return
            dormir(max(0, (p - reloj()).total_seconds()))
            ayer = p.date() - dt.timedelta(days=1)
            for intento in (1, 2):
                base = {"prevista_utc": p.isoformat(), "consulta_utc": recoger.ahora(), "intento": intento,
                        "fecha_del_dato": str(ayer)}
                try:
                    r = clasificar(pedir(cliente, ayer - dt.timedelta(days=1), ayer), ayer)
                except recoger.Parada as e:
                    anotar({**base, "estado": "parada"})
                    print(e, flush=True)
                    return
                anotar({**base, **r})
                if not r["estado"].startswith("fallo"):
                    break
                if intento == 1:
                    dormir(60)
    finally:
        # ¿queda trabajo? lo lee el workflow para lanzar la siguiente ejecucion
        queda = not cliente.parada.exists() and siguiente(reloj(), {f["prevista_utc"] for f in leer()}) is not None
        Path("/tmp/queda").write_text("si" if queda else "no", encoding="utf-8")


def origen():
    """Dias de junio y julio de 2005 en que hay datos de las cuatro. Solo si existe el dato y su codigo."""
    c, out = recoger.Cliente(parada=PARADA), []
    for intento in (1, 2, 3):
        r = pedir(c, dt.date(2005, 6, 25), dt.date(2005, 7, 20), idEst=",".join(CUATRO))
        f = recoger.filas(r or {})
        dentro = [x for x in f if "2005-06-25" <= x["fecha"] <= "2005-07-20"]
        out.append({"utc": recoger.ahora(), "fechas_devueltas": sorted({x["fecha"] for x in f})})
        if dentro:
            break
        time.sleep(60)
    (DATA / "origen_19061_19064.json").write_text(json.dumps(
        {"intentos": out, "filas": [{k: v for k, v in x.items() if k not in ("utmx", "utmy")} for x in dentro]},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out), len(dentro), flush=True)


def resumen(filas=None):
    """Por dia: ultima consulta sin publicar, primera con ayer disponible y primera con ayer publicado. Y los fallos."""
    filas = leer() if filas is None else filas
    dias = []
    for d in DIAS:
        fs = [f for f in filas if f["prevista_utc"][:10] == str(d)]
        buenas = [f for f in fs if not f["estado"].startswith(("fallo", "parada"))]
        hay = [f for f in buenas if f["estado"] == "ayer disponible"]
        pub = [f for f in hay if int(f["control_n_completas"] or 0)
               and int(f["n_completas"]) >= 0.95 * int(f["control_n_completas"])]
        primera = pub[0]["consulta_utc"] if pub else ""
        antes = [f for f in buenas if f not in pub and (not primera or f["consulta_utc"] < primera)]
        dias.append({"dia": str(d), "dato_de": str(d - dt.timedelta(days=1)), "consultas": len(
            {f["prevista_utc"] for f in fs}), "ultima_sin_publicar": antes[-1]["consulta_utc"] if antes else "",
            "primera_disponible": hay[0]["consulta_utc"] if hay else "", "primera_publicado": primera})
    primeros = [f for f in filas if str(f["intento"]) == "1"]
    fallos = [f for f in primeros if f["estado"].startswith("fallo")]
    segundos = [f for f in filas if str(f["intento"]) == "2"]
    return dias, {"consultas_previstas": len(previstas()), "consultas_hechas": len(primeros),
                  "fallos_al_primer_intento": len(fallos),
                  "fallos_tambien_al_segundo": sum(f["estado"].startswith("fallo") for f in segundos)}


if __name__ == "__main__":
    if sys.argv[1] == "resumen":
        for x in resumen()[0]:
            print(x)
        print(resumen()[1])
    else:
        {"vigilar": vigilar, "origen": origen}[sys.argv[1]]()
