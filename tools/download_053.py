"""Pluviometros AEMET del estudio 05.3 (config/thresholds_v5_3.json): fase 0 y descarga. Solo biblioteca estandar.

NO compara nada con la lluvia SIAR ni la lee. Se lanza desde Actions (.github/workflows/estudio053_aemet.yml).

    AEMET_API_KEY=... python tools/download_053.py fase0      # inventario y limites de dias por peticion
    AEMET_API_KEY=... python tools/download_053.py diarios    # 2020-01-01 a 2026-10-31; repetible: solo pide lo que falta
    python tools/download_053.py resumen                      # recuentos por pluviometro (sin red)

La clave va en la cabecera del primer paso (cliente de prototipo_web/lluvia.py): nunca en la URL, los ficheros ni los
mensajes. Los limites de OpenData se comprueban en fase0 y quedan en data/raw_053/aemet/fase0.json.

De cada fila solo se guarda la precipitacion con el texto original («Ip», «Acum», «12,4» o vacio). El SHA256 de cada
respuesta completa queda en peticiones.csv; las respuestas, en el artefacto de la ejecucion.
"""

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import importlib.util
import io
import json
import os
import sys
import time
import unicodedata
from pathlib import Path
from urllib import parse

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("lluvia_web", ROOT / "prototipo_web/lluvia.py")
W = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(W)

OUT = ROOT / "data/raw_053/aemet"
START, END = dt.date(2020, 1, 1), dt.date(2026, 10, 31)
DENTRO = ("ALMERIA", "CADIZ", "CORDOBA", "GRANADA", "HUELVA", "JAEN", "MALAGA", "SEVILLA", "BADAJOZ", "CACERES")
LIMITROFES = ("MURCIA", "ALBACETE", "CIUDAD REAL", "TOLEDO", "AVILA", "SALAMANCA")
IDS_POR_PETICION = W.MAX_IDS
DIAS_POR_PETICION = 180
PAUSA = 3.0          # s entre peticiones: por debajo del limite por minuto, con sitio para la web y la prevision oficial
RONDAS = 4
CAMPOS = ["indicativo", "fecha", "prec"]
CAMPOS_PET = ["desde", "hasta", "ids", "estado", "filas", "sha256_respuesta", "bytes", "descargado_utc"]


def log(*a):
    print(*a, flush=True)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def ahora():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def provincia(e):
    t = unicodedata.normalize("NFD", (e.get("provincia") or "").upper())
    return "".join(c for c in t if not unicodedata.combining(c)).strip()


def dos_pasos(ruta, clave, get=None, sleep=time.sleep):
    """(estado, descripcion, filas, bytes). Lanza W.AemetError (mensajes sin clave ni URL) si algo no cuadra."""
    get = get or W.pedir
    try:
        w = json.loads(get(W.API + ruta, {"api_key": clave, "Accept": "application/json"}).decode("latin-1"))
    except ValueError:
        raise W.AemetError("respuesta inicial no JSON") from None
    if not isinstance(w, dict):
        raise W.AemetError("respuesta inicial inesperada")
    estado = w.get("estado") if isinstance(w.get("estado"), int) else None
    desc = str(w.get("descripcion") or "").replace(clave, "***")[:200]
    if estado != 200 or not w.get("datos"):
        return estado, desc, None, b""
    u = parse.urlparse(str(w["datos"]))
    if u.scheme != "https" or u.hostname != W.HOST:
        raise W.AemetError("direccion de datos inesperada")
    sleep(1.5)
    body = get(w["datos"], {"Accept": "application/json"})
    if clave.encode() in body:
        raise W.AemetError("los datos contienen la clave: no se guardan")
    try:
        filas = json.loads(body.decode("latin-1"))
    except ValueError:
        raise W.AemetError("datos no JSON") from None
    if not isinstance(filas, list) or not all(isinstance(r, dict) and "indicativo" in r for r in filas):
        raise W.AemetError("datos con formato inesperado")
    return estado, desc, filas, body


def ruta_diarios(a, b, ids=None):
    ruta = f"/valores/climatologicos/diarios/datos/fechaini/{a}T00:00:00UTC/fechafin/{b}T23:59:59UTC/"
    return ruta + (f"estacion/{','.join(ids)}" if ids else "todasestaciones")


# ---------------------------------------------------------------------------------------------- fase 0
def seleccionar(inv):
    sel = sorted((e for e in inv if provincia(e) in DENTRO + LIMITROFES), key=lambda e: e["indicativo"])
    faltan = set(DENTRO + LIMITROFES) - {provincia(e) for e in sel}
    if faltan:
        raise SystemExit(f"provincias sin pluviometros en el inventario: {sorted(faltan)}")
    return sel


def fase0(clave, out=OUT, get=None, sleep=time.sleep):
    est, desc, inv, body = dos_pasos("/valores/climatologicos/inventarioestaciones/todasestaciones", clave, get, sleep)
    if inv is None:
        raise SystemExit(f"inventario AEMET: estado {est} {desc}")
    sel = seleccionar(inv)
    out.mkdir(parents=True, exist_ok=True)
    (out / "inventario.json").write_text(json.dumps(sel, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    log(f"inventario: {len(inv)} estaciones en Espana; {len(sel)} en las 16 provincias")
    ids = [e["indicativo"] for e in sel]
    fin = dt.date(2024, 6, 30)
    pruebas = []
    casos = [(1, n) for n in (180, 184, 200, 366)] + [(25, 180), (26, 30)] + [(0, n) for n in (15, 16, 31)]
    for n_ids, dias in casos:
        sleep(PAUSA)
        a = fin - dt.timedelta(days=dias - 1)
        r = {"estaciones": n_ids or "todas", "dias": dias}
        try:
            st, desc, filas, _b = dos_pasos(ruta_diarios(a, fin, ids[:n_ids]), clave, get, sleep)
            r.update(estado=st, descripcion=desc, filas=None if filas is None else len(filas))
            if filas:
                f = [x["fecha"] for x in filas]
                r.update(primera=min(f), ultima=max(f), pluviometros=len({x["indicativo"] for x in filas}))
        except W.AemetError as e:
            r.update(estado=None, descripcion=str(e))
        pruebas.append(r)
        log("  limite:", r)
    res = {"fuente": "AEMET OpenData, inventario y climatologia diaria. (c) AEMET", "consultado_utc": ahora(),
           "inventario_total": len(inv), "sha256_inventario_total": sha(body), "seleccionadas": len(sel),
           "provincias_dentro": DENTRO, "provincias_limitrofes": LIMITROFES, "pruebas_de_limite": pruebas}
    (out / "fase0.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------------------------- diarios
def ventanas(a=START, b=END, dias=DIAS_POR_PETICION):
    while a <= b:
        c = min(a + dt.timedelta(days=dias - 1), b)
        yield a, c
        a = c + dt.timedelta(days=1)


def leer_csv(path):
    if not path.exists():
        return []
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def escribir_csv(path, campos, filas):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    b = buf.getvalue().encode("utf-8")
    path.write_bytes(gzip.compress(b, mtime=0) if path.suffix == ".gz" else b)


def comprobar(filas, ids, a, b):
    """Cada fila es de una estacion y un dia pedidos y no hay dos valores distintos para el mismo dia."""
    v = {}
    for r in filas:
        k = (r["indicativo"], str(r.get("fecha"))[:10])
        if r["indicativo"] not in ids or not (str(a) <= k[1] <= str(b)):
            raise W.AemetError("fila de otra estacion o de otro dia")
        x = "" if r.get("prec") is None else str(r["prec"]).strip()
        if v.setdefault(k, x) != x:
            raise W.AemetError("dos valores distintos para el mismo dia")
    return v


def guardar(out, datos, pet):
    por_anio = {}
    for (i, f), p in sorted(datos.items()):
        por_anio.setdefault(f[:4], []).append({"indicativo": i, "fecha": f, "prec": p})
    for y, filas in por_anio.items():
        escribir_csv(out / f"prec_{y}.csv.gz", CAMPOS, filas)
    escribir_csv(out / "peticiones.csv", CAMPOS_PET, [pet[k] for k in sorted(pet)])


def diarios(clave, out=OUT, crudos=None, get=None, sleep=time.sleep):
    """Devuelve el numero de peticiones sin completar. Lo ya completado en peticiones.csv no se repite."""
    ids = [e["indicativo"] for e in json.loads((out / "inventario.json").read_text(encoding="utf-8"))]
    pet = {(r["desde"], r["ids"]): r for r in leer_csv(out / "peticiones.csv")}
    datos = {(r["indicativo"], r["fecha"]): r["prec"] for p in sorted(out.glob("prec_*.csv.gz")) for r in leer_csv(p)}
    tareas = [(a, b, ids[k:k + IDS_POR_PETICION]) for a, b in ventanas() for k in range(0, len(ids), IDS_POR_PETICION)]
    log(f"{len(ids)} pluviometros, {len(tareas)} peticiones; ya hechas {len(pet)}")
    for ronda in range(RONDAS):
        faltan = [t for t in tareas if (str(t[0]), " ".join(t[2])) not in pet]
        if not faltan:
            break
        if ronda:
            log(f"repesca {ronda}: {len(faltan)} peticiones")
            sleep(120)
        for n, (a, b, g) in enumerate(faltan):
            sleep(PAUSA)
            try:
                st, desc, filas, body = dos_pasos(ruta_diarios(a, b, g), clave, get, sleep)
                if filas is None and not (st == 404 and "no hay datos" in desc.lower()):
                    raise W.AemetError(f"estado {st} {desc}")
                v = comprobar(filas or [], set(g), a, b)
            except W.AemetError as e:
                log(f"! {a}..{b} {g[0]}-{g[-1]}: {e}")
                if str(e) in ("HTTP 401", "HTTP 403"):
                    raise SystemExit("AEMET rechaza la clave") from None
                continue
            datos.update(v)
            pet[(str(a), " ".join(g))] = dict(zip(CAMPOS_PET, (str(a), str(b), " ".join(g), st, len(v), sha(body),
                                                               len(body), ahora())))
            if crudos and body:
                crudos.mkdir(parents=True, exist_ok=True)
                (crudos / f"{a}_{g[0]}.json.gz").write_bytes(gzip.compress(body, mtime=0))
            if n % 20 == 0:
                log(f"  {n}/{len(faltan)} {a} {g[0]}-{g[-1]}: {len(v)} filas")
        guardar(out, datos, pet)  # tras cada ronda: si el trabajo se corta, lo hecho no se pierde
    quedan = sum((str(a), " ".join(g)) not in pet for a, _b, g in tareas)
    log(f"filas {len(datos)}; peticiones sin completar {quedan}")
    return quedan


# --------------------------------------------------------------------------------------------- resumen
def resumen(out=OUT):
    """manifest.json: SHA256 de cada fichero y, por pluviometro, dias con fila, con dato, «Ip», «Acum» y vacios."""
    inv = json.loads((out / "inventario.json").read_text(encoding="utf-8"))
    c = {e["indicativo"]: {"filas": 0, "con_dato": 0, "ip": 0, "acum": 0, "vacio": 0, "primera": None, "ultima": None}
         for e in inv}
    raros = {}
    for p in sorted(out.glob("prec_*.csv.gz")):
        for r in leer_csv(p):
            s, v = c[r["indicativo"]], r["prec"]
            s["filas"] += 1
            s["ip"] += v == "Ip"
            s["acum"] += v == "Acum"
            s["vacio"] += v == ""
            if W.valor_aemet(v) is not None:
                s["con_dato"] += 1
                s["primera"] = min(s["primera"] or r["fecha"], r["fecha"])
                s["ultima"] = max(s["ultima"] or r["fecha"], r["fecha"])
            elif v not in ("", "Acum"):
                raros[v] = raros.get(v, 0) + 1
    pet = leer_csv(out / "peticiones.csv")
    fs = sorted(p for p in out.iterdir() if p.is_file() and p.name != "manifest.json")
    man = {"fuente": "AEMET OpenData, climatologia diaria (prec). (c) AEMET; reutilizacion citando a AEMET",
           "periodo": [str(START), str(END)], "dias_del_periodo": (END - START).days + 1, "peticiones": len(pet),
           "descargado_utc": [min((r["descargado_utc"] for r in pet), default=None),
                              max((r["descargado_utc"] for r in pet), default=None)],
           "sha256": {p.name: sha(p.read_bytes()) for p in fs}, "valores_no_reconocidos": raros,
           "pluviometros": [{"indicativo": e["indicativo"], "nombre": e.get("nombre"), "provincia": e.get("provincia"),
                             **c[e["indicativo"]]} for e in inv]}
    (out / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    con = sum(s["con_dato"] > 0 for s in c.values())
    log(f"{len(inv)} pluviometros; {con} con algun dato; valores no reconocidos: {raros or 'ninguno'}")
    return man


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("que", choices=["fase0", "diarios", "resumen"])
    ap.add_argument("--crudos", type=Path, help="carpeta (fuera del repo) para las respuestas completas")
    a = ap.parse_args(argv)
    if a.que == "resumen":
        resumen()
        return 0
    clave = os.environ.get("AEMET_API_KEY", "").strip()
    if not clave:
        raise SystemExit("falta AEMET_API_KEY")
    try:
        if a.que == "fase0":
            fase0(clave)
            return 0
        quedan = diarios(clave, crudos=a.crudos)
        resumen()
        return 1 if quedan else 0
    except W.AemetError as e:
        raise SystemExit(f"AEMET: {e}") from None
    except Exception as e:  # noqa: BLE001  (solo el tipo: el texto podria llevar la cabecera)
        raise SystemExit(f"fallo inesperado: {type(e).__name__}") from None


if __name__ == "__main__":
    sys.exit(main())
