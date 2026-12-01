"""Estudio 05.1: correcciones de la lluvia de Open-Meteo con la de SIAR (config/thresholds_v5_1.json, congelado).

Todas se ajustan por particion SOLO con las estaciones de entrenamiento de esa particion y SOLO con DESARROLLO
(2004-2019); la estacion evaluada no entra nunca (tests en tests/test_estudio_05_1.py).

- OM_umbral: dias de OM por debajo de u a 0, u en {0.5, 1, 2, 3} elegido para igualar la frecuencia de dias > 1 mm
  de SIAR (todas las estaciones de entrenamiento juntas, dias con las dos lluvias). Empate: el u menor.
- OM_cuantiles (PRINCIPAL): mapeo de cuantiles empirico por mes natural, OM -> SIAR, con los pares de las estaciones
  de entrenamiento. Detalle de implementacion (no lo fija el JSON):
    * 0 de OM -> 0 (no se crea lluvia en un dia seco);
    * v > 0: probabilidad p = p0_om + (1 - p0_om) F+(v), con p0_om la fraccion de dias secos de OM y F+ la
      distribucion empirica de los dias con lluvia de OM (posiciones (rango - 0,5) / n, interpolacion lineal);
      salida = cuantil p de SIAR (interpolacion lineal), que es 0 si p cae en la masa de dias secos de SIAR;
    * por encima del maximo de OM: el cuantil maximo de SIAR mas el exceso (extrapolacion constante).
- SIAR_IDW: IDW de potencia 2 de la lluvia SIAR del mismo dia de las estaciones de entrenamiento con dato.
"""

import math

import numpy as np

THRESHOLDS = (0.5, 1.0, 2.0, 3.0)
WET = 1.0  # mm: frecuencia de dias > 1 mm


# --------------------------------------------------------------------------------------- umbral
def apply_threshold(om, u):
    om = np.asarray(om, dtype=float)
    return np.where(om < u, 0.0, om)


def fit_threshold(om, siar, candidates=THRESHOLDS):
    """u que iguala la frecuencia de dias > 1 mm de OM umbralizada a la de SIAR (pares)."""
    om, siar = np.asarray(om, float), np.asarray(siar, float)
    target = float(np.mean(siar > WET))
    gaps = [(abs(float(np.mean(apply_threshold(om, u) > WET)) - target), u) for u in candidates]
    return min(gaps)[1]


# ----------------------------------------------------------------------------------- cuantiles
def fit_qmap_month(om, siar):
    om, siar = np.asarray(om, float), np.asarray(siar, float)
    pos = np.sort(om[om > 0])
    p0 = float(np.mean(om <= 0))
    return {"p0_om": p0, "om_pos": pos, "siar_sorted": np.sort(siar), "n": len(om)}


def _siar_quantile(m, p):
    s = m["siar_sorted"]
    n = len(s)
    # cuantil con posiciones (rango - 0,5) / n, interpolacion lineal y extremos constantes
    pp = (np.arange(1, n + 1) - 0.5) / n
    return np.interp(p, pp, s)


def apply_qmap_month(m, v):
    v = np.asarray(v, float)
    out = np.zeros_like(v)
    pos = m["om_pos"]
    wet = v > 0
    if not wet.any() or len(pos) == 0:
        return out
    n = len(pos)
    # posicion media de los empates: rango medio por valor unico
    uniq, first = np.unique(pos, return_index=True)
    last = np.append(first[1:], n) - 1
    fpos = ((first + last) / 2 + 0.5) / n
    x = v[wet]
    f = np.interp(x, uniq, fpos)
    # por debajo del minimo positivo de OM: proporcional dentro del primer escalon
    low = x < uniq[0]
    f[low] = fpos[0] * x[low] / uniq[0]
    p = m["p0_om"] + (1 - m["p0_om"]) * f
    y = _siar_quantile(m, p)
    top = x > uniq[-1]
    y[top] = m["siar_sorted"][-1] + (x[top] - uniq[-1])
    out[wet] = np.maximum(y, 0.0)
    return out


def fit_qmap(om, siar, months):
    """Mapas por mes natural (1-12) con los pares (om, siar) y su mes."""
    om, siar, months = np.asarray(om, float), np.asarray(siar, float), np.asarray(months)
    return {mm: fit_qmap_month(om[months == mm], siar[months == mm]) for mm in range(1, 13)}


def apply_qmap(maps, v, months):
    v, months = np.asarray(v, float), np.asarray(months)
    out = np.zeros_like(v)
    for mm in range(1, 13):
        k = months == mm
        if k.any():
            out[k] = apply_qmap_month(maps[mm], v[k])
    return out


# -------------------------------------------------------------------------------------------- IDW
def haversine(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def idw_series(target_pos, train_values, train_pos, power=2.0):
    """train_values: dict estacion -> array diario (nan = sin dato). Media ponderada 1/d^2 de las que tienen dato."""
    names = sorted(train_values)
    w = np.array([1.0 / haversine(target_pos, train_pos[s]) ** power for s in names])
    V = np.vstack([np.asarray(train_values[s], float) for s in names])
    ok = ~np.isnan(V)
    num = np.where(ok, V * w[:, None], 0.0).sum(axis=0)
    den = np.where(ok, w[:, None], 0.0).sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / den, np.nan)


# -------------------------------------------------------------------------------- ajuste por fold
def fit_fold(pairs, train):
    """pairs: DataFrame (station_code, date, om, siar) de DESARROLLO. Ajusta umbral y cuantiles SOLO con `train`."""
    d = pairs[pairs.station_code.isin(train)].dropna(subset=["om", "siar"])
    d = d[(d.date >= "2004-01-01") & (d.date <= "2019-12-31")]
    months = d.date.str[5:7].astype(int).to_numpy()
    return {
        "train": sorted(train),
        "n_pares": int(len(d)),
        "u": fit_threshold(d.om, d.siar),
        "frec_siar_gt1": float(np.mean(d.siar > WET)),
        "frec_om_gt1": float(np.mean(d.om > WET)),
        "qmap": fit_qmap(d.om, d.siar, months),
    }
