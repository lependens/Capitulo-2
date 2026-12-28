"""Segunda cuenta independiente de la cifra principal del 05.3: solo biblioteca estandar, sin importar nada del estudio.

Lee los mismos ficheros y repite por otro camino la IDW, las semanas y el error con el mismo peso por estacion en
2020-2025. Compara con results/interpretation.json.

    python studies/05_3_lluvia_peninsula/verificar.py             # datos reales, despues de run.py real
    python studies/05_3_lluvia_peninsula/verificar.py --dir DIR   # carpeta de run.py inventado
"""

import argparse
import csv
import datetime as dt
import glob
import gzip
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def filas(p):
    with (gzip.open if str(p).endswith(".gz") else open)(p, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def grados(t, seg):
    """DDMMSS + hemisferio; `seg` = cifras tras los minutos (2: AEMET, segundos; 5: SIAR, milesimas de segundo)."""
    t = t.strip()
    n, h = t[:-1], t[-1].upper()
    s = int(n[-seg:]) / 10 ** (seg - 2)
    v = int(n[:-seg - 2]) + int(n[-seg - 2:-seg]) / 60 + s / 3600
    return -v if h in "WSO" else v


def vector(la, lo):
    la, lo = math.radians(la), math.radians(lo)
    return math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)


def km(a, b):
    return 2 * 6371.0 * math.asin(math.dist(a, b) / 2)       # por la cuerda, no por el haversine


def leer(estaciones, siar, aemet, om, quitados):
    ev, com = {}, {}
    for r in filas(estaciones):
        ev[r["station_code"]] = vector(float(r["latitude_deg"]), float(r["longitude_deg_derived"]))
        com[r["station_code"]] = r["region"]
    fuera = {(r["station_code"], r["mes"]) for r in filas(quitados)}
    lluvia = {}
    for r in filas(siar):
        v = float(r["precip_mm"])
        if (r["station_code"], r["date"][:7]) not in fuera and 0 <= v <= 400:
            lluvia.setdefault("S" + r["station_code"], {})[r["date"]] = v
    for p in glob.glob(str(aemet / "prec_*.csv.gz")):
        for r in filas(p):
            t = r["prec"].strip()
            if t and t != "Acum":
                lluvia.setdefault("A" + r["indicativo"], {})[r["fecha"]] = 0.0 if t == "Ip" else float(t.replace(",", "."))
    cat = json.loads(gzip.open(ROOT / "studies/06_andalucia_extremadura/data/catalogo_siar_estaciones.json.gz").read())
    pos = {"S" + r["Codigo"].strip(): vector(grados(r["Latitud"], 5), grados(r["Longitud"], 5)) for r in cat["datos"]
           if "S" + r["Codigo"].strip() in lluvia}
    for r in json.loads((aemet / "inventario.json").read_text(encoding="utf-8")):
        if "A" + r["indicativo"] in lluvia:
            pos["A" + r["indicativo"]] = vector(grados(r["latitud"], 2), grados(r["longitud"], 2))
    omd = {}
    for r in filas(om / "manifest.csv"):
        if r["product"] == "archive_lluvia":
            j = json.loads(gzip.open(om / r["file"]).read())["daily"]
            omd.setdefault(r["station_code"], {}).update(
                {d: v for d, v in zip(j["time"], j["precipitation_sum"]) if v is not None})
    return ev, com, lluvia, pos, omd


def contar(ev, lluvia, pos, omd):
    """{estacion: {R0, R2, R4: MAE semanal; n}} en las semanas de 2020-2025 completas en todo."""
    lunes, out = [], {}
    d = dt.date(2020, 1, 6)
    while d <= dt.date(2025, 12, 31):
        lunes.append([(d + dt.timedelta(k)).isoformat() for k in range(7)])
        d += dt.timedelta(7)
    for s, p in ev.items():
        peso = {g: 1 / km(p, q) ** 2 for g, q in pos.items() if g != "S" + s and 2 <= km(p, q) <= 50}
        redes = {"R2": [g for g in peso if g[0] == "S"], "R4": list(peso)}

        def idw(red, dia):
            a = b = 0.0
            for g in redes[red]:
                v = lluvia[g].get(dia)
                if v is not None:
                    a += peso[g] * v
                    b += peso[g]
            return a / b if b else None
        suma, n = {"R0": 0.0, "R2": 0.0, "R4": 0.0}, 0
        for sem in lunes:
            verdad = [lluvia["S" + s].get(x) for x in sem]
            if None in verdad:
                continue
            est = {"R0": [omd[s].get(x) for x in sem], "R2": [idw("R2", x) for x in sem], "R4": [idw("R4", x) for x in sem]}
            if any(None in v for v in est.values()):
                continue
            n += 1
            for f, v in est.items():
                suma[f] += abs(math.fsum(v) - math.fsum(verdad))
        if n:
            out[s] = {**{f: x / n for f, x in suma.items()}, "n": n}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path)
    a = ap.parse_args(argv)
    if a.dir:
        d = a.dir
        r = (d / "estaciones.csv", d / "siar_lluvia.csv.gz", d / "aemet", d / "raw_om", d / "results/meses_quitados.csv")
        res = d / "results"
    else:
        res = HERE / "results"
        r = (ROOT / "studies/06_4_prevision_peninsula/data/estaciones_064.csv", HERE / "data/siar_lluvia.csv.gz",
             ROOT / "data/raw_053/aemet", HERE / "data/raw_om", res / "meses_quitados.csv")
        if not (res / "interpretation.json").exists():
            raise SystemExit("primero, run.py real: aqui no se calcula nada con la lluvia real antes de tiempo")
    pub = json.loads((res / "interpretation.json").read_text(encoding="utf-8"))
    ev, com, lluvia, pos, omd = leer(*r)
    c = contar(ev, lluvia, pos, omd)
    media = lambda f, g=None: sum(v[f] for s, v in c.items() if g in (None, com[s])) / sum(g in (None, com[s]) for s in c)  # noqa: E731
    h, malas = pub["hipotesis"], 0
    pares = [(f"{x} - {y}", media(x) - media(y), h[k]["delta"]) for k, x, y in
             (("H53_1", "R4", "R0"), ("H53_2", "R4", "R2"), ("H53_2b", "R2", "R0"))]
    pares += [(f"{f} {g}", media(f, g), pub["mae_por_comunidad"][g][f]) for g in sorted(set(com.values())) for f in ("R0", "R2", "R4")]
    pares.append(("semanas", sum(v["n"] for v in c.values()), h["H53_1"]["n_semanas"]))
    for nombre, mio, suyo in pares:
        mal = abs(mio - suyo) > 1e-6
        malas += mal
        print(f"{'MAL' if mal else 'ok '} {nombre}: segunda cuenta {mio:.6f}, estudio {suyo:.6f}")
    return 1 if malas else 0


if __name__ == "__main__":
    sys.exit(main())
