"""Estudio 06.4, fase A: comprobacion del director (2026-12-28). POST HOC y exploratoria; no cambia ningun veredicto.

Rehace desde results/fase_a/predictions.csv.gz, sin el codigo del estudio, el error semanal y mide dos climatologias que
si tendria una finca sin estacion: la interpolada de las otras 125 (IDW, potencia 2) y la de la estacion mas cercana,
que es la que ensenia la web en la fila «Media historica».

    python studies/06_4_prevision_peninsula/revision_director.py     # escribe results/fase_a/revision_director.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results/fase_a"


def main():
    d = pd.read_csv(RES / "predictions.csv.gz")
    est = pd.read_csv(HERE / "data/estaciones_064.csv").set_index("station_code")
    d["doy"] = pd.to_datetime(d.date).dt.dayofyear
    v = d.pivot_table(index="doy", columns="station_code", values="CLIMA", aggfunc="first").reindex(columns=est.index)
    la, lo = np.radians(est.latitude_deg.to_numpy()), np.radians(est.longitude_deg_derived.to_numpy())
    a = np.sin((la[:, None] - la) / 2) ** 2 + np.cos(la[:, None]) * np.cos(la) * np.sin((lo[:, None] - lo) / 2) ** 2
    km = 2 * 6371 * np.arcsin(np.sqrt(a))
    np.fill_diagonal(km, np.inf)
    w = 1 / np.maximum(km, .1) ** 2
    hay = v.notna().to_numpy()
    idw = v.fillna(0).to_numpy() @ w.T / (hay @ w.T)
    i, j = v.index.get_indexer(d.doy), v.columns.get_indexer(d.station_code)
    d["CLIMA_IDW"] = idw[i, j]
    d["CLIMA_VECINA"] = v.to_numpy()[:, km.argmin(1)][i, j]
    d["CLIMA_VECINA"] = d.CLIMA_VECINA.fillna(d.CLIMA_IDW)
    m = ["CLIMA", "CLIMA_IDW", "CLIMA_VECINA", "RAW_AHC", "HGB_PL"]
    g = d.groupby(["station_code", "issue_date"])
    s = g[["pm"] + m].sum()[g.size() == 7].reset_index()
    e = s[m].sub(s.pm, axis=0).abs()
    rng = np.random.default_rng(20261126)

    def ic(x, y):
        t = pd.DataFrame({"k": s.station_code, "d": e[x] - e[y], "p": s.pm}).groupby("k")[["d", "p"]].sum().to_numpy()
        q = t[rng.integers(0, len(t), (2000, len(t)))].sum(1)
        return {"delta_pts": round(100 * (e[x] - e[y]).mean() / s.pm.mean(), 2),
                "ic95_estaciones": np.percentile(100 * q[:, 0] / q[:, 1], [2.5, 97.5]).round(2).tolist()}

    out = {"declaracion": "POST HOC, exploratorio; no cambia ningun veredicto", "semanas": len(s),
           "km_a_la_vecina_mediana": round(float(np.median(km.min(1))), 1),
           "mae_semanal_pct": {k: round(100 * e[k].mean() / s.pm.mean(), 2) for k in m},
           "comparaciones": {f"{x} - {y}": ic(x, y) for x in ("RAW_AHC", "HGB_PL") for y in ("CLIMA_IDW", "CLIMA_VECINA")}}
    (RES / "revision_director.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
