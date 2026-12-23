"""Descargas del estudio 05.2 (config/thresholds_v5_2.json + adenda config/thresholds_v5_2_1.json).

Solo extrae series en puntos (9 estaciones SIAR y 44 pluviometros AEMET); nada de rejillas en git. Cada fichero de
origen queda en un manifiesto con su SHA256. NO compara nada con la lluvia SIAR. Se lanza desde Actions.

Reglas de extraccion declaradas antes de ver ningun resultado:
- OPERA (R6): dia D (00-24 UTC) = suma de los 24 acumulados horarios ACRR cuya hora final cae en
  D 01:00 .. D+1 00:00 (ODYSSEY: ventana desplazada 5 min, hh-1:05..hh:05). Producto ACRR.h5 si existe, si no
  ACRR_QIND.h5. 'undetect' = 0 mm; 'nodata' o fichero ausente = hora sin dato. El dia solo vale con 24/24 horas.
- EURADCLIM (R5): acumulado de 24 h 00-24 UTC, celda que contiene el punto.
- IMERG (R7): precipitation diaria de 3B-DAY-L V07 (dia UTC), celda de 0,1 grados que contiene el punto.

Uso: python tools/download_052.py OUT {opera AAAA | euradclim | imerg | om2026}
"""

import concurrent.futures as cf
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import math
import os
import re
import sys
import time
import zipfile
from urllib import error, parse, request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Capitulo-2 estudio 05.2 (github.com/lependens/capitulo-2)"
S3 = "https://s3.waw3-1.cloudferro.com"
END = dt.date(2026, 10, 31)


def log(*a):
    print(*a, flush=True)


def get(url, headers=None, attempts=5):
    last = (0, {}, b"")
    for i in range(attempts):
        try:
            with request.urlopen(request.Request(url, headers={"User-Agent": UA, **(headers or {})}), timeout=90) as r:
                return r.status, dict(r.headers), r.read()
        except error.HTTPError as e:
            last = (e.code, dict(e.headers), e.read(2000))
            if e.code not in (429, 500, 502, 503, 504):
                return last
        except (error.URLError, TimeoutError, OSError) as e:
            last = (0, {}, str(e).encode())
        time.sleep(min(120, 10 * (i + 1) ** 2))
    return last


def sha(b):
    return hashlib.sha256(b).hexdigest()


def dms(s):
    v = int(s[:-5]) + int(s[-5:-3]) / 60 + int(s[-3:-1]) / 3600
    return -v if s[-1] in "WS" else v


def points(siar_only=False):
    pts = {}
    with open(os.path.join(ROOT, "config/stations.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pts[r["station_code"]] = (float(r["latitude_deg"]), float(r["longitude_deg_derived"]))
    if not siar_only:
        with open(os.path.join(ROOT, "data/raw_052/aemet/inventario_baleares.json"), encoding="utf-8") as f:
            for e in json.load(f):
                pts[e["indicativo"]] = (dms(e["latitud"]), dms(e["longitud"]))
    return pts


def write_gz_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    with open(path, "wb") as f:
        f.write(gzip.compress(buf.getvalue().encode(), mtime=0))


# --------------------------------------------------------------------------------------------- OPERA
def s3_list(bucket, prefix):
    keys, token = [], None
    while True:
        q = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
        if token:
            q["continuation-token"] = token
        s, _h, b = get(f"{S3}/{bucket}/?{parse.urlencode(q)}")
        if s != 200:
            raise RuntimeError(f"listado {prefix}: HTTP {s}")
        txt = b.decode("utf-8", "replace")
        keys += re.findall(r"<Key>([^<]*)</Key>", txt)
        m = re.search(r"<NextContinuationToken>([^<]*)<", txt)
        if not m:
            return keys
        token = m.group(1)


def grid_index(where, pts):
    from pyproj import Proj
    p = Proj(where["projdef"])
    ulx, uly = p(float(where["UL_lon"]), float(where["UL_lat"]))
    idx = {}
    for code, (lat, lon) in pts.items():
        x, y = p(lon, lat)
        idx[code] = (int((uly - y) // float(where["yscale"])), int((x - ulx) // float(where["xscale"])))
    return idx


def h5_attrs(g):
    return {k: (v.decode() if isinstance(v, bytes) else v) for k, v in g.attrs.items()}


def opera_read(key, pts):
    import h5py
    s, _h, b = get(f"{S3}/openradar-archive/{key}")
    if s != 200:
        return key, None, None, f"HTTP {s}"
    try:
        f = h5py.File(io.BytesIO(b), "r")
        ds = None
        for name in f:
            if name.startswith("dataset") and "data1" in f[name]:
                a = {**(h5_attrs(f[name]["what"]) if "what" in f[name] else {}),
                     **(h5_attrs(f[name]["data1"]["what"]) if "what" in f[name]["data1"] else {})}
                if a.get("quantity") == "ACRR":
                    ds = (f[name]["data1"]["data"], a)
                    break
        if ds is None:
            return key, sha(b), None, "sin ACRR"
        arr, a = ds
        idx = grid_index(h5_attrs(f["where"]), pts)
        gain, off = float(a.get("gain", 1)), float(a.get("offset", 0))
        nod, und = float(a.get("nodata", -9999000)), float(a.get("undetect", -8888000))
        vals = {}
        for code, (i, j) in idx.items():
            v = float(arr[i, j])
            vals[code] = None if v == nod else (0.0 if v == und else max(0.0, v * gain + off))
        return key, sha(b), vals, ""
    except Exception as e:  # noqa: BLE001
        return key, sha(b), None, f"{type(e).__name__}: {e}"


def opera(out, year):
    pts = points()
    d0, d1 = dt.date(year, 1, 1), min(dt.date(year, 12, 31), END)
    # horas finales: D 01:00 .. D+1 00:00 para cada dia D
    wanted = {}
    day = d0
    while day <= d1 + dt.timedelta(days=1):
        if day <= d1 + dt.timedelta(days=1):
            pre = f"{day:%Y/%m/%d}/OPERA/COMP/"
            ks = s3_list("openradar-archive", pre)
            for prod in ("ACRR.h5", "ACRR_QIND.h5"):
                for k in ks:
                    m = re.search(r"OPERA@(\d{8})T(\d{2})00@0@" + re.escape(prod) + "$", k)
                    if m:
                        t = dt.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H")
                        wanted.setdefault(t, k)  # ACRR.h5 primero
        day += dt.timedelta(days=1)
    log(f"OPERA {year}: {len(wanted)} horas con fichero")
    hourly, man = {}, []
    with cf.ThreadPoolExecutor(24) as ex:
        futs = {ex.submit(opera_read, k, pts): t for t, k in wanted.items()}
        for n, fu in enumerate(cf.as_completed(futs)):
            t = futs[fu]
            key, h, vals, err = fu.result()
            man.append((key, h or "", err))
            if vals is not None:
                hourly[t] = vals
            if n % 1000 == 0:
                log(f"  {n}/{len(futs)}")
    rows = []
    day = d0
    while day <= d1:
        hours = [dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=h) for h in range(1, 25)]
        for code in pts:
            vs = [hourly.get(t, {}).get(code) for t in hours]
            ok = [v for v in vs if v is not None]
            rows.append((code, str(day), f"{sum(ok):.2f}" if len(ok) == 24 else "", len(ok)))
        day += dt.timedelta(days=1)
    write_gz_csv(os.path.join(out, f"opera/opera_daily_{year}.csv.gz"), ["point", "date", "precip_mm", "n_horas"], rows)
    write_gz_csv(os.path.join(out, f"opera/manifest_opera_{year}.csv.gz"), ["key", "sha256", "error"], sorted(man))
    log(f"OPERA {year}: {sum(1 for r in rows if r[2])}/{len(rows)} punto-dias completos; errores "
        f"{sum(1 for m in man if m[2])}")


# ----------------------------------------------------------------------------------------- EURADCLIM
def euradclim(out):
    import h5py
    key = os.environ["KNMI_API_KEY"].strip()
    hdr = {"Authorization": key}
    base = ("https://api.dataplatform.knmi.nl/open-data/v1/datasets/"
            "RAD_OPERA_24H_RAINFALL_ACCUMULATION_EURADCLIM/versions/3.0")
    files, token = [], None
    while True:
        q = {"maxKeys": "500"}
        if token:
            q["nextPageToken"] = token
        s, _h, b = get(f"{base}/files?{parse.urlencode(q)}", hdr)
        if s != 200:
            raise RuntimeError(f"EURADCLIM listado: HTTP {s} {b[:200]!r}")
        j = json.loads(b)
        files += j.get("files", [])
        token = j.get("nextPageToken")
        if not token or not j.get("isTruncated", True):
            break
    sel = [f["filename"] for f in files if re.search(r"20(20|21|22|23)", f["filename"])]
    log(f"EURADCLIM: {len(files)} ficheros; {len(sel)} de 2020-2023; ej. {sel[:2]}")
    pts = points(siar_only=True)
    rows, man = [], []
    for fn in sorted(sel):
        s, _h, b = get(f"{base}/files/{parse.quote(fn)}/url", hdr)
        if s != 200:
            man.append((fn, "", f"url HTTP {s}"))
            continue
        s, _h, data = get(json.loads(b)["temporaryDownloadUrl"])
        if s != 200:
            man.append((fn, "", f"HTTP {s}"))
            continue
        man.append((fn, sha(data), ""))
        members = []
        if zipfile.is_zipfile(io.BytesIO(data)):
            z = zipfile.ZipFile(io.BytesIO(data))
            members = [(m, z.read(m)) for m in z.namelist() if m.endswith((".h5", ".hdf5", ".hdf"))]
        else:
            import tarfile
            try:
                t = tarfile.open(fileobj=io.BytesIO(data))
                members = [(m.name, t.extractfile(m).read()) for m in t.getmembers()
                           if m.isfile() and m.name.endswith((".h5", ".hdf5", ".hdf"))]
            except tarfile.TarError:
                members = [(fn, data)]
        log(f"  {fn}: {len(data) / 1e6:.0f} MB, {len(members)} HDF5")
        for name, raw in members:
            f = h5py.File(io.BytesIO(raw), "r")
            w = h5_attrs(f["where"])
            idx = grid_index(w, pts)
            what = h5_attrs(f["dataset1/what"]) if "what" in f["dataset1"] else {}
            dwhat = h5_attrs(f["dataset1/data1/what"]) if "what" in f["dataset1/data1"] else {}
            a = {**what, **dwhat}
            arr = f["dataset1/data1/data"]
            gain, off = float(a.get("gain", 1)), float(a.get("offset", 0))
            nod, und = float(a.get("nodata", -9999000)), float(a.get("undetect", -8888000))
            end = a.get("enddate") or re.search(r"(\d{8})", name).group(1)
            start = a.get("startdate", end)
            for code, (i, j) in idx.items():
                v = float(arr[i, j])
                v = "" if v == nod else ("0.00" if v == und else f"{max(0.0, v * gain + off):.2f}")
                rows.append((code, f"{start[:4]}-{start[4:6]}-{start[6:8]}", v, f"{start}{a.get('starttime', '')}-{end}{a.get('endtime', '')}", name))
    write_gz_csv(os.path.join(out, "euradclim/euradclim_daily.csv.gz"),
                 ["point", "date", "precip_mm", "ventana_utc", "fichero"], sorted(rows))
    write_gz_csv(os.path.join(out, "euradclim/manifest_euradclim.csv.gz"), ["file", "sha256", "error"], man)


# --------------------------------------------------------------------------------------------- IMERG
# caja de Baleares en indices IMERG (lon (lon+180)/0,1; lat (lat+90)/0,1)
LON0, LON1, LAT0, LAT1 = 1810, 1845, 1284, 1303


def imerg_day(day, hdr):
    base = f"https://gpm1.gesdisc.eosdis.nasa.gov/opendap/GPM_L3/GPM_3IMERGDL.07/{day:%Y/%m}/"
    for ver in ("V07B", "V07C", "V07A"):
        fn = f"3B-DAY-L.MS.MRG.3IMERG.{day:%Y%m%d}-S000000-E235959.{ver}.nc4"
        url = f"{base}{fn}.ascii?precipitation[0:0][{LON0}:{LON1}][{LAT0}:{LAT1}]"
        t0 = time.time()
        s, _h, b = get(url, hdr, attempts=3)
        if day.day == 1:
            log(f"  IMERG {day} {ver}: HTTP {s} en {time.time() - t0:.0f} s; {b[:120]!r}")
        if s == 200:
            return day, fn, b
        if s != 404:
            return day, fn, None
    return day, None, None


def imerg_parse(txt):
    """Respuesta .ascii de OPeNDAP -> {(lon, lat) del centro de celda, redondeados a 0,01: mm}. Error si no hay rejilla."""
    lats, grid = None, {}
    for line in txt.splitlines():
        line = line.strip()
        if line.startswith("precipitation.lat,"):
            lats = [round(float(x), 2) for x in line.split(",")[1:]]
            continue
        m = re.match(r"precipitation\.precipitation\[precipitation\.time=[^\]]*\]\[precipitation\.lon=([-\d.]+)\],(.*)", line)
        if m:
            vals = [float(x) for x in m.group(2).split(",")]
            if lats is None or len(vals) != len(lats):
                raise ValueError("IMERG: fila sin latitudes o de otra longitud")
            for la, v in zip(lats, vals):
                grid[(round(float(m.group(1)), 2), la)] = v
    if len(grid) != (LON1 - LON0 + 1) * (LAT1 - LAT0 + 1):
        raise ValueError(f"IMERG: {len(grid)} celdas leidas, se esperaban {(LON1 - LON0 + 1) * (LAT1 - LAT0 + 1)}")
    return grid


def imerg_cell(lat, lon):
    """Centro de la celda de 0,1 grados que contiene el punto."""
    return round(math.floor(lon * 10 + 1e-9) / 10 + 0.05, 2), round(math.floor(lat * 10 + 1e-9) / 10 + 0.05, 2)


def imerg(out, year=None):
    tok = os.environ["EARTHDATA_TOKEN"].strip()
    hdr = {"Authorization": f"Bearer {tok}"}
    pts = points(siar_only=True)
    d0 = dt.date(year or 2020, 1, 1)
    d1 = min(dt.date(year, 12, 31), END) if year else END
    days = [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)]
    got = {}
    for ronda in range(4):  # rondas de repesca de los dias que fallan
        todo = [d for d in days if d not in got]
        if not todo:
            break
        if ronda:
            log(f"IMERG: repesca {ronda}, {len(todo)} dias")
            time.sleep(120)
        with cf.ThreadPoolExecutor(3) as ex:
            for n, (day, fn, b) in enumerate(ex.map(lambda d: imerg_day(d, hdr), todo)):
                if b is not None:
                    got[day] = (fn, sha(b), imerg_parse(b.decode()))
                if n % 100 == 0:
                    log(f"  IMERG {day}: {fn} {'ok' if b is not None else 'FALLO'}")
    rows, man = [], []
    for day in days:
        fn, h, grid = got.get(day, ("", "", None))
        man.append((str(day), fn, h, "" if grid else "sin fichero"))
        for code, (lat, lon) in pts.items():
            v = grid[imerg_cell(lat, lon)] if grid else None
            rows.append((code, str(day), "" if v is None or v < 0 else f"{v:.3f}"))
    sfx = f"_{year}" if year else ""
    write_gz_csv(os.path.join(out, f"imerg/imerg_daily{sfx}.csv.gz"), ["point", "date", "precip_mm"], rows)
    write_gz_csv(os.path.join(out, f"imerg/manifest_imerg{sfx}.csv.gz"), ["date", "file", "sha256_respuesta", "error"], man)
    log(f"IMERG {year or ''}: {sum(1 for r in rows if r[2])}/{len(rows)} punto-dias con dato; dias sin fichero "
        f"{len(days) - len(got)}: {[str(d) for d in days if d not in got][:20]}")
    if len(got) < 0.95 * len(days):
        raise SystemExit("IMERG: faltan mas del 5 % de los dias")


# ---------------------------------------------------------------------------------- Open-Meteo 2026
def om2026(out):
    """Misma peticion que el producto archive_lluvia del 05 (build_params del paquete), 9 peticiones."""
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from openmeteo_et0 import client
    from openmeteo_et0.stations import load_stations
    rows, man = [], []
    for st in load_stations():
        params = client.build_params("archive_lluvia", st, start="2026-01-01", end="2026-10-31")
        url = client.build_url("archive_lluvia", params)
        s, _h, b = get(url)
        if s != 200:
            raise RuntimeError(f"Open-Meteo {st.code}: HTTP {s}")
        man.append((st.code, url, sha(b)))
        j = json.loads(b)["daily"]
        rows += [(st.code, d, "" if v is None else v) for d, v in zip(j["time"], j["precipitation_sum"])]
        time.sleep(3)
    write_gz_csv(os.path.join(out, "openmeteo/om_lluvia_2026.csv.gz"), ["station_code", "date", "precip_mm"], rows)
    write_gz_csv(os.path.join(out, "openmeteo/manifest_om_2026.csv.gz"), ["station_code", "url", "sha256"], man)


def main():
    out, what = sys.argv[1], sys.argv[2]
    if what == "opera":
        opera(out, int(sys.argv[3]))
    elif what == "imerg" and len(sys.argv) > 3:
        imerg(out, int(sys.argv[3]))
    else:
        {"euradclim": euradclim, "imerg": imerg, "om2026": om2026}[what](out)


if __name__ == "__main__":
    main()
