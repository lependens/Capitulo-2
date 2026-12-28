"""Estudio 06.4, fase A: suma semanal, bootstrap, hipotesis, regla literal (config/thresholds_estudio_06_4.json) y
regla de servicio de la adenda 1 (config/thresholds_estudio_06_4_adenda1.json).

Decisiones A5-A9 del README, fijadas antes de cruzar ninguna prevision real con la PM. No lee ficheros.
Deltas en puntos de % de la suma semanal real media: 100 x (suma |error a| - suma |error b|) / suma PM.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SEED, REPS = 20261126, 2000
MARGEN_PTS = 5.0
UMBRAL_SERVICIO_PTS = 1.5  # adenda 1; fase_a.py comprueba que coincide con el JSON
ESQUEMAS = ("estacion_mes", "semana_red", "jerarquico")
ESTACIONES_ANIO = {12: "invierno", 1: "invierno", 2: "invierno", 3: "primavera", 4: "primavera", 5: "primavera",
                   6: "verano", 7: "verano", 8: "verano", 9: "otono", 10: "otono", 11: "otono"}
ALT_BINS, ALT_LABELS = [-np.inf, 200, 400, 800, np.inf], ["0-200 m", "200-400 m", "400-800 m", "mas de 800 m"]


def semanas(pred, metodos):
    """Suma D+1..D+7 por (estacion, emision) con los 7 horizontes en la cohorte. d1 = primer dia objetivo."""
    g = pred.groupby(["station_code", "issue_date"])
    w = g.agg(n=("lead_days", "nunique"), d1=("date", "min"), pm=("pm", "sum"),
              **{m: (m, "sum") for m in metodos}).reset_index()
    w = w[w.n == 7].drop(columns="n").reset_index(drop=True)
    for m in metodos:
        w[f"ae_{m}"] = (w[m] - w.pm).abs()
    d1 = pd.to_datetime(w.d1)
    w["mes"] = w.d1.str[:7]
    w["semana"] = d1.dt.strftime("%G-%V")
    w["estacion_anio"] = d1.dt.month.map(ESTACIONES_ANIO)
    return w


def _sumas(w, a, b, clave):
    cod, uniq = pd.factorize(clave)
    k = len(uniq)
    return np.column_stack([np.bincount(cod, w[f"ae_{a}"], k), np.bincount(cod, w[f"ae_{b}"], k),
                            np.bincount(cod, w.pm, k)])


def _pts(tot):
    return 100 * (tot[:, 0] - tot[:, 1]) / tot[:, 2]


def _bloques(s, reps, seed):
    idx = np.random.default_rng(seed).integers(0, len(s), size=(reps, len(s)))
    return _pts(np.column_stack([s[:, j][idx].sum(1) for j in range(3)]))


def _jerarquico(w, a, b, reps, seed):
    """A7: estaciones con reemplazo y, dentro de cada una, meses con reemplazo (2 anios son pocos para remuestrear)."""
    est = [_sumas(x, a, b, x.mes) for _, x in w.groupby("station_code")]
    k = np.array([len(x) for x in est])
    pad = np.zeros((len(est), k.max(), 3))
    for i, x in enumerate(est):
        pad[i, :len(x)] = x
    rng = np.random.default_rng(seed)
    out = np.empty((reps, 3))
    for r in range(reps):
        s = rng.integers(0, len(est), size=len(est))
        m = np.floor(rng.random((len(s), k.max())) * k[s][:, None]).astype(int)
        usa = np.arange(k.max())[None, :] < k[s][:, None]
        out[r] = (pad[s[:, None], m] * usa[..., None]).sum((0, 1))
    return _pts(out)


def comparar(w, a, b, reps=REPS, seed=SEED):
    """a - b en la suma semanal con los tres esquemas (IC95 e IC90)."""
    tot = np.array([[w[f"ae_{a}"].sum(), w[f"ae_{b}"].sum(), w.pm.sum()]])
    out = {"a": a, "b": b, "n": int(len(w)), "estaciones": int(w.station_code.nunique()),
           "mae_pct_a": float(100 * tot[0, 0] / tot[0, 2]), "mae_pct_b": float(100 * tot[0, 1] / tot[0, 2]),
           "delta_pts": float(_pts(tot)[0]), "delta_mm": float((tot[0, 0] - tot[0, 1]) / len(w))}
    dist = {"estacion_mes": lambda: _bloques(_sumas(w, a, b, w.station_code + "|" + w.mes), reps, seed),
            "semana_red": lambda: _bloques(_sumas(w, a, b, w.semana), reps, seed),
            "jerarquico": lambda: _jerarquico(w, a, b, reps, seed)}
    for e in ESQUEMAS:
        q = np.percentile(dist[e](), [2.5, 97.5, 5, 95])
        out[e] = {"ic95": [float(q[0]), float(q[1])], "ic90": [float(q[2]), float(q[3])]}
    return out


def mejor(c):
    """a < b: cumple con el IC95 principal; solida si los tres IC95 quedan por debajo de 0."""
    ok = {e: c[e]["ic95"][1] < 0 for e in ESQUEMAS}
    return {"cumple": ok["estacion_mes"], "solida": all(ok.values()), "por_esquema": ok}


def equivalente(c, margen=MARGEN_PTS):
    ok = {e: -margen < c[e]["ic90"][0] and c[e]["ic90"][1] < margen for e in ESQUEMAS}
    return {"cumple": ok["estacion_mes"], "solida": all(ok.values()), "por_esquema": ok, "margen_pts": margen}


def hipotesis(w, **k):
    c1, c2, c3 = (comparar(w, "HGB_PL", "CLIMA", **k), comparar(w, "RAW_AHC", "CLIMA", **k),
                  comparar(w, "HGB_PL", "RAW_AHC", **k))
    return {"H64_1": {**mejor(c1), "comparacion": c1}, "H64_2": {**mejor(c2), "comparacion": c2},
            "H64_3": {**equivalente(c3), "comparacion": c3}}


def regla(h):
    """regla_interpretacion original, literal (con la adenda 1, solo se informa). Si dos partes de la regla se contradicen no elige: lo dice (A9)."""
    s1, s2, eq = h["H64_1"]["solida"], h["H64_2"]["solida"], h["H64_3"]["cumple"]
    c3 = h["H64_3"]["comparacion"]
    menor = "HGB_PL" if c3["delta_pts"] < 0 else "RAW_AHC"
    avisos = []
    if not (s1 or s2):
        return {"parte": 3, "sirve": "CLIMA", "quitar_sin_error_conocido": False, "avisos": avisos,
                "texto": "Ninguno gana a la climatologia con solidez: la web muestra la climatologia como referencia y "
                         "la prevision sigue «experimental»."}
    if eq:
        parte, sirve = 2, "RAW_AHC"
    else:
        parte, sirve = 1, menor
        lo, hi = c3["estacion_mes"]["ic95"]
        if lo <= 0 <= hi:
            avisos.append("H64_3 no se cumple y tampoco hay diferencia clara: se toma el de menor error")
    if not {"HGB_PL": s1, "RAW_AHC": s2}[sirve]:
        avisos.append(f"la regla sirve {sirve}, pero solo el otro gana a la climatologia con solidez: decide el director")
    return {"parte": parte, "sirve": sirve, "quitar_sin_error_conocido": True, "avisos": avisos,
            "texto": f"La web puede ofrecer la prevision de la semana con su error medido; se sirve {sirve}."}


def regla_servicio(h, umbral=UMBRAL_SERVICIO_PTS):
    """Adenda 1: que metodo se sirve. Sustituye al punto (2) de la regla original; H64_1-H64_3 no cambian."""
    solida = {"HGB_PL": h["H64_1"]["solida"], "RAW_AHC": h["H64_2"]["solida"]}
    c = h["H64_3"]["comparacion"]
    condiciones = {"diferencia_suficiente": c["delta_pts"] <= -umbral, "gana_con_solidez": mejor(c)["solida"]}
    elegido, punto = ("HGB_PL", 1) if all(condiciones.values()) else ("RAW_AHC", 2)
    otro = {"HGB_PL": "RAW_AHC", "RAW_AHC": "HGB_PL"}[elegido]
    if not any(solida.values()):
        sirve, punto = "CLIMA", 4
    elif not solida[elegido]:
        sirve, punto = otro, 3
    else:
        sirve = elegido
    out = {"punto": punto, "sirve": sirve, "umbral_pts": umbral, "HGB_PL_menos_RAW_AHC_pts": c["delta_pts"],
           "condiciones_HGB_PL": condiciones, "quitar_sin_error_conocido": sirve != "CLIMA"}
    if sirve == "CLIMA":
        out["texto"] = ("Ninguno gana a la climatologia con solidez: climatologia como referencia y prevision "
                        "«experimental».")
        return out
    alt = {"HGB_PL": "RAW_AHC", "RAW_AHC": "HGB_PL"}[sirve]
    # > 0: el metodo servido falla menos que el otro; < 0: se pierden esos puntos por servirlo
    out["puntos_ganados_frente_al_otro"] = -c["delta_pts"] if sirve == "HGB_PL" else c["delta_pts"]
    g = out["puntos_ganados_frente_al_otro"]
    out["texto"] = (f"Se sirve {sirve} con su error medido; " + ("gana" if g >= 0 else "pierde")
                    + f" {abs(g):.1f} puntos de error frente a {alt}.").replace(".", ",", 1)
    return out


# ---------------------------------------------------------------- tablas
def tabla_semanal(w, metodos, ambito="todas"):
    out = []
    for m in metodos:
        e = w[m] - w.pm
        out.append({"ambito": ambito, "metodo": m, "n": len(w), "estaciones": w.station_code.nunique(),
                    "suma_real_media_mm": w.pm.mean(), "mae_mm": e.abs().mean(), "mae_pct": 100 * e.abs().sum() / w.pm.sum(),
                    "rmse_mm": float(np.sqrt((e ** 2).mean())), "sesgo_mm": e.mean(), "sesgo_pct": 100 * e.sum() / w.pm.sum()})
    return pd.DataFrame(out)


def tabla_horizonte(pred, metodos):
    out = []
    for L, g in pred.groupby("lead_days"):
        for m in metodos:
            e = g[m] - g.pm
            out.append({"lead": L, "metodo": m, "n": len(g), "mae_mm": e.abs().mean(),
                        "mae_pct": 100 * e.abs().sum() / g.pm.sum(), "rmse_mm": float(np.sqrt((e ** 2).mean())),
                        "sesgo_mm": e.mean()})
    return pd.DataFrame(out)


def error_para_la_web(w, m, reps=REPS, seed=SEED):
    """Lo que puede anunciar la web del metodo servido: error medio con IC95, por epoca y reparto."""
    s = _sumas(w.assign(ae_cero=0.0), m, "cero", w.station_code + "|" + w.mes)
    ic = np.percentile(_bloques(s, reps, seed), [2.5, 97.5])
    ape = 100 * w[f"ae_{m}"] / w.pm.clip(lower=1e-9)
    por = w.groupby("station_code").apply(lambda x: 100 * x[f"ae_{m}"].sum() / x.pm.sum(), include_groups=False)
    return {"metodo": m, "mae_mm": float(w[f"ae_{m}"].mean()), "mae_pct": float(100 * w[f"ae_{m}"].sum() / w.pm.sum()),
            "mae_pct_ic95": [float(x) for x in ic],
            "por_epoca_pct": {k: float(100 * x[f"ae_{m}"].sum() / x.pm.sum()) for k, x in w.groupby("estacion_anio")},
            "semanas_con_error_menor_que_pct": {str(k): float(100 * (ape < k).mean()) for k in (10, 15, 20, 25)},
            "error_absoluto_mm_p50_p80_p90": [float(x) for x in np.percentile(w[f"ae_{m}"], [50, 80, 90])],
            "mae_pct_por_estacion_p10_p50_p90": [float(x) for x in np.percentile(por, [10, 50, 90])]}
