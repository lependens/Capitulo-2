"""Estudio 03.6: comprobaciones INFORMATIVAS añadidas al ejecutar (2-1-2027), después de run.py.

No cambian criterios, ni run.py, ni la regla aplicada. Responden a los puntos 1 y 5 de AUDITORIA_PREVIA.md y
ayudan a leer el resultado:

1. Tabla de la regla del 90 %: proporción de días de O1 con el dato disponible, por estación, retraso k y hora,
   contando los «sin determinar» como «no» (la regla) y sin contarlos (auditoría, punto 1).
2. Jackknife de estación para H36.1 y H36.2 (2020-2025): se quita cada estación evaluada y se recalcula la
   diferencia de MAE semanal en puntos de %.
3. Monte Carlo frente a HGB-S0 y a MEDIA_IDEAL (2020-2025 y 2026): en cuántos sorteos gana la media operativa.
4. Descomposición (post hoc): media operativa a las 08 h quitando solo el domingo, o solo IB08, con la regla.

    python3 studies/03_6_semana_operativa/informativo.py   # -> results/informativo.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as R  # noqa: E402


def availability_props(o1):
    rows = []
    for s, g in o1.groupby("estacion"):
        for k in R.LAGS:
            for h in R.HOURS:
                v = g[f"disp_d{k}_{h:02d}h"].astype(str)
                v = v[v != "fuera_de_ventana"]
                det = v[v != "sin_determinar"]
                rows.append(dict(estacion=s, k=k, hora=h, n=len(v), prop_regla=float((v == "si").mean()),
                                 n_sin_determinar=int((v == "sin_determinar").sum()),
                                 prop_sin_sin_determinar=float((det == "si").mean()) if len(det) else None))
    return pd.DataFrame(rows)


def main():
    o1 = pd.read_csv(R.O1_DAYS, dtype=str)
    props = availability_props(o1)
    tab, wds = R.availability_table(o1)
    avail = R.rule90(tab)
    sys.path.insert(0, str(R.ROOT / "studies/03_2_loso_openmeteo_ml"))
    lc = R._load("loso_common", R.ROOT / "studies/03_2_loso_openmeteo_ml/loso_common.py")
    W = R.weight_matrix(lc.distances())
    frames = R.daily_frames()
    out = {"tabla_90": {}, "jackknife": {}, "montecarlo": {}, "descomposicion": {}}

    # 1. tabla (a las 08 h, por estacion y retraso)
    t8 = props[props.hora == 8]
    out["tabla_90"] = {
        "regla_08h": t8.pivot(index="estacion", columns="k", values="prop_regla").round(3).to_dict(orient="index"),
        "sin_sin_determinar_08h": t8.pivot(index="estacion", columns="k",
                                           values="prop_sin_sin_determinar").round(3).to_dict(orient="index"),
        "disponible_regla_08h": {s: [k for k in R.LAGS if avail[(s, k)][R.HOURS.index(8)]] for s in R.STATIONS},
        "disponible_sin_sin_determinar_08h": {
            s: [int(k) for k in t8[(t8.estacion == s) & (t8.prop_sin_sin_determinar >= R.THRESH)].k] for s in R.STATIONS},
    }
    props.to_csv(HERE / "results/disponibilidad_o1.csv", index=False, float_format="%.4f")

    # 2-4
    for label in ("2020-2025", "2026"):
        d = frames[label]
        P_frame = R.pm_pool([R.ROOT / ("data/reference/reference_2020_2025.csv" if label == "2020-2025"
                                       else "data/reference/reference_2026.csv")])
        P = P_frame.to_numpy(float)
        di, si, lag, wd = R.setup(d, P_frame)
        nd = len(P)
        h_i = R.HOURS.index(8)
        hgb = d["hgb"].to_numpy()
        full = R.idw_masked(P, np.ones_like(P, bool), W)[di, si]
        M = R.mask_rule(avail, lag, h_i, nd)
        oper, _ = R.oper_series(d, di, si, R.idw_masked(P, M, W))
        series = {"HGB_S0": hgb, "MEDIA_IDEAL": 0.5 * hgb + 0.5 * full, "MEDIA_OPER_08": oper}
        # descomposicion: solo sin domingo (k = 1) / solo sin IB08, resto toda la red
        M_dom = np.ones_like(P, bool)
        M_dom[lag == 1, :] = False
        M_ib8 = np.ones_like(P, bool)
        M_ib8[:, R.STATIONS.index("IB08")] = False
        series["SOLO_SIN_DOMINGO"] = R.oper_series(d, di, si, R.idw_masked(P, M_dom, W))[0]
        series["SOLO_SIN_IB08"] = R.oper_series(d, di, si, R.idw_masked(P, M_ib8, W))[0]
        # tabla de disponibilidad sin los «sin determinar» (auditoria, punto 1)
        tab2 = {key: m for key, m in tab.items()}
        avail2 = {}
        for (s, k) in tab2:
            p = t8[(t8.estacion == s) & (t8.k == k)].prop_sin_sin_determinar.iloc[0]
            avail2[(s, k)] = np.array([False] * len(R.HOURS))
            avail2[(s, k)][h_i] = p is not None and p >= R.THRESH
        series["MEDIA_OPER_08_sin_sin_determinar"] = R.oper_series(
            d, di, si, R.idw_masked(P, R.mask_rule(avail2, lag, h_i, nd), W))[0]
        s = R.weekly(d, series)
        out["descomposicion"][label] = {c: round(R.mae_pct(s, c), 3) for c in series}
        # jackknife de estacion
        jk = {}
        for st in R.STATIONS:
            g = s[s.station_code != st]
            pm = g["pm"].mean()
            f = lambda c: (g[c] - g["pm"]).abs().mean()  # noqa: E731
            jk[st] = dict(oper_menos_hgb=round(100 * (f("MEDIA_OPER_08") - f("HGB_S0")) / pm, 3),
                          oper_menos_ideal=round(100 * (f("MEDIA_OPER_08") - f("MEDIA_IDEAL")) / pm, 3))
        out["jackknife"][label] = jk
        # Monte Carlo
        mc = pd.read_csv(HERE / "results/montecarlo.csv.gz")
        m8 = mc[(mc.datos == label) & (mc.hora == 8)].mae_pct_semana
        out["montecarlo"][label] = dict(
            hgb_s0=round(R.mae_pct(s, "HGB_S0"), 3), media_ideal=round(R.mae_pct(s, "MEDIA_IDEAL"), 3),
            mc_min=round(float(m8.min()), 3), mc_max=round(float(m8.max()), 3),
            frac_sorteos_mejor_que_hgb=float((m8 < R.mae_pct(s, "HGB_S0")).mean()),
            frac_sorteos_mejor_que_ideal=float((m8 < R.mae_pct(s, "MEDIA_IDEAL")).mean()))
    (HERE / "results/informativo.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                                                   encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
