"""Fase 0 del estudio 05.2: inventario y acceso de las fuentes nuevas de lluvia (config/thresholds_v5_2.json).

NO compara ninguna fuente con la lluvia SIAR. Solo comprueba acceso, licencia y cobertura, y en AEMET
descarga ya los valores climatologicos diarios de Baleares (pequenos; descargar antes de comparar no rompe
el prerregistro). Se lanza desde Actions (la clave de AEMET sale del secreto AEMET_API_KEY).

Uso: python tools/probe_052.py OUT_DIR [aemet|opera|euradclim|imerg|todo]
"""

import datetime as dt
import gzip
import hashlib
import json
import os
import re
import sys
import time
from urllib import error, parse, request

UA = "Capitulo-2 estudio 05.2 (github.com/lependens/capitulo-2)"
AEMET = "https://opendata.aemet.es/opendata/api"
START, END = dt.date(2020, 1, 1), dt.date(2026, 10, 31)
CHUNK_DAYS = 180
STATIONS = {  # config/stations.csv
    "IB01": (39.0100, 1.4397), "IB02": (39.6836, 2.9383), "IB03": (39.5458, 3.1714),
    "IB04": (39.5622, 2.7258), "IB05": (39.4753, 3.0861), "IB06": (39.8028, 3.0422),
    "IB08": (40.0036, 4.0981), "IB10": (39.5511, 2.4644), "IB11": (38.7269, 1.3978),
}


def log(*a):
    print(*a, flush=True)


def get(url, headers=None, attempts=4, limit=None):
    last = None
    for i in range(attempts):
        req = request.Request(url, headers={"User-Agent": UA, **(headers or {})})
        try:
            with request.urlopen(req, timeout=120) as r:
                return r.status, dict(r.headers), r.read(limit) if limit else r.read()
        except error.HTTPError as e:
            body = e.read(2000)
            last = (e.code, dict(e.headers), body)
            if e.code not in (429, 500, 502, 503, 504):
                return last
            time.sleep(min(90, 20 * (i + 1)) if e.code == 429 else 5 * (i + 1))
        except (error.URLError, TimeoutError, OSError) as e:
            last = (0, {}, f"{type(e).__name__}: {e}".encode())
            time.sleep(5 * (i + 1))
    return last


def sha256(b):
    return hashlib.sha256(b).hexdigest()


# ------------------------------------------------------------------------------------- AEMET
def aemet_call(path, key):
    """Peticion en dos pasos de AEMET OpenData; devuelve (estado_envoltorio, descripcion, bytes de datos)."""
    s, _h, b = get(f"{AEMET}{path}", {"api_key": key, "Accept": "application/json"})
    if s != 200:
        return s, b[:200].decode("latin-1", "replace"), None
    w = json.loads(b.decode("latin-1"))
    if w.get("estado") != 200 or "datos" not in w:
        return w.get("estado"), w.get("descripcion"), None
    time.sleep(1.2)
    s2, _h2, d = get(w["datos"])
    return (200 if s2 == 200 else s2), w.get("descripcion"), (d if s2 == 200 else None)


def aemet(out):
    key = os.environ.get("AEMET_API_KEY", "").strip()
    if not key:
        log("AEMET: falta AEMET_API_KEY")
        return
    d = os.path.join(out, "aemet")
    os.makedirs(d, exist_ok=True)
    st, desc, data = aemet_call("/valores/climatologicos/inventarioestaciones/todasestaciones", key)
    log("AEMET inventario:", st, desc)
    if data is None:
        return
    inv = json.loads(data.decode("latin-1"))
    bal = [e for e in inv if "BALEAR" in (e.get("provincia") or "").upper()]
    log(f"AEMET: {len(inv)} estaciones en el inventario; {len(bal)} en Baleares")
    with open(os.path.join(d, "inventario_baleares.json"), "w", encoding="utf-8") as f:
        json.dump(bal, f, ensure_ascii=False, indent=1)
    manifest = []
    for e in bal:
        idema = e["indicativo"]
        rows, notes = [], []
        a = START
        while a <= END:
            b = min(a + dt.timedelta(days=CHUNK_DAYS - 1), END)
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
        fn = f"diarios_{idema}.json.gz"
        with open(os.path.join(d, fn), "wb") as f:
            f.write(gzip.compress(raw, mtime=0))
        prec = [r for r in rows if r.get("prec") not in (None, "")]
        fechas = sorted(r["fecha"] for r in prec)
        manifest.append({"file": fn, "indicativo": idema, "nombre": e.get("nombre"), "sha256_json": sha256(raw),
                         "n_dias": len(rows), "n_prec": len(prec), "primera": fechas[0] if fechas else None,
                         "ultima": fechas[-1] if fechas else None, "avisos": notes,
                         "descargado_utc": dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")})
        log(f"  {idema} {e.get('nombre')}: {len(rows)} dias, {len(prec)} con prec, {fechas[:1]}..{fechas[-1:]}"
            f"{'; avisos: ' + str(len(notes)) if notes else ''}")
    with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"fuente": "AEMET OpenData, valores climatologicos diarios (c) AEMET; reutilizacion citando a AEMET",
                   "periodo": [str(START), str(END)], "ficheros": manifest}, f, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------------------------- OPERA
def opera(out):
    s3 = "https://s3.waw3-1.cloudferro.com"
    for bucket in ("openradar-archive", "openradar-24h", "openradar", "opera-archive", "openradar-composites"):
        for prefix in ("", "2020/01/01/OPERA/COMP/", "2020/"):
            q = parse.urlencode({"list-type": "2", "prefix": prefix, "max-keys": "12", "delimiter": "/"})
            s, _h, b = get(f"{s3}/{bucket}/?{q}", attempts=2)
            txt = b[:1500].decode("utf-8", "replace") if isinstance(b, bytes) else str(b)
            keys = re.findall(r"<(?:Key|Prefix)>([^<]*)</", txt)
            log(f"OPERA S3 {bucket} prefix={prefix!r}: HTTP {s}; {keys[:12]}")
    api = "https://api.meteogate.eu/eu-eumetnet-weather-radar/collections/observations/locations/0-20010-0-OPERA"
    for when in ("2020-01-01T00:00:00Z/2020-01-01T02:00:00Z", "2023-06-01T00:00:00Z/2023-06-01T02:00:00Z",
                 "2025-06-01T00:00:00Z/2025-06-01T02:00:00Z"):
        q = parse.urlencode({"datetime": when, "standard_name": "ACRR", "format": "ODIM"})
        s, h, b = get(f"{api}?{q}", attempts=2)
        txt = b.decode("utf-8", "replace") if isinstance(b, bytes) else str(b)
        hrefs = re.findall(r'"href"\s*:\s*"([^"]+)"', txt)
        log(f"OPERA API {when}: HTTP {s}; ratelimit-remaining={h.get('x-ratelimit-remaining')}; "
            f"{len(hrefs)} enlaces; {hrefs[:4]}; inicio={txt[:400]!r}")
        if hrefs:
            opera_file(hrefs[0])
    # un fichero conocido del cache de 24 h (ayer) para ver la rejilla
    y = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=6)
    url = f"{s3}/openradar-24h/{y:%Y/%m/%d}/OPERA/COMP/OPERA@{y:%Y%m%dT%H}00@0@ACRR.h5"
    opera_file(url)


def opera_file(url):
    s, _h, b = get(url, attempts=2)
    log(f"OPERA fichero {url}: HTTP {s}, {len(b) if isinstance(b, bytes) else 0} bytes")
    if s != 200:
        return
    try:
        import io
        import h5py
        import numpy as np
        from pyproj import Proj
        f = h5py.File(io.BytesIO(b), "r")
        where = dict(f["where"].attrs)
        what = dict(f["dataset1/what"].attrs)
        log("  where:", {k: (v.decode() if isinstance(v, bytes) else v) for k, v in where.items()})
        log("  dataset1/what:", {k: (v.decode() if isinstance(v, bytes) else v) for k, v in what.items()})
        p = Proj(where["projdef"].decode() if isinstance(where["projdef"], bytes) else where["projdef"])
        ulx, uly = p(float(where["UL_lon"]), float(where["UL_lat"]))
        arr = f["dataset1/data1/data"][()]
        for code, (lat, lon) in STATIONS.items():
            x, y = p(lon, lat)
            j, i = int((x - ulx) / float(where["xscale"])), int((uly - y) / float(where["yscale"]))
            log(f"  {code}: fila {i} col {j} valor crudo {arr[i, j]}")
    except Exception as e:  # noqa: BLE001 - sonda
        log("  no se pudo leer:", type(e).__name__, e)


# --------------------------------------------------------------------------------- EURADCLIM
def euradclim(out):
    s, _h, b = get("https://developer.dataplatform.knmi.nl/open-data-api", attempts=2)
    keys = re.findall(rb"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", b or b"")
    log(f"KNMI portal: HTTP {s}; {len(keys)} claves anonimas encontradas")
    if not keys:
        return
    key = keys[0].decode()
    for ds in ("RAD_OPERA_24H_RAINFALL_ACCUMULATION_EURADCLIM",):
        url = (f"https://api.dataplatform.knmi.nl/open-data/v1/datasets/{ds}/versions/3.0/files?"
               + parse.urlencode({"maxKeys": "200", "orderBy": "filename"}))
        s, _h, b = get(url, {"Authorization": key})
        try:
            j = json.loads(b)
            files = j.get("files", [])
            log(f"EURADCLIM {ds} v3.0: HTTP {s}; {len(files)} ficheros; primero {files[:1]}; ultimo {files[-1:]}")
        except Exception:  # noqa: BLE001
            log(f"EURADCLIM {ds}: HTTP {s}; {b[:300]!r}")


# ------------------------------------------------------------------------------------- IMERG
def imerg(out):
    base = "https://gpm1.gesdisc.eosdis.nasa.gov/opendap/GPM_L3/GPM_3IMERGDL.07/2020/01/"
    fn = "3B-DAY-L.MS.MRG.3IMERG.20200101-S000000-E235959.V07B.nc4"
    tok = os.environ.get("EARTHDATA_TOKEN", "").strip()
    for name, hdr in (("sin credenciales", {}), ("con EARTHDATA_TOKEN", {"Authorization": f"Bearer {tok}"} if tok else None)):
        if hdr is None:
            log("IMERG: no hay secreto EARTHDATA_TOKEN")
            continue
        s, _h, b = get(base + fn + ".dds", hdr, attempts=2)
        log(f"IMERG {name}: HTTP {s}; {(b or b'')[:200]!r}")


# ------------------------------------------------------------------- segunda sonda (fase 0b)
KNMI_ANON = ("eyJvcmciOiI1ZTU1NGUxOTI3NGE5NjAwMDEyYTNlYjEiLCJpZCI6IjUzYTg1ZDBhMmQ5YzRkYzJiYWNlNzQ4NTQ2Zjk4ODExIiwiaCI6"
             "Im11cm11cjEyOCJ9")  # clave anonima publica del portal de KNMI (valida hasta 2027-08-01)
S3 = "https://s3.waw3-1.cloudferro.com"


def s3_list(bucket, prefix):
    keys, token = [], None
    while True:
        q = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
        if token:
            q["continuation-token"] = token
        s, _h, b = get(f"{S3}/{bucket}/?{parse.urlencode(q)}", attempts=3)
        txt = b.decode("utf-8", "replace")
        keys += list(zip(re.findall(r"<Key>([^<]*)</Key>", txt), map(int, re.findall(r"<Size>(\d+)</Size>", txt))))
        m = re.search(r"<NextContinuationToken>([^<]*)<", txt)
        if not m:
            return keys
        token = m.group(1)


def opera2(out):
    for day in ("2020/01/01", "2021/07/01", "2023/01/15", "2024/06/01", "2026/10/31"):
        ks = s3_list("openradar-archive", f"{day}/OPERA/COMP/")
        acrr = [(k, z) for k, z in ks if k.endswith("@ACRR.h5")]
        prods = sorted({k.split("@")[-1] for k, _ in ks})
        log(f"OPERA {day}: {len(ks)} ficheros; productos {prods}; ACRR.h5: {len(acrr)} (MB medio "
            f"{sum(z for _, z in acrr) / max(1, len(acrr)) / 1e6:.2f}); ej. {acrr[:2]}")
        tif = [(k, z) for k, z in ks if k.endswith("@ACRR.tiff")]
        log(f"   ACRR.tiff: {len(tif)}; ej. {tif[:1]}")
        if acrr:
            opera_file(f"{S3}/openradar-archive/{acrr[len(acrr) // 2][0]}")


def euradclim2(out):
    base = "https://api.dataplatform.knmi.nl/open-data/v1/datasets/RAD_OPERA_24H_RAINFALL_ACCUMULATION_EURADCLIM/versions/3.0"
    s, _h, b = get(f"{base}/files?" + parse.urlencode({"maxKeys": "500", "orderBy": "filename"}), {"Authorization": KNMI_ANON})
    try:
        files = json.loads(b).get("files", [])
    except Exception:  # noqa: BLE001
        log(f"EURADCLIM: HTTP {s}; {b[:300]!r}")
        return
    log(f"EURADCLIM v3.0 24 h: HTTP {s}; {len(files)} ficheros; primero {files[:1]}; ultimo {files[-1:]}")
    f2020 = [f for f in files if "2020" in f["filename"]]
    log(f"  2020: {len(f2020)}; tamanos MB {[round(f.get('size', 0) / 1e6) for f in f2020]}")


def imerg2(out):
    base = "https://gpm1.gesdisc.eosdis.nasa.gov/opendap/GPM_L3/GPM_3IMERGDL.07/2020/01/"
    fn = "3B-DAY-L.MS.MRG.3IMERG.20200101-S000000-E235959.V07B.nc4"
    # celda de IB04 (lon 2.7258, lat 39.5622): indices lon (2.7258+180)/0.1, lat (39.5622+90)/0.1
    s, _h, b = get(base + fn + ".ascii?precipitation[0][1827:1827][1295:1295]", attempts=2)
    log(f"IMERG subconjunto sin credenciales: HTTP {s}; {(b or b'')[:300]!r}")


def opera_h5_summary(url, full=False):
    import io
    import h5py
    from pyproj import Proj
    s, _h, b = get(url, attempts=3)
    if s != 200:
        log(f"  {url}: HTTP {s}")
        return None
    f = h5py.File(io.BytesIO(b), "r")
    if full:
        f.visititems(lambda n, o: log("   ", n, dict((k, (v.decode() if isinstance(v, bytes) else v))
                                                    for k, v in o.attrs.items()) if o.attrs else "",
                                      getattr(o, "shape", "")))
    w = {k: (v.decode() if isinstance(v, bytes) else v) for k, v in f["where"].attrs.items()}
    p = Proj(w["projdef"])
    ulx, uly = p(float(w["UL_lon"]), float(w["UL_lat"]))
    arr = f["dataset1/data1/data"][()]
    wh = {k: (v.decode() if isinstance(v, bytes) else v) for k, v in f["dataset1/data1/what"].attrs.items()} \
        if "what" in f["dataset1/data1"] else {}
    if not wh and "what" in f["dataset1"]:
        wh = {k: (v.decode() if isinstance(v, bytes) else v) for k, v in f["dataset1/what"].attrs.items()}
    vals = {}
    for code, (lat, lon) in STATIONS.items():
        x, y = p(lon, lat)
        j, i = int((x - ulx) / float(w["xscale"])), int((uly - y) / float(w["yscale"]))
        vals[code] = float(arr[i, j])
    return w, wh, vals


def opera3(out):
    import collections
    for day, prod in (("2020/01/20", "ACRR_QIND"), ("2022/10/15", "ACRR_QIND"), ("2026/10/20", "ACRR")):
        ks = [k for k, _ in s3_list("openradar-archive", f"{day}/OPERA/COMP/") if k.endswith(f"@{prod}.h5")]
        log(f"OPERA {day} {prod}: {len(ks)} ficheros; {ks[:3]}")
        nod = collections.Counter()
        tot = collections.defaultdict(float)
        hourly = [k for k in ks if re.search(r"T\d\d00@", k)]
        for n, k in enumerate(hourly):
            r = opera_h5_summary(f"{S3}/openradar-archive/{k}", full=(n == 0))
            if r is None:
                continue
            w, wh, vals = r
            if n == 0:
                log("  where:", {a: w[a] for a in ("projdef", "xsize", "ysize", "xscale", "UL_lon", "UL_lat")})
                log("  what:", wh)
            for c, v in vals.items():
                gain, off = float(wh.get("gain", 1)), float(wh.get("offset", 0))
                if v in (float(wh.get("nodata", -9999000)), -9999000.0):
                    nod[c] += 1
                elif v not in (float(wh.get("undetect", -8888000)), -8888000.0):
                    tot[c] += v * gain + off
        log(f"  {len(hourly)} horas; horas sin dato por estacion {dict(nod)}; suma cruda {dict((c, round(v, 2)) for c, v in tot.items())}")


def euradclim3(out):
    for i in range(6):
        time.sleep(60 * i)
        base = "https://api.dataplatform.knmi.nl/open-data/v1/datasets/RAD_OPERA_24H_RAINFALL_ACCUMULATION_EURADCLIM/versions/3.0"
        s, h, b = get(f"{base}/files?" + parse.urlencode({"maxKeys": "500"}), {"Authorization": KNMI_ANON}, attempts=1)
        if s == 200:
            files = json.loads(b).get("files", [])
            log(f"EURADCLIM: {len(files)} ficheros; {files[:2]}; {files[-1:]}")
            f0 = files[len(files) // 2]["filename"] if files else None
            if f0:
                s2, _h2, b2 = get(f"{base}/files/{parse.quote(f0)}/url", {"Authorization": KNMI_ANON}, attempts=2)
                log(f"  url de {f0}: HTTP {s2}; {b2[:200]!r}")
            return
        log(f"EURADCLIM intento {i}: HTTP {s}; {h.get('Retry-After')} {b[:200]!r}")


def imerg4(out):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import download_052 as D
    hdr = {"Authorization": f"Bearer {os.environ.get('EARTHDATA_TOKEN', '').strip()}"}
    for day in (dt.date(2020, 1, 20), dt.date(2023, 6, 1), dt.date(2026, 10, 1)):
        t0 = time.time()
        d, fn, b = D.imerg_day(day, hdr)
        log(f"IMERG {day}: {fn}; {time.time() - t0:.0f} s; {(b or b'')[:400]!r}")


def latencia_aemet(out):
    """Ultimo dia publicado de los valores climatologicos diarios en Baleares (retraso de R4 en un servicio)."""
    key = os.environ.get("AEMET_API_KEY", "").strip()
    hoy = dt.datetime.now(dt.timezone.utc).date()
    ini = hoy - dt.timedelta(days=13)
    st, desc, data = aemet_call(f"/valores/climatologicos/diarios/datos/fechaini/{ini}T00:00:00UTC/"
                                f"fechafin/{hoy}T23:59:59UTC/todasestaciones", key)
    log(f"AEMET latencia, peticion del {hoy}: {st} {desc}")
    if data is None:
        return
    n = {}
    for r in json.loads(data.decode("latin-1")):
        if "BALEAR" in (r.get("provincia") or "").upper() and r.get("prec") not in (None, ""):
            n[r["fecha"]] = n.get(r["fecha"], 0) + 1
    log("  estaciones de Baleares con prec por dia:", dict(sorted(n.items())))


def main():
    out = sys.argv[1]
    what = sys.argv[2] if len(sys.argv) > 2 else "todo"
    os.makedirs(out, exist_ok=True)
    for name, fn in (("opera", opera), ("euradclim", euradclim), ("imerg", imerg), ("aemet", aemet),
                     ("opera2", opera2), ("euradclim2", euradclim2), ("imerg2", imerg2),
                     ("opera3", opera3), ("euradclim3", euradclim3), ("imerg4", imerg4),
                     ("latencia_aemet", latencia_aemet)):
        if what == name or (what == "todo" and name in ("opera", "euradclim", "imerg", "aemet")) or (what == "fase0b" and name.endswith("2")) or (what == "fase0c" and name.endswith("3")):
            log(f"===== {name}")
            try:
                fn(out)
            except Exception as e:  # noqa: BLE001 - sonda: seguir con las demas
                log(f"{name}: ERROR {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
