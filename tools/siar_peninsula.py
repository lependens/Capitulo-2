"""SIAR diario de Andalucia y Extremadura para el prototipo web (IDW y marcador de la peninsula).

Se ejecuta en el servidor de casa una vez al dia, de madrugada (cron 02:05 UTC, antes de que SIAR Sync gaste la
cuota), con el mismo cliente, credenciales y formato que la sonda O1, SIN tocar SIAR Sync:
  - se pide POR PROVINCIA (ambito PROVINCIA; 10 provincias). SIAR devuelve TODAS las estaciones activas de la provincia;
    se guardan las 126 de M* y, solo por su lluvia, las 15 de SOLO_LLUVIA (vienen en la misma respuesta: sin mas cuota);
  - UNA CONSULTA POR MINUTO, y cada una con MAX_REG_PETICION registros como mucho contando las estaciones reales. La
    cuenta admite 100 registros por minuto y desde el 14-12-2026 el contador por minuto de SIAR esta congelado: no
    sirve para saber si el minuto esta lleno (del 18 al 21-12 fallaron cada noche BA, GR y H);
  - diaria: hoy-3 .. hoy-1 (10 consultas);
  - repesca: provincias y dias de hoy-REPESCA[0] .. hoy-REPESCA[1] sin ninguna fila en las capturas;
  - barrido de revisiones hoy-35 .. hoy-4, repartido por provincias en los siete dias de la semana (BARRIDO_DIA);
  - lo que falla se vuelve a pedir una vez al final. Cada consulta queda en consultas.csv con su codigo HTTP;
  - nunca pide si despues quedarian menos de MARGEN registros o peticiones (el margen de Josep para SIAR Sync), y
    termina antes del minuto 41, el de la sonda O1.
Salida: data/raw/siar_peninsula/capturas/AAAA-MM-DD.csv (columnas de la sonda O1), estado.csv y consultas.csv; commit y push.

    python3 tools/siar_peninsula.py              # en el servidor (cron 02:05)
    python3 tools/siar_peninsula.py --no-push    # prueba sin subir
    python3 tools/siar_peninsula.py --zona murcia_clm   # Murcia y Castilla-La Mancha (cron 03:05; ver configurar)
    python3 tools/siar_peninsula.py --zona cv_aragon    # C. Valenciana y Aragon (SIN instalar; ver configurar)
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import siar_latency_probe as probe  # noqa: E402
import siar_latency_server as server  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW_REL = "data/raw/siar_peninsula"
FICHA_MSTAR = ROOT / "studies/06_1_limpieza_hgb/modelo/ficha.json"
DIAS_ATRAS = (3, 1)          # hoy-3 .. hoy-1
REPESCA = (12, 4)           # hoy-12 .. hoy-4: provincias y dias sin ninguna fila
BARRIDO = (35, 4)           # hoy-35 .. hoy-4
BARRIDO_DIA = {0: ("SE",), 1: ("BA",), 2: ("CC",), 3: ("J",), 4: ("AL", "CA"), 5: ("CO", "GR"), 6: ("H", "MA")}
BARRIDO_PARTIDO = ()         # provincias tan grandes que el barrido se reparte: 1 de cada 7 tramos cada noche
CATALOGO = ROOT / "studies/06_andalucia_extremadura/data/catalogo_estaciones.csv"
# Las demas estaciones activas de las 10 provincias, sin las «bajo plastico»: la red de lluvia del 05.3 (J01 tambien)
SOLO_LLUVIA = ("AL201", "BA107", "BA108", "BA109", "CA10", "CA11", "CC107", "CC108", "CC109", "GR102", "GR12", "H11",
               "H12", "J01", "MA11")
MARGEN = 1000
MAX_REG_PETICION = 70       # de los 100 por minuto de la cuenta
MAX_MINUTOS = 34            # 02:05 -> 02:39: antes de la sonda O1 (minuto 41)
MAX_SEGUIDOS = 5            # si fallan tantas consultas seguidas, se para (cuota o servicio caido)
CONSULTAS_COLS = ["run_id", "hora_utc", "intento", "consulta", "provincia", "desde", "hasta", "http", "registros",
                  "filas", "detalle"]
ESTADO_COLS = ["run_id", "inicio_utc", "fin_utc", "hora_local", "estado", "barrido", "detalle",
               "peticiones_dia", "max_peticiones_dia", "registros_dia", "max_registros_dia", "consultas_ok", "filas"]


def estaciones():
    """Las 126 estaciones de entrenamiento de M* (06.1), que ya excluye J01, y las de SOLO_LLUVIA.

    La IDW de la ET0 y el marcador no usan las segundas: semanal_peninsula.py pide las suyas por codigo."""
    return sorted([*json.loads(FICHA_MSTAR.read_text(encoding="utf-8"))["entrenamiento"]["estaciones"], *SOLO_LLUVIA])


def configurar(zona):
    """Murcia y Castilla-La Mancha: las 68 estaciones activas del 07, en su propia carpeta.

    Murcia tiene 40 estaciones en SIAR: solo cabe un dia por consulta, y su barrido (32 dias) se reparte.

    cv_aragon (2027-01-02, preparada y sin instalar): las estaciones de las dos zonas nuevas, en su propia carpeta.
    La provincia de Valencia es la mayor y su barrido se reparte igual."""
    global RAW_REL, CATALOGO, BARRIDO_DIA, BARRIDO_PARTIDO, estaciones
    if zona == "cv_aragon":
        RAW_REL = "data/raw/siar_cv_aragon"
        CATALOGO = ROOT / "studies/10_mas_regiones/data/estaciones_captura.csv"
        BARRIDO_DIA = {0: ("A",), 1: ("CS",), 2: ("HU",), 3: ("TE",), 4: ("Z",), 5: (), 6: ()}
        BARRIDO_PARTIDO = ("V",)
        return _de_fichas("comunitat_valenciana", "aragon")
    if zona != "murcia_clm":
        raise SystemExit(f"zona desconocida: {zona}")
    RAW_REL = "data/raw/siar_murcia_clm"
    CATALOGO = ROOT / "studies/07_validacion_externa/data/catalogo_estaciones.csv"
    BARRIDO_DIA = {0: ("AB",), 1: ("CR",), 2: ("CU",), 3: ("TO",), 4: ("GU",), 5: (), 6: ()}
    BARRIDO_PARTIDO = ("MU",)
    _de_fichas("murcia", "castilla_la_mancha")


def _de_fichas(*zonas):
    """estaciones() = las de las fichas de esas zonas (prototipo_web/zonas)."""
    global estaciones
    fichas = [ROOT / f"prototipo_web/zonas/{z}.json" for z in zonas]
    estaciones = lambda: sorted(c for f in fichas for c in json.loads(f.read_text(encoding="utf-8"))["estaciones"])  # noqa: E731


def provincias(ests):
    """{codigo de provincia SIAR: [estaciones]}: el prefijo del codigo de estacion (AL01 -> AL, H05 -> H)."""
    out = {}
    for e in ests:
        out.setdefault(e.rstrip("0123456789"), []).append(e)
    return out


def activas():
    """{provincia: estaciones activas en SIAR}: las que devuelve el ambito PROVINCIA, no solo las de M*."""
    out = {}
    with open(CATALOGO, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if not (r.get("fecha_baja") or "").strip():
                p = r["station_code"].rstrip("0123456789")
                out[p] = out.get(p, 0) + 1
    return out


def tramos(ini, fin, n_est, max_reg=MAX_REG_PETICION):
    """Parte [ini, fin] en tramos de dias con n_est x dias <= max_reg."""
    paso = max(1, max_reg // max(n_est, 1))
    out, a = [], ini
    while a <= fin:
        b = min(fin, a + timedelta(days=paso - 1))
        out.append((a, b))
        a = b + timedelta(days=1)
    return out


def con_filas(raw):
    """{(provincia, fecha ISO)} con alguna fila en las capturas guardadas."""
    out = set()
    for f in sorted((raw / "capturas").glob("*.csv")):
        with open(f, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                out.add((r["estacion"].rstrip("0123456789"), r["fecha_civil"]))
    return out


def huecos(raw, hoy, provs):
    """[(provincia, desde, hasta)]: rachas de dias de la ventana de repesca sin ninguna fila."""
    hay, out = con_filas(raw), []
    for p in sorted(provs):
        racha = None
        for k in range(REPESCA[0], REPESCA[1] - 1, -1):
            d = hoy - timedelta(days=k)
            if (p, d.isoformat()) in hay:
                racha = None
            elif racha:
                racha[2] = d
            else:
                racha = [p, d, d]
                out.append(racha)
    return [tuple(x) for x in out]


def peticiones(raw, hoy, ests):
    """[(consulta, provincia, desde, hasta, estaciones)] por orden de prioridad: diaria, repesca, barrido."""
    provs, act, out = provincias(ests), activas(), []

    def anadir(consulta, p, a, b):
        for x, y in tramos(a, b, max(act.get(p, 0), len(provs[p]))):
            out.append((consulta, p, x, y, provs[p]))

    for p in sorted(provs):
        anadir("diaria", p, hoy - timedelta(days=DIAS_ATRAS[0]), hoy - timedelta(days=DIAS_ATRAS[1]))
    for p, a, b in huecos(raw, hoy, provs):
        anadir("repesca", p, a, b)
    for p in BARRIDO_DIA[hoy.weekday()]:
        if p in provs:
            anadir("barrido", p, hoy - timedelta(days=BARRIDO[0]), hoy - timedelta(days=BARRIDO[1]))
    for p in BARRIDO_PARTIDO:                      # en 7 noches seguidas pasan todos los dias de la ventana
        if p in provs:
            ts = tramos(hoy - timedelta(days=BARRIDO[0]), hoy - timedelta(days=BARRIDO[1]), max(act.get(p, 0), len(provs[p])))
            out += [("barrido", p, a, b, provs[p]) for i, (a, b) in enumerate(ts) if i % 7 == hoy.weekday()]
    return out


def necesidad(pet):
    """(peticiones, registros) que gasta una lista de consultas."""
    act = activas()
    return len(pet) + 2, sum(max(act.get(p, 0), len(es)) * ((b - a).days + 1) for _c, p, a, b, es in pet)


def cabe(pet, info, margen=MARGEN):
    max_req, used = int(info.get("MaxAccesosDia") or 0), int(info.get("NumAccesosDiaActual") or 0)
    max_rec, used_rec = int(info.get("MaxRegistrosDia") or 0), int(info.get("RegistrosAcumuladosDia") or 0)
    req, rec = necesidad(pet)
    if max_req and max_req - used - req < margen // 10:
        return f"peticiones: quedan {max_req - used}, hacen falta {req} y el margen"
    if max_rec and max_rec - used_rec - rec < margen:
        return f"registros: quedan {max_rec - used_rec}, hacen falta {rec} y {margen} de margen"
    return ""


def pedir_provincia(worker, token, prov, a, b):
    """(datos o None, codigo HTTP, detalle). El detalle nunca lleva el token."""
    try:
        r = worker._siar_get(f"{worker.API_BASE}/Datos/{worker.TIPO_DATOS}/PROVINCIA",
                             params={"token": token, "Id": prov, "FechaInicial": a.isoformat(),
                                     "FechaFinal": b.isoformat(), "DatosCalculados": "true"}, timeout=60)
    except Exception as exc:  # noqa: BLE001  (red: el texto puede llevar la URL con el token; solo el tipo)
        return None, "", type(exc).__name__
    texto = " ".join(str(getattr(r, "text", "") or "").replace(token, "***").split())[:160]
    if r.status_code != 200:
        return None, r.status_code, texto
    try:
        d = r.json()
    except ValueError:
        return None, 200, "respuesta no JSON"
    datos = next((d[k] for k in ("datos", "Datos") if d.get(k) is not None), None) if isinstance(d, dict) else d
    return (datos, 200, "") if isinstance(datos, list) else (None, 200, texto or "sin lista de datos")


def siguiente_minuto(now, sleep):
    """Espera al segundo 2 del minuto siguiente."""
    t = now()
    sleep(62 - t.second - t.microsecond / 1e6)


def capturar(worker, raw, now=probe.utc_now, ests=None, sleep=time.sleep):
    ests = ests or estaciones()
    start = now()
    hoy = start.astimezone(probe.TZ).date()
    run_id = start.strftime("%Y%m%dT%H%M%SZ")
    st = dict(run_id=run_id, inicio_utc=probe.iso(start), fin_utc="", hora_local=start.astimezone(probe.TZ).strftime("%Y-%m-%d %H:%M"),
              estado="", barrido="no", detalle="", peticiones_dia="", max_peticiones_dia="", registros_dia="",
              max_registros_dia="", consultas_ok=0, filas=0)

    def fin(estado, detalle=""):
        st.update(estado=estado, detalle=probe.limpiar(detalle)[:300], fin_utc=probe.iso(now()))
        probe.append_csv(raw / "estado.csv", ESTADO_COLS, [st])
        return estado

    if not worker.SIAR_NIF or not worker.SIAR_PASSWORD:
        return "sin_credenciales"
    try:
        token, info = probe.authenticate(worker)
    except probe.QuotaMessage as exc:
        return fin("cuota_agotada", str(exc))
    except Exception as exc:  # noqa: BLE001
        fin("error", str(exc))
        raise RuntimeError(probe.limpiar(exc)) from None
    st.update(peticiones_dia=info.get("NumAccesosDiaActual", ""), max_peticiones_dia=info.get("MaxAccesosDia", ""),
              registros_dia=info.get("RegistrosAcumuladosDia", ""), max_registros_dia=info.get("MaxRegistrosDia", ""))
    pet, notas = peticiones(raw, hoy, ests), []
    for quitar in ("barrido", "repesca"):                      # si no cabe, primero cae el barrido y luego la repesca
        falta = cabe(pet, info)
        if falta and any(x[0] == quitar for x in pet):
            pet = [x for x in pet if x[0] != quitar]
            notas.append(f"{quitar} aplazado ({falta})")
    falta = cabe(pet, info)
    if falta:
        return fin("cuota_reservada", falta)
    st["barrido"] = "si" if any(x[0] == "barrido" for x in pet) else "no"
    cols = probe.capture_cols(worker)
    destino = raw / "capturas" / f"{start.strftime('%Y-%m-%d')}.csv"
    cola, sin_datos, seguidos, primera = [(1, x) for x in pet], [], 0, True
    while cola:
        intento, x = cola.pop(0)
        if (now() - start).total_seconds() > MAX_MINUTOS * 60 or seguidos >= MAX_SEGUIDOS:
            notas.append("tope de duracion" if seguidos < MAX_SEGUIDOS else f"{seguidos} fallos seguidos")
            sin_datos += [x] + [y for _i, y in cola]
            break
        if not primera:
            siguiente_minuto(now, sleep)
        primera = False
        consulta, prov, a, b, es = x
        ts = now()
        datos, http, detalle = pedir_provincia(worker, token, prov, a, b)
        nuevas = []
        for est in es:
            nuevas.extend(probe.capture_rows(worker, run_id, ts, est, consulta,
                                             [d for d in datos or [] if d.get("Estacion") == est]))
        probe.append_csv(raw / "consultas.csv", CONSULTAS_COLS, [dict(
            run_id=run_id, hora_utc=probe.iso(ts), intento=intento, consulta=consulta, provincia=prov,
            desde=a.isoformat(), hasta=b.isoformat(), http=http, registros="" if datos is None else len(datos),
            filas=len(nuevas), detalle=detalle)])
        print(f"{consulta} {prov} {a}..{b}: HTTP {http}, {len(nuevas)} filas {detalle}", flush=True)
        if datos is None:
            seguidos += 1
            if intento == 1:
                cola.append((2, x))
            else:
                sin_datos.append(x)
            continue
        seguidos = 0
        st["consultas_ok"] += 1
        st["filas"] += len(nuevas)
        probe.append_csv(destino, cols, nuevas)       # se guarda al momento: un corte no pierde lo ya pedido
    if sin_datos:
        notas.append(f"{len(sin_datos)} consultas sin datos: " + ", ".join(f"{c} {p} {a:%d-%m}" for c, p, a, _b, _e in sin_datos))
    if not st["consultas_ok"]:
        fin("error", "; ".join(notas))
        raise RuntimeError("SIAR: todas las consultas fallaron")
    return fin("parcial" if sin_datos else "ok", "; ".join(notas))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=str(server.REPO))
    ap.add_argument("--env-file", default=server.ENV_FILE)
    ap.add_argument("--capitulo1", default=server.CAPITULO1)
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--zona", default="")
    a = ap.parse_args(argv)
    if a.zona:
        configurar(a.zona)
    server.check_worker(a.capitulo1)
    os.environ.update(server.load_credentials(a.env_file))
    if not a.no_push:
        server.git(a.repo, "pull", "--rebase", "--autostash", "-q")
    error = None
    try:
        print(capturar(probe.load_worker(a.capitulo1), Path(a.repo) / RAW_REL))
    except Exception as exc:  # noqa: BLE001  (ya anotado en estado.csv: se publica antes de fallar)
        error = exc
    ok = True if a.no_push else server.publish(a.repo, raw_rel=RAW_REL, stamp=probe.utc_now().strftime("%Y-%m-%d-%H%M") + (f" {a.zona}" if a.zona else " peninsula"))
    if error is not None:
        raise error
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
