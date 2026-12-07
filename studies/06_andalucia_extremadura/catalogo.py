"""Estudio 06, fase 0: catalogo de estaciones SIAR de Andalucia y Extremadura (solo metadatos, sin PM).

    capture --capitulo1 RUTA   consulta Info/ESTACIONES de la API SIAR y guarda la respuesta original
                               (gzip determinista) con su SHA256. La lanza .github/workflows/estudio06_catalogo.yml
    build                      de la respuesta guardada a data/catalogo_estaciones.csv (formato de config/stations.csv
                               mas region y fechas de alta y baja) y data/catalogo_estaciones.manifest.json
    resumen                    recuento por prefijo de codigo (para comprobar los prefijos de provincia)

El cliente SIAR (token, cuota, TLS) se importa de siar-sync/siar_worker.py de Capitulo-1 y la autenticacion de
tools/siar_latency_probe.py; aqui no se copia. Solo libreria estandar fuera de `capture`.

Prefiltro por fechas del catalogo (metadato, no mira la PM): la regla de inclusion de thresholds_v6.json exige
8 anios con >= 300 dias en 2004-2019 y 3 en 2020-2025. Una estacion dada de alta despues del 2012-03-07 no puede
tener 8 anios de 300 dias en 2004-2019, y una dada de baja antes del 2022-10-27 no puede tener 3 en 2020-2025:
se marcan prefiltro=0 y no se descargan. Es una condicion necesaria de la regla, no la regla.
"""
from __future__ import annotations

import argparse
import collections
import csv
import gzip
import hashlib
import io
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
RAW = DATA / "catalogo_siar_estaciones.json.gz"
RAW_META = DATA / "catalogo_siar_estaciones.meta.json"
OUT = DATA / "catalogo_estaciones.csv"
OUT_MANIFEST = DATA / "catalogo_estaciones.manifest.json"
OUT_DESCARGA = DATA / "catalogo_descarga.csv"  # solo prefiltro = 1: lo que se descarga de Open-Meteo y AgERA5

# Prefijos de codigo SIAR por provincia. Se comprueban con `resumen` sobre la respuesta real antes de usarlos.
REGIONS = {
    "Andalucia": ["AL", "CA", "CO", "GR", "H", "J", "MA", "SE"],  # HU es Huesca, no Huelva (H),
    "Extremadura": ["BA", "CC"],
}
LAST_INSTALL = date(2012, 3, 7)   # 8 x 300 dias de 2012-03-07 a 2019-12-31 es el limite (ver docstring)
FIRST_BAJA = date(2022, 10, 27)   # 2020, 2021 y 300 dias de 2022 (1-ene..27-oct), contando el dia de baja
FIELDS = ["station_code", "name", "latitude_deg", "longitude_deg_derived", "altitude_m", "longitude_catalog",
          "latitude_catalog", "region", "termino", "fecha_instalacion", "fecha_baja", "prefiltro"]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def gzip_deterministic(body: bytes) -> bytes:
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz:
        gz.write(body)
    return buf.getvalue()


def dms(text: str) -> float:
    """Formato SIAR DDMMSSmmm + hemisferio (390036000N, 012623000E, 053712000W) a grados decimales."""
    t = str(text).strip().upper()
    hemi, digits = t[-1], t[:-1]
    if hemi not in "NSEW" or not digits.isdigit() or len(digits) not in (9, 10):
        raise ValueError(f"coordenada SIAR no reconocida: {text!r}")
    if len(digits) == 10:  # tres cifras de grados
        d, rest = int(digits[:3]), digits[3:]
    else:
        d, rest = int(digits[:2]), digits[2:]
    m, s, ms = int(rest[:2]), int(rest[2:4]), int(rest[4:7])
    v = d + m / 60 + (s + ms / 1000) / 3600
    return -v if hemi in "SW" else v


def region_of(code: str):
    prefix = "".join(ch for ch in code if ch.isalpha()).upper()
    for region, prefixes in REGIONS.items():
        if prefix in prefixes:
            return region
    return None


def civil_date(value):
    """Fecha civil de un timestamp SIAR. Los timestamps sin zona son UTC (como en siar_worker): 22:00/23:00 del
    dia anterior es la medianoche local del dia siguiente."""
    if not value:
        return ""
    from datetime import datetime, timedelta, timezone
    from zoneinfo import ZoneInfo
    s = str(value).strip().replace("Z", "+00:00")
    ts = datetime.fromisoformat(s)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(ZoneInfo("Europe/Madrid")).date().isoformat()


def records(body: bytes):
    data = json.loads(body)
    datos = data.get("datos", data.get("Datos")) if isinstance(data, dict) else data
    if not isinstance(datos, list):
        raise ValueError("Info/ESTACIONES con formato inesperado")
    return datos


def _plain(text):
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFD", str(text)) if unicodedata.category(ch) != "Mn").lower()


def bajo_plastico(name):
    """Adenda 4 (thresholds_v6_4.json): estacion dentro de invernadero segun el nombre del catalogo."""
    return "bajo plastico" in " ".join(_plain(name).split())


def excluded_codes(body: bytes):
    """Codigos fuera del universo por la adenda 4 (solo metadatos)."""
    return sorted(str(r.get("Codigo", "")).strip().upper() for r in records(body)
                  if region_of(str(r.get("Codigo", ""))) and bajo_plastico(r.get("Estacion", "")))


def build_rows(body: bytes):
    rows = []
    for r in records(body):
        code = str(r.get("Codigo", "")).strip().upper()
        region = region_of(code)
        if region is None:
            continue
        if bajo_plastico(r.get("Estacion", "")):
            continue  # adenda 4: fuera del universo
        alta, baja = civil_date(r.get("Fecha_Instalacion")), civil_date(r.get("Fecha_Baja"))
        pre = int(bool(alta) and date.fromisoformat(alta) <= LAST_INSTALL
                  and (not baja or date.fromisoformat(baja) >= FIRST_BAJA))
        rows.append({
            "station_code": code, "name": str(r.get("Estacion", "")).strip(),
            "latitude_deg": f"{dms(r['Latitud']):.4f}", "longitude_deg_derived": f"{dms(r['Longitud']):.4f}",
            "altitude_m": f"{float(r['Altitud']):g}", "longitude_catalog": r["Longitud"],
            "latitude_catalog": r["Latitud"], "region": region, "termino": str(r.get("Termino", "")).strip(),
            "fecha_instalacion": alta, "fecha_baja": baja, "prefiltro": pre,
        })
    rows.sort(key=lambda x: x["station_code"])
    return rows


def write_csv(path, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def cmd_capture(capitulo1):
    sys.path.insert(0, str(ROOT / "tools"))
    import siar_latency_probe as probe  # autenticacion compartida con O1
    worker = probe.load_worker(capitulo1)
    token, _ = probe.authenticate(worker)
    cuota = worker.esperar_cuota(token, 1)
    if isinstance(cuota, dict) and ("error" in cuota or "error_token" in cuota):
        raise RuntimeError(f"ACCESOS: {cuota}")
    res = worker._siar_get(f"{worker.API_BASE}/Info/ESTACIONES", params={"token": token}, timeout=60)
    err = worker._parse_response_error(res)
    if err:
        raise RuntimeError(f"ESTACIONES: {err}")
    body = res.content
    n = len(records(body))
    DATA.mkdir(parents=True, exist_ok=True)
    RAW.write_bytes(gzip_deterministic(body))
    from datetime import datetime, timezone
    meta = {"endpoint": "Info/ESTACIONES", "api_base": worker.API_BASE,
            "fetched_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sha256_response": sha256_bytes(body), "bytes": len(body), "n_registros": n}
    RAW_META.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"Info/ESTACIONES: {n} estaciones, {len(body)} bytes, sha256 {meta['sha256_response']}")


def load_raw():
    body = gzip.decompress(RAW.read_bytes())
    meta = json.loads(RAW_META.read_text(encoding="utf-8"))
    if sha256_bytes(body) != meta["sha256_response"]:
        raise ValueError("la respuesta guardada no coincide con su SHA256")
    return body, meta


def cmd_build():
    body, meta = load_raw()
    rows = build_rows(body)
    write_csv(OUT, rows)
    write_csv(OUT_DESCARGA, [r for r in rows if r["prefiltro"] == 1])
    by = collections.Counter((r["region"], r["prefiltro"]) for r in rows)
    man = {"source": RAW.relative_to(ROOT).as_posix(), "sha256_response": meta["sha256_response"],
           "csv": OUT.relative_to(ROOT).as_posix(), "sha256_csv": sha256_bytes(OUT.read_bytes()),
           "csv_descarga": OUT_DESCARGA.relative_to(ROOT).as_posix(),
           "sha256_csv_descarga": sha256_bytes(OUT_DESCARGA.read_bytes()),
           "regions": REGIONS,
           "excluidas_adenda_4_bajo_plastico": excluded_codes(body), "prefiltro": {"last_install": LAST_INSTALL.isoformat(),
                                             "first_baja": FIRST_BAJA.isoformat()},
           "n": {f"{reg}_prefiltro{p}": c for (reg, p), c in sorted(by.items())}}
    OUT_MANIFEST.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(man["n"], indent=2))


def cmd_resumen():
    body, _ = load_raw()
    c = collections.Counter("".join(ch for ch in str(r.get("Codigo", "")) if ch.isalpha()).upper()
                            for r in records(body))
    keys = sorted({k for r in records(body) for k in r})
    print("campos:", keys)
    for p, n in sorted(c.items()):
        print(f"{p:4s} {n:4d}  {region_of(p + '1') or ''}")


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("--capitulo1", required=True)
    sub.add_parser("build")
    sub.add_parser("resumen")
    a = p.parse_args(argv)
    if a.cmd == "capture":
        cmd_capture(a.capitulo1)
    elif a.cmd == "build":
        cmd_build()
    else:
        cmd_resumen()


if __name__ == "__main__":
    main()
