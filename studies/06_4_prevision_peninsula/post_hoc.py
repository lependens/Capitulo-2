"""Estudio 06.4, fase A: analisis POST HOC (declarado el 2026-12-28, DESPUES de ver el veredicto). Exploratorio: no
cambia H64_1-H64_3 ni lo que se sirve.

Pregunta: la CLIMA prerregistrada usa la PM 2004-2019 de la propia estacion; HGB_PL y RAW_AHC no la ven. Donde no hay
estacion esa climatologia no existe. Se repite la comparacion con la climatologia que si habria: la IDW (potencia 2) de
las climatologias de las estaciones de los otros nueve grupos, la misma informacion que tienen los modelos.

    python post_hoc.py --datos DIR      (tras fase_a.py calcular)
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("estudio064_fase_a", HERE / "fase_a.py")
A = importlib.util.module_from_spec(spec)
sys.modules["estudio064_fase_a"] = A
spec.loader.exec_module(A)


def clima_sin_grupo(te, pmw):
    st, d = A.estaciones(), A.distancias()
    c = pd.DataFrame({s: A.r4.climatology(pmw, [s], window=7) for s in st.index})
    red = {}
    for s in st.index:
        otras = [t for t in st.index if st.grupo[t] != st.grupo[s]]
        w = np.array([1 / d[(s, t)] ** 2 for t in otras])
        red[s] = (c[otras] * w).sum(axis=1) / w.sum()
    red = pd.DataFrame(red)
    doy = pd.to_datetime(te.date).dt.dayofyear
    return red.to_numpy()[red.index.get_indexer(doy), red.columns.get_indexer(te.station_code)]


def main(datos, res=HERE / "results/fase_a"):
    te = pd.read_csv(res / "predictions.csv.gz")
    te["CLIMA_RED"] = clima_sin_grupo(te, A.cargar_pm(datos))
    m = ["CLIMA", "CLIMA_RED", "RAW_AHC", "HGB_PL"]
    w = A.est.semanas(te, m)
    ep = pd.concat([A.est.tabla_semanal(w, m)] + [A.est.tabla_semanal(x, m, k) for k, x in w.groupby("estacion_anio")])
    out = {"declaracion": "POST HOC, exploratorio (2026-12-28, tras ver el veredicto); no cambia nada",
           "comparaciones": [A.est.comparar(w, a, b) for a, b in (("HGB_PL", "CLIMA_RED"), ("RAW_AHC", "CLIMA_RED"),
                                                                  ("CLIMA_RED", "CLIMA"))],
           "mae_semanal_pct": ep.pivot(index="ambito", columns="metodo", values="mae_pct").round(3).to_dict("index")}
    (res / "post_hoc.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", required=True)
    print(json.dumps(main(ap.parse_args().datos), indent=1, ensure_ascii=False))
