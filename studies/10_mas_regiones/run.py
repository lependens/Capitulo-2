"""Estudio 10, partes A y B (thresholds_v10.json). La parte C va aparte, cuando el 06.4 cierre su fase A.

    python studies/10_mas_regiones/run.py preparar --pm06 D6 --pm07 D7 [--pm10 D10] --work W   (W FUERA del repo)
    python studies/10_mas_regiones/run.py reproducir --work W   M* en Murcia y CLM frente al metrics.csv del 07
    python studies/10_mas_regiones/run.py a --work W            parte A: metricas, hipotesis, regla y sensibilidades
    python studies/10_mas_regiones/run.py b --work W            parte B: 500 examenes al azar de 2022

Sin --pm10, preparar no toca la C. Valenciana (sirve para `reproducir`). Con --pm10 exige que la lista de estaciones
este en origin/main con el SHA256 de su manifiesto.

Importa, sin copiar: el run.py del 07 (panel, evaluacion, M*, semanas, resumen) y, a traves de el, el del 06 (red IDW
y vecina, AHC, HGB); el run.py del 07.1 (comprobacion de la receta de M*); y del 06.1 el bootstrap jerarquico del MAE
semanal (informe.py) y los detectores (limpieza.py).

Decisiones de implementacion (el JSON no las fija; escritas el 2026-12-28, sin haber visto ninguna ET0 de la CV):
  G1 cohorte comun: PM valida, entradas de M* finitas, pool de red no vacio y TODOS los metodos con valor. Semanas
     lunes-domingo con los 7 dias en la cohorte (weekly del 07).
  G2 pool de la red: las 126 de la lista limpia del 06.1 + las 73 incluidas del 07 (Galicia tambien, como en el 07) +
     las incluidas de la CV, menos la evaluada.
  G3 las hipotesis se deciden con la metrica principal, el MAE semanal en % (diferencia en puntos). Bootstrap
     principal: estaciones enteras con reemplazo. Comprobacion: hier_weekly del 06.1 (estaciones y, dentro, anios).
     2.000 replicas, semilla 20261126 en los dos. Se cumple solo si los dos IC 95 % quedan por debajo de 0.
  G4 H10_2 y la regla A4 y A5 se deciden con la estimacion puntual, como dice el JSON.
  G5 OM_AHC: media de los coeficientes mensuales de las 126 en 2004-2019, como en el informe del 06.1.
  G6 MSTAR_AMPLIO: columnas, hiperparametros y periodo de M* (2017-2019) con las 126 + 29 MU + 40 CLM.
  G7 franjas: altitud [0, 200), [200, 500), >= 500 m; distancia a la estacion mas cercana del pool < 5, 5-10, 10-20,
     >= 20 km (la fija de cada estacion, no la del dia).
  G8 detectores Q1 y Q3 del 06.1 sobre 2004-2019, con el z robusto entre las incluidas de la CV y la IDW del pool G2.
     Q2 no se usa (no se descarga Open-Meteo de la CV antes de 2020).
  G9 sensibilidades: sin las marcadas por Q1 o Q3 (ni evaluadas ni en la red); sin A1020 (bajo malla; ni evaluada ni
     en la red); sin red a menos de 1 km de la evaluada. No cambian la regla.
  G10 influencia: cada veredicto se rehace quitando de la evaluacion una estacion y las parejas de estaciones.
  G11 parte B: se apartan round(0,22 x n) estaciones; la red de cada examen son las no apartadas de la lista de la
     parte B; metricas sobre todos los dias-estacion apartados juntos, con las mismas filas para todos los metodos.
     R2 = correlacion al cuadrado; NSE = 1 - SSE/SST. REG_DIA: minimos cuadrados de cada dia, recortada a >= 0.
     La lectura de la regla se aplica a MEDIA (lo que se serviria); la de los demas metodos se da como informacion.
     Con el rango del JSON (0,24-0,30) y, aparte, con el 0,30 de la figura 5 del articulo, que es el de validacion.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import itertools
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent
RES = HERE / "results"
DATA10 = HERE / "data"
S06, S061, S07 = (STUDIES / x for x in ("06_andalucia_extremadura", "06_1_limpieza_hgb", "07_validacion_externa"))
THR = json.loads((ROOT / "config/thresholds_v10.json").read_text(encoding="utf-8"))
SEED, NB = 20261126, 2000
UMBRAL_H2, UMBRAL_A2 = 11.0, 15.0
METHODS = ["OM", "MSTAR", "IDW", "MEDIA", "OM_AHC", "PM_vecina", "MSTAR_AMPLIO"]
ALT_BINS, ALT_LABELS = [-1, 200, 500, float("inf")], ["0-200 m", "200-500 m", ">= 500 m"]
D_BINS, D_LABELS = [0, 5, 10, 20, float("inf")], ["< 5 km", "5-10 km", "10-20 km", ">= 20 km"]
UPV = {"mae": (0.24, 0.30), "r2": 0.95, "nse": 0.95,      # el rango del JSON
       "figura_5": {"mae": 0.30, "rmse": 0.42, "mbe": -0.09, "r2": 0.95, "nse": 0.95}}   # DRI, 14 apartadas, p. 7


def _load(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


R71 = _load("e10_run071", STUDIES / "07_1_local_sin_altitud/run.py")
R7 = R71.R7


def i61():
    """informe.py del 06.1 (hier_weekly). Se carga despues de R7.r06(work), que fija E06_DATA."""
    return _load("e10_informe061", S061 / "informe.py")


# ------------------------------------------------------------------------------------------------ preparar
def lista_en_main():
    """La lista local es la de origin/main y su SHA256 es el del manifiesto que tambien esta alli."""
    show = lambda p: subprocess.run(["git", "-C", str(ROOT), "show", f"origin/main:{p}"],  # noqa: E731
                                    capture_output=True, check=True).stdout
    base = "studies/10_mas_regiones/data/"
    try:
        lista, man = show(base + "estaciones_incluidas.csv"), json.loads(show(base + "lista.manifest.json"))
    except subprocess.CalledProcessError as e:
        raise SystemExit("la lista de estaciones no esta en origin/main: no se abre ninguna ET0 de la CV") from e
    h = hashlib.sha256(lista).hexdigest()
    if h != man["sha256"]["estaciones_incluidas.csv"] or lista != (DATA10 / "estaciones_incluidas.csv").read_bytes():
        raise SystemExit("la lista local no es la publicada en origin/main con su SHA256")
    return h


def cmd_preparar(pm06, pm07, pm10, work, om10=None):
    work = Path(work).resolve()
    if work == ROOT or ROOT in work.parents:
        raise SystemExit("--work debe estar fuera del repo")
    d = work / "data"
    d.mkdir(parents=True, exist_ok=True)
    (work / "res06").mkdir(exist_ok=True)
    man06 = json.loads((S06 / "data/lista.manifest.json").read_text(encoding="utf-8"))["pm_fuera_del_repo"]
    for n in ("reference_ae.csv", "siar_inputs_ae.csv"):
        if R7._sha_gz(Path(pm06) / (n + ".gz")) != man06[n]:
            raise SystemExit(f"{n}: SHA256 distinto del de la lista del 06")
    if pm10 is not None:
        print("lista publicada en main, SHA256", lista_en_main())
    read = pd.read_csv
    for k in ("reference", "siar_inputs"):
        f = [read(Path(pm06) / f"{k}_ae.csv.gz"), read(Path(pm07) / f"{k}_07.csv")]
        if pm10 is not None:
            f.append(read(Path(pm10) / f"{k}_10.csv"))
        pd.concat(f, ignore_index=True).to_csv(d / f"{k}_ae.csv", index=False)
    om = [read(S06 / "data/openmeteo_archive.csv.gz"), read(S07 / "data/openmeteo_archive.csv.gz")]
    cats = [read(S06 / "data/catalogo_descarga.csv"), read(S07 / "data/catalogo_descarga.csv")]
    inc06, inc07 = read(S06 / "data/estaciones_incluidas.csv"), read(S07 / "data/estaciones_incluidas.csv")
    b = read(DATA10 / "estaciones_parte_B.csv")
    cv = read(DATA10 / "estaciones_incluidas.csv").iloc[:0]
    if pm10 is not None:
        om.append(read(om10 or DATA10 / "openmeteo_archive.csv.gz"))
        cats.append(read(DATA10 / "catalogo_descarga.csv"))
        cv = read(DATA10 / "estaciones_incluidas.csv")
    else:
        b = b[b.region != "CV"]
    pd.concat(om, ignore_index=True).to_csv(d / "openmeteo_archive.csv", index=False)
    cols = ["station_code", "latitude_deg", "longitude_deg_derived", "altitude_m", "region"]
    pd.concat([c[cols] for c in cats], ignore_index=True).to_csv(d / "estaciones.csv", index=False)
    c2 = ["station_code", "region"]
    inc06[c2].to_csv(d / "incluidas_06.csv", index=False)
    inc07[c2].to_csv(d / "incluidas_07.csv", index=False)
    cv[c2].to_csv(d / "incluidas_cv.csv", index=False)
    b[c2].to_csv(d / "parte_b.csv", index=False)
    # lo que entra en el panel; el pool de la red se da siempre explicito (G2, G11)
    pd.concat([x[c2] for x in (inc06, inc07, cv, b)]).drop_duplicates("station_code") \
        .to_csv(d / "estaciones_incluidas.csv", index=False)
    (work / "res06/seleccion.json").write_bytes((S06 / "results/seleccion.json").read_bytes())
    print(f"datos en {d}: 06 {len(inc06)}, 07 {len(inc07)}, CV {len(cv)}, parte B {len(b)}")


def listas(work):
    d = Path(work) / "data"
    leer = lambda n: pd.read_csv(d / n)  # noqa: E731
    exc = set(pd.read_csv(S061 / "data/excluidas.csv").station_code)
    inc06 = sorted(leer("incluidas_06.csv").station_code)
    return {"06": inc06, "06_limpia": [s for s in inc06 if s not in exc], "07": leer("incluidas_07.csv"),
            "CV": sorted(leer("incluidas_cv.csv").station_code), "B": sorted(leer("parte_b.csv").station_code)}


# ------------------------------------------------------------------------------------------------ predicciones
def coef_ahc(r, codes):
    """G5."""
    df = r.panel()
    dev = df[(df.period == "DEV") & df.target_ok & np.isfinite(df.et0_om_mm) & df.station_code.isin(codes)]
    return r.lc.mean_coefs(r.lc.ahc_by_station(dev, "et0_om_mm", "monthly"), sorted(set(dev.station_code)))


def mstar_amplio(r, ev, codes):
    """G6: la receta de M* con las estaciones dadas. Con las 126 tiene que salir M* (se comprueba en reproducir)."""
    R71.check_recipe(r)
    tr, X = r.train_rows(R71.MODEL, codes)
    m = (tr.date >= "2017-01-01").to_numpy()
    assert not set(ev.station_code) & set(tr.station_code[m]), "estacion evaluada en el entrenamiento"
    Xe = r.features(R71.MODEL, ev)
    ok = np.isfinite(Xe).all(1)
    out = np.full(len(ev), np.nan)
    out[ok] = np.clip(r.fit_predict(r.selection()["hgb_params"], X[m], tr["ET0_PM_FAO56_V1"].to_numpy()[m], Xe[ok]),
                      0, None)
    return out


def d1_fija(r, codes, pool):
    d = r.dist()
    return {s: min(d[(s, t)] for t in pool if t != s) for s in codes}


def red(r, ev, pool, min_km=0.0):
    """IDW y vecina con el pool dado, escondiendo a cada estacion las que tenga a menos de min_km (G9)."""
    if min_km <= 0:
        return r.net(ev, pool)[["IDW_PM", "PM_1", "n_pool"]].to_numpy(float)
    out = np.full((len(ev), 3), np.nan)
    d = r.dist()
    for s in ev.station_code.unique():
        m = (ev.station_code == s).to_numpy()
        out[m] = r.net(ev[m], [t for t in pool if t == s or d[(s, t)] >= min_km])[["IDW_PM", "PM_1", "n_pool"]]
    return out


def base(r, codes):
    ev = R7.eval_frame(r, codes).reset_index(drop=True)
    p = pd.DataFrame({"station_code": ev.station_code, "date": ev.date, "period": ev.period, "region": ev.region,
                      "pm": ev.ET0_PM_FAO56_V1, "target_ok": ev.target_ok, "altitude_m": ev.altitude_m,
                      "OM": ev.et0_om_mm, "MSTAR": R7.m_star(r, ev)})
    return ev, p


def con_red(r, ev, p, pool, min_km=0.0):
    n = red(r, ev, pool, min_km)
    q = p.assign(IDW=n[:, 0], PM_vecina=n[:, 1], n_pool=n[:, 2])
    return q.assign(MEDIA=0.5 * q.MSTAR + 0.5 * q.IDW)


def cohorte(p, period, methods=METHODS):
    """G1."""
    m = (p.period == period) & p.target_ok & (p.n_pool > 0) & np.isfinite(p[methods].to_numpy(float)).all(1)
    return p[m].reset_index(drop=True)


# ------------------------------------------------------------------------------------------------ estadistica
def tabla_estacion(d, a, b):
    """Por estacion: suma de errores semanales absolutos de a y b y suma de PM (mismas semanas)."""
    w = R7.weekly(d, [a, b])
    return pd.DataFrame({"s": w.station_code, "ea": (w[a] - w.pm).abs(), "eb": (w[b] - w.pm).abs(), "pm": w.pm}) \
        .groupby("s").sum()


def boot_estaciones(t, seed=SEED, n_boot=NB):
    """G3, principal: estaciones enteras con reemplazo. Delta (a - b) del MAE semanal en puntos de %."""
    x = t[["ea", "eb", "pm"]].to_numpy(float)
    idx = np.random.default_rng(seed).integers(0, len(x), size=(n_boot, len(x)))
    s = x[idx].sum(1)
    dd = 100 * (s[:, 0] - s[:, 1]) / s[:, 2]
    tot = x.sum(0)
    return {"delta_pts": float(100 * (tot[0] - tot[1]) / tot[2]),
            "ic95_pts": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))]}


def mejora(c):
    """Se cumple solo si los dos IC 95 % quedan por debajo de 0."""
    return bool(c["estaciones"]["ic95_pts"][1] < 0 and c["jerarquico"]["ic95_pts"][1] < 0)


def comparar(d, a, b):
    t = tabla_estacion(d, a, b)
    h = i61().hier_weekly(d, a, b, seed=SEED, n_boot=NB)
    c = {"a": a, "b": b, "estaciones": boot_estaciones(t), "jerarquico": {k: h[k] for k in ("delta_pts", "ic95_pts")}}
    c["cumple"] = mejora(c)
    c["estaciones_en_que_a_mejora"] = f"{int((t.ea < t.eb).sum())} de {len(t)}"
    w = R7.weekly(d, [a, b])
    y = pd.DataFrame({"y": w.date.str[:4], "d": (w[a] - w.pm).abs() - (w[b] - w.pm).abs()}).groupby("y").d.mean()
    c["anios_con_a_mejor"] = f"{int((y < 0).sum())} de {len(y)}"
    return c


def mae_pct(d, m):
    w = R7.weekly(d, [m])
    return 100 * float((w[m] - w.pm).abs().sum() / w.pm.sum())


def influencia(d):
    """G10: ¿una o dos estaciones sostienen un veredicto?"""
    out = {}
    for h, a, b in (("H10_1", "MSTAR", "OM"), ("H10_3", "MEDIA", "IDW")):
        t = tabla_estacion(d, a, b)
        x = t[["ea", "eb", "pm"]].to_numpy(float)
        tot = x.sum(0)
        delta = lambda q: 100 * (tot[0] - q[0] - tot[1] + q[1]) / (tot[2] - q[2])  # noqa: E731
        base_ok = boot_estaciones(t)["ic95_pts"][1] < 0
        cambia = [s for s in t.index if (boot_estaciones(t.drop(s))["ic95_pts"][1] < 0) != base_ok]
        pares = {(t.index[i], t.index[j]): delta(x[i] + x[j]) for i, j in itertools.combinations(range(len(t)), 2)}
        peor = max(pares, key=pares.get) if delta(np.zeros(3)) < 0 else min(pares, key=pares.get)
        out[h] = {"delta_pts": float(delta(np.zeros(3))), "estaciones_que_solas_cambian_el_ic": cambia,
                  "pareja_mas_influyente": list(peor), "delta_sin_esa_pareja": float(pares[peor]),
                  "ic95_sin_esa_pareja": boot_estaciones(t.drop(list(peor)))["ic95_pts"]}
    t = tabla_estacion(d, "MSTAR", "OM")
    x = t[["ea", "pm"]].to_numpy(float)
    tot = x.sum(0)
    v1 = {s: float(100 * (tot[0] - x[i, 0]) / (tot[1] - x[i, 1])) for i, s in enumerate(t.index)}
    v2 = [float(100 * (tot[0] - x[i, 0] - x[j, 0]) / (tot[1] - x[i, 1] - x[j, 1]))
          for i, j in itertools.combinations(range(len(t)), 2)]
    out["H10_2"] = {"mae_pct": float(100 * tot[0] / tot[1]), "sin_una_min_max": [min(v1.values()), max(v1.values())],
                    "sin_dos_min_max": [min(v2), max(v2)],
                    "una_o_dos_cambian_el_veredicto": bool((min(v2) <= UMBRAL_H2) != (max(v2) <= UMBRAL_H2))}
    return out


# ------------------------------------------------------------------------------------------------ regla de la parte A
def regla_a(h1, mae_mstar, mae_media, franjas):
    """A1-A5 literales. franjas: {etiqueta: (mae MSTAR, mae OM)}."""
    h2 = mae_mstar <= UMBRAL_H2
    servir = "MSTAR" if mae_media > mae_mstar else "MEDIA"
    err = mae_media if servir == "MEDIA" else mae_mstar
    if not h1:
        res = ("A3", "no se sirve con este modelo")
    elif h2:
        res = ("A1", "comprobada")
    elif err <= UMBRAL_A2:
        res = ("A2", "experimental")
    else:
        res = ("A2", "no se sirve (error por encima del 15 %)")
    return {"regla": res[0], "estado": res[1], "metodo_servido": servir, "mae_semanal_pct_servido": err,
            "franjas_sin_error_conocido": [k for k, (m, o) in franjas.items() if m >= o]}


def analizar(d):
    """Hipotesis y regla sobre una cohorte."""
    m = {k: mae_pct(d, k) for k in METHODS}
    h1, h3 = comparar(d, "MSTAR", "OM"), comparar(d, "MEDIA", "IDW")
    b = pd.cut(d.altitude_m, ALT_BINS, labels=ALT_LABELS, right=False).astype(str)
    fr = {k: (mae_pct(g, "MSTAR"), mae_pct(g, "OM")) for k, g in d.groupby(b)}
    return {"n_dias": int(len(d)), "n_estaciones": int(d.station_code.nunique()), "mae_semanal_pct": m,
            "H10_1": h1, "H10_2": {"mae_semanal_pct": m["MSTAR"], "umbral": UMBRAL_H2,
                                   "cumple": bool(m["MSTAR"] <= UMBRAL_H2)},
            "H10_3": h3, "regla": regla_a(h1["cumple"], m["MSTAR"], m["MEDIA"], fr)}


def detectores(r, cv, pool):
    """G8: Q1 y Q3 de limpieza.py del 06.1 sobre 2004-2019."""
    df = r.panel()
    e = df[(df.period == "DEV") & df.target_ok & df.station_code.isin(cv)].reset_index(drop=True)
    x = pd.DataFrame({"station_code": e.station_code, "date": e.date, "year": e.year,
                      "pm": e.ET0_PM_FAO56_V1.to_numpy(float), "idw": red(r, e, pool)[:, 0],
                      "om": e.et0_om_mm.to_numpy(float), "etpmon": e.EtPMon.to_numpy(float)})
    t = i61().lim.detectors(x)
    return t[["station_code", "dias_pm", "q1_media_pm_menos_idw", "q1_z", "Q1", "q3_mediana_abs_pm_menos_etpmon",
              "q3_z", "Q3"]]


def resumen(d, etiquetas):
    w = R7.weekly(d, METHODS)
    return [{**etiquetas, **x} for x in R7.summary(d, w, METHODS)] if len(w) else []


def cmd_a(work, res=RES):
    r = R7.r06(work)
    L = listas(work)
    cv = L["CV"]
    if not cv:
        raise SystemExit("W se preparo sin la CV (falta --pm10)")
    pool = L["06_limpia"] + sorted(L["07"].station_code) + cv
    ev, p = base(r, cv)
    p["OM_AHC"] = r.lc.apply_ahc(ev, "et0_om_mm", coef_ahc(r, L["06_limpia"]), "monthly")
    grande = L["06_limpia"] + sorted(L["07"][L["07"].region.isin(["MU", "CLM"])].station_code)
    p["MSTAR_AMPLIO"] = mstar_amplio(r, ev, grande)
    q = con_red(r, ev, p, pool)
    q["d1_km"] = q.station_code.map(d1_fija(r, cv, pool))
    q.to_csv(Path(work) / "pred_A.csv.gz", index=False)
    t = cohorte(q, "TEST")
    out = {"estudio": "10, parte A", "papel": "confirmatoria" if len(cv) >= 20 else "descriptiva",
           "filas_fuera_de_cohorte": {
               "sin_pm_valida": int(((q.period == "TEST") & ~q.target_ok).sum()),
               "sin_algun_metodo": int(((q.period == "TEST") & q.target_ok).sum() - len(t))},
           **analizar(t), "influencia": influencia(t),
           "info": {f"{a}_menos_{b}": comparar(t, a, b) for a, b in (
               ("MSTAR", "OM_AHC"), ("MSTAR", "IDW"), ("MEDIA", "PM_vecina"), ("MSTAR_AMPLIO", "MSTAR"))}}
    # G8 y G9
    det = detectores(r, cv, pool)
    marcadas = sorted(det[det.Q1 | det.Q3].station_code)
    out["detectores"] = {"Q1": sorted(det[det.Q1].station_code), "Q3": sorted(det[det.Q3].station_code)}
    sens = {}
    for nombre, quita in (("sin_marcadas_Q1_Q3", marcadas), ("sin_A1020", ["A1020"])):
        k = ~p.station_code.isin(quita)
        sens[nombre] = {"quitadas": quita, **analizar(cohorte(con_red(
            r, ev[k].reset_index(drop=True), p[k].reset_index(drop=True), [s for s in pool if s not in quita]),
            "TEST"))}
    sens["sin_red_a_menos_de_1_km"] = analizar(cohorte(con_red(r, ev, p, pool, 1.0), "TEST"))
    out["sensibilidades"] = sens
    # tablas
    c26 = cohorte(q, "C26")
    met = resumen(t, {"ambito": "TEST 2020-2025"}) + resumen(c26, {"ambito": "2026 (ene-oct)"})
    out["confirmacion_2026"] = {"n_dias": int(len(c26)), "mae_semanal_pct": {m: mae_pct(c26, m) for m in METHODS}}
    est, fr = [], []
    for s, g in t.groupby("station_code"):
        est += resumen(g, {"station_code": s, "altitude_m": g.altitude_m.iloc[0], "d1_km": g.d1_km.iloc[0]})
    for col, bins, lab in (("altitude_m", ALT_BINS, ALT_LABELS), ("d1_km", D_BINS, D_LABELS)):
        for k, g in t.groupby(pd.cut(t[col], bins, labels=lab, right=False).astype(str)):
            fr += resumen(g, {"franja": k})
    for y, g in t.groupby(t.date.str[:4]):
        fr += resumen(g, {"franja": y})
    res = Path(res)
    res.mkdir(parents=True, exist_ok=True)
    f = lambda rows, n: pd.DataFrame(rows).to_csv(res / n, index=False, float_format="%.6f")  # noqa: E731
    f(met, "a_metrics.csv"), f(est, "a_metrics_by_station.csv"), f(fr, "a_metrics_strata.csv")
    f(det, "a_detectores.csv")
    R7.jdump(out, res / "a_interpretation.json")
    print(json.dumps({"mae": out["mae_semanal_pct"], "regla": out["regla"],
                      **{h: out[h]["cumple"] for h in ("H10_1", "H10_2", "H10_3")}}, indent=1, ensure_ascii=False))
    return out


# ------------------------------------------------------------------------------------------------ parte B
def reg_dia(pm, X, dentro, fuera):
    """G11: regresion de cada dia (filas de pm) con ordenada, longitud, latitud y altitud. NaN con < 5 estaciones."""
    out = np.full((pm.shape[0], len(fuera)), np.nan)
    A = np.column_stack([np.ones(len(X)), (X - X.mean(0)) / X.std(0)])
    for i in range(pm.shape[0]):
        ok = [j for j in dentro if np.isfinite(pm[i, j])]
        if len(ok) >= 5:
            c, *_ = np.linalg.lstsq(A[ok], pm[i, ok], rcond=None)
            out[i] = np.clip(A[fuera] @ c, 0, None)
    return out


def metricas_b(y, x):
    e = x - y
    return {"mae": float(np.abs(e).mean()), "rmse": float(np.sqrt((e ** 2).mean())), "r2": float(np.corrcoef(x, y)[0, 1] ** 2),
            "nse": float(1 - (e ** 2).sum() / ((y - y.mean()) ** 2).sum()), "sesgo": float(e.mean())}


def examenes(pm, mstar, dist, X, n_part, frac, seed):
    """pm, mstar: dias x estaciones (NaN donde no hay). dist: km entre estaciones."""
    n = pm.shape[1]
    k = int(round(frac * n))
    rng = np.random.default_rng(seed)
    filas = []
    with np.errstate(divide="ignore"):
        W = 1.0 / dist ** 2
    for i in range(n_part):
        fuera = np.sort(rng.choice(n, size=k, replace=False))
        dentro = np.setdiff1d(np.arange(n), fuera)
        P = pm[:, dentro]
        ok = np.isfinite(P)
        w = W[np.ix_(dentro, fuera)]
        with np.errstate(invalid="ignore"):
            idw = (np.where(ok, P, 0) @ w) / (ok.astype(float) @ w)
        pred = {"IDW": idw, "MSTAR": mstar[:, fuera]}
        pred["MEDIA"] = 0.5 * pred["IDW"] + 0.5 * pred["MSTAR"]
        pred["REG_DIA"] = reg_dia(pm, X, dentro, fuera)
        y = pm[:, fuera]
        m = np.isfinite(y) & np.logical_and.reduce([np.isfinite(v) for v in pred.values()])
        for nombre, v in pred.items():
            filas.append({"particion": i, "metodo": nombre, "n_apartadas": k, "n": int(m.sum()),
                          "et0_media": float(y[m].mean()), **metricas_b(y[m], v[m])})
    return pd.DataFrame(filas)


def lectura_b(p5, p95, rango):
    """reading de la parte B, literal."""
    if rango[0] > p95:
        return "error menor en un examen parecido"
    if rango[1] < p5:
        return "error mayor"
    return "del mismo orden"


def cmd_b(work, res=RES, n_part=500):
    r = R7.r06(work)
    B = listas(work)["B"]
    _, p = base(r, B)
    p = p[p.date.str.startswith("2022")]
    pm = p[p.target_ok].pivot(index="date", columns="station_code", values="pm").reindex(columns=B)
    ms = p.pivot(index="date", columns="station_code", values="MSTAR").reindex(index=pm.index, columns=B)
    st = r.stations().loc[B]
    d = r.dist()
    D = np.array([[d[(a, b)] for b in B] for a in B])
    X = st[["longitude_deg_derived", "latitude_deg", "altitude_m"]].to_numpy(float)
    e = examenes(pm.to_numpy(float), ms.to_numpy(float), D, X, n_part, 0.22, SEED)
    out = {"estudio": "10, parte B (descriptiva)", "n_estaciones": len(B), "apartadas": int(e.n_apartadas.iloc[0]),
           "particiones": n_part, "et0_media_mm_dia": float(np.nanmean(pm.to_numpy(float))), "publicado_UPV": UPV,
           "metodos": {}}
    for m, g in e.groupby("metodo"):
        q = {k: [float(g[k].quantile(x)) for x in (0.5, 0.05, 0.95)] for k in ("mae", "rmse", "r2", "nse", "sesgo")}
        out["metodos"][m] = {**{k: dict(zip(("mediana", "p5", "p95"), v)) for k, v in q.items()},
                             "lectura_mae": lectura_b(q["mae"][1], q["mae"][2], UPV["mae"]),
                             "lectura_mae_figura_5": lectura_b(q["mae"][1], q["mae"][2],
                                                               (UPV["figura_5"]["mae"],) * 2)}
    out["lectura"] = out["metodos"]["MEDIA"]["lectura_mae"]
    res = Path(res)
    res.mkdir(parents=True, exist_ok=True)
    e.to_csv(res / "b_particiones.csv", index=False, float_format="%.6f")
    R7.jdump(out, res / "b_interpretation.json")
    print(json.dumps({m: v["mae"] for m, v in out["metodos"].items()}, indent=1), out["lectura"])
    return out


# ------------------------------------------------------------------------------------------------ reproduccion del 07
def cmd_reproducir(work, res=RES):
    """La cadena del 10 sobre Murcia y CLM, frente a results/metrics.csv del 07. No toca la CV."""
    r = R7.r06(work)
    L = listas(work)
    pub = pd.read_csv(S07 / "results/metrics.csv")
    pub = pub[pub.periodo == "TEST"].set_index(["region", "method"])
    ev, p = base(r, sorted(L["07"][L["07"].region.isin(["MU", "CLM"])].station_code))
    q = con_red(r, ev, p, L["06"] + sorted(L["07"].station_code))      # el pool del 07 llevaba J01
    ms = ["OM", "MSTAR", "IDW", "MEDIA", "PM_vecina"]
    nombre = {"OM": "OM_crudo", "MSTAR": "M_estrella", "MEDIA": "media_M_estrella"}
    t = cohorte(q, "TEST", ms)
    filas = []
    for reg, g in t.groupby("region"):
        for x in R7.summary(g, R7.weekly(g, ms), ms):
            y = pub.loc[(reg, nombre.get(x["method"], x["method"]))]
            filas.append({"region": reg, "metodo": x["method"], "n_dias": x["n_dias"], "n_dias_07": int(y.n_dias),
                          "mae_sem_pct": x["mae_sem_pct"], "mae_sem_pct_07": float(y.mae_sem_pct)})
    # G6: la misma receta con las 126 tiene que dar M*
    muestra = ev.iloc[::50]
    dif = np.nanmax(np.abs(mstar_amplio(r, muestra, L["06_limpia"]) - R7.m_star(r, muestra)))
    f = pd.DataFrame(filas)
    ok = bool((f.n_dias == f.n_dias_07).all() and (f.mae_sem_pct - f.mae_sem_pct_07).abs().max() < 1e-4)
    out = {"que": "cadena del estudio 10 en Murcia y CLM frente a metrics.csv del 07 (TEST 2020-2025)", "pasa": ok,
           "receta_MSTAR_dif_max_mm_dia": float(dif), "filas": filas}
    R7.jdump(out, Path(res) / "reproduce_07.json")
    print(f.to_string(), "\npasa:", ok, " receta de M*, diferencia maxima:", dif)
    if not ok:
        raise SystemExit("la cadena no reproduce el 07: se para")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("preparar")
    s.add_argument("--pm06", required=True, type=Path)
    s.add_argument("--pm07", required=True, type=Path)
    s.add_argument("--pm10", type=Path)
    s.add_argument("--om10", type=Path, help="tabla de Open-Meteo de la CV (por defecto la del repo; para pruebas)")
    s.add_argument("--work", required=True, type=Path)
    for n in ("reproducir", "a", "b"):
        s = sub.add_parser(n)
        s.add_argument("--work", required=True, type=Path)
        s.add_argument("--res", type=Path, default=RES, help="carpeta de resultados (para pruebas)")
    a = ap.parse_args(argv)
    if a.cmd == "preparar":
        cmd_preparar(a.pm06, a.pm07, a.pm10, a.work, a.om10)
    else:
        {"reproducir": cmd_reproducir, "a": cmd_a, "b": cmd_b}[a.cmd](a.work, a.res)


if __name__ == "__main__":
    main()
