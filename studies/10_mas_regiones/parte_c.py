"""Estudio 10, parte C: prevision de la ET0 de D+1..D+7 en C. Valenciana, Murcia y CLM, sin reentrenar alli.
Criterios: config/thresholds_v10.json (parte_C), config/thresholds_v10_adenda1.json y config/thresholds_v10_adenda2.json.

    python studies/10_mas_regiones/parte_c.py bajar     --tars DIR       previous runs de la release datos-10-om (gh)
    python studies/10_mas_regiones/parte_c.py preparar  --tars DIR --datos064 D64 --work W --datos D
    python studies/10_mas_regiones/parte_c.py control   --datos064 D64   reproduce cifras publicadas del 06.4
    python studies/10_mas_regiones/parte_c.py simular   --datos D [--caso bueno|inutil|no_lineal]     datos INVENTADOS
    python studies/10_mas_regiones/parte_c.py calcular  --datos D [--salida S]

D64 es la carpeta que deja `studies/06_4_prevision_peninsula/fase_a.py bajar` y `preparar --productos previous_runs`,
con la reference_ae.csv.gz de la release datos-06. W es la de `run.py preparar` con --pm10. D, fuera del repo.
`calcular` no usa datos reales mientras falte un trozo de previous runs o haya codigo sin confirmar en git, ni escribe
resultados simulados dentro del estudio.

Importa sin copiar el fase_a.py del 06.4 (tablas, AHC, HGB por horizonte, simulacion) y su estadistica064.py. Se carga
una copia propia de fase_a.py con el catalogo ampliado: las 126 y las 118 de la parte C.

Decisiones de implementacion (los JSON no las fijan; escritas el 2026-12-28, antes de descargar ninguna prevision):
  K1 cohorte: filas con PM valida y todos los metodos; semana = emision con los 7 dias (D+1..D+7) en la cohorte y
     fechas objetivo en 2025-01-01..2026-10-31. Una emision por dia, asi que las semanas se solapan (como el 06.4).
  K2 RAW_AHC: coeficiente medio de las 126 en 2017-2019 (el de la web). HGB_PL: por horizonte, entrenado con las 126
     completas (en el 06.4 se quitaba el grupo de la evaluada; aqui la evaluada es de otra region).
  K3 CLIMA y CLIMA_IDW: PM 2004-2019, dias del anio a 7 o menos (15 dias), `climatology` del 04. La IDW usa todas las
     demas estaciones (126 + parte C), sin radio maximo.
  K4 H10_6, H10_7 y H10_8: solida = IC 95 % por debajo de 0 en los tres esquemas de la adenda (estaciones enteras;
     jerarquico, estaciones y meses; semanas de red). H10_4: los dos de thresholds_v10.json (estaciones y jerarquico).
  K5 H10_5: 1,25 x el MAE semanal de RAW_AHC publicado por la fase A del 06.4.
  K6 manda la regla E1-E4 de la adenda 2 («se juzga lo que se sirve») y D5 de la adenda 1. Se informan, sin decidir,
     D1-D4 de la adenda 1 (con el metodo elegido con las tres regiones juntas) y C1-C3 de thresholds_v10.json.
  K7 «gana» y «solida» son siempre lo mismo: K4 con los tres esquemas. D5: se avisa si el metodo servido no gana asi a
     CLIMA en esa region.
  K8 sensibilidad: sin A1020 (bajo malla), ni evaluada ni en la climatologia de las demas. No cambia la regla.
  K9 influencia: metodo servido - CLIMA_IDW en cada region, sin la estacion o la pareja que mas lo favorecen.
  K10 E4: el error en Andalucia y Extremadura sale de las predicciones publicadas de la fase A del 06.4. Si se sirve
     MEZCLA, con la CLIMA_IDW de las otras 125 estaciones (thresholds_estudio_06_4_adenda2.json).
"""
from __future__ import annotations

import argparse
import gzip
import importlib.util
import itertools
import json
import shutil
import subprocess
import sys
import tarfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
S064 = ROOT / "studies/06_4_prevision_peninsula"
RES = HERE / "results"
sys.path.insert(0, str(ROOT / "src"))


def _load(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


A = _load("e10_fase_a", S064 / "fase_a.py")          # copia propia: aqui se le cambia el catalogo
E = A.est
OM = _load("e10_openmeteo", HERE / "openmeteo.py")
THR = json.loads((ROOT / "config/thresholds_v10.json").read_text(encoding="utf-8"))["parte_C"]
REGIONES = ["CV", "MU", "CLM"]
METODOS = ["RAW_AHC", "HGB_PL", "CLIMA_IDW", "MEZCLA", "CLIMA", "RAW"]
TRES, DOS = ("estaciones", "jerarquico", "semana_red"), ("estaciones", "jerarquico")
UMBRAL_HGB, UMBRAL_MEZCLA, FACTOR_H5 = 1.5, 0.5, 1.25
GRUPO_C = 99                                         # no es ninguno de los 10 de la web: entrenan las 126
assert tuple(THR["test"]) == A.TEST and A.ADENDA1["umbral_practico_puntos"] == UMBRAL_HGB

_est126 = A.estaciones


@lru_cache(maxsize=1)
def estaciones():
    """Las 126 (con su grupo de la web) y las 118 de la parte C (grupo aparte)."""
    a = _est126()
    c = pd.read_csv(HERE / "data/catalogo_parte_C.csv").set_index("station_code")
    assert not set(a.index) & set(c.index)
    return pd.concat([a, c.assign(grupo=GRUPO_C)]).sort_index()


A.estaciones = estaciones                            # A.distancias, cargar_pm, etc. usan ya el catalogo ampliado


def las_126():
    st = estaciones()
    return list(st.index[st.grupo != GRUPO_C])


def parte_c():
    st = estaciones()
    return list(st.index[st.grupo == GRUPO_C])


# ------------------------------------------------------------------------------------------------ metodos
def climatologias(pmw, codigos):
    """Tabla dia del anio x estacion (K3)."""
    return pd.DataFrame({s: A.r4.climatology(pmw, [s], window=7) for s in codigos if s in pmw.columns})


def clima_idw(clim, codigos, fuera=None):
    """IDW (potencia 2) de las climatologias de las demas. fuera(s, t): True si t no puede informar a s."""
    d, out = A.distancias(), {}
    for s in codigos:
        otras = [t for t in clim.columns if t != s and not (fuera and fuera(s, t))]
        v = clim[otras].to_numpy(float)
        w = np.array([d[(s, t)] ** -2.0 for t in otras]) * np.isfinite(v)
        out[s] = np.nansum(v * w, axis=1) / w.sum(1)
    return pd.DataFrame(out, index=clim.index)


def buscar(tabla, te):
    """Valor de una tabla dia del anio x estacion en las filas de te."""
    i = tabla.index.get_indexer(pd.to_datetime(te.date).dt.dayofyear)
    return tabla.to_numpy()[i, tabla.columns.get_indexer(te.station_code)]


def predicciones(datos, log=print):
    st, pmw, c = estaciones(), A.cargar_pm(datos), parte_c()
    d = A.cargar_prevision(datos, "previous_runs", pmw)
    te = d[d.date.between(*A.TEST) & d.station_code.isin(c)].copy()
    clim = climatologias(pmw, list(st.index))
    te["CLIMA"] = buscar(clim, te)
    te["CLIMA_IDW"] = buscar(clima_idw(clim, c), te)
    te["CLIMA_IDW_sin_A1020"] = buscar(clima_idw(clim, c, lambda s, t: t == "A1020"), te)
    te["RAW"] = te.et0_om_mm
    coef = A.coeficientes_ahc(datos, pmw)(c)         # media de las 126: las de la parte C, fuera
    te["RAW_AHC"] = A.lc.apply_ahc(te, "et0_om_mm", coef, "monthly")
    te["HGB_PL"] = A.hgb_por_horizonte(d, te)        # grupo 99: entrena con las 126 hasta 2024
    te["MEZCLA"] = 0.5 * te.RAW_AHC + 0.5 * te.CLIMA_IDW
    ok = te.pm.notna() & te[METODOS].notna().all(axis=1)
    cuentas = {"filas_test": len(te), "sin_pm": int(te.pm.isna().sum()),
               "sin_algun_metodo_con_pm": int((te.pm.notna() & ~ok).sum()), "cohorte": int(ok.sum()),
               "estaciones": int(te[ok].station_code.nunique()),
               "estaciones_que_entrenan": int(d[(d.date <= A.TRAIN_END) & (d.station_code.map(st.grupo) != GRUPO_C)
                                                & d.pm.notna()].station_code.nunique())}
    log(json.dumps(cuentas))
    cols = ["station_code", "issue_date", "date", "lead_days", "pm"] + METODOS + ["CLIMA_IDW_sin_A1020"]
    return te[ok][cols].reset_index(drop=True), cuentas


# ------------------------------------------------------------------------------------------------ estadistica
def comparar(w, a, b, reps=E.REPS):
    """`comparar` del 06.4 mas el bootstrap de estaciones enteras, que es el principal aqui."""
    c = E.comparar(w, a, b, reps=reps)
    q = np.percentile(E._bloques(E._sumas(w, a, b, w.station_code), reps, E.SEED), [2.5, 97.5, 5, 95])
    c["estaciones_ic"] = {"ic95": [float(q[0]), float(q[1])], "ic90": [float(q[2]), float(q[3])]}
    c["solida"] = solida(c)
    por = w.groupby("station_code")[[f"ae_{a}", f"ae_{b}"]].sum()
    c["estaciones_en_que_a_mejora"] = f"{int((por[f'ae_{a}'] < por[f'ae_{b}']).sum())} de {len(por)}"
    return c


def _ic(c, esquema):
    return c["estaciones_ic" if esquema == "estaciones" else esquema]["ic95"]


def solida(c, esquemas=TRES):
    return bool(all(_ic(c, e)[1] < 0 for e in esquemas))


def influencia(w, a, b, reps):
    """K9: la estacion y la pareja que mas favorecen a a, y como queda sin ellas."""
    s = w.groupby("station_code")[[f"ae_{a}", f"ae_{b}", "pm"]].sum()
    x, tot = s.to_numpy(float), s.to_numpy(float).sum(0)
    delta = lambda q: 100 * (tot[0] - q[0] - tot[1] + q[1]) / (tot[2] - q[2])  # noqa: E731
    una = max(range(len(x)), key=lambda i: delta(x[i]))
    dos = max(itertools.combinations(range(len(x)), 2), key=lambda p: delta(x[p[0]] + x[p[1]]))
    out = {}
    for nombre, idx in (("una", [una]), ("dos", list(dos))):
        quita = [s.index[i] for i in idx]
        c = comparar(w[~w.station_code.isin(quita)], a, b, reps)
        out[nombre] = {"quitadas": quita, "delta_pts": c["delta_pts"], "solida": c["solida"]}
    return out


# ------------------------------------------------------------------------------------------------ hipotesis y regla
def mae_064():
    """K5: MAE semanal de RAW_AHC en la fase A del 06.4 (publicado)."""
    d = json.loads((S064 / "results/fase_a/interpretation.json").read_text(encoding="utf-8"))
    c = d["hipotesis"]["H64_2"]["comparacion"]
    assert c["a"] == "RAW_AHC"
    return c["mae_pct_a"]


def hipotesis(w, reps=E.REPS, ref064=None):
    """H10_4 a H10_8. w: semanas de las tres regiones con la columna region."""
    ref = mae_064() if ref064 is None else ref064
    h = {"por_region": {}}
    for r in REGIONES:
        x = w[w.region == r]
        c4, c6, c7, cm = (comparar(x, m, b, reps) for m, b in (
            ("RAW_AHC", "CLIMA"), ("RAW_AHC", "CLIMA_IDW"), ("HGB_PL", "CLIMA_IDW"), ("MEZCLA", "CLIMA_IDW")))
        mae = c4["mae_pct_a"]
        h["por_region"][r] = {
            "H10_4": {"cumple": solida(c4, DOS), "comparacion": c4},
            "H10_5": {"cumple": bool(mae <= FACTOR_H5 * ref), "mae_pct": mae, "umbral": FACTOR_H5 * ref},
            "H10_6": {"cumple": c6["solida"], "comparacion": c6}, "H10_7": {"cumple": c7["solida"], "comparacion": c7},
            "MEZCLA_menos_CLIMA_IDW": {"cumple": cm["solida"], "comparacion": cm}}
    c8 = comparar(w, "MEZCLA", "RAW_AHC", reps)
    h["H10_8"] = {"cumple": bool(c8["delta_pts"] <= -UMBRAL_MEZCLA and c8["solida"]), "comparacion": c8}
    c = comparar(w, "HGB_PL", "RAW_AHC", reps)
    h["HGB_PL_candidato"] = {"cumple": bool(c["delta_pts"] <= -UMBRAL_HGB and c["solida"]), "comparacion": c}
    c = comparar(w, "MEZCLA", "CLIMA_IDW", reps)
    h["MEZCLA_menos_CLIMA_IDW"] = {"cumple": c["solida"], "comparacion": c}
    return h


def elegir(hgb, mezcla, mae_todas):
    """El candidato de menor error semanal; sin candidatos, RAW_AHC."""
    cand = (["HGB_PL"] if hgb else []) + (["MEZCLA"] if mezcla else [])
    return min(cand, key=lambda m: mae_todas[m]) if cand else "RAW_AHC"


CONTRA_IDW = {"RAW_AHC": "H10_6", "HGB_PL": "H10_7", "MEZCLA": "MEZCLA_menos_CLIMA_IDW"}


def regla(h, mae, gana_a_clima):
    """E1-E4 de la adenda 2 y D5 de la 1, literal: primero se elige el metodo y despues se juzga ese metodo."""
    m = elegir(h["HGB_PL_candidato"]["cumple"], h["H10_8"]["cumple"] and h["MEZCLA_menos_CLIMA_IDW"]["cumple"],
               mae["todas"])
    reg = {}
    for r in REGIONES:
        ok = h["por_region"][r][CONTRA_IDW[m]]["cumple"]
        reg[r] = {"regla": "E2" if ok else "E3", "estado": "con su error medido" if ok else "experimental",
                  "error_semanal_pct": mae[r][m],
                  "frente_a": "la media historica de las estaciones de alrededor" if ok else None,
                  "D5_avisar_climatologia_propia": not gana_a_clima[m][r]}
    todas = all(x["regla"] == "E2" for x in reg.values())
    return {"E1_metodo_servido": m, "por_region": reg, "E4_se_cumple_en_las_tres": todas,
            "E4_andalucia_y_extremadura": "dejan de ser experimentales, con el mismo metodo" if todas
            else "siguen experimentales"}


def regla_adenda_1(h, mae):
    """D1-D4 de la adenda 1, sustituida: solo se informa que habria salido."""
    m = elegir(h["HGB_PL_candidato"]["cumple"], h["H10_8"]["cumple"], mae["todas"])
    est = {r: "con su error medido" if h["por_region"][r]["H10_6"]["cumple"] else "experimental" for r in REGIONES}
    todas = all(h["por_region"][r]["H10_6"]["cumple"] for r in REGIONES)
    return {"D4_metodo_servido": m, "estado_por_region": est,
            "error_semanal_pct": {r: mae[r][m] for r in REGIONES},
            "D3_andalucia_y_extremadura": "dejan de ser experimentales" if todas else "siguen experimentales"}


def diferencias(nueva, vieja):
    """En que cambia el resultado respecto a la adenda 1 (lista vacia: en nada)."""
    out = []
    if nueva["E1_metodo_servido"] != vieja["D4_metodo_servido"]:
        out.append(f"metodo servido: {nueva['E1_metodo_servido']} en vez de {vieja['D4_metodo_servido']}")
    for r in REGIONES:
        a, b = nueva["por_region"][r]["estado"], vieja["estado_por_region"][r]
        if a != b:
            out.append(f"{r}: {a} en vez de {b}")
    if nueva["E4_se_cumple_en_las_tres"] != vieja["D3_andalucia_y_extremadura"].startswith("dejan"):
        out.append(f"Andalucia y Extremadura: {nueva['E4_andalucia_y_extremadura']}")
    return out


def regla_original(h):
    """C1-C3 de thresholds_v10.json: solo se informan (K7)."""
    p = h["por_region"]
    return {**{r: "C1" if p[r]["H10_4"]["cumple"] else "C2" for r in REGIONES},
            "C3_vale_el_error_del_06_4_en_otra_region": all(p[r]["H10_5"]["cumple"] for r in REGIONES)}


def con_region(w):
    return w.assign(region=w.station_code.map(estaciones().region))


def decidir(te, reps):
    """Hipotesis y las dos reglas sobre unas predicciones."""
    w = con_region(E.semanas(te, METODOS))
    h = hipotesis(w, reps)
    mae = {k: {m: float(100 * x[f"ae_{m}"].sum() / x.pm.sum()) for m in METODOS}
           for k, x in [("todas", w)] + list(w.groupby("region"))}
    gana = {m: {r: solida(comparar(w[w.region == r], m, "CLIMA", reps)) for r in REGIONES} for m in CONTRA_IDW}
    nueva, vieja = regla(h, mae, gana), regla_adenda_1(h, mae)
    return w, h, mae, nueva, vieja


def error_andalucia_extremadura(metodo, datos, pred=S064 / "results/fase_a/predictions.csv.gz"):
    """E4 y K10: MAE semanal (%) del metodo servido en las 126, con las predicciones publicadas de la fase A."""
    te = pd.read_csv(pred)
    if metodo == "MEZCLA":
        c = las_126()
        te["MEZCLA"] = 0.5 * te.RAW_AHC + 0.5 * buscar(clima_idw(climatologias(A.cargar_pm(datos), c), c), te)
    w = E.semanas(te, [metodo])
    return float(100 * w[f"ae_{metodo}"].sum() / w.pm.sum())


def analizar(te, cuentas, reps=E.REPS, datos=None):
    """datos: solo con previsiones reales, para el error de E4."""
    w, h, mae, rg, vieja = decidir(te, reps)
    servido = rg["E1_metodo_servido"]
    if datos is not None and rg["E4_se_cumple_en_las_tres"]:
        rg["E4_error_semanal_pct"] = error_andalucia_extremadura(servido, datos)
    # K8: sin A1020, ni evaluada ni en la climatologia interpolada
    t2 = te[te.station_code != "A1020"].assign(CLIMA_IDW=lambda x: x.CLIMA_IDW_sin_A1020,
                                               MEZCLA=lambda x: 0.5 * x.RAW_AHC + 0.5 * x.CLIMA_IDW_sin_A1020)
    _, h2, mae2, rg2, _ = decidir(t2, reps)
    sens = {"sin_A1020": {"metodo_servido": rg2["E1_metodo_servido"],
                          "estado_por_region": {r: rg2["por_region"][r]["estado"] for r in REGIONES},
                          "mae_semanal_pct_CV": mae2["CV"],
                          "H10_6_CV_delta_pts": h2["por_region"]["CV"]["H10_6"]["comparacion"]["delta_pts"]}}
    inf = {r: influencia(w[w.region == r], servido, "CLIMA_IDW", reps) for r in REGIONES}
    res = {"estudio": "10, parte C", "criterios": ["config/thresholds_v10.json", "config/thresholds_v10_adenda1.json",
                                                   "config/thresholds_v10_adenda2.json"],
           "cuentas": cuentas, "semanas": int(len(w)), "mae_semanal_pct": mae, "hipotesis": h, "regla": rg,
           "regla_adenda_1_informada": {**vieja, "que_cambia_con_la_adenda_2": diferencias(rg, vieja)},
           "regla_original_informada": regla_original(h), "sensibilidades": sens,
           "influencia_servido_menos_CLIMA_IDW": inf,
           "error_para_la_web": {r: E.error_para_la_web(w[w.region == r], servido, reps=reps) for r in REGIONES}}
    w["banda"] = pd.cut(w.station_code.map(estaciones().altitude_m).astype(float), [-np.inf, 200, 500, np.inf],
                        labels=["0-200 m", "200-500 m", ">= 500 m"], right=False).astype(str)
    tab = [E.tabla_semanal(w, METODOS)]
    for c in ("region", "estacion_anio", "banda"):
        tab += [E.tabla_semanal(x, METODOS, f"{c}: {k}") for k, x in w.groupby(c)]
    tab += [E.tabla_semanal(x, METODOS, f"{r}, {k}") for (r, k), x in w.groupby(["region", "estacion_anio"])]
    por = pd.concat([E.tabla_semanal(x, METODOS, s) for s, x in w.groupby("station_code")]).rename(
        columns={"ambito": "station_code"}).drop(columns="estaciones")
    por.insert(1, "region", por.station_code.map(estaciones().region))
    te = te.assign(region=te.station_code.map(estaciones().region))
    hor = pd.concat([E.tabla_horizonte(x, METODOS).assign(region=r) for r, x in te.groupby("region")])
    return res, {"semanal": pd.concat(tab, ignore_index=True), "por_estacion": por, "horizonte": hor}


# ------------------------------------------------------------------------------------------------ ordenes
def _git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def cmd_calcular(datos, salida=RES, reps=E.REPS):
    datos, salida = Path(datos), Path(salida)
    sim = (datos / A.MARCA).exists()
    if sim and salida.resolve().is_relative_to(HERE):
        raise SystemExit("datos simulados: la salida no puede estar dentro del estudio")
    if not sim:
        falta = len(OM.pendientes("previous_runs"))
        if falta:
            raise SystemExit(f"descarga incompleta (parte C: {falta} trozos): no se calcula nada con datos reales")
        if _git("status", "--porcelain", "--", "*.py", "config"):
            raise SystemExit("hay codigo o criterios sin confirmar en git: se para")
        control_ahc(datos)
    te, cuentas = predicciones(datos)
    res, tab = analizar(te, cuentas, reps, None if sim else datos)
    salida.mkdir(parents=True, exist_ok=True)
    te.to_csv(datos / "predicciones_C.csv.gz", index=False, float_format="%.4f")    # fuera del repo
    res["procedencia"] = {"simulado": sim, "git": _git("rev-parse", "HEAD"),
                          "entradas_sha256": {p.name: A.sha(p) for p in sorted(datos.glob("*.csv.gz"))}}
    for k, t in tab.items():
        t.to_csv(salida / f"c_{k}.csv", index=False, float_format="%.4f")
    (salida / "c_interpretation.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("mae_semanal_pct", "regla", "regla_adenda_1_informada",
                                          "regla_original_informada")}, indent=1, ensure_ascii=False))
    return res


def control_ahc(datos):
    """K2: el coeficiente transferido es el que ya usa la web."""
    c = A.coeficientes_ahc(datos, A.cargar_pm(datos, hasta=A.AHC_PERIODO[1]))(parte_c())
    dif = max(abs(c[int(k)] - v) for k, v in A.ficha_web()["ahc_mensual"]["valores"].items())
    if dif >= 1e-5:
        raise SystemExit(f"AHC distinto del de la web ({dif})")
    return dif


def cmd_control(datos064, salida=RES, reps=E.REPS):
    """Con las predicciones publicadas del 06.4 (Andalucia y Extremadura, ya miradas): la climatologia interpolada y los
    IC de este codigo dan los del post hoc, y el AHC es el de la web."""
    f = S064 / "results/fase_a"
    te, pub = pd.read_csv(f / "predictions.csv.gz"), json.loads((f / "post_hoc.json").read_text(encoding="utf-8"))
    st, c126 = estaciones(), las_126()
    clim = climatologias(A.cargar_pm(datos064), c126)
    te["CLIMA_IDW"] = buscar(clima_idw(clim, c126, lambda s, t: st.grupo[s] == st.grupo[t]), te)
    w, filas = E.semanas(te, ["CLIMA", "CLIMA_IDW", "RAW_AHC", "HGB_PL"]), []
    for m in ("HGB_PL", "RAW_AHC"):
        c = comparar(w, m, "CLIMA_IDW", reps)
        p = next(x for x in pub["comparaciones"] if (x["a"], x["b"]) == (m, "CLIMA_RED"))
        difs = [abs(c["delta_pts"] - p["delta_pts"])] + [abs(u - v) for e in ("semana_red", "jerarquico")
                                                       for u, v in zip(c[e]["ic95"], p[e]["ic95"])]
        filas.append({"a": m, "b": "CLIMA_IDW", "delta_pts": c["delta_pts"], "delta_pts_06_4": p["delta_pts"],
                      "dif_max_delta_e_ic95": max(difs)})
    out = {"que": "codigo de la parte C sobre las predicciones publicadas de la fase A del 06.4, frente a post_hoc.json",
           "comparaciones": filas, "dif_AHC_con_la_web": control_ahc(datos064)}
    d = json.loads((f / "interpretation.json").read_text(encoding="utf-8"))["hipotesis"]
    out["E4_dif_con_el_error_publicado"] = max(
        abs(error_andalucia_extremadura(m, datos064) - d[k]["comparacion"]["mae_pct_a"])
        for m, k in (("RAW_AHC", "H64_2"), ("HGB_PL", "H64_1")))
    out["pasa"] = bool(max([x["dif_max_delta_e_ic95"] for x in filas] + [out["E4_dif_con_el_error_publicado"]]) < 1e-3)
    Path(salida).mkdir(parents=True, exist_ok=True)
    (Path(salida) / "c_control_06_4.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    if not out["pasa"]:
        raise SystemExit("no reproduce el 06.4: se para")


def bajar(tars):
    tars = Path(tars)
    tars.mkdir(parents=True, exist_ok=True)
    api = "repos/lependens/capitulo-2/releases"
    rid = subprocess.check_output(["gh", "api", f"{api}/tags/datos-10-om", "--jq", ".id"], text=True).strip()
    ids = dict(x.split("\t")[::-1] for x in subprocess.check_output(
        ["gh", "api", "--paginate", f"{api}/{rid}/assets?per_page=100", "--jq", '.[]|"\\(.id)\\t\\(.name)"'],
        text=True).split("\n") if x)
    for r in pd.read_csv(OM.ASSETS).itertuples():
        if r.asset.startswith("openmeteo_previous_runs_") and not (
                (tars / r.asset).exists() and A.sha(tars / r.asset) == r.sha256):
            with open(tars / r.asset, "wb") as f:
                subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream", f"{api}/assets/{ids[r.asset]}"],
                               stdout=f, check=True)


def preparar(tars, datos064, work, datos):
    """Junta la prevision de las 126 (06.4) y de las 118, la PM de todas y el archive de las 126."""
    _load("e10_run", HERE / "run.py").lista_en_main()
    datos, datos064 = Path(datos).resolve(), Path(datos064)
    if datos.is_relative_to(ROOT):
        raise SystemExit("--datos debe estar fuera del repo")
    pref = "openmeteo_previous_runs_"
    errs = OM.d6.check_assets(tars, assets_csv=OM.ASSETS, prefix=pref)
    if errs:
        raise SystemExit("\n".join(errs))
    raw = datos / "raw_om"
    raw.mkdir(parents=True, exist_ok=True)
    for r in pd.read_csv(OM.ASSETS).itertuples():
        if r.asset.startswith(pref):
            with tarfile.open(Path(tars) / r.asset) as t:
                t.extractall(raw, filter="data")
    shutil.copy(OM.RAW / "manifest.csv", raw / "manifest.csv")
    nueva, vieja = A.tabla_diaria("previous_runs", raw), pd.read_csv(datos064 / "openmeteo_previous_runs.csv.gz")
    assert set(nueva.station_code) <= set(parte_c()) and set(vieja.station_code) == set(las_126())
    pd.concat([vieja, nueva], ignore_index=True).to_csv(datos / "openmeteo_previous_runs.csv.gz", index=False)
    shutil.copy(datos064 / "openmeteo_archive.csv.gz", datos)
    with open(Path(work) / "data/reference_ae.csv", "rb") as f, gzip.open(datos / "reference_ae.csv.gz", "wb") as g:
        shutil.copyfileobj(f, g)
    print(f"{nueva.station_code.nunique()} estaciones nuevas, {len(nueva)} filas")


def simular(datos, caso="bueno", codigos=None, **k):
    """Datos INVENTADOS con el simulador del 06.4 y el catalogo ampliado."""
    antes = A.PRODUCTOS
    try:
        A.PRODUCTOS = ["previous_runs"]
        A.simular(datos, caso, codigos=codigos, **k)
    finally:
        A.PRODUCTOS = antes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    pide = {"bajar": ["tars"], "preparar": ["tars", "datos064", "work", "datos"], "control": ["datos064"],
            "simular": ["datos"], "calcular": ["datos"]}
    for c, req in pide.items():
        q = sub.add_parser(c)
        for x in req:
            q.add_argument(f"--{x}", required=True, type=Path)
        if c == "simular":
            q.add_argument("--caso", default="bueno", choices=["bueno", "inutil", "no_lineal"])
        if c in ("calcular", "control"):
            q.add_argument("--salida", type=Path, default=RES)
    a = vars(ap.parse_args(argv))
    {"bajar": bajar, "preparar": preparar, "control": cmd_control, "simular": simular,
     "calcular": cmd_calcular}[a.pop("cmd")](**a)


if __name__ == "__main__":
    main()
