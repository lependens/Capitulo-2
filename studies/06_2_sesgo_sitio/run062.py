"""Estudio 06.2: el sesgo del sitio (mapa de correccion, sensor en la finca, calibracion con pocas semanas, intervalos).

    E06_DATA=DIR python studies/06_2_sesgo_sitio/run062.py oog       M* fuera de grupo en 2017-2019 (particion del 06.1)
    E06_DATA=DIR python studies/06_2_sesgo_sitio/run062.py mapa      K1-K4 en LOSO 2017-2019 y K* (solo DESARROLLO)
    E06_DATA=DIR python studies/06_2_sesgo_sitio/run062.py fit [--workers N] [--max-hours H] [--list]
                                                                     HGB_N1-N3, LOSO, prediccion de TEST y 2026
    E06_DATA=DIR python studies/06_2_sesgo_sitio/run062.py report    (informe062.py) partes 1-4, H62.1-H62.5

Criterios: config/thresholds_estudio_06_2.json (congelados). Codigo importado sin copiar: run061.py del 06.1 (panel,
pool limpio, columnas y ajuste de M*, cohorte y metrica de la seleccion) y, a traves de el, run.py del 06 (grupos
KMeans, distancias, red, weekly_abs, hier_boot, PM_VIENTO) y loso_common del 03.2.

Decisiones de implementacion (el JSON no las fija; fijadas antes de mirar ningun dato de 2020 en adelante):
  P1 Cohorte de DESARROLLO: la de la seleccion del 06.1 (R.selection_cohort: PM valida y entradas de M* finitas,
     2017-2019, pool limpio de 126). c(s,m) y el sesgo de M* se calculan sobre esas filas.
  P2 Coordenadas planas en km: equirectangular con la latitud media del pool (R = 6371 km).
  P3 K1: IDW potencia 2 con todas las demas estaciones (como network.py del 03.1.2, sin radio maximo).
  P4 K2: GaussianProcessRegressor por mes, kernel C * Matern(nu = 0,5) (= exponencial) + WhiteKernel, normalize_y
     (media y escala de las demas estaciones: kriging con media constante), hiperparametros por maxima verosimilitud
     con las demas estaciones, n_restarts_optimizer = 2, random_state = 0.
  P5 K3: regresion lineal por mes de c(s,m) sobre altitud, log1p(distancia a la costa) y TPI 5 km (terreno.csv del
     06) con las demas estaciones; K2 sobre sus residuos; prediccion = regresion + residuo interpolado.
  P6 K4: sesgo relativo de M* b(s,m) = suma de PM / suma de M* fuera de grupo - 1; se interpola con K2 (P4) y se
     aplica M* x (1 + b interpolado). M* fuera de grupo = 5 grupos del 06.1 (seleccion_061.json), B6 con 2017-2019.
  P7 Seleccion: media por estacion del MAE de la suma semanal en % (R.weekly_mae_pct_by_station, semanas
     lunes-domingo con 7 dias), sobre las mismas filas para los cuatro. Gana el menor; entre los que quedan a menos de
     0,2 puntos del mejor, el mas sencillo (K1 < K2 < K3 < K4).
  P8 HGB_N (parte 2): columnas de M* con las de Open-Meteo sustituidas por las medidas de SIAR del nivel; N1:
     tmax_c, tmin_c -> TempMax, TempMin y se anade TempMedia (M* no tiene temperatura media); N2: + rh_mean_pct,
     rh_max_pct, rh_min_pct -> HumedadMedia, HumedadMax, HumedadMin; N3: + shortwave_sum_mj_m2 -> Radiacion. Se
     mantienen et0_om_mm, el viento de Open-Meteo, el calendario y Ra. LOSO con el pool limpio, 2017-2019,
     hiperparametros del 06 (run061.fit_predict).
"""
from __future__ import annotations

import argparse
import gzip
import importlib.util
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent
THR = json.loads((ROOT / "config/thresholds_estudio_06_2.json").read_text(encoding="utf-8"))
RES = Path(os.environ.get("E062_RES", HERE / "results"))
CELLS = RES / "cells"


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


R = _load("estudio06_1_run", STUDIES / "06_1_limpieza_hgb/run061.py")
r06, lc = R.r06, R.lc
STAR = "B6_SIN_ALT_2017"                          # M* (06.1)
SEL061 = STUDIES / "06_1_limpieza_hgb/results/seleccion_061.json"
MODEL_DIR = STUDIES / "06_1_limpieza_hgb/modelo"
DEV = ("2017-01-01", "2019-12-31")
TIE_PTS = 0.2
KS = ["K1_IDW", "K2_KRIGING", "K3_REGRESION_KRIGING", "K4_MSTAR_RESIDUO"]
REG_VARS = ["altitude_m", "log1p_costa_km", "tpi_5km"]
EARTH_KM = 6371.0

M_COLS = list(R.CANDIDATES[STAR])
SUBS = {"N1_T": {"tmax_c": "TempMax", "tmin_c": "TempMin"},
        "N2_T_HR": {"tmax_c": "TempMax", "tmin_c": "TempMin", "rh_mean_pct": "HumedadMedia",
                    "rh_max_pct": "HumedadMax", "rh_min_pct": "HumedadMin"},
        "N3_T_HR_RS": {"tmax_c": "TempMax", "tmin_c": "TempMin", "rh_mean_pct": "HumedadMedia",
                       "rh_max_pct": "HumedadMax", "rh_min_pct": "HumedadMin", "shortwave_sum_mj_m2": "Radiacion"}}
LEVELS = list(SUBS)


def level_cols(level):
    """P8."""
    cols = [SUBS[level].get(c, c) for c in M_COLS]
    return cols + ["TempMedia"]


def hgb_name(level):
    return "HGB_" + level.split("_")[0]


# ---------------------------------------------------------------- M* (06.1), sin reentrenar
def check_model():
    """SHA256 del modelo frente a ficha.json y version de scikit-learn."""
    import hashlib
    import sklearn
    ficha = json.loads((MODEL_DIR / "ficha.json").read_text(encoding="utf-8"))
    sha = hashlib.sha256((MODEL_DIR / "m_estrella.joblib").read_bytes()).hexdigest()
    ok = sha == ficha["sha256"] and sklearn.__version__ == ficha["entorno"]["scikit-learn"]
    return {"sha256": sha, "ficha": ficha["sha256"], "sklearn": sklearn.__version__, "coincide": ok,
            "columnas_iguales": ficha["entradas"] == M_COLS}


# ---------------------------------------------------------------- geometria
@lru_cache(maxsize=1)
def xy_km():
    """P2."""
    st = r06.stations().loc[R.clean_pool()]
    lat = st.latitude_deg.to_numpy(float)
    lon = st.longitude_deg_derived.to_numpy(float)
    lat0 = math.radians(lat.mean())
    x = EARTH_KM * np.radians(lon) * math.cos(lat0)
    y = EARTH_KM * np.radians(lat)
    return pd.DataFrame({"x": x, "y": y}, index=st.index)


def to_xy(lat, lon):
    pool = r06.stations().loc[R.clean_pool()]
    lat0 = math.radians(pool.latitude_deg.to_numpy(float).mean())
    return EARTH_KM * np.radians(np.asarray(lon, float)) * math.cos(lat0), EARTH_KM * np.radians(np.asarray(lat, float))


# ---------------------------------------------------------------- interpoladores
def idw(xy_tr, v_tr, xy_p, power=2.0):
    d = np.sqrt(((xy_p[:, None, :] - xy_tr[None, :, :]) ** 2).sum(-1))
    d = np.maximum(d, 1e-6)
    w = 1.0 / d ** power
    return (w * v_tr[None, :]).sum(1) / w.sum(1)


def gp_fit(xy_tr, v_tr):
    """P4."""
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
    k = (ConstantKernel(1.0, (1e-3, 1e3)) * Matern(length_scale=100.0, length_scale_bounds=(1.0, 5000.0), nu=0.5)
         + WhiteKernel(0.1, (1e-6, 10.0)))
    gp = GaussianProcessRegressor(kernel=k, normalize_y=True, n_restarts_optimizer=2, random_state=0)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        gp.fit(xy_tr, v_tr)
    return gp


def kriging(xy_tr, v_tr, xy_p):
    gp = gp_fit(xy_tr, v_tr)
    return gp.predict(xy_p), gp


def reg_kriging(xy_tr, z_tr, v_tr, xy_p, z_p):
    """P5."""
    A = np.column_stack([np.ones(len(z_tr)), z_tr])
    beta, *_ = np.linalg.lstsq(A, v_tr, rcond=None)
    res = v_tr - A @ beta
    r_p, _ = kriging(xy_tr, res, xy_p)
    return np.column_stack([np.ones(len(z_p)), z_p]) @ beta + r_p


def interpolate(method, train, test, values, xy, z):
    """values: Serie por estacion; devuelve el valor interpolado en `test` (lista) con las estaciones `train`."""
    v = values.loc[train].to_numpy(float)
    xt, xp = xy.loc[train].to_numpy(float), xy.loc[test].to_numpy(float)
    if method == "K1_IDW":
        return idw(xt, v, xp)
    if method in ("K2_KRIGING", "K4_MSTAR_RESIDUO"):
        return kriging(xt, v, xp)[0]
    if method == "K3_REGRESION_KRIGING":
        return reg_kriging(xt, z.loc[train].to_numpy(float), v, xp, z.loc[test].to_numpy(float))
    raise KeyError(method)


# ---------------------------------------------------------------- datos de DESARROLLO
def dev_cohort():
    """P1: cohorte de la seleccion del 06.1 en 2017-2019."""
    df = R.panel()
    return R.selection_cohort(df, R.clean_pool()).reset_index(drop=True)


@lru_cache(maxsize=1)
def groups061():
    g = json.loads(SEL061.read_text(encoding="utf-8"))["grupos"]
    again = r06.spatial_groups(R.clean_pool())
    assert again == g, "los grupos KMeans no coinciden con los del 06.1"
    return g


def cmd_oog():
    """M* fuera de grupo en 2017-2019: los 5 ajustes de B6 de la seleccion del 06.1 (no se guardaron) recalculados con
    la misma particion, las mismas filas y los mismos hiperparametros."""
    df = R.panel()
    if df.date.max() > DEV[1]:
        raise SystemExit("oog solo usa datos hasta 2019: se para.")
    pool, groups = R.clean_pool(), groups061()
    ev = dev_cohort()
    Xe = R.features(STAR, ev)
    g_ev = ev.station_code.map(groups).to_numpy()
    pred = np.full(len(ev), np.nan)
    fits = []
    for k in range(r06.N_GROUPS):
        t0 = time.time()
        train = [s for s in pool if groups[s] != k]
        tr, X = R.train_rows(STAR, train)
        sel = g_ev == k
        p, nneg = R.fit_predict(X, tr.ET0_PM_FAO56_V1.to_numpy(), Xe[sel])
        pred[sel] = p
        fits.append({"grupo": k, "n_train": int(len(tr)), "n_eval": int(sel.sum()), "negativas": nneg,
                     "segundos": round(time.time() - t0, 1)})
        print(fits[-1], flush=True)
    out = pd.DataFrame({"station_code": ev.station_code, "date": ev.date, "pm": ev.ET0_PM_FAO56_V1.astype(float),
                        "OM_crudo": ev.et0_om_mm.astype(float), "M_oog": pred})
    score = float(R.weekly_mae_pct_by_station(out, "M_oog").mean())
    ref = json.loads(SEL061.read_text(encoding="utf-8"))["puntuacion_mae_semanal_pct"][STAR]
    RES.mkdir(parents=True, exist_ok=True)
    out[["station_code", "date", "M_oog"]].to_csv(RES / "m_estrella_oog_2017_2019.csv.gz", index=False,
                                                 float_format="%.6f")          # sin la PM (fuera del repo, como el 06)
    meta = {"filas": int(len(out)), "estaciones": int(out.station_code.nunique()), "ajustes": fits,
            "mae_semanal_pct_media_estaciones": score, "seleccion_061": ref, "reproduce": abs(score - ref) < 0.01}
    (RES / "m_estrella_oog.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return meta


@lru_cache(maxsize=1)
def oog():
    """M* fuera de grupo con la PM y Open-Meteo de la cohorte de DESARROLLO (P1)."""
    p = pd.read_csv(RES / "m_estrella_oog_2017_2019.csv.gz", dtype={"date": str})
    ev = dev_cohort()
    d = pd.DataFrame({"station_code": ev.station_code, "date": ev.date, "pm": ev.ET0_PM_FAO56_V1.astype(float),
                      "OM_crudo": ev.et0_om_mm.astype(float)})
    d = d.merge(p[["station_code", "date", "M_oog"]], on=["station_code", "date"], how="left", validate="one_to_one")
    assert np.isfinite(d.M_oog).all(), "faltan predicciones fuera de grupo"
    return d


def monthly_ratio(d, num, den):
    """suma(num) / suma(den) por estacion y mes."""
    g = d.assign(month=pd.to_datetime(d.date).dt.month).groupby(["station_code", "month"])
    return (g[num].sum() / g[den].sum()).rename("v").reset_index()


def coef_table(d):
    """c(s,m) = suma PM / suma ET0 Open-Meteo; b(s,m) = suma PM / suma M* - 1."""
    c = monthly_ratio(d, "pm", "OM_crudo").pivot(index="station_code", columns="month", values="v")
    b = monthly_ratio(d, "pm", "M_oog").pivot(index="station_code", columns="month", values="v") - 1.0
    return c, b


@lru_cache(maxsize=1)
def zvars():
    st = r06.stations().loc[R.clean_pool()]
    return st[REG_VARS].astype(float)


def loso_surfaces(c, b, methods=KS, stations_=None):
    """Valor interpolado LOSO por estacion y mes para cada metodo: {metodo: DataFrame estacion x mes}. En K4 es b."""
    xy, z = xy_km(), zvars()
    pool = list(c.index)
    stations_ = stations_ or pool
    out = {m: pd.DataFrame(np.nan, index=stations_, columns=range(1, 13)) for m in methods}
    for mth in range(1, 13):
        for s in stations_:
            train = [t for t in pool if t != s and np.isfinite(c.loc[t, mth])]
            for m in methods:
                vals = b[mth] if m == "K4_MSTAR_RESIDUO" else c[mth]
                tr = [t for t in train if np.isfinite(vals.loc[t])]
                out[m].loc[s, mth] = interpolate(m, tr, [s], vals, xy, z)[0]
        print("mes", mth, flush=True)
    return out


def apply_surface(d, method, surf):
    """K1-K3: c_interp x OM; K4: M x (1 + b_interp). d: station_code, date, OM_crudo y la columna de M*."""
    mth = pd.to_datetime(d.date).dt.month.to_numpy()
    v = surf.to_numpy()[surf.index.get_indexer(d.station_code), mth - 1]
    if method == "K4_MSTAR_RESIDUO":
        return d["M"].to_numpy(float) * (1.0 + v)
    return d.OM_crudo.to_numpy(float) * v


def choose(scores):
    """P7."""
    best = min(scores.values())
    near = [k for k in KS if k in scores and scores[k] - best < TIE_PTS]
    return near[0]


def cmd_mapa():
    df = R.panel()
    if df.date.max() > DEV[1]:
        raise SystemExit("la seleccion del mapa solo usa datos hasta 2019: se para.")
    d = oog()
    c, b = coef_table(d)
    surf = loso_surfaces(c, b)
    dd = d.rename(columns={"M_oog": "M"})
    for m in KS:
        dd[m] = apply_surface(dd, m, surf[m])
    scores = {m: float(R.weekly_mae_pct_by_station(dd, m).mean()) for m in KS}
    scores["M_estrella_oog"] = float(R.weekly_mae_pct_by_station(dd, "M").mean())
    scores["OM_crudo"] = float(R.weekly_mae_pct_by_station(dd, "OM_crudo").mean())
    star = choose({m: scores[m] for m in KS})
    by_st = pd.DataFrame({m: R.weekly_mae_pct_by_station(dd, m) for m in KS + ["M", "OM_crudo"]})
    RES.mkdir(parents=True, exist_ok=True)
    for m in KS:
        surf[m].to_csv(RES / f"superficie_loso_{m}.csv", float_format="%.6f")
    c.to_csv(RES / "coeficiente_c_2017_2019.csv", float_format="%.6f")
    b.to_csv(RES / "sesgo_b_mstar_2017_2019.csv", float_format="%.6f")
    by_st.to_csv(RES / "seleccion_062_por_estacion.csv", float_format="%.4f")
    out = {"estudio": "06.2, parte 1 (seleccion del mapa, solo DESARROLLO)", "periodo": DEV,
           "periodo_datos": [str(df.date.min()), str(df.date.max())], "filas": int(len(dd)),
           "estaciones": int(dd.station_code.nunique()),
           "puntuacion_mae_semanal_pct": scores, "rmse_diario": {m: lc.metrics(dd[m].to_numpy(), dd.pm.to_numpy())["rmse"]
                                                                 for m in KS + ["M", "OM_crudo"]},
           "K_estrella": star, "regla": "menor media por estacion del MAE semanal en %; a menos de 0,2 puntos gana el "
                                        "mas sencillo (K1 < K2 < K3 < K4)", "modelo_M": check_model(),
           "env": R.r32.env_info()}
    (RES / "seleccion_062.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"puntuacion": scores, "K*": star}, indent=2))
    return out


@lru_cache(maxsize=1)
def selection():
    return json.loads((RES / "seleccion_062.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- parte 2: HGB_N (LOSO, TEST y 2026)
def features_level(level, d):
    cal = lc.calendar_inputs(d)
    cols = {"doy_sin": cal[:, 0], "doy_cos": cal[:, 1]}
    return np.column_stack([cols[c] if c in cols else d[c].to_numpy(dtype=float)
                            for c in level_cols(level)]).astype(float)


def cell_path(station, level):
    return CELLS / f"R0_{station}__{hgb_name(level)}.json.gz"


def fit_cell(station, level, deadline=None):
    if deadline is not None and time.time() > deadline:
        return "OMITIDA (limite de horas)", 0.0
    t0 = time.time()
    df = R.panel()
    train = [s for s in R.clean_pool() if s != station]
    tr = df[(df.period == "DEV") & df.target_ok & df.station_code.isin(train) & (df.date >= DEV[0])]
    X = features_level(level, tr)
    ok = np.isfinite(X).all(1)
    tr, X = tr[ok], X[ok]
    ev = df[df.period.isin(["TEST", "C26"]) & (df.station_code == station)]
    Xe = features_level(level, ev)
    oke = np.isfinite(Xe).all(1)
    ev, Xe = ev[oke], Xe[oke]
    assert station not in set(tr.station_code)
    assert not set(tr.station_code) & set(R.lim.excluded())
    pred, nneg = R.fit_predict(X, tr.ET0_PM_FAO56_V1.to_numpy(), Xe)
    out = {"study": "06.2", "test": station, "model": hgb_name(level), "level": level, "features": level_cols(level),
           "params": R.PARAMS, "n_train": int(len(tr)), "n_train_stations": int(tr.station_code.nunique()),
           "negatives_clipped": nneg, "date": ev.date.tolist(), "pred": [round(float(v), 6) for v in pred],
           "seconds": round(time.time() - t0, 1), "env": R.r32.env_info()}
    p = cell_path(station, level)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(out, f)
    tmp.replace(p)
    return p.name, out["seconds"]


def all_cells():
    return [(s, lv) for s in R.clean_pool() for lv in LEVELS]


def _worker(args):
    return fit_cell(*args)


def cmd_fit(workers, max_hours, list_only):
    if not (RES / "seleccion_062.json").exists():
        raise SystemExit("K* no esta elegido: primero `mapa` (y su commit).")
    cells = all_cells()
    todo = [(s, lv) for s, lv in cells if not cell_path(s, lv).exists()]
    print(f"celdas: {len(cells)}, hechas: {len(cells) - len(todo)}, pendientes: {len(todo)}", flush=True)
    if list_only or not todo:
        return
    deadline = time.time() + max_hours * 3600 if max_hours else None
    R.panel()
    if workers <= 1:
        for s, lv in todo:
            print(s, lv, *fit_cell(s, lv, deadline), flush=True)
        return
    with ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(_worker, (s, lv, deadline)): (s, lv) for s, lv in todo}
        for fu in as_completed(futs):
            print(*futs[fu], *fu.result(), flush=True)


def read_cell(station, level):
    p = cell_path(station, level)
    if not p.exists():
        return None
    with gzip.open(p, "rt", encoding="utf-8") as f:
        c = json.load(f)
    return pd.Series(c["pred"], index=c["date"], dtype=float)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("oog")
    sub.add_parser("mapa")
    f = sub.add_parser("fit")
    f.add_argument("--workers", type=int, default=1)
    f.add_argument("--max-hours", type=float)
    f.add_argument("--list", action="store_true")
    sub.add_parser("report")
    a = ap.parse_args(argv)
    if a.cmd == "oog":
        cmd_oog()
    elif a.cmd == "mapa":
        cmd_mapa()
    elif a.cmd == "fit":
        cmd_fit(a.workers, a.max_hours, a.list)
    else:
        _load("estudio06_2_informe", HERE / "informe062.py").main()


if __name__ == "__main__":
    main()
