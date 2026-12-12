"""Estudio 08.2: analisis pedidos por la revision externa 3 (POST HOC declarado, 2026-12-12).

Uso (desde la raiz del repo):
    python studies/08_2_revision_externa_3/run.py     # E23, E22, E24 y E21 -> results/ (~10 s)

Criterios: config/thresholds_v8_2.json (congelado antes de calcular). Nada de aqui cambia una hipotesis ni un
veredicto prerregistrado. Solo datos de Baleares (SiAR, MAPA; Open-Meteo) que ya estan en el repo: ninguna descarga.

Codigo importado sin copiar: el 08.1 (studies/08_1_robustez_2/run.py), que importa el 08 y este el 03.2, 03.3, 03.5,
05 y 05.1: series diarias y semanales, motor de IC (bloques, bootstrap por estacion, jackknife, signos), PM con viento
corregido. Del estudio 01 se reutilizan sus funciones de PM (src/openmeteo_et0/pm.py) y de cohorte (metrics.cohort_hash)
y se reproduce su cohorte con su misma regla (diagnose_inputs.py), comprobando cifras y SHA256 publicados.
"""
from __future__ import annotations

import gzip
import importlib.util
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


r81 = _load("estudio08_1_run", STUDIES / "08_1_robustez_2/run.py")
r08, lc = r81.r08, r81.lc
from openmeteo_et0 import metrics as M01  # noqa: E402  (src en sys.path via el 08)
from openmeteo_et0.pm import WIND_10M_TO_2M, et0_pm  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

THR = json.loads((ROOT / "config/thresholds_v8_2.json").read_text(encoding="utf-8"))
RES = Path(os.environ.get("E082_RES_DIR", HERE / "results"))
HGB, IDW, MEDIA, AHC, NEAR, OM, RIDGE, PMV = r81.HGB, r81.IDW, r81.MEDIA, r81.AHC, r81.NEAR, r81.OM, r81.RIDGE, r81.PMV
TABLE_SOURCES = [OM, NEAR, IDW, AHC, PMV, RIDGE, HGB, MEDIA]       # fuentes de la tabla 1 del articulo
STATIONS = r81.STATIONS
# Estudio 01 (README e inputs_2020_2025/summary.md): cifras y SHA256 publicados
E01 = {"n": 19251, "sha": "7f24e7d90d83a619aa78fc4d094013f6e38d0953748223fb701d7b606f49eb26",
       "OM_nativa": (0.752, 0.542), "PM_todo_OM": (0.737, 0.521), "PM_solo_viento_OM": (0.658, 0.509)}
PM_ALL, PM_WIND = "PM_todas_entradas_OM", "PM_SIAR_solo_viento_OM"


# ===================================================================================== E23
def cohort_01():
    """Cohorte del estudio 01 con su misma regla (diagnose_inputs.py): estacion activa, PM_FAO56_V1 valida, y los 7
    inputs del sensor y de Open-Meteo presentes. Calcula sus tres filas: ET0 nativa, PM con todas las entradas de
    Open-Meteo (viento x0,748) y PM del sensor con solo el viento de Open-Meteo."""
    st = {s.code: s for s in load_stations()}
    ref = pd.read_csv(ROOT / "data/reference/reference_2020_2025.csv", usecols=["station_code", "date",
                                                                                "ET0_PM_FAO56_V1"])
    ref = ref[ref.ET0_PM_FAO56_V1.notna()]
    inp = pd.read_csv(ROOT / "data/reference/siar_inputs_2020_2025.csv")
    om = pd.read_csv(ROOT / "data/processed/openmeteo_archive.csv")
    d = inp.merge(ref, on=["station_code", "date"]).merge(om, on=["station_code", "date"])
    d = d[d.station_code.isin(st)]
    s_cols = ["TempMax", "TempMin", "HumedadMax", "HumedadMin", "HumedadMedia", "VelViento", "Radiacion"]
    m_cols = ["tmax_c", "tmin_c", "rh_max_pct", "rh_min_pct", "rh_mean_pct", "wind10_mean_ms", "shortwave_sum_mj_m2"]
    d = d[d[s_cols + m_cols].notna().all(axis=1)].sort_values(["station_code", "date"]).reset_index(drop=True)
    lat = d.station_code.map({k: v.latitude for k, v in st.items()}).to_numpy()
    alt = d.station_code.map({k: v.altitude_m for k, v in st.items()}).to_numpy()
    u2om = d.wind10_mean_ms.to_numpy() * WIND_10M_TO_2M
    d[PM_ALL] = [et0_pm(*a) for a in zip(d.tmax_c, d.tmin_c, d.rh_max_pct, d.rh_min_pct, u2om,
                                          d.shortwave_sum_mj_m2, lat, alt, d.date)]
    d[PM_WIND] = [et0_pm(*a) for a in zip(d.TempMax, d.TempMin, d.HumedadMax, d.HumedadMin, u2om,
                                           d.Radiacion, lat, alt, d.date)]
    return d.rename(columns={"ET0_PM_FAO56_V1": "pm_01", "et0_om_mm": "OM_01"})[
        ["station_code", "date", "pm_01", "OM_01", PM_ALL, PM_WIND]]


def _bias_ci(df, cols, blocks, nb):
    """Sesgo medio (y diferencia de sesgos frente a la primera columna no se pide): IC de bloques, mismos remuestreos."""
    draws = lc.boot_draws(nb)
    n = np.bincount(blocks, minlength=nb).astype(float)
    out = {}
    for c in cols:
        s = np.bincount(blocks, (df[c] - df.pm).to_numpy(), nb)
        v = s[draws].sum(1) / n[draws].sum(1)
        out[c] = (float(s.sum() / n.sum()), float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)))
    return out


def e23():
    c01 = cohort_01()
    d81, _ = r81.daily("2020-2025")
    k = ["station_code", "date"]
    same_keys = (len(c01) == len(d81) and
                 c01[k].sort_values(k).reset_index(drop=True).equals(d81[k].sort_values(k).reset_index(drop=True)))
    sha01 = M01.cohort_hash(c01[k].to_dict("records"))
    sha81 = M01.cohort_hash(d81[k].to_dict("records"))
    j = d81.merge(c01, on=k, how="inner", validate="one_to_one")
    dif_pm = float((j.pm - j.pm_01).abs().max())
    dif_om = float((j[OM] - j.OM_01).abs().max())
    chk = {"n_01": len(c01), "n_08_1": len(d81), "n_interseccion": len(j), "mismas_claves": bool(same_keys),
           "sha_01": sha01, "sha_01_publicado": E01["sha"], "sha_08_1": sha81,
           "dif_max_referencia_pm": dif_pm, "dif_max_et0_nativa": dif_om}
    # control: reproduce las cifras publicadas del 01
    for name, col in (("OM_nativa", "OM_01"), ("PM_todo_OM", PM_ALL), ("PM_solo_viento_OM", PM_WIND)):
        e = c01[col] - c01.pm_01
        r, b = math.sqrt(float((e ** 2).mean())), float(e.mean())
        chk[f"reproduce_01_{name}"] = bool(abs(r - E01[name][0]) < 5e-4 and abs(b - E01[name][1]) < 5e-4)
        chk[f"rmse_{name}"], chk[f"sesgo_{name}"] = r, b
    paired = same_keys and sha01 == E01["sha"] and dif_pm < 1e-5 and dif_om < 1e-5
    chk["pareada"] = bool(paired)
    if not paired:
        return chk, pd.DataFrame(), pd.DataFrame()
    t = j[["fold", "station_code", "date", "pm", OM, PM_ALL, PM_WIND, PMV]].copy()
    blocks, nb = r81._blocks_daily(t, "2020-2025")             # estacion-anio, 54 bloques, semilla 20261126
    rows = r81.rows_ci(t, [(c, None) for c in (OM, PM_ALL, PM_WIND, PMV)], "rmse", "2020-2025",
                       extra={"metrica": "RMSE diario"})
    bias = _bias_ci(t, [OM, PM_ALL, PM_WIND, PMV], blocks, nb)
    lev = pd.DataFrame(rows)
    lev["sesgo"] = [bias[c][0] for c in lev.A]
    lev["sesgo_ic_bloques_lo"] = [bias[c][1] for c in lev.A]
    lev["sesgo_ic_bloques_hi"] = [bias[c][2] for c in lev.A]
    pairs = [(PM_ALL, OM), (PM_WIND, OM), (PMV, OM), (PMV, PM_ALL), (PM_WIND, PM_ALL)]
    comp = pd.DataFrame(r81.rows_ci(t, pairs, "rmse", "2020-2025", extra={"metrica": "RMSE diario"}))
    return chk, lev, comp


# ===================================================================================== E22
def e22():
    d, _ = r81.daily("2026")
    rows = r81.rows_ci(d, [(MEDIA, IDW)], "rmse", "2026", extra={"hipotesis": "C2", "metrica": "RMSE diario"})
    st = r81.per_station(d, [MEDIA, IDW], "rmse", "2026")
    r = rows[0]
    boot_bajo_0 = r["ic_estacion_boot_hi"] < 0
    jack_bajo_0 = r["ic_jackknife_hi"] < 0
    regla = ("C2 sigue como confirmacion en el articulo" if boot_bajo_0 and jack_bajo_0 else
             "C2 se mantiene como confirmacion prerregistrada (regla del 03.5) pero el texto dice "
             "'sin confirmar con la estacion como unidad'")
    per = pd.DataFrame(st)
    per["media_menos_IDW"] = per[MEDIA] - per[IDW]
    return pd.DataFrame(rows), per, {"boot_estacion_bajo_0": bool(boot_bajo_0), "jackknife_bajo_0": bool(jack_bajo_0),
                                     "lectura": regla}


# ===================================================================================== E24
def e24():
    """MAE de la suma semanal en mm/semana. El motor del 08.1 da el MAE en % de la suma semanal media de PM con
    denominador fijo; es lineal, asi que mm/semana = % x suma media / 100 (valor, IC y jackknife)."""
    rows = []
    for lab, sub in (("2020-2025", "abr-sep"), ("2026", "abr-sep"), ("2026", "todo")):
        s = r81.weekly(lab)
        if sub == "abr-sep":
            s = r81.abr_sep_weekly(s)
        pm = float(s.pm.mean())
        f = pm / 100.0
        for r in r81.rows_ci(s, [(c, None) for c in TABLE_SOURCES], "mae", lab, weekly=True):
            out = {"periodo": lab, "subconjunto": sub, "fuente": r["A"], "n_semanas": len(s),
                   "pm_semanal_media_mm": pm, "mae_pct": r["valor"], "n_bloques": r["n_bloques"],
                   "bloques": "estacion-anio" if lab == "2020-2025" else "estacion-mes"}
            for key in ("valor", "ic_bloques_lo", "ic_bloques_hi", "ic_estacion_boot_lo", "ic_estacion_boot_hi",
                        "ic_jackknife_lo", "ic_jackknife_hi"):
                out[key.replace("valor", "mae_mm_semana")] = r[key] * f
            rows.append(out)
    return pd.DataFrame(rows)


# ===================================================================================== E21
HOURLY_NEEDED = ["temperature_2m", "relative_humidity_2m", "wind_speed_10m", "shortwave_radiation"]


def hourly_inventory():
    """Que variables horarias de Open-Meteo (producto archive, el del estudio) hay en data/raw para Baleares, y en
    que anios. Lee el manifiesto de descargas (URL de cada fichero), sin abrir la red."""
    man = pd.read_csv(ROOT / "data/raw/manifest.csv").rename(columns={"tag": "window"})
    man = man[man.url.astype(str).str.contains("open-meteo.com")]           # solo productos de Open-Meteo
    out = []
    for prod, g in man.groupby("product"):
        hv = set()
        for u in g.url:
            q = str(u).split("hourly=")
            if len(q) > 1:
                hv |= {v for v in q[1].split("&")[0].split(",") if "previous_day" not in v}
        out.append({"producto": prod, "estaciones": g.station_code.nunique(),
                    "ventanas": f"{g.window.min()} .. {g.window.max()}", "variables_horarias": ",".join(sorted(hv)),
                    "tiene_las_4_de_PM": all(v in hv for v in HOURLY_NEEDED)})
    return pd.DataFrame(out)


def e21():
    inv = hourly_inventory()
    arch = inv[inv.producto == "archive"].iloc[0]
    ok = bool(arch.tiene_las_4_de_PM)
    return inv, {"producto_del_estudio": "archive",
                 "variables_horarias_archive": arch.variables_horarias,
                 "datos_suficientes": ok,
                 "lectura": ("se ejecuta" if ok else
                             "no se ejecuta: el archive guardado solo tiene horarias la humedad y el viento; la "
                             "temperatura, la radiacion y la ET0 nativa son diarias. Haria falta descargar "
                             "(prohibido por la regla) -> limitacion declarada")}


# ===================================================================================== controles
def controls(c23):
    out = {}
    out["E23_reproduce_01"] = all(v for k, v in c23.items() if k.startswith("reproduce_01_"))
    out["E23_sha_01_publicado"] = c23["sha_01"] == E01["sha"]
    # E22: el IC de bloques de C2 = 03.5 (paired_ci.csv)
    pc = pd.read_csv(STUDIES / "03_5_confirmacion_2026/results/paired_ci.csv")
    a = pc[(pc.scope == "F1") & (pc.hypothesis == "C2")].iloc[0]
    d, _ = r81.daily("2026")
    b = r81.rows_ci(d, [(MEDIA, IDW)], "rmse", "2026")[0]
    out["E22_C2_reproduce_03_5"] = bool(abs(a.delta_rmse - b["valor"]) < 1e-5 and abs(a.ci95_lo - b["ic_bloques_lo"]) < 1e-5
                                        and abs(a.ci95_hi - b["ic_bloques_hi"]) < 1e-5)
    # E23: la fila PMV de la tabla 1a = E4.7 del 08 / E11 del 08.1 (0,463 / +0,128)
    d20, _ = r81.daily("2020-2025")
    m = lc.metrics(d20[PMV], d20.pm)
    out["E23_PMV_reproduce_08_1"] = bool(abs(m["rmse"] - 0.463) < 5e-4 and abs(m["bias"] - 0.128) < 5e-4)
    # E24: el MAE % de abril-septiembre = E9 del 08.1
    e9 = pd.read_csv(STUDIES / "08_1_robustez_2/results/e9_abr_sep_mae_ic.csv")
    s = r81.abr_sep_weekly(r81.weekly("2020-2025"))
    mine = r81.rows_ci(s, [(HGB, None)], "mae", "2020-2025", weekly=True)[0]
    ref = e9[(e9.periodo == "2020-2025") & (e9.A == HGB)].iloc[0]
    out["E24_reproduce_E9_08_1"] = bool(abs(ref.valor - mine["valor"]) < 1e-5
                                        and abs(ref.ic_jackknife_hi - mine["ic_jackknife_hi"]) < 1e-5)
    return out


def main():
    RES.mkdir(parents=True, exist_ok=True)
    w = lambda df, n: df.to_csv(RES / n, index=False, float_format="%.6f")  # noqa: E731
    c23, l23, p23 = e23()
    ctrl = controls(c23)
    if not all(ctrl.values()):
        raise SystemExit(f"control fallido: {ctrl}")
    if c23["pareada"]:
        w(l23, "e23_tabla1a_pareada.csv")
        w(p23, "e23_tabla1a_diferencias.csv")
    c22, p22, r22 = e22()
    w(c22, "e22_c2_ic_por_estacion.csv")
    w(p22, "e22_c2_por_estacion.csv")
    t24 = e24()
    w(t24, "e24_mae_semanal_mm.csv")
    inv, r21 = e21()
    inv.to_csv(RES / "e21_inventario_horario.csv", index=False)
    interp = {"estudio": "08.2", "tipo": "post hoc, declarado (2026-12-12)",
              "motivo": "revision externa 3, seccion 2 (articulo/REVISION_EXTERNA_3.md)",
              "criterios": "config/thresholds_v8_2.json",
              "no_cambia": "ninguna hipotesis ni ningun veredicto prerregistrado",
              "E23": {**c23, "lectura": ("coinciden -> tabla 1a pareada con IC de bloques estacion-anio"
                                         if c23["pareada"] else "no coinciden -> se dice y se informa la diferencia")},
              "E22": r22, "E21": r21}
    (RES / "interpretation.json").write_text(json.dumps(interp, indent=2, ensure_ascii=False), encoding="utf-8")
    man = {"study": "08.2", "controles": ctrl, "seed": lc.BOOT_SEED, "reps": lc.BOOT_REPS,
           "inputs_sha256": {p: r81.sha256(ROOT / p) for p in (
               "data/reference/reference_2020_2025.csv", "data/reference/siar_inputs_2020_2025.csv",
               "data/processed/openmeteo_archive.csv", "config/thresholds_v8_2.json")},
           "env": {"python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__}}
    (RES / "run_manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"controles": ctrl, "E23": interp["E23"]["lectura"], "E22": r22, "E21": r21["lectura"]},
                     indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
