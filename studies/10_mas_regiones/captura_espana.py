"""Estudio 10: captura diaria de la prevision ECMWF (datos abiertos, CC BY 4.0) en las estaciones SIAR de Espana que no
cubren las otras capturas (06.4: 126 de Andalucia y Extremadura; ecmwf_forecast: Baleares).

Por que ya: la prevision tal como se emitio no se puede reconstruir. No gasta cupo de Open-Meteo. No se compara con nada:
solo se guarda. Mismos campos, pasos y vecinos que tools/capture_ecmwf.py (se importa), con dos diferencias:
  - un fichero por emision con todas las estaciones (no uno por estacion): una linea de manifiesto por emision;
  - la busqueda de vecinos se hace una vez por rejilla y se reutiliza, y se comprueba con el ultimo campo.
`expandir` devuelve el formato por estacion de siempre, el que lee openmeteo_et0.ecmwf_daily.

    estaciones                      regenera data/estaciones_captura.csv desde el catalogo SIAR guardado por el 06
    capturar [--max-edad-h 24]      emisiones 00z/12z que falten
    lista | empaquetar --antes L --tar T      crudos nuevos a un .tar para la release datos-10
    recapturar [--guardar] [--source S]       vuelve a pedir las emisiones guardadas con coordenadas distintas de las de
                                    estaciones_captura.csv. Antes de guardar, el resto de estaciones tiene que salir
                                    identico. Lo crudo no se sobrescribe: vale la captura mas reciente de cada emision
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import capture_ecmwf as ce  # noqa: E402
from openmeteo_et0 import store, utm  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

DATA = HERE / "data"
ESTACIONES = DATA / "estaciones_captura.csv"
RAW = DATA / "raw_ecmwf"
ASSETS = DATA / "assets.csv"
YA_CAPTURADAS = ROOT / "studies/06_4_prevision_peninsula/data/estaciones_064.csv"
CODIGO = "ESPANA"          # station_code del manifiesto: el fichero trae todas


def _load(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        sys.modules[key] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[key])
    return sys.modules[key]


def _cat():
    return _load("estudio06_catalogo", ROOT / "studies/06_andalucia_extremadura/catalogo.py")


def _descarga06():
    return _load("estudio06_descarga", ROOT / "studies/06_andalucia_extremadura/descarga.py")


def prefijo(code):
    return "".join(ch for ch in code if ch.isalpha()).upper()


def cmd_estaciones(out=ESTACIONES):
    """Activas (sin fecha de baja), sin las bajo plastico, sin Baleares y sin las 126 que ya se capturan."""
    c = _cat()
    body, _ = c.load_raw()
    with open(YA_CAPTURADAS, newline="", encoding="utf-8") as f:
        ya = {r["station_code"] for r in csv.DictReader(f)}
    filas = []
    for r in c.records(body):
        code = str(r.get("Codigo", "")).strip().upper()
        if code in ya or prefijo(code) == "IB" or c.civil_date(r.get("Fecha_Baja")) or c.bajo_plastico(r.get("Estacion", "")):
            continue
        lat, lon, _ = utm.coordenadas(r, c.dms)      # las UTM si difieren mas de 1 km: HU04, HU06 y GC110 (y V109)
        filas.append({"station_code": code, "name": str(r.get("Estacion", "")).strip(),
                      "latitude_deg": f"{lat:.4f}", "longitude_deg_derived": f"{lon:.4f}",
                      "altitude_m": f"{float(r['Altitud']):g}", "provincia": prefijo(code),
                      "fecha_instalacion": c.civil_date(r.get("Fecha_Instalacion")), "fecha_baja": ""})
    filas.sort(key=lambda x: x["station_code"])
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    return len(filas)


def rejilla(gid):
    import eccodes
    return tuple(eccodes.codes_get(gid, k) for k in ("gridType", "Ni", "Nj", "latitudeOfFirstGridPointInDegrees",
                                                     "longitudeOfFirstGridPointInDegrees", "jScansPositively"))


def vecinos(gid, estaciones):
    import eccodes
    out = {}
    for s in estaciones:
        out[s.code] = [{"lat": r.lat, "lon": r.lon, "distance_km": r.distance, "index": r.index}
                       for r in eccodes.codes_grib_find_nearest(gid, s.latitude, s.longitude, is_lsm=False, npoints=4)]
    return out


def extraer(path, estaciones):
    """{'vecinos': {codigo: [4 x lat, lon, distancia]}, 'valores': {variable: {paso: {codigo: [4]}}}}."""
    import eccodes
    codes = [s.code for s in estaciones]
    red = vec = None
    valores, ultimo = {}, None
    with open(path, "rb") as f:
        while True:
            gid = eccodes.codes_grib_new_from_file(f)
            if gid is None:
                break
            try:
                if red is None:
                    red, vec = rejilla(gid), vecinos(gid, estaciones)
                    idx = [v["index"] for c in codes for v in vec[c]]
                elif rejilla(gid) != red:
                    raise ValueError("cambia la rejilla dentro de la emision")
                v = [float(x) for x in eccodes.codes_get_double_elements(gid, "values", idx)]
                name, step = eccodes.codes_get(gid, "shortName"), str(int(eccodes.codes_get(gid, "step")))
                valores.setdefault(name, {})[step] = {c: v[4 * i:4 * i + 4] for i, c in enumerate(codes)}
                ultimo = (gid, name, step)
                for s in (estaciones[0], estaciones[-1]):           # control: la busqueda directa da lo mismo
                    d = [x["value"] for x in ce._nearest(gid, s.latitude, s.longitude)]
                    if d != valores[name][step][s.code]:
                        raise ValueError(f"vecinos distintos en {s.code}, {name}, paso {step}")
            finally:
                eccodes.codes_release(gid)
    if ultimo is None:
        return None
    return {"vecinos": {c: [{k: x[k] for k in ("lat", "lon", "distance_km")} for x in vec[c]] for c in codes},
            "valores": valores}


def faltan_campos(d):
    return [f"{v} {s}" for v in ce.PARAMS for s in ce.STEPS if str(s) not in d["valores"].get(v, {})
            and not (s == 0 and v in ("ssrd", "tp"))]                # las acumuladas pueden no traer el paso 0


def expandir(doc, code):
    """Payload de una estacion con el formato de capture_ecmwf.py (el que lee ecmwf_daily)."""
    e, vec = doc["estaciones"][code], doc["vecinos"][code]
    campos = {n: {s: [{**vec[i], "value": x} for i, x in enumerate(v[code])] for s, v in pasos.items()}
              for n, pasos in doc["valores"].items()}
    return {"station_code": code, "latitude": e["latitude"], "longitude": e["longitude"], "fields": campos,
            **{k: doc[k] for k in ("run", "license", "grid", "params")}}


def cmd_capturar(max_edad_h, reintentos, raw_dir=RAW, estaciones_csv=ESTACIONES):
    from ecmwf.opendata import Client
    cl = Client(source=ce.SOURCE, resol="0p25")
    req = dict(type="fc", stream="oper", step=ce.STEPS, param=ce.PARAMS)
    latest = cl.latest(**req).replace(tzinfo=None)
    est = load_stations(estaciones_csv)
    done = {(r["station_code"], r["tag"]) for r in store.read_manifest(raw_dir)}
    ahora = datetime.now(timezone.utc).replace(tzinfo=None)
    runs, fallos = ce.emisiones_pendientes(latest, ahora, max_edad_h, done, [CODIGO]), 0
    if not runs:
        print(f"= {ce.tag_of(latest)}: ya capturada")
    for run in runs:
        tag = ce.tag_of(run)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                g = Path(tmp) / "fc.grib2"
                ce._retrieve(cl, run, g, req, reintentos)
                d = extraer(g, est)
            mal = ["sin campos"] if d is None else faltan_campos(d)
            if mal:
                raise ValueError(f"faltan {len(mal)} campos: {mal[:5]}")
            doc = {"run": tag, "license": ce.LICENSE_NOTE, "grid": "0.25deg", "params": ce.PARAMS,
                   "estaciones": {s.code: {"latitude": s.latitude, "longitude": s.longitude} for s in est}, **d}
            url = f"ecmwf-opendata source={ce.SOURCE} resol=0p25 stream=oper type=fc run={tag} params={','.join(ce.PARAMS)}"
            body = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()
            p = store.save_raw(ce.PRODUCT, CODIGO, tag, url, body, raw_dir=raw_dir)
            print(f"+ {tag}: {len(est)} estaciones, {p.stat().st_size} bytes comprimidos")
        except Exception as e:  # noqa: BLE001 - una emision mala no impide la otra
            print(f"::error::{tag}: {type(e).__name__}: {e}")
            fallos += 1
    return 1 if fallos else 0


def ultimas(raw_dir):
    """{etiqueta: documento} con la captura mas reciente de cada emision (necesita los crudos en raw_dir)."""
    out = {}
    for r in sorted(store.read_manifest(raw_dir), key=lambda r: r["fetched_at_utc"]):
        out[r["tag"]] = json.loads(store.load_raw(r["file"], raw_dir))
    return out


def desplazadas(doc, est):
    """Codigos cuya coordenada en el documento no es la del catalogo actual."""
    e = doc["estaciones"]
    return [s.code for s in est if s.code not in e or (e[s.code]["latitude"], e[s.code]["longitude"]) != (s.latitude, s.longitude)]


def distintas(viejo, nuevo):
    """Codigos con algun vecino o valor distinto entre dos documentos de la misma emision."""
    out = set(viejo["vecinos"]) ^ set(nuevo["vecinos"])
    comunes = set(viejo["vecinos"]) & set(nuevo["vecinos"])
    out |= {c for c in comunes if viejo["vecinos"][c] != nuevo["vecinos"][c]}
    a, b = viejo["valores"], nuevo["valores"]
    if {(v, s) for v in a for s in a[v]} != {(v, s) for v in b for s in b[v]}:
        raise ValueError("las dos capturas no tienen los mismos campos")
    for v in a:
        for s in a[v]:
            out |= {c for c in comunes if a[v][s][c] != b[v][s][c]}
    return sorted(out)


def cmd_recapturar(source, guardar, raw_dir=RAW, estaciones_csv=ESTACIONES, cliente=None):
    est = load_stations(estaciones_csv)
    fallos = 0
    for tag, viejo in sorted(ultimas(raw_dir).items()):
        mal = desplazadas(viejo, est)
        if not mal:
            print(f"= {tag}: coordenadas al dia")
            continue
        try:
            if cliente is None:
                from ecmwf.opendata import Client
                cliente = Client(source=source, resol="0p25")
            run = datetime.strptime(tag, "%Y-%m-%d_%Hz")
            with tempfile.TemporaryDirectory() as tmp:
                g = Path(tmp) / "fc.grib2"
                ce._retrieve(cliente, run, g, dict(type="fc", stream="oper", step=ce.STEPS, param=ce.PARAMS), 3)
                d = extraer(g, est)
            if d is None or faltan_campos(d):
                raise ValueError("emision incompleta")
            otras = sorted(set(distintas(viejo, d)) - set(mal))
            if otras:
                raise ValueError(f"{len(otras)} estaciones sin corregir salen distintas ({otras[:5]}): no se guarda")
            print(f"+ {tag}: {len(est) - len(mal)} estaciones identicas; corregidas {mal}")
            if guardar:
                doc = {"run": tag, "license": ce.LICENSE_NOTE, "grid": "0.25deg", "params": ce.PARAMS,
                       "recaptura": {"motivo": "coordenadas del catalogo corregidas con las UTM", "estaciones": mal},
                       "estaciones": {s.code: {"latitude": s.latitude, "longitude": s.longitude} for s in est}, **d}
                url = (f"ecmwf-opendata source={source} resol=0p25 stream=oper type=fc run={tag} "
                       f"params={','.join(ce.PARAMS)} recaptura={'+'.join(mal)}")
                store.save_raw(ce.PRODUCT, CODIGO, tag, url, json.dumps(doc, sort_keys=True, separators=(",", ":")).encode(),
                               raw_dir=raw_dir)
        except Exception as e:  # noqa: BLE001 - una emision mala no impide las otras
            print(f"::error::{tag}: {type(e).__name__}: {e}")
            fallos += 1
    return 1 if fallos else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("estaciones")
    s.add_parser("lista")
    c = s.add_parser("capturar")
    c.add_argument("--max-edad-h", type=float, default=24)
    c.add_argument("--reintentos", type=int, default=3)
    r = s.add_parser("recapturar")
    r.add_argument("--source", default=ce.SOURCE, choices=["ecmwf", "google", "azure", "aws"])
    r.add_argument("--guardar", action="store_true", help="sin esto solo comprueba")
    e = s.add_parser("empaquetar")
    e.add_argument("--antes", required=True)
    e.add_argument("--tar", required=True)
    a = p.parse_args(argv)
    if a.cmd == "estaciones":
        print(cmd_estaciones())
    elif a.cmd == "capturar":
        return cmd_capturar(a.max_edad_h, a.reintentos)
    elif a.cmd == "recapturar":
        return cmd_recapturar(a.source, a.guardar)
    elif a.cmd == "lista":
        print("\n".join(_descarga06().present_files(RAW)) if RAW.exists() else "")
    else:
        antes = Path(a.antes).read_text(encoding="utf-8").split() if Path(a.antes).exists() else []
        print(_descarga06().package(antes, Path(a.tar), Path(a.tar).name, raw_dir=RAW, assets_csv=ASSETS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
