"""Estudio 11, Aragon a ciegas (config/thresholds_v11.json): la parte A del 10 en otra region.

    python studies/11_aragon/run.py preparar --pm06 D6 --pm07 D7 [--pm10 D10 --pm11 D11] --work W   (W FUERA del repo)
    python studies/11_aragon/run.py reproducir --work W    M* en Murcia y CLM frente al metrics.csv del 07
    python studies/11_aragon/run.py cortes                 tercios de viento (solo Open-Meteo): ANTES de ningun error
    python studies/11_aragon/run.py a --work W             metricas, hipotesis, regla y sensibilidades

preparar sin --pm11 no toca Aragon (sirve para `reproducir`). Con --pm11 exige --pm10 y que la lista de estaciones este
en origin/main con el SHA256 de su manifiesto. `a` exige, ademas, que los cortes de viento esten en origin/main.

Importa, sin copiar: el run.py del 10 (cadena, red, cohorte, bootstrap, regla A1-A4, M* ampliado, detectores) y, a
traves de el, los del 07, 07.1 y 06 y el informe.py del 06.1; del 07, PM_VIENTO.

Decisiones de implementacion (el JSON no las fija; escritas el 2027-01-02, sin haber calculado ningun error de Aragon):
  D1  cohorte comun (G1 del 10): PM valida, entradas de M* finitas, pool de red no vacio y TODOS los metodos con valor,
      tambien los informativos. Semanas lunes-domingo con los 7 dias en la cohorte.
  D2  pool de la red: las 126 de la lista limpia del 06.1 + las 73 del 07 + las 56 de la C. Valenciana (10) + las 48 de
      Aragon, menos la evaluada.
  D3  H11_1 y H11_3 se deciden con el MAE semanal en % (diferencia en puntos), con los dos bootstrap del 10 (G3):
      2.000 replicas, semilla 20261126, los dos IC 95 % por debajo de 0. H11_2, A4, A5 y A6, con la estimacion puntual.
  D4  OM_AHC y MSTAR_AMPLIO como G5 y G6 del 10.
  D5  PM_VIENTO: cociente mensual SIAR/Open-Meteo de 2004-2019 (m08.wind_ratios, como en el 07), media de las 126 de la
      lista limpia, que es lo que dice el JSON. El 07 promedio sus 127 (con J01).
  D6  viento de cada estacion: media de wind10_mean_ms de TODOS los dias de 2020-2025 del archive, esten o no en la
      cohorte. Cortes: cuantiles 1/3 y 2/3 (interpolacion lineal); tercios [.., c1), [c1, c2), [c2, ..).
  D7  franjas de altitud [0,200), [200,500), [500,800) y >= 800 m; de distancia a la estacion mas cercana del pool,
      < 5, 5-10, 10-20 y >= 20 km.
  D8  A5: cuentan las estaciones de la franja que estan en la cohorte; "no mejora" es MAE de M* >= MAE de OM; el metodo
      servido es el de toda la region (A4). A6: el mas ventoso es el tercio 3; "supera en mas de 2 puntos" es su MAE
      servido menos el de la region > 2,0.
  D9  fuera de lo visto: percentil 99 de wind10_mean_ms diario de las filas de entrenamiento de M* (126, 2017-2019);
      se miran los dias de la cohorte de TEST por encima.
  D10 detectores Q1 y Q3 como G8 del 10 (2004-2019, z robusto entre las incluidas de Aragon, IDW del pool D2).
  D11 influencia: se rehacen H11_1, H11_2, H11_3, el estado y el metodo servido quitando de la evaluacion cada estacion
      y cada pareja (bootstrap de estaciones). La pareja que mas mueve H11_1 y H11_3, tambien con el jerarquico.
  D12 por anio: cada semana es del anio de su lunes; quitar un anio es quitar sus semanas. El IC 95 % de H11_2 es un
      bootstrap de estaciones con la misma semilla.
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
DATA11 = HERE / "data"
REL = "studies/11_aragon/"


def _load(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


R10 = _load("e11_run10", STUDIES / "10_mas_regiones/run.py")     # copia propia del modulo: se le cambian constantes
R7, R71, SEED, NB = R10.R7, R10.R71, R10.SEED, R10.NB
METHODS = ["OM", "MSTAR", "IDW", "MEDIA", "OM_AHC", "PM_vecina", "PM_VIENTO", "MSTAR_AMPLIO"]
ALT_BINS, ALT_LABELS = [-1, 200, 500, 800, float("inf")], ["0-200 m", "200-500 m", "500-800 m", ">= 800 m"]
D_BINS, D_LABELS = R10.D_BINS, R10.D_LABELS
R10.METHODS = METHODS                                            # lo usan resumen() del 10
TERCIOS = ["tercio 1 (menos viento)", "tercio 2", "tercio 3 (mas viento)"]
MIN_FRANJA, UMBRAL_FRANJA, UMBRAL_VIENTO = 5, 15.0, 2.0
UMBRAL_H2 = R10.UMBRAL_H2
TEST = ("2020-01-01", "2025-12-31")


# ------------------------------------------------------------------------------------------------ guardas
def en_main(rel, root=ROOT):
    try:
        return subprocess.run(["git", "-C", str(root), "show", f"origin/main:{rel}"], capture_output=True,
                              check=True).stdout
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"{rel} no esta en origin/main") from e


def lista_en_main():
    """La lista local es la de origin/main y su SHA256 es el del manifiesto que tambien esta alli."""
    lista = en_main(REL + "data/estaciones_incluidas.csv")
    man = json.loads(en_main(REL + "data/lista.manifest.json"))
    h = hashlib.sha256(lista).hexdigest()
    if h != man["sha256"]["estaciones_incluidas.csv"] or lista != (DATA11 / "estaciones_incluidas.csv").read_bytes():
        raise SystemExit("la lista local no es la publicada en origin/main con su SHA256")
    return h


def comprobar_pm(pm11, manifest=None):
    """La PM de Aragon es la misma con la que se hizo la lista."""
    man = json.loads((manifest or DATA11 / "lista.manifest.json").read_text(encoding="utf-8"))
    for n, h in man["pm_fuera_del_repo"].items():
        got = hashlib.sha256((Path(pm11) / n).read_bytes()).hexdigest()
        if got != h:
            raise SystemExit(f"{n}: SHA256 distinto del de la lista (¿otro commit de Capitulo-1?)")


# ------------------------------------------------------------------------------------------------ preparar
def anadir_aragon(work, pm11, om11, catalogo=DATA11 / "catalogo_descarga.csv",
                  incluidas=DATA11 / "estaciones_incluidas.csv"):
    """Anade Aragon a las tablas que dejo el preparar del 10 en W/data."""
    d = Path(work) / "data"
    read = pd.read_csv
    inc = read(incluidas)[["station_code", "region"]]
    for k in ("reference", "siar_inputs"):
        x = read(Path(pm11) / f"{k}_11.csv")
        pd.concat([read(d / f"{k}_ae.csv"), x[x.station_code.isin(inc.station_code)]], ignore_index=True) \
            .to_csv(d / f"{k}_ae.csv", index=False)
    om = read(om11)
    if set(inc.station_code) - set(om.station_code):
        raise SystemExit("faltan estaciones de Aragon en la tabla de Open-Meteo")
    pd.concat([read(d / "openmeteo_archive.csv"), om], ignore_index=True).to_csv(d / "openmeteo_archive.csv",
                                                                                 index=False)
    cols = ["station_code", "latitude_deg", "longitude_deg_derived", "altitude_m", "region"]
    pd.concat([read(d / "estaciones.csv"), read(catalogo)[cols]], ignore_index=True) \
        .to_csv(d / "estaciones.csv", index=False)
    inc.to_csv(d / "incluidas_ar.csv", index=False)
    pd.concat([read(d / "estaciones_incluidas.csv"), inc]).drop_duplicates("station_code") \
        .to_csv(d / "estaciones_incluidas.csv", index=False)
    print(f"Aragon: {len(inc)} estaciones")


def cmd_preparar(pm06, pm07, pm10, pm11, work, om10=None, om11=None):
    if pm11 is None:
        R10.cmd_preparar(pm06, pm07, None, work)
        return
    if pm10 is None:
        raise SystemExit("con --pm11 hace falta --pm10: la C. Valenciana esta en la red")
    print("lista publicada en main, SHA256", lista_en_main())
    comprobar_pm(pm11)
    R10.cmd_preparar(pm06, pm07, pm10, work, om10)
    anadir_aragon(work, pm11, om11 or DATA11 / "openmeteo_archive.csv.gz")


def listas(work):
    d = Path(work) / "data"
    return {**R10.listas(work), "AR": sorted(pd.read_csv(d / "incluidas_ar.csv").station_code)}


def pool_de(L):
    return L["06_limpia"] + sorted(L["07"].station_code) + L["CV"] + L["AR"]


# ------------------------------------------------------------------------------------------------ viento
def cortes_de_viento(om, codes):
    """D6."""
    x = om[om.station_code.isin(codes) & om.date.between(*TEST)]
    v = x.groupby("station_code").wind10_mean_ms.mean()
    n = x.groupby("station_code").wind10_mean_ms.count()
    dias = len(pd.date_range(*TEST))
    if set(codes) - set(v.index) or (n < dias).any():
        raise SystemExit("falta viento de Open-Meteo en alguna estacion o dia de 2020-2025")
    v = v.sort_index()
    c1, c2 = (float(q) for q in np.quantile(v.to_numpy(), [1 / 3, 2 / 3]))
    tercio = 1 + (v >= c1).astype(int) + (v >= c2).astype(int)
    return {"periodo": list(TEST), "variable": "wind10_mean_ms (Open-Meteo archive)", "cortes_ms": [c1, c2],
            "n_por_tercio": {str(k): int((tercio == k).sum()) for k in (1, 2, 3)},
            "estaciones": {s: {"viento_ms": round(float(v[s]), 4), "tercio": int(tercio[s])} for s in v.index}}


def cmd_cortes(om11=None, res=RES, incluidas=DATA11 / "estaciones_incluidas.csv"):
    om11 = Path(om11 or DATA11 / "openmeteo_archive.csv.gz")
    out = cortes_de_viento(pd.read_csv(om11, usecols=["station_code", "date", "wind10_mean_ms"]),
                           list(pd.read_csv(incluidas).station_code))
    res = Path(res)
    res.mkdir(parents=True, exist_ok=True)
    R7.jdump(out, res / "cortes_viento.json")
    print(json.dumps({k: out[k] for k in ("cortes_ms", "n_por_tercio")}, indent=1))
    return out


def cortes_publicados():
    return json.loads(en_main(REL + "results/cortes_viento.json"))


def pm_viento(r, ev, codes):
    """D5."""
    k = R7.pm_viento(r, ev, None)
    kk = k[k.station_code.isin(codes)].groupby("month").k.mean()
    return np.clip(r.m08.pm_viento(ev, kk)[0], 0, None)


def p99_entrenamiento(r, codes):
    """D9. Devuelve (percentil 99, filas): las filas deben ser las de la ficha de M*."""
    tr, _ = r.train_rows(R71.MODEL, codes)
    tr = tr[tr.date >= "2017-01-01"]
    return float(np.percentile(tr.wind10_mean_ms, 99)), int(len(tr))


# ------------------------------------------------------------------------------------------------ hipotesis y regla
def lunes(d):
    t = pd.to_datetime(d.date)
    return (t - pd.to_timedelta(t.dt.weekday, unit="D")).dt.year


def franjas(d, columna, etiquetas, servido):
    """A5 y D8 para cada etiqueta, este o no en la cohorte."""
    out = {}
    for k in etiquetas:
        g = d[d[columna] == k]
        n = int(g.station_code.nunique())
        f = {"n_estaciones": n}
        motivos = [f"menos de {MIN_FRANJA} estaciones"] if n < MIN_FRANJA else []
        if n:
            f.update({m: R10.mae_pct(g, m) for m in ("MSTAR", "OM", servido)})
            motivos += ["M* no mejora a Open-Meteo"] if f["MSTAR"] >= f["OM"] else []
            motivos += [f"error por encima del {UMBRAL_FRANJA:g} %"] if f[servido] > UMBRAL_FRANJA else []
        out[k] = {**f, "sin_error_conocido": bool(motivos), "motivos": motivos}
    return out


def a6(tercios, error_region, servido):
    t = tercios[TERCIOS[-1]]
    anunciar = bool(not t["sin_error_conocido"] and t[servido] - error_region > UMBRAL_VIENTO)
    return {"anunciar_el_tercio_mas_ventoso": anunciar,
            "diferencia_pts": None if servido not in t else float(t[servido] - error_region)}


def intervalo_h2(d, seed=SEED, n_boot=NB):
    t = R10.tabla_estacion(d, "MSTAR", "OM")[["ea", "pm"]].to_numpy(float)
    s = t[np.random.default_rng(seed).integers(0, len(t), size=(n_boot, len(t)))].sum(1)
    return [float(np.percentile(100 * s[:, 0] / s[:, 1], q)) for q in (2.5, 97.5)]


def analizar(d):
    """H11_1-H11_3 y A1-A6 sobre una cohorte con las columnas altitude_m y tercio."""
    m = {k: R10.mae_pct(d, k) for k in METHODS}
    h1, h3 = R10.comparar(d, "MSTAR", "OM"), R10.comparar(d, "MEDIA", "IDW")
    regla = R10.regla_a(h1["cumple"], m["MSTAR"], m["MEDIA"], {})
    del regla["franjas_sin_error_conocido"]
    servido = regla["metodo_servido"]
    d = d.assign(franja_alt=pd.cut(d.altitude_m, ALT_BINS, labels=ALT_LABELS, right=False).astype(str))
    alt, vto = franjas(d, "franja_alt", ALT_LABELS, servido), franjas(d, "tercio", TERCIOS, servido)
    return {"n_dias": int(len(d)), "n_estaciones": int(d.station_code.nunique()), "mae_semanal_pct": m,
            "H11_1": h1, "H11_2": {"mae_semanal_pct": m["MSTAR"], "umbral": UMBRAL_H2,
                                   "cumple": bool(m["MSTAR"] <= UMBRAL_H2), "ic95_pct": intervalo_h2(d)},
            "H11_3": h3, "regla": regla, "A5_altitud": alt, "A5_viento": vto,
            "A6": a6(vto, regla["mae_semanal_pct_servido"], servido)}


def veredictos(t1, t3):
    """Con las tablas por estacion de (MSTAR, OM) y (MEDIA, IDW): lo que decide la regla (D11, bootstrap de estaciones)."""
    h1 = R10.boot_estaciones(t1)["ic95_pts"][1] < 0
    mstar = 100 * float(t1.ea.sum() / t1.pm.sum())
    media = 100 * float(t3.ea.sum() / t3.pm.sum())
    r = R10.regla_a(bool(h1), mstar, media, {})
    return {"H11_1": bool(h1), "H11_2": bool(mstar <= UMBRAL_H2),
            "H11_3": bool(R10.boot_estaciones(t3)["ic95_pts"][1] < 0),
            "estado": r["estado"], "metodo_servido": r["metodo_servido"]}


def influencia(d):
    """D11: ¿una o dos estaciones sostienen un veredicto?"""
    t1, t3 = R10.tabla_estacion(d, "MSTAR", "OM"), R10.tabla_estacion(d, "MEDIA", "IDW")
    base = veredictos(t1, t3)
    cambios = {k: {"solas": [], "parejas": []} for k in base}
    for n, clave in ((1, "solas"), (2, "parejas")):
        for fuera in itertools.combinations(t1.index, n):
            v = veredictos(t1.drop(list(fuera)), t3.drop(list(fuera)))
            for k in base:
                if v[k] != base[k]:
                    cambios[k][clave].append("+".join(fuera))
    pareja = {}
    for h, a, b, t in (("H11_1", "MSTAR", "OM", t1), ("H11_3", "MEDIA", "IDW", t3)):
        delta = {p: 100 * float((t.drop(list(p)).ea.sum() - t.drop(list(p)).eb.sum()) / t.drop(list(p)).pm.sum())
                 for p in itertools.combinations(t.index, 2)}
        peor = max(delta, key=delta.get)                   # la que, al quitarla, mas acerca la diferencia a 0 o la pasa
        if 100 * (t.ea.sum() - t.eb.sum()) / t.pm.sum() >= 0:
            peor = min(delta, key=delta.get)
        g = d[~d.station_code.isin(peor)]
        c = R10.comparar(g, a, b)
        pareja[h] = {"estaciones": list(peor), "delta_sin_ellas_pts": delta[peor], "cumple_sin_ellas": c["cumple"],
                     "ic95_estaciones": c["estaciones"]["ic95_pts"], "ic95_jerarquico": c["jerarquico"]["ic95_pts"]}
    return {"base": base,
            "cambian": {k: {c: {"n": len(x), "ejemplos": x[:10]} for c, x in v.items()} for k, v in cambios.items()},
            "una_o_dos_sostienen_algun_veredicto": any(v["solas"] or v["parejas"] for v in cambios.values()),
            "pareja_mas_influyente": pareja}


def quitando_cada_anio(d):
    """D12."""
    y = lunes(d)
    out = {}
    for a in sorted(y.unique()):
        x = analizar(d[(y != a).to_numpy()])
        out[str(a)] = {"H11_1": x["H11_1"]["cumple"], "H11_1_delta_pts": x["H11_1"]["estaciones"]["delta_pts"],
                       "H11_2": x["H11_2"]["cumple"], "mae_mstar_pct": x["mae_semanal_pct"]["MSTAR"],
                       "H11_3": x["H11_3"]["cumple"], "H11_3_delta_pts": x["H11_3"]["estaciones"]["delta_pts"],
                       "estado": x["regla"]["estado"], "metodo_servido": x["regla"]["metodo_servido"]}
    return out


# ------------------------------------------------------------------------------------------------ calculo
def cmd_a(work, res=RES, cortes=None):
    r = R7.r06(work)
    L = listas(work)
    ar, pool = L["AR"], pool_de(L)
    cortes = cortes or cortes_publicados()
    om = pd.read_csv(Path(work) / "data/openmeteo_archive.csv", usecols=["station_code", "date", "wind10_mean_ms"])
    if cortes_de_viento(om, ar) != cortes:
        raise SystemExit("los cortes de viento publicados no salen de estos datos")
    ev, p = R10.base(r, ar)
    p["OM_AHC"] = r.lc.apply_ahc(ev, "et0_om_mm", R10.coef_ahc(r, L["06_limpia"]), "monthly")
    grande = L["06_limpia"] + sorted(L["07"][L["07"].region.isin(["MU", "CLM"])].station_code)
    p["MSTAR_AMPLIO"] = R10.mstar_amplio(r, ev, grande)
    p["PM_VIENTO"] = pm_viento(r, ev, L["06_limpia"])
    p["viento_om"] = ev.wind10_mean_ms.to_numpy()
    p["tercio"] = p.station_code.map({s: TERCIOS[v["tercio"] - 1] for s, v in cortes["estaciones"].items()})
    q = R10.con_red(r, ev, p, pool)
    q["d1_km"] = q.station_code.map(R10.d1_fija(r, ar, pool))
    q.to_csv(Path(work) / "pred_A11.csv.gz", index=False)
    t = R10.cohorte(q, "TEST", METHODS)
    principal = analizar(t)
    out = {"estudio": "11", "papel": "confirmatoria" if len(ar) >= 20 else "descriptiva",
           "filas_fuera_de_cohorte": {
               "sin_pm_valida": int(((q.period == "TEST") & ~q.target_ok).sum()),
               "sin_algun_metodo": int(((q.period == "TEST") & q.target_ok).sum() - len(t))},
           **principal, "influencia": influencia(t), "quitando_cada_anio": quitando_cada_anio(t),
           "info": {f"{a}_menos_{b}": R10.comparar(t, a, b) for a, b in (
               ("MSTAR", "OM_AHC"), ("MSTAR", "IDW"), ("MEDIA", "PM_vecina"), ("MSTAR", "PM_VIENTO"),
               ("MSTAR_AMPLIO", "MSTAR"))}}
    p99, n_train = p99_entrenamiento(r, L["06_limpia"])
    f = t[t.viento_om > p99]
    out["fuera_de_lo_visto"] = {"p99_ms": p99, "filas_entrenamiento": n_train, "pct_dias": 100 * len(f) / len(t),
                                "n_dias": int(len(f)),
                                "mae_dia_mm": {m: float((f[m] - f.pm).abs().mean()) for m in ("OM", "MSTAR", "MEDIA")}
                                if len(f) else {},
                                "sesgo_dia_mm": {m: float((f[m] - f.pm).mean()) for m in ("OM", "MSTAR", "MEDIA")}
                                if len(f) else {}}
    det = R10.detectores(r, ar, pool)
    out["detectores"] = {"Q1": sorted(det[det.Q1].station_code), "Q3": sorted(det[det.Q3].station_code)}
    sens = {}
    for nombre, quita in (("sin_marcadas_Q1_Q3", sorted(det[det.Q1 | det.Q3].station_code)),
                          ("sin_HU04_HU06", ["HU04", "HU06"])):
        k = ~p.station_code.isin(quita)
        g = R10.con_red(r, ev[k.to_numpy()].reset_index(drop=True), p[k].reset_index(drop=True),
                        [s for s in pool if s not in quita])
        sens[nombre] = {"quitadas": quita, **analizar(R10.cohorte(g, "TEST", METHODS))}
    out["sensibilidades"] = sens
    c26 = R10.cohorte(q, "C26", METHODS)
    out["confirmacion_2026"] = {"n_dias": int(len(c26)),
                                "mae_semanal_pct": {m: R10.mae_pct(c26, m) for m in METHODS} if len(c26) else {}}
    met = R10.resumen(t, {"ambito": "TEST 2020-2025"}) + R10.resumen(c26, {"ambito": "2026 (ene-oct)"})
    est, fr = [], []
    for s, g in t.groupby("station_code"):
        est += R10.resumen(g, {"station_code": s, "altitude_m": g.altitude_m.iloc[0], "d1_km": g.d1_km.iloc[0],
                               "tercio": g.tercio.iloc[0]})
    for col, bins, lab in (("altitude_m", ALT_BINS, ALT_LABELS), ("d1_km", D_BINS, D_LABELS)):
        for k, g in t.groupby(pd.cut(t[col], bins, labels=lab, right=False).astype(str)):
            fr += R10.resumen(g, {"franja": k})
    for k, g in t.groupby("tercio"):
        fr += R10.resumen(g, {"franja": k})
    for y, g in t.groupby(lunes(t).to_numpy()):
        fr += R10.resumen(g, {"franja": str(y)})
    res = Path(res)
    res.mkdir(parents=True, exist_ok=True)
    g = lambda rows, n: pd.DataFrame(rows).to_csv(res / n, index=False, float_format="%.6f")  # noqa: E731
    g(met, "a_metrics.csv"), g(est, "a_metrics_by_station.csv"), g(fr, "a_metrics_strata.csv")
    g(det, "a_detectores.csv")
    R7.jdump(out, res / "a_interpretation.json")
    print(json.dumps({"mae": out["mae_semanal_pct"], "regla": out["regla"],
                      **{h: out[h]["cumple"] for h in ("H11_1", "H11_2", "H11_3")}}, indent=1, ensure_ascii=False))
    return out


def cmd_reproducir(work, res=RES):
    """La cadena del 10 en Murcia y CLM (M* 8,61 % y 9,67 %) y las filas con las que se entreno M*."""
    res = Path(res)
    R10.cmd_reproducir(work, res)
    r = R7.r06(work)
    p = res / "reproduce_07.json"
    out = json.loads(p.read_text(encoding="utf-8"))
    p99, n = p99_entrenamiento(r, R10.listas(work)["06_limpia"])
    ficha = json.loads((R7.S061 / "modelo/ficha.json").read_text(encoding="utf-8"))
    out["entrenamiento_M"] = {"filas": n, "filas_en_la_ficha": ficha["entrenamiento"]["filas"], "p99_viento_ms": p99}
    R7.jdump(out, p)
    print(out["entrenamiento_M"])
    if n != ficha["entrenamiento"]["filas"]:
        raise SystemExit("las filas de entrenamiento de M* no son las de su ficha: se para")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("preparar")
    s.add_argument("--pm06", required=True, type=Path)
    s.add_argument("--pm07", required=True, type=Path)
    s.add_argument("--pm10", type=Path)
    s.add_argument("--pm11", type=Path)
    s.add_argument("--om10", type=Path)
    s.add_argument("--om11", type=Path)
    s.add_argument("--work", required=True, type=Path)
    s = sub.add_parser("cortes")
    s.add_argument("--om11", type=Path)
    s.add_argument("--res", type=Path, default=RES)
    for n in ("reproducir", "a"):
        s = sub.add_parser(n)
        s.add_argument("--work", required=True, type=Path)
        s.add_argument("--res", type=Path, default=RES, help="carpeta de resultados (para pruebas)")
    a = ap.parse_args(argv)
    if a.cmd == "preparar":
        cmd_preparar(a.pm06, a.pm07, a.pm10, a.pm11, a.work, a.om10, a.om11)
    elif a.cmd == "cortes":
        cmd_cortes(a.om11, a.res)
    else:
        {"reproducir": cmd_reproducir, "a": cmd_a}[a.cmd](a.work, a.res)


if __name__ == "__main__":
    main()
