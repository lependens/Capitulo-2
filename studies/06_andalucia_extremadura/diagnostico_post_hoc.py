"""Estudio 06: diagnostico POST HOC declarado el 2026-12-10 (motivo: revision del director, README); no cambia ninguna
regla ni veredicto.

1. Error de HGB-S0 por anio y por mes (TEST 2020-2025, cohorte r = 0) en AL12, GR10, J04 y J01, junto a Open-Meteo
   crudo, IDW y HGB-S0 sin altitud. Pregunta: el fallo dura todo el periodo o es un tramo.
3. J01 (Huesa): PM de la referencia (ET0_PM_FAO56_V1) frente a EtPMon de SIAR, y que variable dispara la PM en los
   dias con ET0 > 12 mm/dia: entradas de SIAR de esos dias frente a su climatologia (mismo mes, resto de dias de J01)
   y frente a la vecina mas cercana el mismo dia.

    python studies/06_andalucia_extremadura/diagnostico_post_hoc.py --pred predictions.csv.gz --pm DIR_PM

DIR_PM: carpeta con reference_ae.csv y siar_inputs_ae.csv (.gz valen), los de la release datos-06.
Salida: results/diagnostico_post_hoc.json y results/diagnostico_mensual.csv.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
ST = ["AL12", "GR10", "J04", "J01"]
METHODS = ["HGB_S0", "OM_crudo", "IDW", "HGB_S0_SIN_ALT"]
VARS = ["TempMax", "TempMin", "TempMedia", "HumedadMax", "HumedadMin", "HumedadMedia", "VelViento", "Radiacion"]
HIGH_ET0 = 12.0


def _read(d, name):
    for p in (Path(d) / name, Path(d) / (name + ".gz")):
        if p.exists():
            return pd.read_csv(p)
    raise FileNotFoundError(Path(d) / name)


def rmse(e):
    e = np.asarray(e, float)
    return math.sqrt(float(np.mean(e ** 2))) if len(e) else float("nan")


def by_period(p):
    rows = []
    for (s, key, val), g in pd.concat([
            p.assign(k="anio", v=p.date.str[:4]), p.assign(k="mes", v=p.date.str[:7])]).groupby(["station_code", "k", "v"]):
        r = {"station_code": s, "escala": key, "periodo": val, "n": len(g)}
        for m in METHODS:
            r[f"rmse_{m}"] = rmse(g[m] - g.pm)
            r[f"sesgo_{m}"] = float((g[m] - g.pm).mean())
        rows.append(r)
    return pd.DataFrame(rows)


def persistence(tab):
    """Por estacion: en cuantos anios y meses HGB-S0 es peor que Open-Meteo crudo y su sesgo por anio."""
    out = {}
    for s, g in tab.groupby("station_code"):
        y = g[g.escala == "anio"]
        m = g[(g.escala == "mes") & (g.n >= 20)]
        out[s] = {"sesgo_HGB_S0_por_anio": dict(zip(y.periodo, y.sesgo_HGB_S0.round(3))),
                  "rmse_HGB_S0_por_anio": dict(zip(y.periodo, y.rmse_HGB_S0.round(3))),
                  "rmse_OM_crudo_por_anio": dict(zip(y.periodo, y.rmse_OM_crudo.round(3))),
                  "anios_HGB_peor_que_OM": int((y.rmse_HGB_S0 > y.rmse_OM_crudo).sum()), "anios": int(len(y)),
                  "meses_HGB_peor_que_OM": int((m.rmse_HGB_S0 > m.rmse_OM_crudo).sum()), "meses": int(len(m)),
                  "meses_sesgo_HGB_mayor_0_5": int((m.sesgo_HGB_S0 > 0.5).sum())}
    return out


def j01(ref, inp, cat):
    r = ref[ref.station_code == "J01"].merge(inp[inp.station_code == "J01"], on=["station_code", "date"])
    r = r[r.ET0_PM_FAO56_V1.notna()]
    both = r[r.EtPMon.notna()]
    diff = both.ET0_PM_FAO56_V1 - both.EtPMon
    out = {"dias": int(len(r)),
           "pm_frente_a_EtPMon": {"n": int(len(both)), "sesgo": float(diff.mean()), "rmse": rmse(diff),
                                  "max_abs": float(diff.abs().max()), "corr": float(both.ET0_PM_FAO56_V1.corr(both.EtPMon))}}
    hi = r[r.ET0_PM_FAO56_V1 > HIGH_ET0].copy()
    out["dias_pm_mayor_12"] = int(len(hi))
    out["dias_EtPMon_mayor_12"] = int((r.EtPMon > HIGH_ET0).sum())
    out["dias_pm_mayor_12_por_anio"] = hi.date.str[:4].value_counts().sort_index().to_dict()
    out["dias_pm_mayor_12_por_mes"] = hi.date.str[5:7].value_counts().sort_index().to_dict()
    # climatologia de J01: mismo mes, dias sin ET0 > 12
    r["mes"] = r.date.str[5:7]
    clim = r[r.ET0_PM_FAO56_V1 <= HIGH_ET0].groupby("mes")[VARS].median()
    hi["mes"] = hi.date.str[5:7]
    z = {}
    for v in VARS:
        base = hi.mes.map(clim[v])
        z[v] = {"mediana_dias_altos": float(hi[v].median()), "mediana_climatologia_mismo_mes": float(base.median()),
                "diferencia_mediana": float((hi[v] - base).median())}
    out["variables_dias_altos_frente_a_climatologia"] = z
    # vecina mas cercana del catalogo el mismo dia
    c = cat.set_index("station_code")
    la, lo = math.radians(c.loc["J01", "latitude_deg"]), math.radians(c.loc["J01", "longitude_deg_derived"])
    d = {}
    for s, row in c.iterrows():
        if s == "J01" or s not in set(inp.station_code):
            continue
        p2, l2 = math.radians(row.latitude_deg), math.radians(row.longitude_deg_derived)
        d[s] = 6371 * 2 * math.asin(math.sqrt(math.sin((p2 - la) / 2) ** 2 + math.cos(la) * math.cos(p2)
                                              * math.sin((l2 - lo) / 2) ** 2))
    near = min(d, key=d.get)
    nb = hi[["date"] + VARS].merge(inp[inp.station_code == near][["date"] + VARS], on="date", suffixes=("", "_vec"))
    out["vecina"] = {"codigo": near, "km": round(d[near], 1), "dias_comunes": int(len(nb)),
                     "diferencia_mediana_J01_menos_vecina": {v: float((nb[v] - nb[f"{v}_vec"]).median()) for v in VARS}}
    allc = inp[inp.station_code == "J01"][["date"] + VARS].merge(inp[inp.station_code == near][["date"] + VARS],
                                                               on="date", suffixes=("", "_vec"))
    out["vecina"]["todo_el_periodo_medias"] = {
        v: {"J01": float(allc[v].mean()), near: float(allc[f"{v}_vec"].mean())} for v in VARS}
    out["vecina"]["viento_medio_por_anio"] = {
        y: {"J01": round(float(g.VelViento.mean()), 2), near: round(float(g.VelViento_vec.mean()), 2)}
        for y, g in allc.groupby(allc.date.str[:4])}
    pr = ref[ref.station_code.isin(["J01", near])].pivot(index="date", columns="station_code", values="ET0_PM_FAO56_V1")
    out["vecina"]["pm_media_todo_el_periodo"] = {c: float(pr[c].mean()) for c in pr.columns}
    pmn = ref[(ref.station_code == near)].set_index("date").ET0_PM_FAO56_V1
    out["vecina"]["pm_vecina_mediana_dias_altos"] = float(pmn.reindex(hi.date).median())
    out["pm_J01_mediana_dias_altos"] = float(hi.ET0_PM_FAO56_V1.median())
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True)
    ap.add_argument("--pm", required=True)
    a = ap.parse_args(argv)
    p = pd.read_csv(a.pred)
    p = p[(p.r == 0) & (p.period == "TEST") & p.core.astype(bool) & p.station_code.isin(ST)]
    p = p[np.isfinite(p[METHODS]).all(axis=1)]
    tab = by_period(p)
    RES.mkdir(exist_ok=True)
    tab.to_csv(RES / "diagnostico_mensual.csv", index=False, float_format="%.4f")
    ref, inp = _read(a.pm, "reference_ae.csv"), _read(a.pm, "siar_inputs_ae.csv")
    cat = pd.read_csv(HERE / "data/catalogo_descarga.csv")
    out = {"declaracion": "post hoc (2026-12-10, motivo: revision del director); no cambia ninguna regla",
           "1_por_anio_y_mes": persistence(tab), "3_J01": j01(ref, inp, cat)}
    (RES / "diagnostico_post_hoc.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
