"""Estudio 12, fase 0: recoge de MeteoGalicia que mide cada estacion y desde cuando. SIN GUARDAR NI MOSTRAR VALORES.

Fuente: MeteoGalicia (Xunta de Galicia), servicios JSON publicos. Licencia y cita: INVENTARIO.md, punto 1.

Regla de oro: los valores de temperatura, humedad, radiacion y viento se descartan en memoria. De cada medida solo
queda si existe y su codigo de validacion. La ET0 y el balance hidrico ni se piden (la peticion lleva idParam).

Con cuidado: una peticion cada vez, 5 s de pausa; se para a los 5 fallos seguidos o a la primera respuesta 401, 403 o
429, y entonces queda escrito en data/parada.json y ninguna ejecucion posterior vuelve a pedir nada.

    python studies/12_galicia/recoger.py muestra    # lista de estaciones y 40 fechas (en Actions)
    python studies/12_galicia/recoger.py latencia   # una peticion: el dato de ayer, si ha salido (en Actions)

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
CAMPOS_ESTACION = ["idEstacion", "estacion", "concello", "provincia", "altitude", "lat", "lon", "utmx", "utmy"]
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
        url = BASE + servicio + ("?" + urllib.parse.urlencode(params, safe="/,") if params else "")
        fila = {"url": url, "utc": ahora()}
        self.registro.append(fila)
        try:
            with self.abrir(urllib.request.Request(url, headers={"User-Agent": AGENTE}), timeout=120) as r:
                crudo = r.read()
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


def diarios(cliente, fecha):
    d = fecha.strftime("%d/%m/%Y")
    return cliente.pedir("datosDiariosEstacionsMeteo.action", "listDatosDiarios", dataIni=d, dataFin=d,
                         idParam=",".join(PARAMETROS))


def muestra():
    c = Cliente()
    if c.parada.exists():  # sin tocar lo ya recogido
        print("parada anterior, no se pide nada:", c.parada.read_text(encoding="utf-8"), flush=True)
        return
    todas, faltan, error = [], [], None
    try:
        lista = c.pedir("listaEstacionsMeteo.action", "listaEstacionsMeteo")
        if lista:
            est = [{k: e.get(k) for k in CAMPOS_ESTACION} for e in lista["listaEstacionsMeteo"]]
            (DATA / "lista_estaciones.json").write_text(
                json.dumps({"consulta_utc": ahora(), "campos_del_servicio": sorted({k for e in
                            lista["listaEstacionsMeteo"] for k in e}), "estaciones": est},
                           ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            print("estaciones en la lista:", len(est), flush=True)
        pendientes = list(FECHAS)
        for vuelta in range(2):  # una segunda oportunidad a las fechas que fallen
            faltan = []
            for f in pendientes:
                r = diarios(c, f)
                if r is None:
                    faltan.append(f)
                    continue
                n = filas(r)
                todas += n
                print(f, "estaciones:", len(n), "dias:", sorted({x["fecha"] for x in n}), flush=True)
            pendientes = faltan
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
        {"fuente": "MeteoGalicia (Xunta de Galicia)", "parada": error, "fechas_sin_respuesta": [str(f) for f in faltan],
         "nota": "sha256 de cada respuesta tal como llego; las respuestas no se guardan porque llevan valores",
         "peticiones": c.registro}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("peticiones:", c.peticiones, "parada:", error, flush=True)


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
        r = diarios(c, ayer)
        fila["estado"] = "ok" if r else "fallo"
        if r:
            fila.update(recuento(filas(r), ayer))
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
    {"muestra": muestra, "latencia": latencia}[sys.argv[1]]()
