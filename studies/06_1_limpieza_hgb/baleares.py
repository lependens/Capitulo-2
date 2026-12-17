"""Estudio 06.1, punto 4 de la regla (POST HOC, pedido por el director el 2026-12-17): M* en Baleares.

    python studies/06_1_limpieza_hgb/baleares.py        -> results/baleares/

1. M* sin reentrenar (modelo/m_estrella.joblib, SHA256 comprobado contra modelo/ficha.json) en las 9 estaciones de
   Baleares con las entradas de Open-Meteo del 03.2: TEST 2020-2025 y enero-octubre de 2026.
2. M*-B (post hoc, declarado): la receta de M* (S0 sin altitud, 2017-2019, hiperparametros del 06) reentrenada en
   Baleares en LOSO F1 (las mismas filas de DESARROLLO que la celda HGB-S0 del 03.2, recortadas a 2017-2019, como E3
   del 08).
3. Comparadores y filas: las del 08 (19.251 dias de 2020-2025, series del 05.1/08) y las del 03.5 (2.664 dias de
   2026): HGB-S0 del 03.2, IDW, media HGB-S0 + IDW, PM con viento corregido (E4.7 del 08; en 2026 con la misma
   funcion y los cocientes de 2004-2019 de las otras 8) y OM x AHC.
   Metricas: RMSE diario (IC de bloques estacion-anio, paired_delta_ci del 03.2; en 2026 bloques estacion-mes) y MAE
   de la suma semanal en % (boot_pairs del 05.1 via el 08). Ademas, bootstrap jerarquico: estaciones con reemplazo y,
   dentro, sus bloques (anios; meses en 2026), 2.000 replicas, semilla 20261126.
4. Pregunta para la web: M*-B o media M*-B + IDW frente a media HGB-S0 + IDW (lo que sirve hoy). Solo propuesta.

Codigo importado sin copiar: run.py del 08 (y a traves de el 03.2, 03.5, 05.1) y run061.py.
"""
from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


R08 = _load("estudio08_run", STUDIES / "08_robustez_comunicacion/run.py")
R = _load("estudio06_1_run", HERE / "run061.py")
r35, r32, lc = R08.r35, R08.r32, R08.lc
OUT = HERE / "results/baleares"
MODEL = HERE / "modelo/m_estrella.joblib"
RECIPE = "B6_SIN_ALT_2017"
TRAIN = ("2017-01-01", "2019-12-31")
SEED, NB = 20261126, 2000

HGB, IDW, MEDIA, AHC, OM, NEAR, PMV = (R08.HGB, R08.IDW, R08.MEDIA, R08.AHC, R08.OM, R08.NEAR, R08.PM_VIENTO)
MSTAR, MSTARB, MED_B, MED_STAR = "M_estrella", "M_estrella_B", "media_M_estrella_B_IDW", "media_M_estrella_IDW"
NEW = [MSTAR, MSTARB, MED_B, MED_STAR]
BASE = [HGB, IDW, MEDIA, PMV, AHC]
SHOW = NEW + BASE + [NEAR, OM]
PAIRS = [(a, b) for a in NEW for b in BASE] + [(MSTARB, MSTAR)]
WEB = [(MSTARB, MEDIA), (MED_B, MEDIA)]


# ---------------------------------------------------------------- predicciones
def star_model():
    ficha = json.loads((HERE / "modelo/ficha.json").read_text(encoding="utf-8"))
    sha = hashlib.sha256(MODEL.read_bytes()).hexdigest()
    if sha != ficha["sha256"]:
        raise SystemExit(f"SHA256 de M* distinto: {sha} != {ficha['sha256']}")
    import joblib
    return joblib.load(MODEL), ficha, sha


def rows_with_inputs(keys, panel):
    r = keys[["fold", "station_code", "date"]].merge(panel, on=["station_code", "date"], how="left",
                                                    validate="many_to_one")
    assert len(r) == len(keys)
    return r


def predict_star(model, rows):
    X = R.features(RECIPE, rows)
    assert np.isfinite(X).all(), "entradas no finitas"
    return np.clip(model.predict(X), 0, None)


def fit_star_b():
    """M*-B: 9 celdas LOSO F1. Devuelve predicciones de 2020-2025 y 2026 y la ficha de las celdas."""
    pan = r35.panel()
    p20, p26, info = [], [], []
    for f in R08.f1_folds():
        dev, _, test, _ = r32.train_test(f, "S0", pan)
        m = (dev.date >= TRAIN[0]) & (dev.date <= TRAIN[1])
        tr = dev[m]
        X = R.features(RECIPE, tr)
        ok = np.isfinite(X).all(1)
        r26, _ = r35.rows_2026(f, "HGB-S0")
        Xp = np.vstack([R.features(RECIPE, test), R.features(RECIPE, r26)])
        assert np.isfinite(Xp).all()
        pred, nneg = R.fit_predict(X[ok], tr.ET0_PM_FAO56_V1.to_numpy()[ok], Xp)
        assert not set(f["test"]) & set(tr.station_code)
        p20.append(pd.DataFrame({"fold": f["id"], "station_code": test.station_code.to_numpy(),
                                 "date": test.date.to_numpy(), MSTARB: pred[:len(test)]}))
        p26.append(pd.DataFrame({"fold": f["id"], "station_code": r26.station_code.to_numpy(),
                                 "date": r26.date.to_numpy(), MSTARB: pred[len(test):]}))
        info.append({"fold": f["id"], "test": f["test"], "n_train": int(ok.sum()),
                     "train_stations": sorted(set(tr.station_code)), "negativas": nneg})
    return pd.concat(p20, ignore_index=True), pd.concat(p26, ignore_index=True), info


def pm_viento_2026(d26):
    """E4.7 del 08 en 2026: misma funcion y cocientes mensuales de 2004-2019 de las otras 8."""
    k = R08.wind_ratios()
    p = r35.panel26()
    out = []
    for f in R08.f1_folds():
        kk = k[k.station_code.isin(f["train"])].groupby("month").k.mean()
        t = d26[d26.fold == f["id"]][["fold", "station_code", "date"]].merge(p, on=["station_code", "date"],
                                                                           how="left", validate="one_to_one")
        pred, _ = R08.pm_viento(t, kk)
        out.append(pd.DataFrame({"fold": f["id"], "station_code": t.station_code, "date": t.date, PMV: pred}))
    return pd.concat(out, ignore_index=True)


def build():
    model, ficha, sha = star_model()
    d20, _ = R08.daily_2020_2025()
    d26, _ = R08.daily_2026()
    d20 = d20.copy()
    d26 = d26.copy()
    d20[MSTAR] = predict_star(model, rows_with_inputs(d20, r35.panel()))
    d26[MSTAR] = predict_star(model, rows_with_inputs(d26, r35.panel26()))
    b20, b26, info = fit_star_b()
    k = ["fold", "station_code", "date"]
    d20 = d20.merge(b20, on=k, how="left", validate="one_to_one")
    d26 = d26.merge(b26, on=k, how="left", validate="one_to_one").merge(pm_viento_2026(d26), on=k, how="left",
                                                                       validate="one_to_one")
    for d in (d20, d26):
        d[MED_B] = 0.5 * d[MSTARB] + 0.5 * d[IDW]
        d[MED_STAR] = 0.5 * d[MSTAR] + 0.5 * d[IDW]
    assert len(d20) == 19251 and len(d26) == 2664
    assert d20[SHOW].notna().all().all() and d26[SHOW].notna().all().all()
    return d20, d26, info, sha, ficha


# ---------------------------------------------------------------- estadistica
def block_key(d, label):
    return d.station_code + "_" + (d.date.str[:4] if label == "2020-2025" else d.date.str[:7])


def rmse(x):
    return math.sqrt(float(np.mean(np.square(x))))


def daily_ci(d, a, b, label):
    blk, ub = pd.factorize(block_key(d, label))
    draws = lc.boot_draws(len(ub))
    return lc.paired_delta_ci(d[a].to_numpy(), d[b].to_numpy(), d.pm.to_numpy(), blk, draws)


def hier(units, kind):
    """units: filas con station_code, blk y fa, fb (error^2 diario o |error| semanal) y pm. Estaciones con
    reemplazo y, dentro, bloques con reemplazo. kind 'rmse' -> delta RMSE; 'mae' -> delta en puntos de %."""
    g = units.groupby(["station_code", "blk"]).agg(fa=("fa", "sum"), fb=("fb", "sum"), pm=("pm", "sum"),
                                                    n=("fa", "size")).reset_index()
    by = [x[["fa", "fb", "pm", "n"]].to_numpy() for _, x in g.groupby("station_code")]
    rng = np.random.default_rng(SEED)

    def stat(t):
        return (math.sqrt(t[0] / t[3]) - math.sqrt(t[1] / t[3])) if kind == "rmse" else 100 * (t[0] - t[1]) / t[2]
    dd = np.empty(NB)
    for i in range(NB):
        tot = np.zeros(4)
        for j in rng.integers(0, len(by), size=len(by)):
            y = by[j]
            tot += y[rng.integers(0, len(y), size=len(y))].sum(0)
        dd[i] = stat(tot)
    return stat(g[["fa", "fb", "pm", "n"]].sum().to_numpy()), float(np.percentile(dd, 2.5)), \
        float(np.percentile(dd, 97.5))


def weekly(d, label):
    s = R08.SEM.aggregate(d.assign(scheme="F1_loso"), SHOW, "semana")
    return s.assign(blk=s.station_code + "_" + (s.periodo.str[:4] if label == "2020-2025" else s.periodo.str[:7]))


def compare(d, s, label):
    rows = []
    wk = R08.weekly_mae_ci(s, label, PAIRS)
    wk = wk[wk.metrica == "MAE"].set_index(["a", "b"])
    for a, b in PAIRS:
        d0, lo, hi = daily_ci(d, a, b, label)
        hu = d.assign(blk=block_key(d, label), fa=(d[a] - d.pm) ** 2, fb=(d[b] - d.pm) ** 2)
        _, hlo, hhi = hier(hu, "rmse")
        su = s.assign(fa=(s[a] - s.pm).abs(), fb=(s[b] - s.pm).abs())
        w0, wlo, whi = hier(su, "mae")
        r = wk.loc[(a, b)]
        rows.append({"datos": label, "A": a, "B": b, "rmse_A": rmse(d[a] - d.pm), "rmse_B": rmse(d[b] - d.pm),
                     "d_rmse": d0, "ic95_bloques": [lo, hi], "ic95_jerarquico": [hlo, hhi],
                     "mae_sem_pct_A": 100 * (s[a] - s.pm).abs().mean() / s.pm.mean(),
                     "mae_sem_pct_B": 100 * (s[b] - s.pm).abs().mean() / s.pm.mean(),
                     "d_mae_pts": float(r.dif_pts), "ic95_bloques_sem": [float(r.ic_lo_pts), float(r.ic_hi_pts)],
                     "d_mae_pts_jer": w0, "ic95_jerarquico_sem": [wlo, whi]})
    return rows


def table(d, s, label):
    out = []
    for c in SHOW:
        e = d[c] - d.pm
        out.append({"datos": label, "fuente": c, "n_dias": len(d), "rmse": rmse(e), "sesgo": float(e.mean()),
                    "mae_sem_pct": 100 * (s[c] - s.pm).abs().mean() / s.pm.mean(), "semanas": len(s)})
    return out


def by_station(d):
    return pd.DataFrame([{"station_code": st, **{c: rmse(g[c] - g.pm) for c in SHOW}}
                         for st, g in d.groupby("station_code")])


def verdict(r):
    if r["ic95_bloques"][1] < 0 and r["ic95_bloques_sem"][1] < 0:
        solid = r["ic95_jerarquico"][1] < 0 and r["ic95_jerarquico_sem"][1] < 0
        return "mejora" + (" (solida)" if solid else " (no solida con el jerarquico)")
    if r["ic95_bloques"][0] > 0 or r["ic95_bloques_sem"][0] > 0:
        return "empeora en alguna metrica"
    return "no se distingue"


def main():
    d20, d26, info, sha, ficha = build()
    s20, s26 = weekly(d20, "2020-2025"), weekly(d26, "2026")
    comps = compare(d20, s20, "2020-2025") + compare(d26, s26, "2026")
    tab = table(d20, s20, "2020-2025") + table(d26, s26, "2026")
    control = {"rmse_HGB_S0_2020_2025": rmse(d20[HGB] - d20.pm), "esperado": 0.433}
    assert abs(control["rmse_HGB_S0_2020_2025"] - 0.433) < 6e-4, control
    web = {f"{a} - {b} ({c['datos']})": verdict(c) for c in comps for a, b in WEB
           if c["A"] == a and c["B"] == b}
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"estudio": "06.1, punto 4 (post hoc, 2026-12-17)", "M_estrella_sha256": sha,
           "M_estrella_sha256_ficha": ficha["sha256"], "filas": {"2020-2025": len(d20), "2026": len(d26)},
           "semanas": {"2020-2025": len(s20), "2026": len(s26)}, "control": control,
           "M_estrella_B_celdas": info, "tabla": tab, "comparaciones": comps, "pregunta_web": web,
           "nota": "Solo propuesta: decide el director."}
    (OUT / "baleares.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=float) + "\n",
                                       encoding="utf-8")
    pd.DataFrame(tab).to_csv(OUT / "metricas.csv", index=False, float_format="%.4f")
    pd.DataFrame(comps).to_csv(OUT / "comparaciones.csv", index=False, float_format="%.4f")
    by_station(d20).to_csv(OUT / "rmse_por_estacion_2020_2025.csv", index=False, float_format="%.4f")
    k = ["fold", "station_code", "date", "pm"]
    pd.concat([d20[k + SHOW].assign(datos="2020-2025"), d26[k + SHOW].assign(datos="2026")]).to_csv(
        OUT / "predicciones.csv.gz", index=False, float_format="%.4f")
    print(json.dumps(web, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
