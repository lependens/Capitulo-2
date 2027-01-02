"""Estudio 12, fase 1: segunda cuenta del sesgo y el MAE semanal de Monforte. No importa nada del calculo principal.

    python studies/12_galicia/fase1_segunda.py --mg data/fase1/valores_resto.csv.gz --siar C1/datos_siar_v3/LU02_datos_completos.csv

PM FAO-56 escrita otra vez, solo con la biblioteca estandar. Mismas reglas: dias con las seis variables y PM >= 0 en las
dos, anios con >= 300 dias comunes, semanas de lunes a domingo con los 7 dias.
"""
import argparse
import csv
import gzip
import math
from collections import Counter
from datetime import date, timedelta

LU02 = (42 + 30 / 60 + 24 / 3600, 331.0)
MONFORTE = (42.513783, 286.0)


def pm(tx, tn, hx, hn, rs, u, lat, z, d):
    if tx < tn or not 0 <= hn <= hx <= 100 or rs < 0 or u < 0:
        return None
    es = lambda t: 0.6108 * math.exp(17.27 * t / (t + 237.3))
    j, t = d.timetuple().tm_yday, (tx + tn) / 2
    ea = (es(tn) * hx + es(tx) * hn) / 200
    vpd = (es(tx) + es(tn)) / 2 - ea
    fi, de = math.radians(lat), 0.409 * math.sin(2 * math.pi * j / 365 - 1.39)
    ws = math.acos(-math.tan(fi) * math.tan(de))
    ra = 1440 / math.pi * 0.0820 * (1 + 0.033 * math.cos(2 * math.pi * j / 365)) * (
        ws * math.sin(fi) * math.sin(de) + math.cos(fi) * math.cos(de) * math.sin(ws))
    f = 1.35 * min(1.0, rs / ((0.75 + 2e-5 * z) * ra)) - 0.35
    rnl = 4.903e-9 * ((tx + 273.16) ** 4 + (tn + 273.16) ** 4) / 2 * (0.34 - 0.14 * math.sqrt(ea)) * f
    pend = 4098 * es(t) / (t + 237.3) ** 2
    gam = 0.665e-3 * 101.3 * ((293 - 0.0065 * z) / 293) ** 5.26
    e = (0.408 * pend * (0.77 * rs - rnl) + gam * 900 / (t + 273) * u * vpd) / (pend + gam * (1 + 0.34 * u))
    return e if e >= 0 else None


def monforte(ruta):
    d = {}
    with gzip.open(ruta, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["idEstacion"] == "10171" and r["codigo"] in ("1", "5") and r["valor"] != "":
                d.setdefault(r["fecha"], {})[r["parametro"]] = float(r["valor"])
    out = {}
    for f, v in d.items():
        try:
            u = v["VV_AVG_2m"] if "VV_AVG_2m" in v else v["VV_AVG_10m"] * 4.87 / math.log(67.8 * 10 - 5.42)
            out[f] = pm(v["TA_MAX_1.5m"], v["TA_MIN_1.5m"], v["HR_MAX_1.5m"], v["HR_MIN_1.5m"], v["IRD_SUM_1.5m"] / 100, u,
                        *MONFORTE, date.fromisoformat(f))
        except KeyError:
            pass
    return out


def siar(ruta):
    out = {}
    with open(ruta, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            c = [r[k].strip() for k in ("TempMax", "TempMin", "HumedadMax", "HumedadMin", "Radiacion", "VelViento")]
            if all(c):
                out[r["Fecha"][:10]] = pm(*map(float, c), *LU02, date.fromisoformat(r["Fecha"][:10]))
    return out


def cuenta(a, b, ini="2020-01-01", fin="2025-12-31"):
    com = {f for f in a if a[f] is not None and b.get(f) is not None and ini <= f <= fin}
    n = Counter(f[:4] for f in com)
    com = {f for f in com if n[f[:4]] >= 300}
    x, y = [], []
    d = date.fromisoformat(ini)
    d -= timedelta(days=d.weekday())
    while str(d) <= fin:
        w = [str(d + timedelta(days=k)) for k in range(7)]
        if all(f in com for f in w):
            x.append(sum(a[f] for f in w))
            y.append(sum(b[f] for f in w))
        d += timedelta(days=7)
    m = sum(y)
    return {"semanas": len(x), "sesgo_pct": 100 * (sum(x) - m) / m, "mae_pct": 100 * sum(abs(p - q) for p, q in zip(x, y)) / m}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mg", required=True)
    ap.add_argument("--siar", required=True)
    q = ap.parse_args()
    print(cuenta(monforte(q.mg), siar(q.siar)))
