"""Estudio 06, fase 0: crudos de Open-Meteo fuera de git (assets de la release `datos-06`).

Los crudos (gzip, uno por estacion y anio) viven en data/raw_om/ dentro del runner y se suben como un .tar por
ejecucion a la release; en git solo quedan data/raw_om/manifest.csv (URL, fecha de consulta y SHA256 de cada
respuesta) y data/assets.csv (SHA256 de cada .tar). Lo lanza .github/workflows/estudio06_openmeteo.yml.

    pendientes [--start --end]     cuantos trozos estacion-anio faltan (0 = descarga completa)
    empaquetar --antes LISTA --tar SALIDA --asset NOMBRE
                                   mete en SALIDA los crudos que no estaban en LISTA y anota el asset
    lista                          ficheros crudos presentes (para LISTA)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import cli, store  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("fetch_agera5", ROOT / "tools" / "fetch_agera5.py")
fa = _ilu.module_from_spec(_spec)  # herramienta del estudio 03.4 (se importa, no se copia)
_spec.loader.exec_module(fa)

DATA = HERE / "data"
RAW_OM = DATA / "raw_om"
RAW_AG = DATA / "raw_ag"
RAW_E5 = DATA / "raw_e5"
RAWS = {"om": RAW_OM, "ag": RAW_AG, "e5": RAW_E5}
CATALOGO = DATA / "catalogo_descarga.csv"
ASSETS = DATA / "assets.csv"
ASSET_FIELDS = ["asset", "sha256", "n_ficheros", "bytes", "creado_utc"]
START, END = "2004-01-01", "2026-10-31"
# Adenda 2 (thresholds_v6_2.json): tramo informativo 2000-2003, solo Open-Meteo, despues del principal.
START_EXT, END_EXT = "2000-01-01", "2003-12-31"


def tramo_a_descargar(raw_dir=RAW_OM, catalog=CATALOGO):
    """(inicio, fin, pendientes) del tramo que toca: primero el principal; completo, la ampliacion."""
    n = len(pending(raw_dir, catalog))
    if n:
        return START, END, n
    return START_EXT, END_EXT, len(pending(raw_dir, catalog, start=START_EXT, end=END_EXT))


def expected_chunks(catalog=CATALOGO, start=START, end=END):
    out = []
    for st in load_stations(catalog):
        for a, b in cli.year_chunks(start, end):
            if (st.active_from and b < st.active_from) or (st.active_to and a > st.active_to):
                continue
            out.append((st.code, f"{a}_{b}"))
    return out


def pending(raw_dir=RAW_OM, catalog=CATALOGO, product="archive", start=START, end=END):
    done = {(r["station_code"], r["tag"]) for r in store.read_manifest(raw_dir) if r["product"] == product}
    return [c for c in expected_chunks(catalog, start, end) if c not in done]


def pending_agera5(raw_dir=RAW_AG, catalog=CATALOGO, start=START, end=END):
    tag = f"{start}_{end}"
    done = {r["station_code"] for r in store.read_manifest(raw_dir) if r["product"] == fa.PRODUCT and r["tag"] == tag}
    return [st.code for st in load_stations(catalog) if st.code not in done]


def fetch_agera5_parallel(catalog=CATALOGO, raw_dir=RAW_AG, start=START, end=END, workers=4, max_minutes=None,
                          retriever=None, clock=None):
    """Envoltorio del 06 sobre tools/fetch_agera5.py (03.4): misma peticion (fa.build_request, una por estacion con
    todo el periodo), misma descripcion y mismo guardado que fa.run_fetch, pero con `workers` peticiones a la vez en
    la cola del CDS y sin enviar nuevas pasados `max_minutes`. El guardado es secuencial (manifiesto)."""
    import time as _t
    from concurrent.futures import ThreadPoolExecutor, as_completed
    retriever = retriever or fa.cds_retrieve
    clock = clock or _t.monotonic
    t0 = clock()
    tag = f"{start}_{end}"
    todo = [st for st in load_stations(catalog) if st.code in set(pending_agera5(raw_dir, catalog, start, end))]
    print(f"AgERA5: {len(todo)} estaciones pendientes")
    failures = []

    def one(st):
        if max_minutes is not None and clock() - t0 > max_minutes * 60:
            return st, None, None
        req = fa.build_request(st.latitude, st.longitude, start, end)
        try:
            return st, req, retriever(req)
        except Exception as e:  # noqa: BLE001
            return st, req, e

    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        for fut in as_completed([ex.submit(one, st) for st in todo]):
            st, req, res = fut.result()
            if req is None:
                continue
            if isinstance(res, Exception):
                failures.append(f"{st.code}: {type(res).__name__}: {str(res)[:300]}")
                print(f"! {st.code}: {type(res).__name__}: {str(res)[:300]}", file=sys.stderr)
                continue
            p = store.save_raw(fa.PRODUCT, st.code, tag, fa.describe(req), res, raw_dir, ext=fa.sniff_ext(res))
            print(f"+ {st.code}: {len(res)} bytes -> {p.name}")
    return failures


def present_files(raw_dir=RAW_OM):
    return sorted(p.relative_to(raw_dir).as_posix() for p in raw_dir.rglob("*.gz"))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def package(before, tar_path, asset, raw_dir=RAW_OM, assets_csv=ASSETS, now=None):
    """Empaqueta (tar sin comprimir: los crudos ya van en gzip) los ficheros nuevos. Devuelve cuantos."""
    new = [f for f in present_files(raw_dir) if f not in set(before)]
    if not new:
        return 0
    with tarfile.open(tar_path, "w", format=tarfile.PAX_FORMAT) as tar:
        for f in new:
            info = tar.gettarinfo(str(raw_dir / f), arcname=f)
            info.mtime, info.uid, info.gid, info.uname, info.gname = 0, 0, 0, "", ""
            with open(raw_dir / f, "rb") as fh:
                tar.addfile(info, fh)
    now = now or datetime.now(timezone.utc)
    first = not assets_csv.exists()
    with open(assets_csv, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=ASSET_FIELDS, lineterminator="\n")
        if first:
            w.writeheader()
        w.writerow({"asset": asset, "sha256": sha256_file(tar_path), "n_ficheros": len(new),
                    "bytes": Path(tar_path).stat().st_size, "creado_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ")})
    return len(new)


def check_assets(dir_with_tars, assets_csv=ASSETS, prefix=""):
    """Comprueba los .tar descargados de la release (los que empiezan por prefix) contra assets.csv."""
    errs = []
    if not assets_csv.exists():
        return errs
    with open(assets_csv, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if not r["asset"].startswith(prefix):
                continue
            p = Path(dir_with_tars) / r["asset"]
            if not p.exists():
                errs.append(f"falta {r['asset']}")
            elif sha256_file(p) != r["sha256"]:
                errs.append(f"SHA256 distinto: {r['asset']}")
    return errs


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    pe = sub.add_parser("pendientes")
    pe.add_argument("--fuente", choices=["om", "ag", "e5"], default="om")
    pe.add_argument("--tramo", choices=["principal", "ampliacion", "siguiente"], default="principal",
                    help="siguiente: imprime 'inicio fin n' del tramo que toca (solo om)")
    li = sub.add_parser("lista")
    li.add_argument("--fuente", choices=["om", "ag", "e5"], default="om")
    e = sub.add_parser("empaquetar")
    e.add_argument("--fuente", choices=["om", "ag", "e5"], default="om")
    e.add_argument("--antes", required=True)
    e.add_argument("--tar", required=True)
    e.add_argument("--asset", required=True)
    g = sub.add_parser("agera5")
    g.add_argument("--workers", type=int, default=4)
    g.add_argument("--max-minutes", type=float)
    c = sub.add_parser("comprobar")
    c.add_argument("--dir", required=True)
    c.add_argument("--prefijo", default="")
    a = p.parse_args(argv)
    raw = RAWS[getattr(a, "fuente", "om")]
    if a.cmd == "pendientes":
        if a.fuente == "ag":
            print(len(pending_agera5()))
        elif a.tramo == "siguiente":
            print(*tramo_a_descargar())
        elif a.tramo == "ampliacion":
            print(len(pending(start=START_EXT, end=END_EXT)))
        else:
            print(len(pending()))
    elif a.cmd == "lista":
        print("\n".join(present_files(raw)) if raw.exists() else "")
    elif a.cmd == "agera5":
        fails = fetch_agera5_parallel(workers=a.workers, max_minutes=a.max_minutes)
        if fails:
            print(f"{len(fails)} fallidas: se reintentan en la proxima ejecucion", file=sys.stderr)
    elif a.cmd == "empaquetar":
        before = Path(a.antes).read_text(encoding="utf-8").split() if Path(a.antes).exists() else []
        print(package(before, Path(a.tar), a.asset, raw_dir=raw))
    else:
        errs = check_assets(a.dir, prefix=a.prefijo)
        for x in errs:
            print(x, file=sys.stderr)
        return 1 if errs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
