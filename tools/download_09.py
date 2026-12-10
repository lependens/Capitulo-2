"""Descargas del estudio 09 (config/thresholds_v9.json): viento AEMET 2004-2019, fichas y SIGPAC de Baleares.

NO compara nada: solo descarga, cuenta disponibilidad y deja manifiesto con SHA256. Se lanza desde Actions
(.github/workflows/estudio09.yml); la clave de AEMET sale del secreto AEMET_API_KEY.

Reutiliza la peticion en dos pasos de AEMET y el cliente HTTP del 05.2 (tools/probe_052.py).

Uso:
  python tools/download_09.py OUT probe            # fichas OSCAR/WMO y estructura de los servicios SIGPAC
  python tools/download_09.py OUT aemet [INI FIN]  # valores climatologicos diarios de las 44 estaciones del 05.2
  python tools/download_09.py OUT sigpac [PAGINAS]  # recintos SIGPAC de Baleares (IDEIB/FOGAIBA), paginas ESRI JSON
"""

import datetime as dt
import gzip
import hashlib
import json
import os
import re
import sys
import time
from urllib import parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from probe_052 import aemet_call, get  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV = os.path.join(ROOT, "data/raw_052/aemet/inventario_baleares.json")
CHUNK_DAYS = 180
OSCAR = "https://oscar.wmo.int/surface/rest/api"
ATOM = "https://www.fega.gob.es/atom/es.fega.sigpac.xml"
OGC = "https://sigpac-hubcloud.es/ogcapi"
IDEIB = "https://ideib.caib.es/geoserveis/rest/services/public/GOIB_SIGPAC_IB/MapServer"


def log(*a):
    print(*a, flush=True)


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def now():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")


def save(path, b):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b)


# ------------------------------------------------------------------------------------- AEMET
def aemet(out, ini="2004-01-01", fin="2019-12-31"):
    key = os.environ.get("AEMET_API_KEY", "").strip()
    if not key:
        sys.exit("AEMET: falta AEMET_API_KEY")
    start, end = dt.date.fromisoformat(ini), dt.date.fromisoformat(fin)
    d = os.path.join(out, "aemet")
    os.makedirs(d, exist_ok=True)
    inv = json.load(open(INV, encoding="utf-8"))
    manifest = []
    for e in inv:
        idema = e["indicativo"]
        rows, notes = [], []
        a = start
        while a <= end:
            b = min(a + dt.timedelta(days=CHUNK_DAYS - 1), end)
            path = (f"/valores/climatologicos/diarios/datos/fechaini/{a}T00:00:00UTC/"
                    f"fechafin/{b}T23:59:59UTC/estacion/{idema}")
            st, desc, data = aemet_call(path, key)
            if data is not None:
                rows.extend(json.loads(data.decode("latin-1")))
            else:
                notes.append(f"{a}..{b}: {st} {desc}")
            time.sleep(1.5)
            a = b + dt.timedelta(days=1)
        raw = json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")
        fn = f"diarios_{idema}_{start.year}_{end.year}.json.gz"
        save(os.path.join(d, fn), gzip.compress(raw, mtime=0))
        w = sorted(r["fecha"] for r in rows if r.get("velmedia") not in (None, ""))
        manifest.append({"file": fn, "indicativo": idema, "nombre": e.get("nombre"), "sha256_json": sha256(raw),
                         "n_dias": len(rows), "n_velmedia": len(w), "primera_velmedia": w[0] if w else None,
                         "ultima_velmedia": w[-1] if w else None, "avisos": notes, "descargado_utc": now()})
        log(f"  {idema} {e.get('nombre')}: {len(rows)} dias, {len(w)} con velmedia"
            f"{'; avisos: ' + str(len(notes)) if notes else ''}")
    with open(os.path.join(d, f"manifest_{start.year}_{end.year}.json"), "w", encoding="utf-8") as f:
        json.dump({"fuente": "AEMET OpenData, valores climatologicos diarios (c) AEMET; reutilizacion citando a AEMET",
                   "periodo": [str(start), str(end)], "ficheros": manifest}, f, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------------------------- fichas
def fichas(out):
    """Fichas WMO OSCAR/Surface de las estaciones AEMET con indicativo sinoptico (alturas de los sensores)."""
    d = os.path.join(out, "fichas")
    inv = json.load(open(INV, encoding="utf-8"))
    res = []
    for e in inv:
        sinop = (e.get("indsinop") or "").strip()
        if not sinop:
            continue
        wid = f"0-20000-0-{sinop}"
        s, _h, b = get(f"{OSCAR}/search/station?{parse.urlencode({'wigosId': wid})}", attempts=3)
        save(os.path.join(d, f"oscar_search_{e['indicativo']}.json"), b or b"")
        ids = re.findall(rb'"id"\s*:\s*(\d+)', b or b"")
        rep = None
        if s == 200 and ids:
            s2, _h2, rep = get(f"{OSCAR}/wmd/download/{wid}", attempts=3)
            if s2 != 200:
                s2, _h2, rep = get(f"{OSCAR}/stations/station/{ids[0].decode()}/stationReport", attempts=3)
            save(os.path.join(d, f"oscar_wmdr_{e['indicativo']}.xml"), rep or b"")
            log(f"OSCAR {e['indicativo']} {wid}: busqueda {s}, ficha {s2}, {len(rep or b'')} bytes")
        else:
            log(f"OSCAR {e['indicativo']} {wid}: busqueda {s}; {(b or b'')[:200]!r}")
        res.append({"indicativo": e["indicativo"], "wigos": wid, "http_busqueda": s,
                    "sha256_ficha": sha256(rep) if rep else None, "descargado_utc": now()})
    with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"fuente": "WMO OSCAR/Surface (fichas WMDR); datos de AEMET", "fichas": res}, f, indent=1)


# ------------------------------------------------------------------------------------- SIGPAC (sondeo)
def sigpac_probe(out):
    d = os.path.join(out, "sigpac_probe")
    s, _h, b = get(ATOM, attempts=3)
    save(os.path.join(d, "atom_raiz.xml"), b or b"")
    log(f"ATOM raiz: HTTP {s}, {len(b or b'')} bytes")
    txt = (b or b"").decode("utf-8", "replace")
    for ent in re.findall(r"<entry>(.*?)</entry>", txt, flags=re.S)[:60]:
        t = re.search(r"<title[^>]*>(.*?)</title>", ent, flags=re.S)
        links = re.findall(r'<link[^>]*href="([^"]+)"', ent)
        log("  entrada:", (t.group(1).strip() if t else "?")[:120], links[:4])
    subs = [u for u in re.findall(r'href="([^"]+\.xml)"', txt) if u != ATOM]
    for u in subs[:12]:
        s2, _h2, b2 = get(u, attempts=2)
        t2 = (b2 or b"").decode("utf-8", "replace")
        name = re.sub(r"[^A-Za-z0-9_.-]", "_", u.rsplit("/", 1)[-1])
        save(os.path.join(d, f"sub_{name}"), b2 or b"")
        bal = [x for x in re.findall(r'href="([^"]+)"', t2) if re.search(r"(^|[^0-9])07[^0-9]|balear", x, re.I)]
        log(f"ATOM sub {u}: HTTP {s2}, {len(b2 or b'')} bytes; enlaces Baleares {len(bal)}: {bal[:6]}")
    for path in ("/collections/recintos?f=json", "/collections/recintos/queryables?f=json",
                 "/collections/recintos/items?f=json&limit=3&bbox=2.72,39.55,2.74,39.57"):
        s3, h3, b3 = get(OGC + path, attempts=2)
        save(os.path.join(d, "ogc_" + re.sub(r"[^A-Za-z0-9]+", "_", path)[:60] + ".json"), b3 or b"")
        log(f"OGC API {path}: HTTP {s3}; {(b3 or b'')[:1500]!r}")
    for u in ("https://www.fega.gob.es/orig/", "https://www.fega.gob.es/atom/es.fega.sigpac.xml",
              IDEIB + "?f=pjson"):
        s4, _h4, b4 = get(u, attempts=2)
        log(f"{u}: HTTP {s4}; {len(b4 or b'')} bytes; {(b4 or b'')[:800]!r}")


# ------------------------------------------------------------------------------------- SIGPAC (IDEIB, FOGAIBA)
F_IDEIB = "SIGPAC_FOGAIBA."
SIGPAC_FIELDS = ",".join(F_IDEIB + c for c in ("OBJECTID", "MUNICIPIO", "COEF_REGAD", "USO_SIGPAC"))
PAGE = 1000


def _page(lay, a, z):
    """Una pagina por rango de OBJECTID (campo cualificado: la capa es una union). ESRI JSON en EPSG:25831; la
    geometria se generaliza a 1 m (maxAllowableOffset), despreciable en circulos de 500 m a 5 km."""
    q = {"where": f"{F_IDEIB}OBJECTID>={a} AND {F_IDEIB}OBJECTID<={z}", "outFields": SIGPAC_FIELDS,
         "returnGeometry": "true", "maxAllowableOffset": "1", "geometryPrecision": "1", "f": "json"}
    b, n = b"", -1
    for attempt in range(4):
        s, _h, b = get(lay + "/query?" + parse.urlencode(q), attempts=3)
        try:
            j = json.loads(b)
            if "error" in j:
                raise ValueError(j["error"])
            n = len(j["features"])
            break
        except Exception:  # noqa: BLE001
            n = -1
            time.sleep(15 * (attempt + 1))
    return b or b"", n


def sigpac(out, pages_dir):
    """Todos los recintos de la capa 'Recintes SIGPAC maxima actualitat Illes Balears' (IDEIB, FOGAIBA), en paginas
    ESRI JSON (gzip) de 1000 identificadores. Las paginas van fuera de git (release datos-09); en git, el manifiesto
    con el SHA256 de cada pagina."""
    from concurrent.futures import ThreadPoolExecutor
    d = os.path.join(out, "sigpac")
    os.makedirs(d, exist_ok=True)
    os.makedirs(pages_dir, exist_ok=True)
    lay = IDEIB + "/1"
    for name, url in (("capa.json", lay + "?f=pjson"), ("servicio.json", IDEIB + "?f=pjson"),
                      ("iteminfo.json", IDEIB + "/info/iteminfo?f=pjson")):
        s, _h, b = get(url, attempts=3)
        save(os.path.join(d, name), b or b"")
        log(f"{name}: HTTP {s}, {len(b or b'')} bytes")
    s, _h, b = get(lay + "/query?" + parse.urlencode({"where": "1=1", "returnIdsOnly": "true", "f": "json"}), attempts=4)
    ids = sorted(json.loads(b)["objectIds"])
    s, _h, b = get(lay + "/query?" + parse.urlencode({"where": F_IDEIB + "COEF_REGAD>0", "returnIdsOnly": "true",
                                                       "f": "json"}), attempts=4)
    n_reg = len(json.loads(b)["objectIds"])
    log(f"SIGPAC: {len(ids)} recintos en la capa; {n_reg} con coeficiente de regadio > 0")
    chunks = [ids[i:i + PAGE] for i in range(0, len(ids), PAGE)]
    t0 = time.time()
    pages, n_tot, bad = [], 0, 0

    def work(k):
        c = chunks[k]
        raw, n = _page(lay, c[0], c[-1])
        fn = f"pagina_{k:04d}.json.gz"
        save(os.path.join(pages_dir, fn), gzip.compress(raw, mtime=0))
        return {"file": fn, "objectid": [c[0], c[-1]], "n": n, "esperados": len(c), "sha256_json": sha256(raw)}

    with ThreadPoolExecutor(3) as ex:
        for k, r in enumerate(ex.map(work, range(len(chunks)))):
            pages.append(r)
            n_tot += max(r["n"], 0)
            if r["n"] != r["esperados"]:
                bad += 1
                log(f"  AVISO {r['file']}: {r['n']} recintos, se esperaban {r['esperados']}")
            if k % 50 == 0:
                log(f"  {r['file']}: {n_tot} recintos acumulados, {time.time() - t0:.0f} s")
    with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"fuente": "Recintes SIGPAC maxima actualitat Illes Balears (FOGAIBA, IDEIB, " + lay + ")",
                   "licencia": "CC BY-SA (Administracio de la Comunitat Autonoma de les Illes Balears; ver iteminfo.json)",
                   "consulta": "rangos de SIGPAC_FOGAIBA.OBJECTID; ESRI JSON EPSG:25831; maxAllowableOffset 1 m",
                   "descargado_utc": now(), "n_recintos_capa": len(ids), "n_recintos_regadio_capa": n_reg,
                   "n_recintos_descargados": n_tot, "paginas_incompletas": bad,
                   "paginas_fuera_de_git": "release datos-09, sigpac_ib_paginas.tar.gz", "paginas": pages},
                  f, ensure_ascii=False, indent=1)
    log(f"SIGPAC: {n_tot} de {len(ids)} recintos descargados; {bad} paginas incompletas; {time.time() - t0:.0f} s")
    if n_tot < 0.99 * len(ids):
        sys.exit("SIGPAC: descarga incompleta (> 1 % sin bajar)")

def sigpac_queries(out):
    """Sondeo de variantes de consulta a la capa del IDEIB (la consulta con geometria por rangos fallo)."""
    lay = IDEIB + "/1/query?"
    F = "SIGPAC_FOGAIBA."
    tests = {
        "json_coef_geom": {"where": F + "COEF_REGAD>0", "outFields": "*", "returnGeometry": "true",
                           "resultRecordCount": "2", "f": "json"},
        "geojson_coef": {"where": F + "COEF_REGAD>0", "outFields": "*", "resultRecordCount": "2", "outSR": "4326",
                         "f": "geojson"},
        "objectids": {"objectIds": "8591731,8591732", "outFields": "*", "f": "json"},
        "rango_oid": {"where": f"{F}OBJECTID>=8591731 AND {F}OBJECTID<=8591735", "outFields": F + "OBJECTID",
                      "returnGeometry": "false", "f": "json"},
        "rango_oid_geom": {"where": f"{F}OBJECTID>=8591731 AND {F}OBJECTID<=8591735", "outFields": F + "COEF_REGAD",
                           "f": "json"},
        "envelope": {"geometry": "468000,4380000,469000,4381000", "geometryType": "esriGeometryEnvelope",
                     "inSR": "25831", "spatialRel": "esriSpatialRelIntersects", "outFields": F + "COEF_REGAD",
                     "f": "json"},
        "envelope_nofields": {"geometry": "468000,4380000,469000,4381000", "geometryType": "esriGeometryEnvelope",
                              "inSR": "25831", "f": "json"},
        "ids_coef": {"where": F + "COEF_REGAD>0", "returnIdsOnly": "true", "f": "json"},
        "offset_nogeom": {"where": F + "COEF_REGAD>0", "outFields": F + "OBJECTID", "returnGeometry": "false",
                          "resultOffset": "2000", "resultRecordCount": "3", "f": "json"},
    }
    for name, q in tests.items():
        s, _h, b = get(lay + parse.urlencode(q), attempts=2)
        b = b or b""
        try:
            j = json.loads(b)
            info = f"features={len(j.get('features', []))} ids={len(j.get('objectIds') or [])} err={j.get('error')}"
        except Exception:  # noqa: BLE001
            info = "no JSON"
        log(f"[{name}] HTTP {s} {len(b)} B {info} :: {b[:400]!r}")
    for u in ("https://ideib.caib.es/geoserveis/rest/services/public?f=json",
              "https://ideib.caib.es/geoserveis/services/public/GOIB_SIGPAC_IB/MapServer/WFSServer?service=WFS&request=GetCapabilities",
              "https://ideib.caib.es/geoserveis/rest/services/public/GOIB_SIGPAC_IB/MapServer/1?f=json"):
        s, _h, b = get(u, attempts=2)
        b = b or b""
        hit = re.findall(rb"[^\"<>]*SIGPAC[^\"<>]*", b)[:20]
        log(f"[{u}] HTTP {s} {len(b)} B; SIGPAC: {hit}; inicio {b[:300]!r}")
        if "MapServer/1?f=json" in u:
            for k in (b"drawingInfo", b"hasZ", b"supportedQueryFormats", b"maxRecordCount", b"geometryField",
                      b"supportsAdvancedQueries", b"standardizedQueries"):
                i = b.find(k)
                log(f"   {k.decode()}: {b[i:i + 200]!r}" if i >= 0 else f"   {k.decode()}: -")


def main():
    out, what = sys.argv[1], sys.argv[2]
    if what == "probe":
        fichas(out)
        sigpac_probe(out)
    elif what == "sigpacq":
        sigpac_queries(out)
    elif what == "sigpac":
        sigpac(out, sys.argv[3] if len(sys.argv) > 3 else os.path.join(out, "_sigpac_paginas"))
    elif what == "aemet":
        aemet(out, *sys.argv[3:5])
    else:
        sys.exit(f"modo desconocido: {what}")


if __name__ == "__main__":
    main()
