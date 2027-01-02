"""Datos estables para otras apps: site/data/v1/ (contrato en CONTRATO_DATOS.md). Solo biblioteca estandar.

La pagina de este repo sigue usando ultimo.json, que puede cambiar. Este programa lo traduce en cada despliegue a un
formato congelado, para que una app externa (Mi riego) no dependa de los cambios de aqui:

    python prototipo_web/publicar_v1.py publicar              # escribe v1/ a partir de ultimo.json y regiones.json
    python prototipo_web/publicar_v1.py comprobar URL         # valida lo ya publicado; sale con error si no cumple

En la v1 solo se AÑADE. Quitar o renombrar un campo, o cambiar su unidad o su significado, exige crear una v2 y seguir
publicando la v1. Una region que no cumple el contrato no se publica: el indice la da como no disponible.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib import request

HERE = Path(__file__).resolve().parent
SITE_DATA = HERE / "site" / "data"
REGIONES = HERE / "contrato_v1" / "regiones.json"
CONTRATO = 1
MAX_DIAS_SIN_CALCULO = 3

CABECERA = ("fecha_calculo", "lunes", "dias_pasada", "dias_semana", "cultivos", "suelos")
PUNTO = ("id", "lat", "lon", "alt", "dominio", "et0_pasada", "lluvia_pasada", "semana_hoy", "semana_hoy_tipo", "lluvia_semana")
PUNTO_NULO = ("lluvia_pasada_fuente", "lluvia_semana_fuente", "siar_pasada")      # siempre presentes; null si no hay
CULTIVO = ("Kc_ini", "Kc_mid", "Kc_end", "fases_dias", "inicio", "Kc_fuera_temporada", "Zr_m", "p")
CULTIVOS = ("cesped", "almendro", "olivo", "vina", "citricos", "tomate_verano")
SUELOS = ("franco_arenoso", "franco_arcilloso")
FUENTES = {"A", "E", "S", "O", None}
TIPOS = {"est", "prev", None}
# en el indice, cuando ningun punto tiene AEMET en la semana pasada (AEMET caida): que el texto no diga lo contrario
SIN_AEMET = {"es": "Pluviómetros de SiAR (faltan los datos de AEMET)", "ca": "Pluviòmetres de SiAR (falten les dades d'AEMET)"}
ORIGEN = {"et0_pasada_origen": {"E", "M", None}, "semana_hoy_origen": {"E", "M", "P", None}}     # opcionales, de toda la region
MAX_ET0, MAX_LLUVIA = 20.0, 700.0       # mm/dia: por encima, dato imposible


def region(origen: dict, r: dict) -> dict:
    """ultimo.json -> fichero de la region en la v1 (solo los campos del contrato)."""
    puntos = []
    for p in origen["puntos"]:
        q = {k: p[k] for k in PUNTO}
        q.update({k: p.get(k) for k in PUNTO_NULO})
        if q["siar_pasada"]:
            q["siar_pasada"] = {k: q["siar_pasada"][k] for k in ("et0", "lluvia", "completa")}
        q["et0_despues"] = p.get("et0_despues", [])
        puntos.append(q)
    doc = {"contrato": CONTRATO, "region": r["id"], "generado_utc": origen["generado_utc"]}
    doc.update({k: origen[k] for k in CABECERA})
    doc["dias_despues"] = origen.get("dias_despues", [])       # añadido el 2027-01-01; un ultimo.json anterior no lo trae
    doc.update({k: origen.get(k) for k in ORIGEN})             # añadidos el 2027-01-01; null si no se sabe
    doc["estaciones"] = {c: {k: v[k] for k in ("nombre", "lat", "lon", "alt")} for c, v in origen["estaciones"].items()}
    doc["puntos"] = puntos
    return doc


def solo_siar(d: dict) -> bool:
    """True si la semana pasada hay lluvia de SIAR y ningun dia de AEMET en ningun punto."""
    f = {c for p in d["puntos"] for c in p["lluvia_pasada_fuente"] or []}
    return "S" in f and not f & {"A", "E"}


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v


def _serie(a, tope, n=7):
    return isinstance(a, list) and len(a) == n and all(v is None or (_num(v) and 0 <= v <= tope) for v in a)


def fallos(d: dict, r: dict) -> list[str]:
    """Lo que no cumple el contrato en el fichero de una region (lista vacia = cumple)."""
    m = []
    try:
        if d["contrato"] != CONTRATO or d["region"] != r["id"]:
            m.append("contrato o region")
        lunes = date.fromisoformat(d["lunes"])
        if lunes.weekday() != 0 or not lunes <= date.fromisoformat(d["fecha_calculo"]) < lunes + timedelta(days=7):
            m.append("lunes o fecha_calculo")
        for k, ini in (("dias_pasada", lunes - timedelta(days=7)), ("dias_semana", lunes)):
            if d[k] != [(ini + timedelta(days=i)).isoformat() for i in range(7)]:
                m.append(k)
        # Los dias posteriores al domingo son opcionales: vacios, o justo los que cubre la prevision (fecha_calculo + 6)
        despues = d.get("dias_despues", [])
        n = (date.fromisoformat(d["fecha_calculo"]) - lunes).days
        if despues and despues != [(lunes + timedelta(days=7 + i)).isoformat() for i in range(n)]:
            m.append("dias_despues")
        m += [k for k, v in ORIGEN.items() if d.get(k) is not None and not (len(d[k]) == 7 and set(d[k]) <= v)]
        for c in CULTIVOS:
            m += [f"cultivo {c}.{k}" for k in CULTIVO if k not in d["cultivos"].get(c, {})]
        for s in SUELOS:
            if not _num(d["suelos"].get(s, {}).get("agua_disponible_mm_por_m")):
                m.append(f"suelo {s}")
        if len(d["puntos"]) < r["min_puntos"] or len({p["id"] for p in d["puntos"]}) != len(d["puntos"]):
            m.append(f"puntos: {len(d['puntos'])} (minimo {r['min_puntos']}, sin repetir)")
        if not any(v is not None for p in d["puntos"] for v in p["semana_hoy"]):
            m.append("semana_hoy vacia en todos los puntos")
        ids = {p["id"] for p in d["puntos"]}
        m += [f"estacion {c} sin punto" for c in d["estaciones"] if c not in ids]
        for p in d["puntos"]:
            s = p["siar_pasada"]
            ok = (all(_num(p[k]) for k in ("lat", "lon", "alt")) and isinstance(p["dominio"], str)
                  and _serie(p["et0_pasada"], MAX_ET0) and _serie(p["semana_hoy"], MAX_ET0)
                  and _serie(p.get("et0_despues", []), MAX_ET0, len(despues))
                  and _serie(p["lluvia_pasada"], MAX_LLUVIA) and _serie(p["lluvia_semana"], MAX_LLUVIA)
                  and len(p["semana_hoy_tipo"]) == 7 and set(p["semana_hoy_tipo"]) <= TIPOS
                  and all(p[k] is None or (len(p[k]) == 7 and set(p[k]) <= FUENTES) for k in PUNTO_NULO[:2])
                  and (s is None or (_serie(s["et0"], MAX_ET0) and _serie(s["lluvia"], MAX_LLUVIA) and isinstance(s["completa"], bool))))
            if not ok:
                m.append(f"punto {p['id']}")
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        m.append(f"{type(e).__name__}: {e}")
    return m


def fallos_indice(ix: dict) -> list[str]:
    m = []
    try:
        if ix["contrato"] != CONTRATO or not ix["regiones"] or not ix["avisos"]:
            m.append("contrato, regiones o avisos")
        for r in ix["regiones"]:
            b = r["bbox"]
            if not (b["oeste"] < b["este"] and b["sur"] < b["norte"] and r["max_km"] > 0 and r["dominios_con_error"]):
                m.append(f"{r['id']}: zona")
            if r["estado"] not in ("comprobada", "experimental") or not isinstance(r["disponible"], bool):
                m.append(f"{r['id']}: estado")
            for x in r["errores"]:
                if x["estado"] not in ("medido", "exploratorio", "sin_medir") or (x["valor"] is None) != (x["estado"] == "sin_medir"):
                    m.append(f"{r['id']}.{x['id']}: valor y estado")
                if not (x["texto"]["es"] and x["texto"]["ca"] and x["estudio"] and x["enlace"]):
                    m.append(f"{r['id']}.{x['id']}: texto o estudio")
    except (KeyError, TypeError) as e:
        m.append(f"{type(e).__name__}: {e}")
    return m


def publicar(site_data=SITE_DATA, regiones=REGIONES) -> dict:
    conf = json.loads(Path(regiones).read_text(encoding="utf-8"))
    out = Path(site_data) / "v1"
    out.mkdir(parents=True, exist_ok=True)
    ix = {"contrato": CONTRATO, "generado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "regiones": [],
          "avisos": conf["avisos"], "atribucion": conf["atribucion"], "licencia": "CC BY 4.0",
          "documentacion": "https://github.com/lependens/Capitulo-2/blob/main/prototipo_web/CONTRATO_DATOS.md"}
    for r in conf["regiones"]:
        destino, d = out / r["fichero"], None
        try:
            d = region(json.loads((Path(site_data) / r["origen"]).read_text(encoding="utf-8")), r)
            m = fallos(d, r)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            m = [f"{type(e).__name__}: {e}"]
        if m:
            destino.unlink(missing_ok=True)
            print(f"::error::datos v1, {r['id']} no se publica: " + "; ".join(m[:10]))
        else:
            destino.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        if not m and solo_siar(d):
            r = {**r, "lluvia_pasada": SIN_AEMET}
        ix["regiones"].append({**{k: v for k, v in r.items() if k not in ("origen", "min_puntos")}, "disponible": not m,
                               "fecha_calculo": None if m else d["fecha_calculo"], "lunes": None if m else d["lunes"]})
    m = fallos_indice(ix)
    if m:
        raise SystemExit("regiones.json no cumple el contrato: " + "; ".join(m))
    (out / "indice.json").write_text(json.dumps(ix, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({"v1": {r["id"]: r["fecha_calculo"] for r in ix["regiones"]}}))
    return ix


def _leer(url):
    q = request.Request(f"{url}?t={int(time.time())}", headers={"User-Agent": "Capitulo-2 comprobar v1", "Cache-Control": "no-cache"})
    with request.urlopen(q, timeout=60) as resp:
        return json.loads(resp.read())


def comprobar(base: str, hoy: date | None = None, leer=_leer, regiones=REGIONES) -> list[str]:
    """Lee lo publicado como lo haria la app y devuelve lo que falla."""
    hoy = hoy or datetime.now(timezone.utc).date()
    minimos = {r["id"]: r for r in json.loads(Path(regiones).read_text(encoding="utf-8"))["regiones"]}
    ix = leer(base.rstrip("/") + "/indice.json")
    m = fallos_indice(ix)
    m += [f"{k}: falta en el indice" for k in minimos if k not in {r["id"] for r in ix["regiones"]}]
    for r in ix["regiones"]:
        if not r["disponible"]:
            m.append(f"{r['id']}: no disponible")
            continue
        d = leer(f"{base.rstrip('/')}/{r['fichero']}")
        m += [f"{r['id']}: {x}" for x in fallos(d, minimos.get(r["id"], {**r, "min_puntos": 1}))]
        if (hoy - date.fromisoformat(d["fecha_calculo"])).days > MAX_DIAS_SIN_CALCULO:
            m.append(f"{r['id']}: ultimo calculo del {d['fecha_calculo']}")
    return m


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    s = a.add_subparsers(dest="orden", required=True)
    s.add_parser("publicar")
    c = s.add_parser("comprobar")
    c.add_argument("url")
    c.add_argument("--intentos", type=int, default=6)
    o = a.parse_args()
    if o.orden == "publicar":
        publicar()
        return 0
    for i in range(o.intentos):                  # la red de GitHub Pages puede tardar en servir lo recien desplegado
        try:
            m = comprobar(o.url)
        except (OSError, ValueError, KeyError, TypeError) as e:
            m = [f"{type(e).__name__}: {e}"]
        if not m:
            print("datos v1 publicados: cumplen el contrato")
            return 0
        if i + 1 < o.intentos:
            time.sleep(20)
    print("::error::datos v1 publicados: " + "; ".join(m[:10]))
    return 1


if __name__ == "__main__":
    sys.exit(main())
