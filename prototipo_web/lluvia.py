"""Lluvia de la web: pluviometros SIAR + AEMET (fuente R4 de los estudios 05.2 y 05.3). Solo biblioteca estandar.

Decision de Josep (2026-12-28). Por punto y dia ya pasado:
1. IDW de potencia 2 de los pluviometros SIAR y AEMET con dato ese dia (reglas del 05.2: «Ip» = 0, «Acum» o vacio =
   sin dato, dia 07-07 de AEMET asignado al dia en que empieza).
2. AEMET publica con 3-4 dias de retraso: hasta que llega, solo SIAR. Se recalcula en cada ejecucion la semana pasada y
   la actual, asi que el valor cambia cuando llega AEMET (la pagina lo marca como provisional).
3. Sin dato de SIAR ni de AEMET, Open-Meteo.
4. En Menorca, los dias sin ningun pluviometro AEMET de Menorca y sin IB08 usan Open-Meteo (los pluviometros de Mallorca
   no valen alli: 05.2 sin la propia estacion).
Andalucia y Extremadura (05.3, AVISO_WEB.md): lo mismo con los pluviometros a 50 km como maximo del punto (en Baleares no
hay limite), su propia red AEMET (203, en 9 peticiones) y los SIAR de las capturas del servidor, con J01 y sin las
estaciones «bajo plastico». Murcia y Castilla-La Mancha siguen con Open-Meteo: alli no se ha probado.

SIAR sale de las capturas de la sonda (verdad.py: ultima captura con el registro valido), sin peticiones nuevas.
AEMET, de OpenData (climatologia diaria), una vez al dia:

    AEMET_API_KEY=... python prototipo_web/lluvia.py descargar [--fecha AAAA-MM-DD]   # datos/aemet/ + manifest.csv
    AEMET_API_KEY=... python prototipo_web/lluvia.py descargar --region peninsula     # datos/aemet_peninsula/

La clave va en la cabecera api_key, nunca en la URL, y no se escribe en ficheros, registros ni errores. Si la descarga
falla, el programa lo dice y termina bien: la web se publica con lo que haya. Con dos grupos seguidos sin respuesta se para
(AEMET caida: cada grupo agota 3 x 30 s); la siguiente ejecucion del dia pide solo los que faltan.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib import error, parse, request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import store  # noqa: E402

API = "https://opendata.aemet.es/opendata/api"
HOST = "opendata.aemet.es"
UA = "Capitulo-2 prototipo web (github.com/lependens/Capitulo-2)"
RAW_DIR = HERE / "datos" / "aemet"
INVENTARIO = ROOT / "data" / "raw_052" / "aemet" / "inventario_baleares.json"
# Andalucia y Extremadura (05.3)
E053 = ROOT / "studies" / "05_3_lluvia_peninsula"
RAW_DIR_PEN = HERE / "datos" / "aemet_peninsula"
INVENTARIO_PEN = ROOT / "data" / "raw_053" / "aemet" / "inventario.json"      # coordenadas originales
EN_RED_PEN = E053 / "results" / "inventario_aemet.csv"                        # en_red = 1: los 203 del estudio
RADIO_KM_PEN = 50.0
MAX_DIA_PEN = 400.0        # limpieza del 05.3: un dia SIAR de mas de 400 mm no es lluvia
CATALOGO_PEN = ROOT / "studies" / "06_andalucia_extremadura" / "catalogo.py"
PRODUCT = "aemet_climatologia_diaria"
MAX_IDS = 25               # OpenData: «No se permite mas de 25 Idemas»
MAX_FALLOS = 2             # grupos seguidos sin respuesta: se para
DIAS = 14                  # f-14 .. f-1: cubre siempre desde el lunes de la semana pasada
LON_MENORCA = 3.7          # al este de Mallorca (cap de Capdepera: 3,48)
IB_MENORCA = "IB08"
# fuente de cada dia
SIAR_AEMET, SOLO_AEMET, SOLO_SIAR, OPEN_METEO = "A", "E", "S", "O"


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


I = _load("prototipo_idw", HERE / "idw.py")


# ---------------------------------------------------------------- estaciones y valores de AEMET

def _grados(s):
    v = int(s[:-5]) + int(s[-5:-3]) / 60 + int(s[-3:-1]) / 3600
    return -v if s[-1] in "WS" else v


def posiciones_aemet(path=INVENTARIO):
    return {e["indicativo"]: (_grados(e["latitud"]), _grados(e["longitud"]))
            for e in json.loads(Path(path).read_text(encoding="utf-8"))}


def posiciones_aemet_peninsula():
    """Los 203 pluviometros AEMET del 05.3."""
    with open(EN_RED_PEN, encoding="utf-8", newline="") as f:
        red = {r["indicativo"] for r in csv.DictReader(f) if r["en_red"] == "1"}
    return {k: v for k, v in posiciones_aemet(INVENTARIO_PEN).items() if k in red}


def posiciones_siar_peninsula():
    """Catalogo SIAR del 06 (el que usa el 05.3) sin las estaciones «bajo plastico». Solo cuentan las que tienen captura."""
    import gzip
    C = _load("catalogo_06_lluvia", CATALOGO_PEN)
    return {r["Codigo"]: (C.dms(r["Latitud"]), C.dms(r["Longitud"]))
            for r in C.records(gzip.decompress(C.RAW.read_bytes())) if not C.bajo_plastico(r["Estacion"])}


def valor_aemet(v):
    """mm, o None si no hay dato. Las mismas reglas que studies/05_2 (run.aemet_value)."""
    if v in (None, "", "Acum", "Varias"):
        return None
    if v == "Ip":
        return 0.0
    try:
        x = float(str(v).replace(",", "."))
    except ValueError:
        return None
    return x if x >= 0 and x != float("inf") else None


# ---------------------------------------------------------------- descarga

class AemetError(RuntimeError):
    """Mensajes propios y cortos: nunca llevan la clave, la URL de datos ni el texto de la excepcion original."""


class _SinRedireccion(request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):      # una redireccion reenviaria la cabecera con la clave a otra direccion
        return None


def pedir(url, headers, intentos=3, sleep=time.sleep):
    """GET. Devuelve los bytes o lanza AemetError con el codigo HTTP o el tipo de fallo, sin mas."""
    abrir = request.build_opener(_SinRedireccion()).open
    fallo = "sin respuesta"
    for i in range(intentos):
        try:
            with abrir(request.Request(url, headers={"User-Agent": UA, **headers}), timeout=30) as r:
                return r.read()
        except error.HTTPError as e:
            fallo = f"HTTP {e.code}"
            if e.code not in (429, 500, 502, 503, 504):
                break
        except Exception as e:  # noqa: BLE001
            fallo = type(e).__name__
        if i < intentos - 1:
            sleep(20 if fallo == "HTTP 429" else 5)
    raise AemetError(fallo)


def url_diarios(ids, a: date, b: date):
    return (f"{API}/valores/climatologicos/diarios/datos/fechaini/{a}T00:00:00UTC/fechafin/{b}T23:59:59UTC/"
            f"estacion/{','.join(ids)}")


def descargar_grupo(url, clave, get=pedir, sleep=time.sleep):
    """Los dos pasos de OpenData: la clave solo va en la cabecera del primero. Devuelve los bytes de los datos."""
    try:
        w = json.loads(get(url, {"api_key": clave, "Accept": "application/json"}).decode("latin-1"))
    except ValueError:
        raise AemetError("respuesta inicial no JSON") from None
    if not isinstance(w, dict) or w.get("estado") != 200 or not w.get("datos"):
        estado = w.get("estado") if isinstance(w, dict) else None
        raise AemetError(f"estado {estado if isinstance(estado, int) else 'desconocido'}")
    u = parse.urlparse(str(w["datos"]))
    if u.scheme != "https" or u.hostname != HOST:
        raise AemetError("direccion de datos inesperada")
    sleep(1.5)
    body = get(w["datos"], {"Accept": "application/json"})
    try:
        filas = json.loads(body.decode("latin-1"))
    except ValueError:
        raise AemetError("datos no JSON") from None
    if not isinstance(filas, list) or not all(isinstance(r, dict) and "fecha" in r and "indicativo" in r for r in filas):
        raise AemetError("datos con formato inesperado")
    if clave.encode() in body:
        raise AemetError("los datos contienen la clave: no se guardan")
    return body


def cmd_descargar(f: date, clave=None, raw_dir=RAW_DIR, get=pedir, sleep=time.sleep, ids=None):
    """Descarga del dia (ids: los de Baleares si no se dicen). Nunca lanza: devuelve el numero de grupos que han fallado."""
    clave = (os.environ.get("AEMET_API_KEY", "") if clave is None else clave).strip()
    if not clave:
        print("AEMET: falta AEMET_API_KEY; se sigue sin datos nuevos")
        return 1
    ids, tag, fallos, seguidos = sorted(ids or posiciones_aemet()), f.isoformat(), 0, 0
    for k in range(0, len(ids), MAX_IDS):
        code = f"grupo{k // MAX_IDS}"
        if store.already_fetched(PRODUCT, code, tag, raw_dir):
            print(f"= AEMET {code} {tag}: ya descargado")
            continue
        if seguidos >= MAX_FALLOS:
            fallos += 1
            print(f"! AEMET {code}: no se pide, {seguidos} grupos seguidos sin respuesta")
            continue
        url = url_diarios(ids[k:k + MAX_IDS], f - timedelta(days=DIAS), f - timedelta(days=1))
        try:
            body = descargar_grupo(url, clave, get, sleep)
            store.save_raw(PRODUCT, code, tag, url, body, raw_dir)
            seguidos = 0
            filas = json.loads(body.decode("latin-1"))
            print(f"+ AEMET {code} {tag}: {len(filas)} filas, ultimo dia {max((r['fecha'] for r in filas), default='-')}")
        except AemetError as e:
            fallos, seguidos = fallos + 1, seguidos + 1
            print(f"! AEMET {code}: {e}")
        except Exception as e:  # noqa: BLE001  (disco, manifiesto...: solo el tipo)
            fallos, seguidos = fallos + 1, seguidos + 1
            print(f"! AEMET {code}: {type(e).__name__}")
        sleep(1.5)
    return fallos


# ---------------------------------------------------------------- lectura

def leer_aemet(desde: date, raw_dir=RAW_DIR):
    """{dia ISO: {indicativo: mm}} desde las descargas guardadas; de cada estacion y dia, la ultima que lo trae."""
    out = {}
    man = [r for r in store.read_manifest(raw_dir) if r["product"] == PRODUCT and r["tag"] > desde.isoformat()]
    for m in sorted(man, key=lambda r: r["fetched_at_utc"]):
        try:
            filas = json.loads(store.load_raw(m["file"], raw_dir).decode("latin-1"))
        except (OSError, ValueError, EOFError):
            print(f"! AEMET: no se puede leer {m['file']}")
            continue
        for r in filas:
            if r["fecha"] >= desde.isoformat():
                out.setdefault(r["fecha"], {})[r["indicativo"]] = valor_aemet(r.get("prec"))
    return {d: {k: v for k, v in e.items() if v is not None} for d, e in out.items()}


# ---------------------------------------------------------------- calculo

def cercanos(lat, lon, pos: dict, max_km):
    """Los pluviometros a max_km o menos (None: todos)."""
    return pos if max_km is None else {k: q for k, q in pos.items() if I.km(lat, lon, *q) <= max_km}


def lluvia_dia(lat, lon, siar: dict, aemet: dict, pos_siar: dict, pos_aemet: dict, om=None, excluir=(), max_km=None):
    """(mm, fuente) de un punto y un dia. siar y aemet: {pluviometro: mm o None} de ese dia; om: Open-Meteo."""
    pos_siar, pos_aemet = cercanos(lat, lon, pos_siar, max_km), cercanos(lat, lon, pos_aemet, max_km)
    s = {k: v for k, v in siar.items() if v is not None and k in pos_siar and k not in excluir}
    a = {k: v for k, v in aemet.items() if v is not None and k in pos_aemet and k not in excluir}
    if lon > LON_MENORCA and IB_MENORCA not in s and not any(pos_aemet[k][1] > LON_MENORCA for k in a):
        s, a = {}, {}
    v = I.idw(lat, lon, {**s, **a}, {**pos_siar, **pos_aemet})
    if v is None:
        return (om, OPEN_METEO) if om is not None else (None, None)
    return v, (SIAR_AEMET if s and a else SOLO_AEMET if a else SOLO_SIAR)


class Lluvia:
    """Los pluviometros de las dos ultimas semanas, listos para pedir la serie de cualquier punto."""

    def __init__(self, siar_por_dia, aemet_por_dia, pos_siar, pos_aemet, max_km=None):
        self.max_km, self.siar, self.aemet, self.pos_siar, self.pos_aemet = (
            max_km, siar_por_dia, aemet_por_dia, pos_siar, pos_aemet)

    def serie(self, lat, lon, dias, om, hasta: date):
        """(mm[], fuentes[]) de una lista de dias; None en los que no han pasado (>= hasta) o no tienen dato."""
        vals, fu = [], []
        ps, pa = (cercanos(lat, lon, p, self.max_km) for p in (self.pos_siar, self.pos_aemet))     # una vez por punto
        for d, o in zip(dias, om):
            v, c = (None, None) if d >= hasta else lluvia_dia(
                lat, lon, self.siar.get(d.isoformat(), {}), self.aemet.get(d.isoformat(), {}), ps, pa, o)
            vals.append(None if v is None else round(v, 2))
            fu.append(c)
        return vals, fu


def cargar(verdad: dict, estaciones: list, desde: date, raw_dir=RAW_DIR, inventario=INVENTARIO):
    """verdad: la de verdad.cargar (SIAR); estaciones: semanal.puntos_estaciones(). Si AEMET no se puede leer, sin AEMET."""
    siar = {}
    for (est, dia), v in verdad.items():
        siar.setdefault(dia, {})[est] = v["lluvia"]
    pos_siar = {s["punto_id"]: (float(s["lat"]), float(s["lon"])) for s in estaciones}
    try:
        aemet, pos_aemet = leer_aemet(desde, raw_dir), posiciones_aemet(inventario)
    except Exception as e:  # noqa: BLE001
        print(f"! AEMET: {type(e).__name__}; se sigue solo con SIAR")
        aemet, pos_aemet = {}, {}
    return Lluvia(siar, aemet, pos_siar, pos_aemet)


def cargar_peninsula(desde: date, capturas, raw_dir=RAW_DIR_PEN):
    """Andalucia y Extremadura. capturas: carpetas de capturas SIAR del servidor (las de Murcia y Castilla-La Mancha
    tambien: sus pluviometros a 50 km o menos cuentan, como en el 05.3)."""
    V, siar, pos_siar = _load("prototipo_verdad", HERE / "verdad.py"), {}, posiciones_siar_peninsula()
    for c in capturas:
        for (est, dia), v in V.leer_capturas(c, pos_siar, desde).items():
            if v["lluvia"] is not None and v["lluvia"] <= MAX_DIA_PEN:
                siar.setdefault(dia, {})[est] = v["lluvia"]
    try:
        aemet, pos_aemet = leer_aemet(desde, raw_dir), posiciones_aemet_peninsula()
    except Exception as e:  # noqa: BLE001
        print(f"! AEMET: {type(e).__name__}; se sigue solo con SIAR")
        aemet, pos_aemet = {}, {}
    return Lluvia(siar, aemet, pos_siar, pos_aemet, RADIO_KM_PEN)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("etapa", choices=["descargar"])
    ap.add_argument("--fecha", default="")
    ap.add_argument("--region", choices=["baleares", "peninsula"], default="baleares")
    a = ap.parse_args()
    from zoneinfo import ZoneInfo
    dia = date.fromisoformat(a.fecha) if a.fecha else datetime.now(ZoneInfo("Europe/Madrid")).date()
    if a.region == "peninsula":
        cmd_descargar(dia, raw_dir=RAW_DIR_PEN, ids=posiciones_aemet_peninsula())
    else:
        cmd_descargar(dia)
