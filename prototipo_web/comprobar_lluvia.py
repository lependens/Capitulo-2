"""Comprueba que lluvia.py reproduce R4 y R2 del 05.2 en las 9 estaciones, sin la propia ni los AEMET a < 2 km.

    PYTHONPATH=src python prototipo_web/comprobar_lluvia.py     # ~1 min

Usa los datos y las reglas del estudio (studies/05_2_lluvia_sin_estacion/run.py) y la funcion que sirve la web
(lluvia.lluvia_dia), dia a dia. Compara con results/rain_daily_052.csv.gz (3 decimales) y rehace el MAE semanal.
Ademas da el error de la mezcla que ve el usuario un lunes: AEMET solo de lunes a jueves, viernes a domingo solo SIAR.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def _load(key, path):
    spec = importlib.util.spec_from_file_location(key, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def main():
    E = _load("estudio052_run", ROOT / "studies/05_2_lluvia_sin_estacion/run.py")
    L = _load("prototipo_lluvia", HERE / "lluvia.py")
    cal = E.calendar()
    pos = E.siar_positions()
    siar = E.load_siar(cal)
    aem, apos = E.load_aemet(cal)
    assert L.posiciones_aemet() == apos
    pub = pd.read_csv(E.RESULTS / "rain_daily_052.csv.gz")
    dic = lambda t: [{k: v for k, v in r.items() if v == v} for r in t.to_dict("records")]  # noqa: E731
    sd, ad = dic(siar), dic(aem)
    dow = pd.to_datetime(pd.Series(cal)).dt.weekday.to_numpy()
    partes, out = [], {}
    for st in sorted(pos):
        excl = {st} | {a for a in apos if E.L.haversine(pos[st], apos[a]) < E.EXCL_KM}
        g = pub[pub.station_code == st].set_index("date").reindex(cal)
        r = pd.DataFrame({"station_code": st, "date": cal, "en_cohorte": g.en_cohorte.to_numpy(), "verdad": g.verdad.to_numpy(),
                          "R0": g.R0.to_numpy(), "R4_pub": g.R4.to_numpy(), "R2_pub": g.R2.to_numpy()})
        idw = lambda i, a: L.I.idw(*pos[st], {k: v for k, v in {**sd[i], **a}.items() if k not in excl}, {**pos, **apos})  # noqa: E731,B023
        # la regla de Menorca no es de R4: aqui se compara la IDW pura; «web» lleva la funcion completa
        r["R4"] = [idw(i, ad[i]) for i in range(len(cal))]
        r["R2"] = [idw(i, {}) for i in range(len(cal))]
        web = [L.lluvia_dia(*pos[st], sd[i], ad[i], pos, apos, r.R0[i] if r.R0[i] == r.R0[i] else None, excl) for i in range(len(cal))]
        r["web"] = [v for v, _ in web]
        lunes = [L.lluvia_dia(*pos[st], sd[i], ad[i] if dow[i] <= 3 else {}, pos, apos, r.R0[i] if r.R0[i] == r.R0[i] else None, excl)
                 for i in range(len(cal))]
        r["web_lunes"] = [v for v, _ in lunes]
        solo = [L.lluvia_dia(*pos[st], sd[i], {}, pos, apos, r.R0[i] if r.R0[i] == r.R0[i] else None, excl) for i in range(len(cal))]
        r["web_solo_siar"] = [v for v, _ in solo]
        partes.append(r)
    d = pd.concat(partes, ignore_index=True)
    d["en_cohorte"] = d.en_cohorte.astype(bool)
    for c in ("R4", "R2"):
        d[c] = d[c].astype(float)
        assert (d[c].isna() == d[c + "_pub"].isna()).all(), c
        out[f"diferencia_diaria_maxima_{c}"] = float((d[c] - d[c + "_pub"]).abs().max())
    for c in ("web", "web_lunes", "web_solo_siar"):
        d[c] = d[c].astype(float)
    src = ["R0", "R2", "R4", "web", "web_lunes", "web_solo_siar"]
    w = E.weekly(d, src)
    w = w[(w.year >= 2020) & (w.year <= 2025)]
    e = w[src].sub(w.verdad, axis=0).abs()
    out["semanas"] = len(w)
    out["MAE_semanal_2020_2025"] = {s: round(float(e[s].mean()), 3) for s in src}
    out["por_estacion"] = {st: {s: round(float(x[s].mean()), 2) for s in src} for st, x in e.groupby(w.station_code)}
    print(json.dumps(out, indent=1))
    assert out["diferencia_diaria_maxima_R4"] <= 0.00051 and out["diferencia_diaria_maxima_R2"] <= 0.00051
    return out


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
