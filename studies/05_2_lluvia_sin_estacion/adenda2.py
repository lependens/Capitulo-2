"""Adenda 2 del 05.2 (config/thresholds_v5_2_2.json, post hoc): R8b = R6a si hay dato ese dia; si no, R4.

Usa build_sources de run.py sin cambios (R6a y R4 son los del estudio). Escribe results/adenda2_*.
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("run_052", HERE / "run.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
RES = HERE / "results"
SRC = ["R0", "R2", "R4", "R8b"]


def combine(r6a, r4):
    return r6a.where(r6a.notna(), r4)


def balance(d, srcs):
    """balance_runs del 05.2 con las fuentes srcs y sin limite de dias rellenos (ninguna tiene huecos)."""
    old = M.SOURCES
    M.SOURCES = srcs
    try:
        _, crops, soils = M.B.load_config()
        return M.balance_runs(d[["station_code", "date", "en_cohorte", "verdad"] + srcs], M.et0_tables(), crops, soils)
    finally:
        M.SOURCES = old


def riego_vs(u, a, b, y0, y1):
    """Mejora de a frente a b (puntos de error de riego), reutilizando riego_pairs con b en el papel de R0."""
    x = u[u.rain.isin([a, b])].copy()
    x["rain"] = x.rain.map({b: "R0", a: a})
    p = M.riego_pairs(x, ["R0", a], y0, y1).rename(columns={"mae_pct_R0": "mae_pct_base"})
    return p.assign(base=b, periodo=f"{y0}-{y1}")


def main():
    # series con toda la precision: el balance riega por umbral y el redondeo del CSV publicado cambia algun riego
    d, _ = M.build_sources(M.calendar())
    d["R8b"] = combine(d.R6a, d.R4)
    assert d[SRC].notna().all().all()
    w = M.weekly(d, SRC)
    u = balance(d, SRC)
    # control: R0 y R4 reproducen el balance ya publicado
    k = ["station_code", "year", "rain", "crop", "soil"]
    c = u.merge(pd.read_csv(RES / "units_052.csv.gz"), on=k, suffixes=("", "_pub"))
    ctrl = float((c.R - c.R_pub).abs().max())
    assert len(c) and ctrl < 1e-3, f"R0, R2 o R4 no reproducen el balance publicado: {ctrl} mm"
    pares = pd.concat([riego_vs(u, "R8b", b, y0, y1) for b in ("R0", "R4") for y0, y1 in
                       ((2023, 2025), (2020, 2025), (2026, 2026))], ignore_index=True)
    pares.to_csv(RES / "adenda2_riego.csv", index=False, float_format="%.3f")
    u[u.rain == "R8b"].to_csv(RES / "adenda2_units.csv.gz", index=False, compression="gzip", float_format="%.4f")
    fr = d.assign(year=d.date.str[:4], radar=d.R6a.notna()).pivot_table(index="station_code", columns="year", values="radar")
    fr.to_csv(RES / "adenda2_fraccion_radar.csv", float_format="%.3f")
    h = pares[(pares.base == "R0") & (pares.periodo == "2023-2025") & (pares.soil == M.SOIL)]
    n_ok = int((h.mejora_puntos >= 2.0).sum())
    out = {"adenda": "5.2.2 (post hoc)", "control_max_dif_R_mm": ctrl,
           "H52_3b": {"n_unidades": int(h.n.min()), "mejora_puntos_por_cultivo": dict(zip(h.crop, h.mejora_puntos)),
                      "ic95": {r.crop: [r.ic_lo, r.ic_hi] for r in h.itertuples()},
                      "cultivos_con_mejora_>=2": n_ok, "cumple": bool(n_ok >= 4)},
           "semanal": [M.paired(w, "R8b", b, y0, y1) for b in ("R0", "R2", "R4")
                       for y0, y1 in ((2020, 2025), (2023, 2025), (2026, 2026))],
           "fraccion_radar": {"2023-2025": float(fr[["2023", "2024", "2025"]].to_numpy().mean()),
                              "2026": float(fr["2026"].mean())}}
    (RES / "adenda2.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out, pares, fr


if __name__ == "__main__":
    o, p, f = main()
    print(json.dumps(o, ensure_ascii=False, indent=1))
    print(p.round(2).to_string())
    print(f.round(2).to_string())
