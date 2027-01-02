"""Control del 05.3 (AVISO_WEB.md, punto 3): la lluvia que sirve la web en Andalucia y Extremadura es la del estudio.

    PYTHONPATH=src python prototipo_web/comprobar_lluvia_peninsula.py              # 2020-01 a 2026-10, 3-5 minutos
    PYTHONPATH=src python prototipo_web/comprobar_lluvia_peninsula.py --desde 2025-11-01 --hasta 2025-11-30

En las 126 estaciones evaluadas, dia a dia, compara la funcion de la web (lluvia.lluvia_dia, con sus posiciones y su
limite de 50 km) con calculo.fuentes del estudio, las dos sin la propia estacion ni los pluviometros a menos de 2 km:
R4 (SIAR + AEMET) y R2 (solo SIAR, lo que ensena la web si AEMET no responde). Con el periodo completo rehace ademas el
error semanal publicado. No escribe nada: la cifra que se publica es la del estudio.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MAX_DIF = 1e-6             # mm


def _load(key, path):
    spec = importlib.util.spec_from_file_location(key, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def main(desde="2020-01-01", hasta="2026-10-31"):
    E = _load("estudio053_run", ROOT / "studies/05_3_lluvia_peninsula/run.py")
    L = _load("prototipo_lluvia", HERE / "lluvia.py")
    C = E.C
    x = E.leer(E.Rutas())
    siar = E.D.limpiar(x["siar"], E.D.meses_sospechosos(x["siar"], x["spos"])[0])
    sel = (siar.index >= desde) & (siar.index <= hasta)
    siar, aem, om = siar[sel], x["aem"][sel], x["om"][sel]
    est, _ = C.fuentes(x["ev"], siar, x["spos"], aem, x["apos"], om)

    ps, pa = L.posiciones_siar_peninsula(), L.posiciones_aemet_peninsula()       # las de la web
    assert not set(siar) - set(ps), "pluviometros SIAR del estudio sin posicion en la web"
    dic = lambda t: [{k: v for k, v in r.items() if v == v} for r in t.to_dict("records")]  # noqa: E731
    sd, ad = dic(siar), dic(aem)
    d = est.copy()
    for st, p in x["ev"].items():
        cs, ca = L.cercanos(*p, ps, L.RADIO_KM_PEN), L.cercanos(*p, pa, L.RADIO_KM_PEN)
        excl = {st} | {k for q in (cs, ca) for k, v in q.items() if L.I.km(*p, *v) < C.EXCL_KM}
        for col, aemet in (("R4", True), ("R2", False)):
            d.loc[d.station_code == st, f"{col}_web"] = [
                np.nan if (v := L.lluvia_dia(*p, sd[i], ad[i] if aemet else {}, cs, ca, None, excl, L.RADIO_KM_PEN)[0]) is None else v
                for i in range(len(sd))]
    out = {"desde": desde, "hasta": hasta, "estaciones": len(x["ev"]), "dias_estacion": len(d), "aemet": len(pa)}
    for c in ("R4", "R2"):
        assert (d[c].isna() == d[f"{c}_web"].isna()).all(), f"{c}: dias con dato distintos"
        out[f"diferencia_diaria_maxima_{c}"] = float((d[c] - d[f"{c}_web"]).abs().max())
        assert out[f"diferencia_diaria_maxima_{c}"] <= MAX_DIF, c
    if desde <= "2020-01-01" and hasta >= "2025-12-31":
        viernes_a_domingo = (est.date.map(lambda s: date.fromisoformat(s).weekday()) >= 4)
        w = d.assign(R4=d.R4_web, R2=d.R2_web, R4_lunes=d.R2_web.where(viernes_a_domingo, d.R4_web))
        t = C.tabla(C.periodo(C.semanas(w), C.TEST)).set_index("fuente").mae
        out["MAE_semanal_2020_2025"] = {k: round(float(v), 3) for k, v in t.items()}
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--desde", default="2020-01-01")
    ap.add_argument("--hasta", default="2026-10-31")
    a = ap.parse_args()
    np.seterr(all="ignore")
    main(a.desde, a.hasta)
