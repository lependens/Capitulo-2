"""Estudio 12, fase 0: recoge de MeteoGalicia que mide cada estacion y desde cuando. SIN GUARDAR NI MOSTRAR VALORES.

Fuente: MeteoGalicia (Xunta de Galicia), servicios JSON publicos. Licencia y cita: INVENTARIO.md, punto 1.

Regla de oro: los valores de temperatura, humedad, radiacion y viento se descartan en memoria. De cada medida solo
queda si existe y su codigo de validacion. La ET0 y el balance hidrico no se leen nunca (no estan en PARAMETROS).

El 29-12-2026 por la tarde el servicio ignoraba todos los parametros: devolvia el dia en curso de una sola estacion,
tambien con su enlace oficial de ejemplo (data/diagnostico.json). Por eso `muestra` prueba antes con la primera fecha y
ninguna respuesta vale si su fecha no es la pedida.

Con cuidado: una peticion cada vez, 5 s de pausa; se para a los 5 fallos seguidos o a la primera respuesta 401, 403 o
429, y entonces queda escrito en data/parada.json y ninguna ejecucion posterior vuelve a pedir nada.

    python studies/12_galicia/recoger.py muestra    # lista de estaciones y 40 fechas (en Actions)
    python studies/12_galicia/recoger.py latencia   # una peticion: el dato de ayer, si ha salido (en Actions)

    python studies/12_galicia/recoger.py programado   # lo que lanza el cron
    python studies/12_galicia/recoger.py diagnostico  # dos peticiones de ejemplo, con las cabeceras

Codigos de validacion (documentacion de MeteoGalicia): 0 sin validar, 1 valido original, 2 sospechoso, 3 erroneo,
5 valido interpolado, 9 no registrado.
En data/muestra.csv.gz cada celda es ese codigo; vacia = la estacion no da ese parametro; «n» detras del codigo = la
medida viene sin valor (nulo o -9999).
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
BASE = "https://servizos.meteogalicia.gal/mgrss/observacion/"
AGENTE = "capitulo-2 estudio 12 (inventario de estaciones; https://github.com/lependens/capitulo-2)"
PARAMETROS = ["TA_MAX_1.5m", "TA_MIN_1.5m", "HR_AVG_1.5m", "HR_MAX_1.5m", "HR_MIN_1.5m", "IRD_SUM_1.5m",
              "VV_AVG_2m", "VV_AVG_10m"]
FECHAS = [dt.date(a, m, 15) for a in range(2017, 2027) for m in (1, 4, 7, 10)]
PAUSA_S = 5
MAX_FALLOS = 5
BLOQUEOS = (401, 403, 429)
CABECERAS = ("Server", "Date", "Age", "Cache-Control", "Expires", "Last-Modified", "ETag", "Vary", "Via", "X-Cache",
             "X-Cache-Hits", "X-Varnish", "Content-Type", "Retry-After")
CAMPOS_ESTACION = ["idEstacion", "estacion", "concello", "provincia", "rede", "altitude", "lat", "lon", "utmx", "utmy"]
SIN_VALOR = -9999


class Parada(Exception):
    """Hay que dejar de pedir: bloqueo o 5 fallos seguidos."""


class Cliente:
    def __init__(self, abrir=urllib.request.urlopen, dormir=time.sleep, parada=DATA / "parada.json"):
        self.abrir, self.dormir, self.parada = abrir, dormir, parada
        self.fallos, self.peticiones, self.registro = 0, 0, []

    def _parar(self, motivo):
        self.parada.parent.mkdir(parents=True, exist_ok=True)
        self.parada.write_text(json.dumps({"motivo": motivo, "utc": ahora()}, indent=1) + "\n", encoding="utf-8")
        raise Parada(motivo)

    def pedir(self, servicio, clave, **params):
        """JSON de un servicio, o None si falla. `clave` es el campo que tiene que traer la respuesta."""
        if self.parada.exists():
            raise Parada("ya habia una parada anterior: " + self.parada.read_text(encoding="utf-8"))
        if self.peticiones:
            self.dormir(PAUSA_S)
        self.peticiones += 1
        url = BASE + servicio + ("?" + urllib.parse.urlencode(params) if params else "")
        fila = {"url": url, "utc": ahora()}
        self.registro.append(fila)
        try:
            with self.abrir(urllib.request.Request(url, headers={"User-Agent": AGENTE}), timeout=120) as r:
                crudo = r.read()
                cab = getattr(r, "headers", None) or {}
                fila["url_final"] = getattr(r, "url", url)
                fila["cabeceras"] = {k: cab.get(k) for k in CABECERAS if cab.get(k)}
            fila.update(http=200, bytes=len(crudo), sha256=hashlib.sha256(crudo).hexdigest())
            datos = json.loads(crudo)
            if not isinstance(datos, dict) or clave not in datos:
                raise ValueError("respuesta sin " + clave)
            self.fallos = 0
            return datos
        except urllib.error.HTTPError as e:
            fila.update(http=e.code)
            if e.code in BLOQUEOS:
                self._parar(f"HTTP {e.code} en {url}")
        except Exception as e:  # noqa: BLE001  (solo el tipo: el mensaje podria llevar un trozo de la respuesta)
            fila.update(error=type(e).__name__)
        self.fallos += 1
        print("fallo", fila.get("http"), fila.get("error"), url, flush=True)
        if self.fallos >= MAX_FALLOS:
            self._parar(f"{MAX_FALLOS} fallos seguidos; el ultimo, {url}")
        return None


def ahora():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def codigo(medida):
    """Codigo de validacion de una medida, con «n» si no trae valor. Unico sitio donde se toca `valor`."""
    c = medida.get("lnCodigoValidacion")
    v = medida.get("valor")
    return ("?" if c is None else str(int(c))) + ("n" if v is None or v == SIN_VALOR else "")


def filas(respuesta):
    """Una fila por dia y estacion, con el codigo de cada parametro y sin valores."""
    out = []
    for dia in respuesta.get("listDatosDiarios") or []:
        for e in dia.get("listaEstacions") or []:
            f = {"fecha": str(dia.get("data"))[:10], "idEstacion": e.get("idEstacion"), "estacion": e.get("estacion"),
                 "concello": e.get("concello"), "provincia": e.get("provincia"), "utmx": e.get("utmx"),
                 "utmy": e.get("utmy")}
            for m in e.get("listaMedidas") or []:
                p = str(m.get("codigoParametro")).strip()
                if p in PARAMETROS:
                    f[p] = codigo(m)
            out.append(f)
    return out


FORMAS = ("fecha_estaciones_parametros", "fecha")


def diarios(cliente, fecha, forma, ids):
    d = fecha.strftime("%d/%m/%Y")
    params = {"dataIni": d, "dataFin": d}
    if forma == "fecha_estaciones_parametros":
        params = {"idEst": ",".join(map(str, ids)), "idParam": ",".join(PARAMETROS), **params}
    params["request_locale"] = "gl"  # como en los enlaces oficiales
    return cliente.pedir("datosDiariosEstacionsMeteo.action", "listDatosDiarios", **params)


def del_dia(respuesta, fecha):
    """Las filas de la fecha pedida; lista vacia si el servicio ha devuelto otra."""
    return [f for f in filas(respuesta) if f["fecha"] == str(fecha)] if respuesta else []


def codigos_que_hay(respuesta):
    """Cuantas estaciones dan cada parametro (solo los nombres, para ver si alguno se llama de otra forma)."""
    n = {}
    for dia in (respuesta or {}).get("listDatosDiarios") or []:
        for e in dia.get("listaEstacions") or []:
            for p in {str(m.get("codigoParametro")).strip() for m in e.get("listaMedidas") or []}:
                n[p] = n.get(p, 0) + 1
    return dict(sorted(n.items()))


def elegir_forma(cliente, ids, fecha):
    """(forma, detalle): prueba las dos formas con una fecha. forma = None si ninguna devuelve ese dia."""
    detalle = {}
    for forma in FORMAS:
        r = diarios(cliente, fecha, forma, ids)
        detalle[forma] = {"fecha_pedida": str(fecha), "fechas_devueltas": sorted({f["fecha"] for f in filas(r or {})}),
                          "estaciones": len(del_dia(r, fecha)), "parametros": codigos_que_hay(r)}
        print(forma, {k: v for k, v in detalle[forma].items()}, flush=True)
    mejor = max(FORMAS, key=lambda f: detalle[f]["estaciones"])  # en empate, la primera: no trae la ET0
    return (mejor if detalle[mejor]["estaciones"] else None), detalle


def muestra():
    c = Cliente()
    if c.parada.exists():  # sin tocar lo ya recogido
        print("parada anterior, no se pide nada:", c.parada.read_text(encoding="utf-8"), flush=True)
        return
    todas, faltan, error, forma, sonda = [], list(FECHAS), None, None, {}
    try:
        lista = c.pedir("listaEstacionsMeteo.action", "listaEstacionsMeteo")
        if not lista:
            raise Parada("no ha llegado la lista de estaciones")
        est = [{k: e.get(k) for k in CAMPOS_ESTACION} for e in lista["listaEstacionsMeteo"]]
        (DATA / "lista_estaciones.json").write_text(
            json.dumps({"consulta_utc": ahora(), "campos_del_servicio": sorted({k for e in
                        lista["listaEstacionsMeteo"] for k in e}), "estaciones": est},
                       ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("estaciones en la lista:", len(est), flush=True)
        ids = [e["idEstacion"] for e in est]
        forma, sonda = elegir_forma(c, ids, FECHAS[0])
        if forma is None:
            raise Parada("ninguna forma de pedir devuelve la fecha pedida")
        for vuelta in range(2):  # una segunda oportunidad a las fechas que fallen
            pendientes, faltan = faltan, []
            for f in pendientes:
                n = del_dia(diarios(c, f, forma, ids), f)
                if not n:
                    faltan.append(f)
                todas += n
                print(f, "estaciones:", len(n), flush=True)
            if not faltan:
                break
    except Parada as e:
        error = str(e)
    todas.sort(key=lambda x: (x["fecha"], int(x["idEstacion"])))
    campos = ["fecha", "idEstacion", "estacion", "concello", "provincia", "utmx", "utmy"] + PARAMETROS
    with open(DATA / "muestra.csv.gz", "wb") as fb, gzip.GzipFile(fileobj=fb, mode="wb", mtime=0, filename="") as gz:
        lineas = [campos] + [[x.get(k, "") if x.get(k) is not None else "" for k in campos] for x in todas]
        gz.write("".join(_csv(l) for l in lineas).encode("utf-8"))
    (DATA / "peticiones.json").write_text(json.dumps(
        {"fuente": "MeteoGalicia (Xunta de Galicia)", "parada": error, "forma": forma, "sonda": sonda,
         "fechas_sin_datos": [str(f) for f in faltan],
         "nota": "sha256 de cada respuesta tal como llego; las respuestas no se guardan porque llevan valores",
         "peticiones": c.registro}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    anotar_intento(forma, c.peticiones, sonda, error)
    print("peticiones:", c.peticiones, "parada:", error, flush=True)


def anotar_intento(forma, peticiones, sonda, parada):
    ruta = DATA / "intentos.csv"
    nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        if nuevo:
            w.writerow(["utc", "forma_que_funciona", "peticiones", "fechas_devueltas", "parada"])
        dev = sorted({f for d in sonda.values() for f in d["fechas_devueltas"]})
        w.writerow([ahora(), forma or "ninguna", peticiones, " ".join(dev), parada or ""])


def programado():
    """Lo que hace el cron: si aun no hay muestra, la reintenta (como mucho cada 3,5 h, 3 peticiones si sigue mal); si
    la hay, una peticion de latencia."""
    previo = json.loads((DATA / "peticiones.json").read_text(encoding="utf-8"))
    if previo.get("forma") is None:
        ultimo = dt.datetime.fromisoformat(previo["peticiones"][-1]["utc"].replace("Z", "+00:00"))
        if dt.datetime.now(dt.timezone.utc) - ultimo < dt.timedelta(hours=3.5):
            print("sin muestra todavia; proximo intento, mas tarde", flush=True)
            return
        muestra()
        if json.loads((DATA / "peticiones.json").read_text(encoding="utf-8")).get("forma") is None:
            return
        time.sleep(PAUSA_S)
    latencia()


def diagnostico():
    """Dos peticiones calcadas de los ejemplos de la documentacion: que fecha, estaciones y parametros devuelven y con
    que cabeceras. Sin valores."""
    c, out = Cliente(), []
    ejemplos = [{"idEst": "10124", "request_locale": "gl"},  # el enlace oficial, tal cual
                {"dataIni": "15/01/2017", "dataFin": "15/01/2017", "idEst": "10124", "request_locale": "gl"}]
    try:
        for q in ejemplos:
            r = c.pedir("datosDiariosEstacionsMeteo.action", "listDatosDiarios", **q)
            f = filas(r or {})
            out.append({"pedido": q, "fechas_devueltas": sorted({x["fecha"] for x in f}),
                        "estaciones_devueltas": [x["idEstacion"] for x in f][:10], "parametros": codigos_que_hay(r)})
    except Parada as e:
        out.append({"parada": str(e)})
    ruta = DATA / "diagnostico.json"
    previo = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    previo.append({"utc": ahora(), "resultado": out, "peticiones": c.registro})
    ruta.write_text(json.dumps(previo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(previo[-1], ensure_ascii=False, indent=1), flush=True)


def _csv(fila):
    import io
    s = io.StringIO()
    csv.writer(s, lineterminator="\n").writerow(fila)
    return s.getvalue()


def recuento(filas_, fecha):
    """Cuantas estaciones dan ya temperatura, humedad, radiacion y viento de `fecha`, y con que codigos."""
    n = {"n_estaciones": 0, "n_completas": 0}
    cods = {}
    for f in filas_:
        if f["fecha"] != str(fecha):
            continue
        n["n_estaciones"] += 1
        viento = f.get("VV_AVG_2m") or f.get("VV_AVG_10m") or ""
        vals = [f.get(p, "") for p in ("TA_MAX_1.5m", "TA_MIN_1.5m", "HR_MAX_1.5m", "HR_MIN_1.5m", "IRD_SUM_1.5m")]
        vals.append(viento)
        if all(v and not v.endswith("n") and v != "9" for v in vals):
            n["n_completas"] += 1
            k = "".join(sorted(set(vals)))
            cods[k] = cods.get(k, 0) + 1
    n["codigos"] = " ".join(f"{k}:{v}" for k, v in sorted(cods.items()))
    return n


def latencia():
    ruta = DATA / "latencia.csv"
    campos = ["consulta_utc", "fecha_del_dato", "estado", "n_estaciones", "n_completas", "codigos"]
    c, t = Cliente(), dt.datetime.now(dt.timezone.utc)
    ayer = t.date() - dt.timedelta(days=1)
    fila = {"consulta_utc": ahora(), "fecha_del_dato": str(ayer)}
    try:
        forma = json.loads((DATA / "peticiones.json").read_text(encoding="utf-8"))["forma"]
        ids = [e["idEstacion"] for e in
               json.loads((DATA / "lista_estaciones.json").read_text(encoding="utf-8"))["estaciones"]]
        r = diarios(c, ayer, forma, ids)
        fila["estado"] = "ok" if r else "fallo"
        if r:
            fila.update(recuento(filas(r), ayer))
            if not fila["n_estaciones"]:
                fila["estado"] = "otra_fecha" if filas(r) else "vacio"
    except Parada as e:
        fila["estado"] = "parada"
        print(e, flush=True)
    nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, campos, restval="", lineterminator="\n")
        if nuevo:
            w.writeheader()
        w.writerow(fila)
    print(fila, flush=True)


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    {"muestra": muestra, "latencia": latencia, "diagnostico": diagnostico,
     "programado": programado}[sys.argv[1]]()
