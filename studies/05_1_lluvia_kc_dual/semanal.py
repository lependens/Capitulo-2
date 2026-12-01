"""Estudio 05.1: error de la ET0 acumulada en 7 dias y en el mes (descriptivo, config/thresholds_v5_1.json -> weekly).

Fuentes: las del 05 en 2020-2025 (03.2 y 03.3) y las del 03.5 en 2026. Referencia: PM_FAO56_V1 de la estacion.
- Semana: lunes-domingo completa (los 7 dias en la cohorte, sin relleno).
- Mes: natural completo (todos sus dias en la cohorte). 2026 llega al 31 de octubre.
Metricas por fuente: n, suma media de la PM, sesgo (mm), RMSE (mm), MAE (mm), RMSE relativo = RMSE / suma media de la
PM (%), error relativo absoluto medio = media de |suma_fuente / suma_PM - 1| (%), y el RMSE diario para comparar.

Uso:
    python studies/05_1_lluvia_kc_dual/semanal.py     # results/error_semanal_mensual.csv
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "studies/05_balance_hidrico"))
import balance as B  # noqa: E402

PRED_2026 = ROOT / "studies/03_5_confirmacion_2026/results/predictions_2026.csv.gz"
RESULTS = HERE / "results"
META_2026 = {"fold", "scheme", "station_code", "date", "pm", "d1_km", "n_pool", "n_pool_ayer", "en_cohorte"}


def daily_2020_2025():
    p2 = pd.read_csv(B.PRED_032)
    p3 = pd.read_csv(B.PRED_033, usecols=["fold", "station_code", "date", "media_fija", "residuo_IDW"])
    d = p2.merge(p3, on=["fold", "station_code", "date"], how="left", validate="one_to_one")
    d["media_S0"] = d["media_fija"]
    d["media_S2"] = 0.5 * d["S2|HGB"] + 0.5 * d["PM_IDW_estaciones_entrenamiento_mismo_dia"]
    src = [s for s in B.SOURCES if s != "PM"]
    d = d[d["pm"].notna()]
    return d[["scheme", "fold", "station_code", "date", "pm"] + src], src


def daily_2026():
    d = pd.read_csv(PRED_2026)
    d = d[d["en_cohorte"].astype(bool) & d["pm"].notna()]
    src = [c for c in d.columns if c not in META_2026]
    return d[["scheme", "fold", "station_code", "date", "pm"] + src], src


def aggregate(d, src, period):
    """Sumas por estacion y semana (lunes) o mes, solo periodos completos y con todas las fuentes."""
    t = pd.to_datetime(d["date"])
    if period == "semana":
        key = (t - pd.to_timedelta(t.dt.weekday, unit="D")).dt.strftime("%Y-%m-%d")
        need = pd.Series(7, index=d.index)
    else:
        key = t.dt.strftime("%Y-%m")
        need = t.dt.days_in_month
    d = d.assign(_k=key.values, _need=need.values)
    d = d.dropna(subset=["pm"] + src)
    g = d.groupby(["scheme", "fold", "station_code", "_k"])
    s = g[["pm"] + src].sum()
    s["n_dias"] = g.size()
    s["need"] = g["_need"].first()
    s = s[s.n_dias == s.need].drop(columns=["n_dias", "need"]).reset_index().rename(columns={"_k": "periodo"})
    if period == "semana":  # la semana tiene que caer entera dentro del anio del estudio (la cohorte ya lo asegura)
        pass
    return s


def metrics(s, d_daily, src, label, period):
    rows = []
    for (scheme), g in s.groupby("scheme"):
        dd = d_daily[d_daily.scheme == scheme]
        for c in src:
            err = g[c] - g["pm"]
            rows.append({
                "datos": label, "scheme": scheme, "periodo": period, "fuente": c, "n": len(g),
                "n_estaciones": g.station_code.nunique(), "suma_media_pm_mm": g["pm"].mean(),
                "sesgo_mm": err.mean(), "rmse_mm": float(np.sqrt((err ** 2).mean())), "mae_mm": err.abs().mean(),
                "rmse_rel_pct": 100 * float(np.sqrt((err ** 2).mean())) / g["pm"].mean(),
                "error_rel_abs_medio_pct": 100 * (g[c] / g["pm"] - 1).abs().mean(),
                "sesgo_rel_pct": 100 * err.mean() / g["pm"].mean(),
                "rmse_diario_mm": float(np.sqrt(((dd[c] - dd["pm"]) ** 2).mean())),
            })
    return rows


def run():
    rows = []
    for label, (d, src) in (("2020-2025", daily_2020_2025()), ("2026", daily_2026())):
        for period in ("semana", "mes"):
            rows += metrics(aggregate(d, src, period), d.dropna(subset=["pm"] + src), src, label, period)
    out = pd.DataFrame(rows)
    RESULTS.mkdir(parents=True, exist_ok=True)
    out.to_csv(RESULTS / "error_semanal_mensual.csv", index=False, float_format="%.4f")
    print(out[(out.scheme == "F1_loso") & (out.periodo == "semana")][["datos", "fuente", "n", "rmse_mm", "rmse_rel_pct"]]
          .to_string(index=False))
    return out


if __name__ == "__main__":
    run()
