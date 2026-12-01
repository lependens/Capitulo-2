"""Estudio 03.4, parte informativa: AgERA5 crudo frente a PM_FAO56_V1 y frente a Open-Meteo crudo (como el estudio 01).

Fuente: AgERA5 v2.0, Copernicus Climate Change Service (C3S), CDS `sis-agrometeorological-indicators-timeseries`,
CC-BY 4.0, DOI 10.24381/f9c1f09d (data/processed/agera5.csv, construido con tools/fetch_agera5.py desde data/raw/agera5).

Que calcula (nada de esto decide el veredicto; config/thresholds_v3_4.json -> hypotheses.informativo):
1. ET0 cruda de AgERA5 y de Open-Meteo frente a PM, en los mismos dias: global, por estacion, por mes y por periodo
   (2004-2019, 2020-2025, 2026). En 2020-2025 tambien en la cohorte comun de V2 (common_core == 1, la del 03.2) con
   la diferencia pareada AgERA5 - Open-Meteo e IC 95 % por bootstrap de bloques estacion-anio (pieza del 03.2).
2. Cada input de AgERA5 (y de Open-Meteo) frente al del sensor SIAR (2020-2025, cohorte del estudio 01: inputs completos).
   Humedad: AgERA5 da la presion de vapor media; para comparar, ea del sensor y de Open-Meteo con FAO-56 ec. 17.
3. Causa por variable: PM recalculada sustituyendo los inputs del sensor por los de AgERA5 (de uno en uno y todos).
   Control: con todos los inputs del sensor la PM recalculada debe reproducir PM_FAO56_V1 (|dif| media < 1e-3).
   Viento: AgERA5 da viento medio a 10 m -> 2 m con el factor FAO-56 (0,748), igual que el estudio 01.
   Humedad: el escenario "HR" usa la ea de AgERA5 directamente (en el estudio 01 se sustituian HRmax/HRmin).

Uso:
    PYTHONPATH=src python studies/03_4_agera5/informativo.py
Salida: studies/03_4_agera5/results/informativo/
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))

from openmeteo_et0.pm import WIND_10M_TO_2M  # noqa: E402


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


lc = _load("estudio03_2_loso_common", ROOT / "studies/03_2_loso_openmeteo_ml/loso_common.py")

OUT = HERE / "results" / "informativo"
AG = ROOT / "data/processed/agera5.csv"
CITE = "AgERA5 v2.0 (Copernicus C3S, CC-BY 4.0, DOI 10.24381/f9c1f09d)"
PERIODS = {"2004-2019": ("2004-01-01", "2019-12-31"), "2020-2025": ("2020-01-01", "2025-12-31"),
           "2026": ("2026-01-01", "2026-10-31")}


# ---------------------------------------------------------------- PM vectorizada (= openmeteo_et0.pm.et0_pm)
def e0(t):
    return 0.6108 * np.exp(17.27 * t / (t + 237.3))


def ea_from_rh(tmax, tmin, rhmax, rhmin):
    """FAO-56 ec. 17, como openmeteo_et0.pm."""
    return (e0(tmin) * rhmax / 100 + e0(tmax) * rhmin / 100) / 2


def et0_pm_ea(tmax, tmin, ea, u2, rs, lat, alt, doy):
    """Misma formula que openmeteo_et0.pm.et0_pm, pero recibiendo ea (kPa); vectorizada."""
    tmean = (tmax + tmin) / 2
    es = (e0(tmax) + e0(tmin)) / 2
    delta = 4098 * e0(tmean) / (tmean + 237.3) ** 2
    gamma = 0.000665 * 101.3 * ((293 - 0.0065 * alt) / 293) ** 5.26
    phi = np.radians(lat)
    dr = 1 + 0.033 * np.cos(2 * np.pi * doy / 365)
    dl = 0.409 * np.sin(2 * np.pi * doy / 365 - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(dl), -1, 1))
    ra = 24 * 60 / np.pi * 0.0820 * dr * (ws * np.sin(phi) * np.sin(dl) + np.cos(phi) * np.cos(dl) * np.sin(ws))
    rso = (0.75 + 2e-5 * alt) * ra
    ratio = np.where(rso > 0, np.minimum(rs / np.where(rso > 0, rso, 1), 1.0), 0.0)
    rnl = 4.903e-9 * (((tmax + 273.16) ** 4 + (tmin + 273.16) ** 4) / 2) * \
        (0.34 - 0.14 * np.sqrt(np.maximum(ea, 0.0))) * (1.35 * ratio - 0.35)
    rn = 0.77 * rs - rnl
    return (0.408 * delta * rn + gamma * 900 / (tmean + 273) * u2 * (es - ea)) / (delta + gamma * (1 + 0.34 * u2))


# ---------------------------------------------------------------- datos
def panel():
    """PM, inputs SIAR, Open-Meteo y AgERA5 por estacion-dia (2004-2026), con common_core de V2 en 2020-2025."""
    ref = pd.concat([pd.read_csv(ROOT / f"data/reference/reference_{p}.csv")
                     for p in ("2004_2019", "2020_2025", "2026")])
    inp = pd.concat([pd.read_csv(ROOT / f"data/reference/siar_inputs_{p}.csv")
                     for p in ("2004_2019", "2020_2025", "2026")]).drop(columns=["quality_status"])
    om = pd.read_csv(ROOT / "data/processed/openmeteo_archive.csv").drop(columns=["product", "fetched_at_utc"])
    ag = pd.read_csv(AG).drop(columns=["fetched_at_utc"])
    df = ref[ref.station_code.isin(lc.STATIONS)].merge(inp, on=["station_code", "date"], how="left",
                                                        validate="one_to_one")
    df = df.merge(om, on=["station_code", "date"], how="left", validate="one_to_one")
    df = df.merge(ag, on=["station_code", "date"], how="left", validate="one_to_one")
    st = lc.load_stations()
    df["lat"] = df.station_code.map(st.latitude_deg)
    df["alt"] = df.station_code.map(st.altitude_m).astype(float)
    df["doy"] = pd.to_datetime(df.date).dt.dayofyear
    df["month"] = df.date.str[5:7]
    pm = df["ET0_PM_FAO56_V1"]
    df["target_ok"] = pm.notna() & np.isfinite(pm) & (pm >= 0)
    v2 = pd.read_csv(ROOT / "data/v2/et0_v2_annual_2020_2025.csv")[["station_id", "date", "common_core"]]
    df = df.merge(v2.rename(columns={"station_id": "station_code"}), on=["station_code", "date"], how="left")
    df["common_core"] = df["common_core"].fillna(0).astype(int)
    df["period"] = np.select([df.date <= "2019-12-31", df.date <= "2025-12-31"], ["2004-2019", "2020-2025"], "2026")
    return df.sort_values(["date", "station_code"]).reset_index(drop=True)


def m(pred, ref):
    return lc.metrics(pred, ref)


def by(df, col, pred_col, ref_col="ET0_PM_FAO56_V1"):
    rows = []
    for k, g in df.groupby(col):
        rows.append({col: k, **m(g[pred_col], g[ref_col])})
    return rows


# ---------------------------------------------------------------- 1) ET0 cruda
def et0_tables(df):
    base = df[df.target_ok & df.et0_ag_mm.notna() & df.et0_om_mm.notna()]
    rows = []
    for per, g in [("2004-2026", base), *[(p, base[base.period == p]) for p in PERIODS]]:
        for src, col in (("AgERA5", "et0_ag_mm"), ("Open-Meteo", "et0_om_mm")):
            rows.append({"periodo": per, "fuente": src, "cohorte": "dias con PM, AgERA5 y Open-Meteo",
                         **m(g[col], g.ET0_PM_FAO56_V1)})
    core = base[(base.period == "2020-2025") & (base.common_core == 1)]
    for src, col in (("AgERA5", "et0_ag_mm"), ("Open-Meteo", "et0_om_mm")):
        rows.append({"periodo": "2020-2025", "fuente": src, "cohorte": "common_core V2 (TEST del 03.2)",
                     **m(core[col], core.ET0_PM_FAO56_V1)})
    blocks, _ = lc.block_index(core.station_code.to_numpy(), core.date.to_numpy())
    d0, lo, hi = lc.paired_delta_ci(core.et0_ag_mm.to_numpy(), core.et0_om_mm.to_numpy(),
                                    core.ET0_PM_FAO56_V1.to_numpy(), blocks, lc.boot_draws(blocks.max() + 1))
    paired = {"comparacion": "RMSE(AgERA5 crudo) - RMSE(Open-Meteo crudo), cohorte common_core 2020-2025",
              "n": int(len(core)), "delta": d0, "ic95": [lo, hi], "bloques": int(blocks.max() + 1)}
    st = []
    for per in ("2004-2026", "2020-2025"):
        g = base if per == "2004-2026" else base[base.period == per]
        for s, gs in g.groupby("station_code"):
            a, o = m(gs.et0_ag_mm, gs.ET0_PM_FAO56_V1), m(gs.et0_om_mm, gs.ET0_PM_FAO56_V1)
            st.append({"periodo": per, "station_code": s, "n": a["n"], "rmse_ag": a["rmse"], "bias_ag": a["bias"],
                       "r2_ag": a["r2"], "rmse_om": o["rmse"], "bias_om": o["bias"], "r2_om": o["r2"]})
    mo = []
    g = base[base.period == "2020-2025"]
    for k, gm in g.groupby("month"):
        a, o = m(gm.et0_ag_mm, gm.ET0_PM_FAO56_V1), m(gm.et0_om_mm, gm.ET0_PM_FAO56_V1)
        mo.append({"mes": k, "n": a["n"], "rmse_ag": a["rmse"], "bias_ag": a["bias"], "rmse_om": o["rmse"],
                   "bias_om": o["bias"]})
    return pd.DataFrame(rows), paired, pd.DataFrame(st), pd.DataFrame(mo)


# ---------------------------------------------------------------- 2) y 3) inputs y sustitucion
SIAR_COLS = ["TempMax", "TempMin", "HumedadMax", "HumedadMin", "VelViento", "Radiacion"]
OM_COLS = ["tmax_c", "tmin_c", "rh_max_pct", "rh_min_pct", "wind10_mean_ms", "shortwave_sum_mj_m2"]
AG_COLS = ["tmax_ag_c", "tmin_ag_c", "vp_ag_hpa", "wind10_ag_ms", "rs_ag_mj_m2"]


def input_cohort(df, period="2020-2025"):
    c = df[(df.period == period) & df.target_ok].copy()
    ok = np.isfinite(c[SIAR_COLS + OM_COLS + AG_COLS].to_numpy(dtype=float)).all(1)
    c = c[ok].copy()
    c["ea_siar"] = ea_from_rh(c.TempMax, c.TempMin, c.HumedadMax, c.HumedadMin)
    c["ea_om"] = ea_from_rh(c.tmax_c, c.tmin_c, c.rh_max_pct, c.rh_min_pct)
    c["ea_ag"] = c.vp_ag_hpa / 10.0
    c["u2_om"] = c.wind10_mean_ms * WIND_10M_TO_2M
    c["u2_ag"] = c.wind10_ag_ms * WIND_10M_TO_2M
    return c


def inputs_table(c):
    var = [("Tmax (C)", "TempMax", "tmax_ag_c", "tmax_c"), ("Tmin (C)", "TempMin", "tmin_ag_c", "tmin_c"),
           ("ea (kPa)", "ea_siar", "ea_ag", "ea_om"), ("Viento a 2 m (m/s)", "VelViento", "u2_ag", "u2_om"),
           ("Radiacion (MJ/m2/dia)", "Radiacion", "rs_ag_mj_m2", "shortwave_sum_mj_m2")]
    rows = []
    for lab, s, a, o in var:
        for src, col in (("AgERA5", a), ("Open-Meteo", o)):
            d = c[col] - c[s]
            rows.append({"variable": lab, "fuente": src, "n": len(c), "media_siar": c[s].mean(),
                         "media_fuente": c[col].mean(), "sesgo": d.mean(), "rmse": float(np.sqrt((d ** 2).mean())),
                         "correlacion": float(np.corrcoef(c[s], c[col])[0, 1])})
    for src, (tx, tn) in (("AgERA5", ("tmax_ag_c", "tmin_ag_c")), ("Open-Meteo", ("tmax_c", "tmin_c"))):
        d = (c[tx] - c[tn]) - (c.TempMax - c.TempMin)
        rows.append({"variable": "Rango diurno (C)", "fuente": src, "n": len(c),
                     "media_siar": (c.TempMax - c.TempMin).mean(), "media_fuente": (c[tx] - c[tn]).mean(),
                     "sesgo": d.mean(), "rmse": float(np.sqrt((d ** 2).mean())), "correlacion": np.nan})
    return pd.DataFrame(rows)


def inputs_by_station(c):
    rows = []
    for s, g in c.groupby("station_code"):
        r = {"station_code": s, "n": len(g)}
        for lab, sv, av in (("tmax", "TempMax", "tmax_ag_c"), ("tmin", "TempMin", "tmin_ag_c"),
                            ("ea", "ea_siar", "ea_ag"), ("u2", "VelViento", "u2_ag"), ("rs", "Radiacion", "rs_ag_mj_m2")):
            r[f"sesgo_{lab}"] = float((g[av] - g[sv]).mean())
        rows.append(r)
    return pd.DataFrame(rows)


def substitution(c):
    groups = {"T": (("TempMax", "tmax_ag_c"), ("TempMin", "tmin_ag_c")), "HR": (("ea_siar", "ea_ag"),),
              "viento": (("VelViento", "u2_ag"),), "Rs": (("Radiacion", "rs_ag_mj_m2"),)}
    scen = [("control: todos del sensor", ()), ("solo T de AgERA5", ("T",)), ("solo HR (ea) de AgERA5", ("HR",)),
            ("solo viento de AgERA5", ("viento",)), ("solo Rs de AgERA5", ("Rs",)), ("T + Rs de AgERA5", ("T", "Rs")),
            ("T + HR de AgERA5", ("T", "HR")), ("todos de AgERA5 (PM propia)", ("T", "HR", "viento", "Rs"))]
    rows, preds = [], {}
    for name, sw in scen:
        v = {k: c[k].to_numpy(float) for k in ("TempMax", "TempMin", "ea_siar", "VelViento", "Radiacion")}
        for g in sw:
            for sk, ak in groups[g]:
                v[sk] = c[ak].to_numpy(float)
        p = et0_pm_ea(v["TempMax"], v["TempMin"], v["ea_siar"], v["VelViento"], v["Radiacion"],
                      c.lat.to_numpy(float), c.alt.to_numpy(float), c.doy.to_numpy(float))
        preds[name] = p
        rows.append({"escenario": name, **m(p, c.ET0_PM_FAO56_V1)})
    rows.append({"escenario": "ET0 nativa de AgERA5", **m(c.et0_ag_mm, c.ET0_PM_FAO56_V1)})
    rows.append({"escenario": "ET0 nativa de Open-Meteo", **m(c.et0_om_mm, c.ET0_PM_FAO56_V1)})
    control = float(np.abs(preds["control: todos del sensor"] - c.ET0_PM_FAO56_V1).mean())
    own = float(np.abs(preds["todos de AgERA5 (PM propia)"] - c.et0_ag_mm).mean())
    return pd.DataFrame(rows), control, own


def fmt(x, d=3, sign=False):
    return "" if pd.isna(x) else (f"{x:+.{d}f}" if sign else f"{x:.{d}f}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = panel()
    et0, paired, st, mo = et0_tables(df)
    c = input_cohort(df)
    inp, inp_st = inputs_table(c), inputs_by_station(c)
    sub, control, own = substitution(c)
    grid = pd.read_csv(AG).groupby("station_code")[["grid_lat", "grid_lon"]].first().reset_index()
    sts = lc.load_stations().reset_index()[["station_code", "name", "latitude_deg", "longitude_deg_derived",
                                            "altitude_m"]]
    grid = sts.merge(grid, on="station_code")
    grid["dist_km"] = lc.haversine_km(grid.latitude_deg, grid.longitude_deg_derived, grid.grid_lat, grid.grid_lon)
    for name, t in (("et0_global.csv", et0), ("et0_por_estacion.csv", st), ("et0_por_mes_2020_2025.csv", mo),
                    ("inputs_2020_2025.csv", inp), ("inputs_por_estacion_2020_2025.csv", inp_st),
                    ("sustitucion_pm_2020_2025.csv", sub), ("celdas_rejilla.csv", grid)):
        t.to_csv(OUT / name, index=False, float_format="%.6f")
    summary = {"fuente": CITE, "pareada_2020_2025": paired, "control_pm_mae": control,
               "pm_propia_vs_et0_agera5_mae": own, "n_cohorte_inputs": int(len(c))}
    (OUT / "resumen.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    L = ["# Estudio 03.4, informativo: AgERA5 crudo", "", f"Fuente: {CITE}.", "",
         "## ET0 cruda frente a PM_FAO56_V1 (mismos dias para las dos fuentes)", "",
         "| Periodo | Cohorte | Fuente | n | RMSE | Sesgo | R2 |", "|---|---|---|---:|---:|---:|---:|"]
    for _, r in et0.iterrows():
        L.append(f"| {r.periodo} | {r.cohorte} | {r.fuente} | {r.n} | {fmt(r.rmse)} | {fmt(r.bias, sign=True)} | "
                 f"{fmt(r.r2)} |")
    L += ["", f"Pareada (common_core 2020-2025, {paired['bloques']} bloques estacion-anio): RMSE AgERA5 - Open-Meteo = "
          f"{paired['delta']:+.3f} [{paired['ic95'][0]:+.3f}; {paired['ic95'][1]:+.3f}] mm/dia.", "",
          "## Por estacion (2020-2025)", "", "| Estacion | RMSE AgERA5 | Sesgo AgERA5 | RMSE OM | Sesgo OM |",
          "|---|---:|---:|---:|---:|"]
    for _, r in st[st.periodo == "2020-2025"].iterrows():
        L.append(f"| {r.station_code} | {fmt(r.rmse_ag)} | {fmt(r.bias_ag, sign=True)} | {fmt(r.rmse_om)} | "
                 f"{fmt(r.bias_om, sign=True)} |")
    L += ["", f"## Inputs frente al sensor SIAR (2020-2025, n = {len(c)})", "",
          "| Variable | Fuente | Media SIAR | Media fuente | Sesgo | RMSE | Correlacion |", "|---|---|---:|---:|---:|---:|---:|"]
    for _, r in inp.iterrows():
        L.append(f"| {r.variable} | {r.fuente} | {r.media_siar:.2f} | {r.media_fuente:.2f} | {r.sesgo:+.2f} | "
                 f"{r.rmse:.2f} | {fmt(r.correlacion)} |")
    L += ["", "## PM recalculada sustituyendo inputs del sensor por los de AgERA5", "",
          f"Control (todos del sensor): |PM recalculada - PM_FAO56_V1| medio = {control:.2e} mm/dia. "
          f"PM propia con todos los inputs de AgERA5 frente a la ET0 que publica AgERA5: |dif| media = {own:.3f}.", "",
          "| Escenario | RMSE | Sesgo | R2 |", "|---|---:|---:|---:|"]
    for _, r in sub.iterrows():
        L.append(f"| {r.escenario} | {fmt(r.rmse)} | {fmt(r.bias, sign=True)} | {fmt(r.r2)} |")
    L += ["", "## Celdas de rejilla (0,1 grados)", "", "| Estacion | Celda | Distancia (km) |", "|---|---|---:|"]
    for _, r in grid.iterrows():
        L.append(f"| {r.station_code} {r['name']} | {r.grid_lat:.1f}, {r.grid_lon:.1f} | {r.dist_km:.1f} |")
    (OUT / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
