"""Recupera pasadas de ECMWF (IFS 0,25 grados) que no se capturaron a tiempo, desde una replica de sus datos abiertos.

Reglas del estudio 04 (config/thresholds_v4_2.json, 2026-12-16):
- antes de usar una replica se descargan de ella pasadas que ya tenemos del servidor de ECMWF y deben coincidir valor a
  valor (mismos puntos, parametros, pasos y valores); si no coinciden, no se recupera nada;
- solo la misma pasada; nunca otra en su lugar (el 04 solo usa la 00z; la 12z, solo con --con-12z, para el 06.4);
- van al manifiesto comun (producto ecmwf_ifs) con source=<replica>, la URL y la hora real de descarga;
- lo crudo no se sobrescribe y lo que ya esta en el manifiesto no se pide.

    PYTHONPATH=src python tools/recuperar_ecmwf.py --source google --comprobar 2026-12-01 2026-12-14
    PYTHONPATH=src python tools/recuperar_ecmwf.py --source google --comprobar 2026-12-01 2026-12-14 \\
        --recuperar 2026-12-09 2026-12-15 --informe studies/04_prevision_et0/replica_ecmwf.json

    # estudio 06.4 (126 estaciones, su propio manifiesto; criterio en su README)
    D=studies/06_4_prevision_peninsula/data; PYTHONPATH=src python tools/recuperar_ecmwf.py \\
        --stations-csv $D/estaciones_064.csv --raw-dir $D/raw_ecmwf --con-12z \\
        --comprobar 2026-12-13_12z --recuperar 2026-12-14_00z 2026-12-14_12z

Fuente: ECMWF, datos abiertos (CC BY 4.0).
"""
import argparse
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import capture_ecmwf as c
from openmeteo_et0 import store
from openmeteo_et0.ecmwf_daily import fuente_captura
from openmeteo_et0.stations import load_stations

REPLICAS = ("google", "azure", "aws")


def urls_de(res):
    """URL de los ficheros de la replica. ecmwf-opendata devuelve pares (URL, trozos del GRIB)."""
    return [u if isinstance(u, str) else str(u[0]) for u in getattr(res, "urls", None) or []]


def descargar(client, run, stations):
    """({estacion: payload}, [URL de la replica]) de una pasada."""
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "fc.grib2"
        res = c._retrieve(client, run, target, dict(type="fc", stream="oper", step=c.STEPS, param=c.PARAMS), 3)
        return c._collect(target, stations), urls_de(res)


def completa(payload):
    return set(payload["fields"]) == set(c.PARAMS) and all(
        {int(s) for s in v} == set(c.STEPS) for v in payload["fields"].values())


def diferencias(ref, new):
    """Compara dos payloads. Devuelve (valores comparados, lista de diferencias)."""
    n, dif = 0, []
    if set(ref["fields"]) != set(new["fields"]):
        dif.append("parametros distintos")
    for par in sorted(set(ref["fields"]) & set(new["fields"])):
        a, b = ref["fields"][par], new["fields"][par]
        if set(a) != set(b):
            dif.append(f"{par}: pasos distintos")
        for step in sorted(set(a) & set(b), key=int):
            n += len(a[step])
            if a[step] != b[step]:
                dif.append(f"{par} +{step} h")
    return n, dif


def capturadas(raw_dir, tag, solo_ecmwf=False):
    """{estacion: fila del manifiesto} de la primera captura de esa pasada."""
    out = {}
    for r in sorted(store.read_manifest(raw_dir), key=lambda r: r["fetched_at_utc"]):
        if r["product"] == c.PRODUCT and r["tag"] == tag and (
                not solo_ecmwf or fuente_captura(r["url"]) in ("", "ecmwf")):
            out.setdefault(r["station_code"], r)
    return out


def comprobar(client, run, stations, raw_dir):
    """Compara la pasada de la replica con la que ya tenemos del servidor de ECMWF, en todas las estaciones."""
    ref = capturadas(raw_dir, c.tag_of(run), solo_ecmwf=True)
    sts = [s for s in stations if s.code in ref]
    if not sts:
        raise SystemExit(f"{c.tag_of(run)}: no hay captura del servidor de ECMWF con que comparar")
    new, urls = descargar(client, run, sts)
    n, dif = 0, []
    for s in sts:
        k, d = diferencias(json.loads(store.load_raw(ref[s.code]["file"], raw_dir)), new[s.code])
        n += k
        dif += [f"{s.code} {x}" for x in d]
    return {"pasada": c.tag_of(run), "estaciones": len(sts), "valores_comparados": n, "diferencias": len(dif),
            "ejemplos": dif[:10], "coincide": n > 0 and not dif, "url_replica": urls[0] if urls else ""}


def leer_pasada(texto, con_12z=False):
    """'AAAA-MM-DD' (00z) o 'AAAA-MM-DD_HHz'. La 12z solo si se pide con --con-12z."""
    run = datetime.strptime(texto, "%Y-%m-%d_%Hz" if "_" in texto else "%Y-%m-%d")
    if run.hour not in ((0, 12) if con_12z else (0,)):
        raise SystemExit(f"{texto}: pasada no admitida" + ("" if con_12z else " (solo 00z; la 12z pide --con-12z)"))
    return run


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=REPLICAS, default="google")
    ap.add_argument("--comprobar", nargs="+", required=True, metavar="AAAA-MM-DD[_HHz]",
                    help="pasadas ya capturadas del servidor de ECMWF, para comparar")
    ap.add_argument("--recuperar", nargs="*", default=[], metavar="AAAA-MM-DD[_HHz]", help="pasadas que faltan")
    ap.add_argument("--raw-dir", type=Path, default=store.RAW_DIR)
    ap.add_argument("--informe", type=Path, default=None, help="JSON con el resultado de la comprobacion")
    ap.add_argument("--stations-csv", type=Path, default=None, help="catalogo de estaciones (defecto: Baleares)")
    ap.add_argument("--con-12z", action="store_true", help="admitir tambien pasadas 12z")
    a = ap.parse_args(argv)
    check_runs = [leer_pasada(d, a.con_12z) for d in a.comprobar]
    missing_runs = [leer_pasada(d, a.con_12z) for d in a.recuperar]

    from ecmwf.opendata import Client

    client = Client(source=a.source, resol="0p25")
    stations = load_stations(a.stations_csv) if a.stations_csv else load_stations()
    checks = [comprobar(client, run, stations, a.raw_dir) for run in check_runs]
    ok = all(x["coincide"] for x in checks)
    informe = {"replica": a.source, "comprobado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "coincide": ok, "comprobaciones": checks, "recuperadas": []}
    fails = 0
    if ok:
        for run in missing_runs:
            tag = c.tag_of(run)
            sts = [s for s in stations if s.code not in capturadas(a.raw_dir, tag)]
            if not sts:
                print(f"= {tag}: ya capturada")
                continue
            try:
                new, urls = descargar(client, run, sts)
            except Exception as e:  # noqa: BLE001 - una pasada que falla no impide las demas
                print(f"! {tag}: {type(e).__name__}: {e}", file=sys.stderr)
                fails += 1
                continue
            url = (f"ecmwf-opendata source={a.source} resol=0p25 stream=oper type=fc run={tag} "
                   f"params={','.join(c.PARAMS)} {urls[0] if urls else ''}").strip()
            for code, payload in new.items():
                if not completa(payload):
                    print(f"! {code} {tag}: incompleta, no se guarda", file=sys.stderr)
                    fails += 1
                    continue
                payload.update({"run": tag, "license": c.LICENSE_NOTE, "grid": "0.25deg", "params": c.PARAMS})
                store.save_raw(c.PRODUCT, code, tag, url, json.dumps(payload, sort_keys=True).encode("utf-8"),
                               raw_dir=a.raw_dir)
                informe["recuperadas"].append(f"{code} {tag}")
    text = json.dumps(informe, indent=1, ensure_ascii=False)
    print(text)
    if a.informe:
        a.informe.write_text(text + "\n", encoding="utf-8")
    if not ok:
        print("La replica no coincide: no se recupera nada.", file=sys.stderr)
    return 0 if ok and not fails else 1


if __name__ == "__main__":
    sys.exit(main())
