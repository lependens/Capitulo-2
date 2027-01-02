"""Estudio 15: la logica, sin datos de disco salvo las listas publicadas (thresholds_v15.json y v15_1.json).

Decisiones que los JSON no fijan (escritas ANTES de calcular ningun error del estudio):
  K1 bloques: k-medias en cada comunidad sobre (lat, lon x cos(lat media)), n_init=10, semilla 20261126;
     n = max(2, n_estaciones / 10 redondeado con el 0,5 hacia arriba).
  K2 medidas de clima (Open-Meteo 2017-2019): temperatura media = media de (tmax+tmin)/2; amplitud anual = mes mas
     calido menos mes mas frio (medias de cada mes del anio); rango diurno = media de tmax-tmin; humedad = media de
     rh_mean_pct; viento = media de wind10_mean_ms; radiacion = media de shortwave_sum_mj_m2. Se tipifican con la media
     y la desviacion (ddof=0) de las 251.
  K3 grupos de clima: un solo k-medias con las 251 (no usa la PM); la estacion escondida va a su centro mas cercano.
  K4 el minimo de 20 se cuenta despues de quitar el bloque escondido. Vale para GRAN_ZONA, CLIMA y ALTURA.
  K5 PARECIDAS: las 60 mas cercanas (distancia euclidea en las medidas tipificadas) al centro del bloque, fuera de el.
     En una region nueva se hacen sus bloques con K1 y se ajusta un modelo por bloque.
  K6 empate exacto en P2: NACIONAL, CLIMA, ALTURA, PARECIDAS.
  K7 semanas lunes-domingo con los 7 dias; el anio y el mes de una semana son los de su lunes.
  K8 red (mezclas): IDW de potencia 2 del dia. Pool = «todas las estaciones de las listas de los estudios 07 y 10 menos
     la evaluada» (adenda 1): las 251 mas las 4 de Galicia, como el pool G2 del estudio 10. La PM de Galicia solo entra
     como vecina: ni entrena ni se evalua.
  K9 reglas con umbral: «0,5 puntos o mas» es delta <= -0,5; «0,2 o mas» es delta <= -0,2; sin redondear antes.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent

SEED, NB = 20261126, 2000
AE = ["Andalucia", "Extremadura"]
LOCALES = ["MU", "CLM", "CV"]
COMUNIDADES = AE + LOCALES
N_ESPERADO = {"Andalucia": 90, "Extremadura": 36, "MU": 29, "CLM": 40, "CV": 56}
N_GALICIA = 4
ZONAS = {"Andalucia": "Sur", "Extremadura": "Sur", "CV": "Este", "MU": "Este", "CLM": "Centro"}
CANDIDATOS = ["M_AE", "LOCAL", "GRAN_ZONA", "NACIONAL", "CLIMA", "ALTURA", "PARECIDAS"]
ELEGIBLES = ["NACIONAL", "CLIMA", "ALTURA", "PARECIDAS"]                     # K6: en este orden
MIN_GRUPO, N_PARECIDAS = 20, 60
MEDIDAS = ["t_media", "amplitud", "rango_diurno", "humedad", "viento", "radiacion"]
Z = [f"z_{m}" for m in MEDIDAS]
MARGEN_P1, MARGEN_S3 = 0.5, 0.2
PERIODOS = {"2017-2019": ("2017-01-01", "2019-12-31"), "2020-2025": ("2020-01-01", "2025-12-31"),
            "2026": ("2026-01-01", "2026-10-31")}


# ------------------------------------------------------------------------------------------------ listas y candado
def listas(studies=STUDIES):
    """Las 251 del estudio y las 4 de Galicia que solo son vecinas de red (columna `estudio`)."""
    cols = ["station_code", "region", "latitude_deg", "longitude_deg_derived", "altitude_m"]

    def cruzar(carpeta, regiones):
        d = studies / carpeta / "data"
        cat, inc = pd.read_csv(d / "catalogo_descarga.csv"), pd.read_csv(d / "estaciones_incluidas.csv")
        inc = inc[inc.region.isin(regiones)][["station_code"]]
        return inc.merge(cat[cols], on="station_code", how="left", validate="one_to_one")

    fuera = set(pd.read_csv(studies / "06_1_limpieza_hgb/data/excluidas.csv").station_code)
    ae = cruzar("06_andalucia_extremadura", AE)
    st = pd.concat([ae[~ae.station_code.isin(fuera)], cruzar("07_validacion_externa", ["MU", "CLM"]),
                    cruzar("10_mas_regiones", ["CV"])], ignore_index=True).assign(estudio=True)
    gal = cruzar("07_validacion_externa", ["GAL"]).assign(estudio=False)
    out = pd.concat([st, gal], ignore_index=True)
    n = st.region.value_counts().to_dict()
    if n != N_ESPERADO or len(gal) != N_GALICIA or out.station_code.duplicated().any() or out.isna().any().any():
        raise SystemExit(f"las listas publicadas no son las del JSON: {n}, Galicia {len(gal)}")
    return out.set_index("station_code")


def ignorables(studies=STUDIES):
    """Estaciones de Andalucia y Extremadura descargadas por el 06 que no entran (J01 y la que no cumplio la regla)."""
    cat = pd.read_csv(studies / "06_andalucia_extremadura/data/catalogo_descarga.csv")
    return set(cat[cat.region.isin(AE)].station_code) - set(listas(studies).index)


def leer_pm(path, permitidas, ignorar=()):
    """Lee la PM de un fichero. Si trae UNA estacion que no esta permitida, se niega ANTES de leer ningun valor.

    Nunca lee EtPMon. `ignorar`: codigos que pueden venir en el fichero y se tiran."""
    codigos = set(pd.read_csv(path, usecols=["station_code"]).station_code.astype(str))
    malas = sorted(codigos - set(permitidas) - set(ignorar))
    if malas:
        raise SystemExit(f"CANDADO: {len(malas)} estaciones no permitidas ({', '.join(malas[:5])}...). "
                         "No se lee su PM.")
    d = pd.read_csv(path, usecols=["station_code", "date", "ET0_PM_FAO56_V1", "quality_status"])
    return d[d.station_code.isin(set(permitidas))].reset_index(drop=True)


# ------------------------------------------------------------------------------------------------ bloques y grupos
def n_bloques(n):
    return max(2, int(math.floor(n / 10 + 0.5)))


def bloques(st):
    """K1. st: indice station_code, con region, latitude_deg y longitude_deg_derived. Devuelve Series 'REGION-k'."""
    from sklearn.cluster import KMeans
    out = {}
    for region, g in st.groupby("region", sort=True):
        g = g.sort_index()
        lat = g.latitude_deg.to_numpy(float)
        xy = np.column_stack([lat, g.longitude_deg_derived.to_numpy(float) * math.cos(math.radians(lat.mean()))])
        k = min(n_bloques(len(g)), len(g))
        lab = KMeans(k, n_init=10, random_state=SEED).fit_predict(xy)
        out.update({s: f"{region}-{int(x)}" for s, x in zip(g.index, lab)})
    return pd.Series(out).reindex(st.index)


def medidas_clima(om, codigos, minimo=1000):
    """K2. om: station_code, date y columnas de Open-Meteo. Solo usa 2017-2019; nunca la PM."""
    ini, fin = PERIODOS["2017-2019"]
    cols = ["tmax_c", "tmin_c", "rh_mean_pct", "wind10_mean_ms", "shortwave_sum_mj_m2"]
    d = om[(om.date >= ini) & (om.date <= fin) & om.station_code.isin(codigos)].dropna(subset=cols)
    n = d.groupby("station_code").size().reindex(codigos, fill_value=0)
    if (n < minimo).any():
        cortas = list(n[n < minimo].index)
        raise SystemExit(f"faltan entradas de Open-Meteo 2017-2019 en {len(cortas)} estaciones ({cortas[:5]}...)")
    t = (d.tmax_c + d.tmin_c) / 2
    d = d.assign(t=t, rango=d.tmax_c - d.tmin_c, mes=d.date.str[5:7])
    g = d.groupby("station_code")
    mens = d.groupby(["station_code", "mes"]).t.mean().groupby("station_code")
    out = pd.DataFrame({"t_media": g.t.mean(), "amplitud": mens.max() - mens.min(), "rango_diurno": g.rango.mean(),
                        "humedad": g.rh_mean_pct.mean(), "viento": g.wind10_mean_ms.mean(),
                        "radiacion": g.shortwave_sum_mj_m2.mean()})
    return out.reindex(codigos)


def tipificar(m, media=None, desv=None):
    media = m[MEDIDAS].mean() if media is None else media
    desv = m[MEDIDAS].std(ddof=0) if desv is None else desv
    z = (m[MEDIDAS] - media) / desv
    z.columns = Z
    return z, media, desv


def grupos_clima(z):
    """K3. Devuelve (Series de grupo 0..2, centros 3x6)."""
    from sklearn.cluster import KMeans
    km = KMeans(3, n_init=50, random_state=SEED).fit(z[Z].to_numpy(float))
    return pd.Series(km.labels_.astype(int), index=z.index), km.cluster_centers_


def grupo_altura(alt):
    return 0 if alt < 200 else 1 if alt < 500 else 2


def mas_cercanas(centro, z, candidatas, n=N_PARECIDAS):
    """K5. Las n candidatas mas cercanas a `centro` (empates por codigo)."""
    cand = sorted(candidatas)
    d = np.sqrt(((z.loc[cand, Z].to_numpy(float) - np.asarray(centro, float)) ** 2).sum(1))
    return [cand[i] for i in np.argsort(d, kind="stable")[:n]]


def entrenamiento(cand, s, st):
    """Estaciones con las que aprende `cand` para evaluar s, y una marca (o None).

    st: las 251, con region, bloque, clima, altura y Z. El bloque de s no entra nunca."""
    fila = st.loc[s]
    fuera = st[st.bloque != fila.bloque]
    marca = None
    if cand == "M_AE":
        sel = fuera[fuera.region.isin(AE)]
    elif cand == "LOCAL":
        sel = fuera[fuera.region == fila.region]
        marca = "menos de 20" if len(sel) < MIN_GRUPO else None
    elif cand == "NACIONAL":
        sel = fuera
    elif cand == "PARECIDAS":
        centro = st.loc[st.bloque == fila.bloque, Z].mean().to_numpy(float)
        return frozenset(mas_cercanas(centro, st, list(fuera.index))), None
    else:
        if cand == "GRAN_ZONA":
            sel = fuera[fuera.region.map(ZONAS) == ZONAS[fila.region]]
        elif cand == "CLIMA":
            sel = fuera[fuera.clima == fila.clima]
        elif cand == "ALTURA":
            sel = fuera[fuera.altura == fila.altura]
        else:
            raise KeyError(cand)
        if len(sel) < MIN_GRUPO:
            sel, marca = fuera, "usa NACIONAL"
    return frozenset(sel.index), marca


# ------------------------------------------------------------------------------------------------ estadistica
def semanas(d, metodos):
    """K7. d: station_code, region, date, pm y una columna por metodo (ya filtrado a la cohorte)."""
    d = d.assign(semana=pd.to_datetime(d.date).dt.to_period("W-SUN"))
    w = d.groupby(["station_code", "region", "semana"], as_index=False).agg(
        n=("pm", "size"), pm=("pm", "sum"), **{m: (m, "sum") for m in metodos})
    w = w[w.n == 7].copy()
    lunes = w.semana.dt.start_time
    w["anio"], w["mes"] = lunes.dt.year, lunes.dt.strftime("%Y-%m")
    return w.reset_index(drop=True)


def mae_pct(w, m):
    return 100 * float((w[m] - w.pm).abs().sum() / w.pm.sum())


def media_comunidades(w, m):
    """Metrica principal: el error por comunidad, y las cinco con el mismo peso."""
    return float(np.mean([mae_pct(w[w.region == c], m) for c in COMUNIDADES]))


def _sumas(w, a, b):
    x = pd.DataFrame({"s": w.station_code, "mes": w.mes, "ea": (w[a] - w.pm).abs(), "eb": (w[b] - w.pm).abs(),
                      "pm": w.pm})
    return x.groupby(["s", "mes"])[["ea", "eb", "pm"]].sum()


def _resumen(g, dd):
    t = g.sum()
    return {"delta_pts": float(100 * (t.ea - t.eb) / t.pm),
            "ic95": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))],
            "ic90": [float(np.percentile(dd, 5)), float(np.percentile(dd, 95))]}


def jerarquico(w, a, b, n_boot=NB, seed=SEED):
    """Estaciones con reemplazo y, dentro de cada una, meses con reemplazo. Delta (a - b) en puntos."""
    g = _sumas(w, a, b)
    por_est = [x.to_numpy(float) for _, x in g.groupby(level=0)]
    rng = np.random.default_rng(seed)
    dd = np.empty(n_boot)
    for i in range(n_boot):
        tot = np.zeros(3)
        for j in rng.integers(0, len(por_est), size=len(por_est)):
            m = por_est[j]
            tot += m[rng.integers(0, len(m), size=len(m))].sum(0)
        dd[i] = 100 * (tot[0] - tot[1]) / tot[2]
    return _resumen(g, dd)


def estacion_mes(w, a, b, n_boot=NB, seed=SEED):
    """El de bloques estacion-mes, al lado."""
    g = _sumas(w, a, b)
    x = g.to_numpy(float)
    rng = np.random.default_rng(seed)
    dd = np.empty(n_boot)
    for i in range(n_boot):
        t = x[rng.integers(0, len(x), size=len(x))].sum(0)
        dd[i] = 100 * (t[0] - t[1]) / t[2]
    return _resumen(g, dd)


# ------------------------------------------------------------------------------------------------ reglas
def regla_p1(h):
    """h: salida de jerarquico(w, 'LOCAL', 'M_AE')."""
    if h["delta_pts"] <= -MARGEN_P1 and h["ic95"][1] < 0:
        return "conviene el modelo propio"
    if h["ic90"][0] > -MARGEN_P1 and h["ic90"][1] < MARGEN_P1:
        return "empatan"
    return "no se puede decir"


def finalista(medias):
    """P2 literal: el de menor error medio entre los que valen para una region nueva."""
    return min(ELEGIBLES, key=lambda c: (medias[c], ELEGIBLES.index(c)))


def adenda1(p1, w):
    """S1, S2 y S3 de thresholds_v15_1.json en una comunidad.

    p1: texto de regla_p1. w: semanas 2020-2025 de la comunidad con LOCAL, M_AE, MEZCLA_LOCAL, MEZCLA_M_AE e IDW."""
    anios = {int(a): mae_pct(g, "LOCAL") - mae_pct(g, "M_AE") for a, g in w.groupby("anio")}
    d2 = mae_pct(w, "LOCAL") - mae_pct(w, "M_AE")
    d3 = mae_pct(w, "MEZCLA_LOCAL") - mae_pct(w, "MEZCLA_M_AE")
    s1 = p1 == "conviene el modelo propio"
    s2 = bool(d2 < 0 and sum(v < 0 for v in anios.values()) >= 4 and len(anios) == 6)
    s3 = bool(d3 <= -MARGEN_S3)
    return {"S1": s1, "S2": s2, "S3": s3, "servir_local": bool(s1 and s2 and s3),
            "falla": [n for n, v in (("S1", s1), ("S2", s2), ("S3", s3)) if not v],
            "LOCAL_menos_M_AE_2020_2025_pts": float(d2), "por_anio_pts": anios,
            "mezcla_LOCAL_menos_mezcla_M_AE_pts": float(d3),
            "mae_semanal_pct": {m: mae_pct(w, m) for m in ("LOCAL", "M_AE", "MEZCLA_LOCAL", "MEZCLA_M_AE", "IDW")}}


def dias_incompletos(om, codigos, columnas):
    """{estacion: dias que le faltan de 2017-2019 con todas las columnas finitas}. Solo las incompletas."""
    ini, fin = PERIODOS["2017-2019"]
    total = len(pd.date_range(ini, fin))
    d = om[om.station_code.isin(codigos) & (om.date >= ini) & (om.date <= fin)]
    d = d[np.isfinite(d[columnas].to_numpy(float)).all(1)]
    n = d.groupby("station_code").date.nunique()
    return {c: total - int(n.get(c, 0)) for c in sorted(codigos) if n.get(c, 0) < total}
