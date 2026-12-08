"""Estudio 05.1, anadido post hoc (2026-12-08, a peticion de Josep para el informe y la comunicacion):
MAE relativo de la ET0 semanal y mensual, e intervalos de confianza de las diferencias pareadas.

NO es un criterio congelado: thresholds_v5_1.json pedia el error semanal como descriptivo (RMSE en mm y %).
Este script no cambia ningun resultado anterior: reutiliza las mismas sumas de semanal.py (mismas semanas,
misma cohorte) y escribe dos ficheros nuevos.

- results/error_semanal_mae.csv: por fuente, MAE (mm) y MAE relativo = MAE / suma media de la PM (%),
  junto al RMSE relativo de semanal.py para comprobar que las sumas son las mismas.
- results/error_semanal_ic.csv: diferencias pareadas A - B en MAE y RMSE de la suma semanal (mm y puntos de %),
  F1, con IC 95 % por bootstrap de bloques: estacion-anio en 2020-2025 (54 bloques, como el 07) y
  estacion-mes en 2026 (como el 03.5). 2.000 replicas, semilla 20261126. El % se calcula siempre sobre la
  suma media de la PM de la cohorte completa (fija en el bootstrap, como el margen del 07).

Uso:
    python studies/05_1_lluvia_kc_dual/semanal_mae.py
"""

import numpy as np
import pandas as pd

import semanal as S

NBOOT, SEED = 2000, 20261126

# (A, B): A es la fuente que se evalua, B el comparador
PAIRS = {
    "2020-2025": {
        "hgb": "S0|HGB", "cercana": "PM_estacion_mas_cercana_mismo_dia",
        "idw": "PM_IDW_estaciones_entrenamiento_mismo_dia", "ahc": "OM_AHC_mensual_medio_entrenamiento",
        "crudo": "OM_crudo", "media": "media_S0",
    },
    "2026": {
        "hgb": "HGB-S0", "cercana": "PM_estacion_mas_cercana_mismo_dia", "idw": "PM_IDW_mismo_dia",
        "ahc": "OM_AHC_mensual_medio_entrenamiento", "crudo": "OM_crudo", "media": "media_S0",
    },
}
COMPARE = [("hgb", "crudo"), ("hgb", "cercana"), ("hgb", "idw"), ("hgb", "ahc"), ("media", "hgb"),
           ("media", "idw")]


def mae_table(s, src, label, period):
    rows = []
    for scheme, g in s.groupby("scheme"):
        pm = g["pm"].mean()
        for c in src:
            e = g[c] - g["pm"]
            rows.append({"datos": label, "scheme": scheme, "periodo": period, "fuente": c, "n": len(g),
                         "suma_media_pm_mm": pm, "mae_mm": e.abs().mean(), "mae_rel_pct": 100 * e.abs().mean() / pm,
                         "rmse_mm": float(np.sqrt((e ** 2).mean())),
                         "rmse_rel_pct": 100 * float(np.sqrt((e ** 2).mean())) / pm})
    return rows


def boot_pairs(s, label, period):
    g = s[s.scheme == "F1_loso"].reset_index(drop=True)
    key = g["periodo"].str[:4] if label == "2020-2025" else g["periodo"].str[:7]
    block = (g["station_code"] + "_" + key).values
    ub, inv = np.unique(block, return_inverse=True)
    rng = np.random.default_rng(SEED)
    draws = rng.integers(0, len(ub), size=(NBOOT, len(ub)))
    counts = np.stack([np.bincount(d, minlength=len(ub)) for d in draws])  # replicas x bloques
    w = counts[:, inv].astype(float)  # peso de cada semana en cada replica
    pm = g["pm"].mean()
    names = PAIRS[label]
    rows = []
    for a, b in COMPARE:
        ea, eb = g[names[a]] - g["pm"], g[names[b]] - g["pm"]
        for metric, fa, fb in (("MAE", ea.abs(), eb.abs()), ("RMSE", ea ** 2, eb ** 2)):
            fa, fb = fa.values, fb.values
            if metric == "MAE":
                pt = fa.mean() - fb.mean()
                bs = (w @ fa - w @ fb) / w.sum(axis=1)
            else:
                pt = np.sqrt(fa.mean()) - np.sqrt(fb.mean())
                bs = np.sqrt((w @ fa) / w.sum(axis=1)) - np.sqrt((w @ fb) / w.sum(axis=1))
            lo, hi = np.percentile(bs, [2.5, 97.5])
            rows.append({"datos": label, "periodo": period, "metrica": metric, "a": names[a], "b": names[b],
                         "n": len(g), "n_bloques": len(ub), "suma_media_pm_mm": pm,
                         "dif_mm": pt, "ic_lo_mm": lo, "ic_hi_mm": hi,
                         "dif_pts": 100 * pt / pm, "ic_lo_pts": 100 * lo / pm, "ic_hi_pts": 100 * hi / pm})
    return rows


def run():
    mae, ic = [], []
    for label, (d, src) in (("2020-2025", S.daily_2020_2025()), ("2026", S.daily_2026())):
        for period in ("semana", "mes"):
            s = S.aggregate(d, src, period)
            mae += mae_table(s, src, label, period)
            ic += boot_pairs(s, label, period)
    mae, ic = pd.DataFrame(mae), pd.DataFrame(ic)
    mae.to_csv(S.RESULTS / "error_semanal_mae.csv", index=False, float_format="%.4f")
    ic.to_csv(S.RESULTS / "error_semanal_ic.csv", index=False, float_format="%.4f")
    v = mae[(mae.scheme == "F1_loso") & (mae.periodo == "semana")]
    print(v[["datos", "fuente", "n", "mae_mm", "mae_rel_pct", "rmse_rel_pct"]].to_string(index=False))
    print(ic[ic.periodo == "semana"][["datos", "metrica", "a", "b", "dif_pts", "ic_lo_pts", "ic_hi_pts"]]
          .to_string(index=False))
    return mae, ic


if __name__ == "__main__":
    run()
