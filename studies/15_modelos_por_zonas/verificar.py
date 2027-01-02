"""Estudio 15, segunda cuenta: codigo aparte. No importa modelos.py ni run.py.

    python studies/15_modelos_por_zonas/verificar.py --work W

Con las predicciones por dia (W/pred.csv.gz) rehace a mano las semanas, el error medio de los candidatos en 2017-2019,
el finalista, y S2 y S3 de la adenda 1, y los compara con results/interpretation.json.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAND = ["M_AE", "LOCAL", "GRAN_ZONA", "NACIONAL", "CLIMA", "ALTURA", "PARECIDAS"]
COMUNIDADES = ["Andalucia", "Extremadura", "MU", "CLM", "CV"]


def semanas(path):
    """{(estacion, lunes): [region, n, pm, {metodo: suma}]} solo con filas completas."""
    out = {}
    with gzip.open(path, "rt", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["target_ok"] != "True" or not r["IDW"] or any(not r[c] for c in CAND):
                continue
            d = date.fromisoformat(r["date"])
            k = (r["station_code"], d - timedelta(days=d.weekday()))
            x = out.setdefault(k, [r["region"], 0, 0.0, defaultdict(float)])
            x[1] += 1
            x[2] += float(r["ET0_PM_FAO56_V1"])
            for c in CAND:
                x[3][c] += float(r[c])
            x[3]["MEZCLA_LOCAL"] += 0.5 * float(r["LOCAL"]) + 0.5 * float(r["IDW"])
            x[3]["MEZCLA_M_AE"] += 0.5 * float(r["M_AE"]) + 0.5 * float(r["IDW"])
    return out


def mae(w, metodo, region, anios):
    num = den = 0.0
    for (_, lunes), (reg, n, pm, p) in w.items():
        dom = lunes + timedelta(days=6)
        if n == 7 and reg == region and lunes.year in anios and dom.year in anios:
            num += abs(p[metodo] - pm)
            den += pm
    return 100 * num / den


def cuenta(w):
    sel, test = {2017, 2018, 2019}, set(range(2020, 2026))
    medias = {c: sum(mae(w, c, r, sel) for r in COMUNIDADES) / 5 for c in CAND}
    fin = sorted(["NACIONAL", "CLIMA", "ALTURA", "PARECIDAS"], key=lambda c: medias[c])[0]
    ad = {}
    for r in ("MU", "CLM", "CV"):
        anios = [a for a in sorted(test) if _mae_anio(w, "LOCAL", r, a, test) < _mae_anio(w, "M_AE", r, a, test)]
        d2 = mae(w, "LOCAL", r, test) - mae(w, "M_AE", r, test)
        d3 = mae(w, "MEZCLA_LOCAL", r, test) - mae(w, "MEZCLA_M_AE", r, test)
        ad[r] = {"d2": d2, "anios_mejor": len(anios), "d3": d3, "S2": d2 < 0 and len(anios) >= 4, "S3": d3 <= -0.2}
    return medias, fin, ad


def _mae_anio(w, metodo, region, anio, periodo):
    num = den = 0.0
    for (_, lunes), (reg, n, pm, p) in w.items():
        if n == 7 and reg == region and lunes.year == anio and (lunes + timedelta(days=6)).year in periodo:
            num += abs(p[metodo] - pm)
            den += pm
    return 100 * num / den


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--res", type=Path, default=HERE / "results")
    a = ap.parse_args(argv)
    medias, fin, ad = cuenta(semanas(a.work / "pred.csv.gz"))
    pub = json.loads((a.res / "interpretation.json").read_text(encoding="utf-8"))
    dif = [abs(medias[c] - pub["error_medio_5_comunidades_2017_2019"][c]) for c in CAND]
    dif += [abs(ad[r]["d2"] - pub["adenda_1"][r]["LOCAL_menos_M_AE_2020_2025_pts"]) for r in ad]
    dif += [abs(ad[r]["d3"] - pub["adenda_1"][r]["mezcla_LOCAL_menos_mezcla_M_AE_pts"]) for r in ad]
    coincide = bool(max(dif) < 1e-3 and fin == pub["finalista"]
                    and all(ad[r][s] == pub["adenda_1"][r][s] for r in ad for s in ("S2", "S3")))
    out = {"coincide": coincide, "dif_max_pts": max(dif), "finalista": fin, "medias": medias, "adenda_1": ad}
    (a.res / "segunda_cuenta.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"coincide": coincide, "dif_max_pts": max(dif), "finalista": fin}))
    if not coincide:
        raise SystemExit("la segunda cuenta no coincide")


if __name__ == "__main__":
    main()
