"""Estudio 15, fase 1 (thresholds_v15.json y su adenda v15_1.json). Sin redes neuronales.

    python studies/15_modelos_por_zonas/run.py pm --capitulo1 C1 --out D      PM de MU, CLM, CV y las 4 de Galicia
    python studies/15_modelos_por_zonas/run.py preparar --pm06 D6 --pm D --work W
    python studies/15_modelos_por_zonas/run.py control --work W               M* y sus errores del 07 y del 10
    python studies/15_modelos_por_zonas/run.py fase1 --work W                 bloques, candidatos, P1, finalista, S1-S3
    python studies/15_modelos_por_zonas/run.py congelar --work W              finalista (y LOCAL que cumpla) a modelo/

D, D6 y W van FUERA del repo. D6 son reference_ae.csv.gz y siar_inputs_ae.csv.gz de la release datos-06.
La logica y las decisiones K1-K9 estan en modelos.py.

Candado: la PM solo se lee con modelos.leer_pm, que se niega si el fichero trae una estacion que no sea de las listas
publicadas (Aragon, Navarra, Castilla y Leon, Madrid o Baleares). EtPMon no se lee nunca.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent
RES = HERE / "results"
MODELO = HERE / "modelo"
OM_CV = HERE / "data/openmeteo_archive_cv_2017_2019.csv.gz"
S061 = STUDIES / "06_1_limpieza_hgb"


def _load(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


M = _load("e15_modelos", HERE / "modelos.py")
lc = _load("e15_loso_common", STUDIES / "03_2_loso_openmeteo_ml/loso_common.py")
nw = _load("e15_network", STUDIES / "03_1_2_loso_sensor_red/network.py")


def fuera_del_repo(p):
    p = Path(p).resolve()
    if p == ROOT or ROOT in p.parents:
        raise SystemExit(f"{p}: debe estar fuera del repo (lleva PM)")
    return p


def ficha_mstar():
    return json.loads((S061 / "modelo/ficha.json").read_text(encoding="utf-8"))


def ajustar(X, y):
    """La receta de M*: HGB con los hiperparametros de su ficha."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    return HistGradientBoostingRegressor(**ficha_mstar()["hiperparametros"]).fit(X, y)


def mstar_publicado():
    import joblib
    path = S061 / "modelo/m_estrella.joblib"
    if hashlib.sha256(path.read_bytes()).hexdigest() != ficha_mstar()["sha256"]:
        raise SystemExit("M*: SHA256 distinto del de la ficha")
    return joblib.load(path)


# ------------------------------------------------------------------------------------------------ PM
def cmd_pm(c1, out):
    """referencia.py del 07 (el del 10 es el mismo camino) solo con las estaciones de las listas publicadas."""
    out = fuera_del_repo(out)
    out.mkdir(parents=True, exist_ok=True)
    r07 = _load("e15_referencia07", STUDIES / "07_validacion_externa/referencia.py")
    st = M.listas()
    for nombre, carpeta, regiones in (("07", "07_validacion_externa", ["MU", "CLM", "GAL"]),
                                      ("10", "10_mas_regiones", ["CV"])):
        quiero = set(st[st.region.isin(regiones)].index)
        cat = pd.read_csv(STUDIES / carpeta / "data/catalogo_descarga.csv", dtype=str, keep_default_na=False)
        cat = cat[cat.station_code.isin(quiero)]
        assert set(cat.station_code) == quiero
        d = out / nombre
        d.mkdir(exist_ok=True)
        cat.to_csv(d / "catalogo_filtrado.csv", index=False, lineterminator="\n")
        r07.CATALOGO = d / "catalogo_filtrado.csv"
        r07.cmd_calcular(Path(c1), "datos_siar_v3", d)
        # los mismos ficheros crudos que usaron el 07 y el 10
        pub = pd.read_csv(STUDIES / carpeta / "data/qa_automatico.csv").set_index("station_code")
        new = pd.read_csv(d / "qa_automatico.csv").set_index("station_code")
        distintos = [s for s in new.index if new.raw_sha256[s] != pub.raw_sha256[s]]
        resumen = {"estaciones": len(new), "crudos_distintos_de_los_publicados": distintos,
                   "qa": new.qa_status.value_counts().to_dict()}
        (d / "control_crudos.json").write_text(json.dumps(resumen, indent=2) + "\n", encoding="utf-8")
        print(nombre, json.dumps(resumen))


# ------------------------------------------------------------------------------------------------ preparar
def cargar_om(om_cv):
    partes = [pd.read_csv(STUDIES / c / "data/openmeteo_archive.csv.gz")
              for c in ("06_andalucia_extremadura", "07_validacion_externa", "10_mas_regiones")]
    if om_cv is not None and Path(om_cv).exists():
        partes.append(pd.read_csv(om_cv))
    om = pd.concat(partes, ignore_index=True).drop(columns=["product", "fetched_at_utc"], errors="ignore")
    if om.duplicated(["station_code", "date"]).any():
        raise SystemExit("Open-Meteo: estacion-dia repetido entre tablas")
    return om


def panel(pm, om, st):
    """Una fila por estacion-dia de 2017-2026 con PM (si la hay) y las 12 entradas de M*."""
    df = pm.merge(om, on=["station_code", "date"], how="left", validate="one_to_one")
    df = df[(df.date >= "2017-01-01") & (df.date <= "2026-10-31")].copy()
    doy = pd.to_datetime(df.date).dt.dayofyear
    ang = 2 * np.pi * doy.to_numpy() / 365.25
    df["doy_sin"], df["doy_cos"] = np.sin(ang), np.cos(ang)
    df["Ra"] = lc.ra_fao56(df.station_code.map(st.latitude_deg).to_numpy(float), doy.to_numpy())
    v = df.ET0_PM_FAO56_V1
    df["target_ok"] = v.notna() & np.isfinite(v) & (v >= 0) & df.quality_status.isin(["PASS", "WARN"])
    df["region"] = df.station_code.map(st.region)
    return df.sort_values(["date", "station_code"]).reset_index(drop=True)


def red(df, st):
    """K8: IDW del dia para las filas de las 251, con pool = 251 + Galicia menos la evaluada."""
    lat, lon = st.latitude_deg.to_numpy(float), st.longitude_deg_derived.to_numpy(float)
    D = lc.haversine_km(lat[:, None], lon[:, None], lat[None, :], lon[None, :])
    dist = {(a, b): float(D[i, j]) for i, a in enumerate(st.index) for j, b in enumerate(st.index)}
    ev = df[df.station_code.isin(st[st.estudio].index)]
    n = nw.network_features(ev.station_code.to_numpy(), ev.date.to_numpy(), list(st.index), nw.pm_wide(df), dist)
    return pd.Series(n.IDW_PM.to_numpy(), index=ev.index)


def cmd_preparar(pm06, pm, work, om_cv=OM_CV):
    work = fuera_del_repo(work)
    work.mkdir(parents=True, exist_ok=True)
    man = json.loads((STUDIES / "06_andalucia_extremadura/data/lista.manifest.json").read_text(encoding="utf-8"))
    p6 = Path(pm06) / "reference_ae.csv.gz"
    import gzip
    h = hashlib.sha256(gzip.decompress(p6.read_bytes())).hexdigest()
    if h != man["pm_fuera_del_repo"]["reference_ae.csv"]:
        raise SystemExit("reference_ae.csv: SHA256 distinto del de la lista del 06")
    st = M.listas()
    de = lambda regs: set(st[st.region.isin(regs)].index)  # noqa: E731
    partes = [M.leer_pm(p6, de(M.AE), M.ignorables()),
              M.leer_pm(Path(pm) / "07/reference_07.csv", de(["MU", "CLM", "GAL"])),
              M.leer_pm(Path(pm) / "10/reference_07.csv", de(["CV"]))]
    ref = pd.concat(partes, ignore_index=True)
    if set(ref.station_code) != set(st.index):
        raise SystemExit(f"faltan estaciones en la PM: {sorted(set(st.index) - set(ref.station_code))[:5]}")
    om = cargar_om(om_cv)
    df = panel(ref, om[om.station_code.isin(st.index)], st)
    df["IDW"] = red(df, st)
    df.to_csv(work / "panel.csv.gz", index=False)
    d = om[(om.date >= "2017-01-01") & (om.date <= "2019-12-31") & om.station_code.isin(st[st.estudio].index)]
    sin = sorted(set(st[st.estudio].index) - set(d.station_code))
    print(f"panel: {len(df)} filas, {df.station_code.nunique()} estaciones (251 + 4 vecinas). "
          f"Sin entradas 2017-2019: {len(sin)}")


def leer_panel(work):
    return pd.read_csv(Path(work) / "panel.csv.gz", low_memory=False)


def filas_eval(df, st):
    ent = ficha_mstar()["entradas"]
    ev = df[df.station_code.isin(st[st.estudio].index)]
    return ev[np.isfinite(ev[ent].to_numpy(float)).all(1)].reset_index(drop=True)


def filas_entreno(ev):
    ini, fin = M.PERIODOS["2017-2019"]
    return ev[(ev.date >= ini) & (ev.date <= fin) & ev.target_ok]


def exigir_cv_completa(om, st):
    """Adenda 2: no se calcula ningun error hasta tener 2017-2019 completo en las 56 de la C. Valenciana."""
    cv = list(st[(st.region == "CV") & st.estudio].index)
    cols = [c for c in ficha_mstar()["entradas"] if c not in ("doy_sin", "doy_cos", "Ra")]
    faltan = M.dias_incompletos(om, cv, cols)
    if faltan:
        raise SystemExit(f"CANDADO adenda 2: {len(faltan)} de {len(cv)} estaciones de CV sin 2017-2019 completo "
                         f"({list(faltan.items())[:5]}): no se calcula ningun error")


# ------------------------------------------------------------------------------------------------ control
def cmd_control(work, res=RES, om_cv=OM_CV):
    """Con la receta y las estaciones de M* salen M* y sus errores publicados (MU, CLM: 07; CV: 10)."""
    st = M.listas()
    exigir_cv_completa(cargar_om(om_cv), st)
    ev = filas_eval(leer_panel(work), st)
    ent = ficha_mstar()["entradas"]
    ae = st[st.region.isin(M.AE) & st.estudio].index
    tr = filas_entreno(ev)
    tr = tr[tr.station_code.isin(ae)]
    nuevo = ajustar(tr[ent].to_numpy(float), tr.ET0_PM_FAO56_V1.to_numpy())
    t = ev[ev.station_code.isin(st[st.region.isin(M.LOCALES)].index)]
    t = t[(t.date >= "2020-01-01") & (t.date <= "2025-12-31") & t.target_ok]
    X = t[ent].to_numpy(float)
    pub = np.clip(mstar_publicado().predict(X), 0, None)
    dif = float(np.max(np.abs(np.clip(nuevo.predict(X), 0, None) - pub)))
    w = M.semanas(t.assign(pm=t.ET0_PM_FAO56_V1, MSTAR=pub), ["MSTAR"])
    p07 = pd.read_csv(STUDIES / "07_validacion_externa/results/metrics.csv")
    p07 = p07[(p07.periodo == "TEST") & (p07.method == "M_estrella")].set_index("region")
    p10 = pd.read_csv(STUDIES / "10_mas_regiones/results/a_metrics.csv")
    p10 = p10[(p10.ambito == "TEST 2020-2025") & (p10.method == "MSTAR")].iloc[0]
    filas = []
    for reg in M.LOCALES:
        y = p10 if reg == "CV" else p07.loc[reg]
        filas.append({"region": reg, "filas_entreno_M_star": int(len(tr)), "n_dias": int((t.region == reg).sum()),
                      "n_dias_publicado": int(y.n_dias), "mae_sem_pct": M.mae_pct(w[w.region == reg], "MSTAR"),
                      "mae_sem_pct_publicado": float(y.mae_sem_pct)})
    f = pd.DataFrame(filas)
    ok = bool(dif < 1e-9 and (f.n_dias == f.n_dias_publicado).all()
              and (f.mae_sem_pct - f.mae_sem_pct_publicado).abs().max() < 1e-4
              and len(tr) == ficha_mstar()["entrenamiento"]["filas"])
    out = {"pasa": ok, "receta_frente_a_M_estrella_dif_max_mm_dia": dif, "filas": filas,
           "calculado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")}
    Path(res).mkdir(parents=True, exist_ok=True)
    (Path(res) / "control_mstar.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f.to_string(), f"\nreceta - M*: {dif}\npasa: {ok}")
    if not ok:
        raise SystemExit("la receta no reproduce M*: se para")


# ------------------------------------------------------------------------------------------------ fase 1
def montar(st, om):
    """Las 251 con bloque, grupo de clima, banda de altura y medidas tipificadas."""
    s = st[st.estudio].drop(columns="estudio").copy()
    s["bloque"] = M.bloques(s)
    med = M.medidas_clima(om, list(s.index))
    z, media, desv = M.tipificar(med)
    s = s.join(med).join(z)
    s["clima"], centros = M.grupos_clima(z)
    s["altura"] = s.altitude_m.map(M.grupo_altura)
    return s, {"medidas": M.MEDIDAS, "media": media.tolist(), "desviacion": desv.tolist(),
               "centros_tipificados": centros.tolist()}


def predecir(s, ev, ajustar_=ajustar, publicado=None):
    """Una columna por candidato. Cada conjunto de entrenamiento distinto se ajusta una vez."""
    ent = ficha_mstar()["entradas"]
    tr = filas_entreno(ev)
    ae = frozenset(s[s.region.isin(M.AE)].index)
    pares, marcas = {}, []
    for cand in M.CANDIDATOS:
        for est in s.index:
            clave, marca = M.entrenamiento(cand, est, s)
            assert est not in clave, "estacion evaluada en el entrenamiento"
            pares.setdefault(clave, []).append((cand, est))
            if marca:
                marcas.append({"candidato": cand, "station_code": est, "marca": marca, "n_entrenan": len(clave)})
    filas_de = ev.groupby("station_code").indices
    X = ev[ent].to_numpy(float)
    pred = {c: np.full(len(ev), np.nan) for c in M.CANDIDATOS}
    for i, (clave, usos) in enumerate(sorted(pares.items(), key=lambda kv: sorted(kv[0])), 1):
        if publicado is not None and clave == ae:
            modelo = publicado                                   # «fuera de alli es el propio M*»
        else:
            t = tr[tr.station_code.isin(clave)]
            modelo = ajustar_(t[ent].to_numpy(float), t.ET0_PM_FAO56_V1.to_numpy())
        idx = np.concatenate([filas_de[e] for e in sorted({e for _, e in usos})])
        y = pd.Series(np.clip(modelo.predict(X[idx]), 0, None), index=idx)
        for cand, est in usos:
            j = filas_de[est]
            pred[cand][j] = y.loc[j].to_numpy()
        print(f"ajuste {i}/{len(pares)}", flush=True)
    return ev.assign(**pred), marcas, len(pares)


def leer_resultados(p):
    """P1, P2, adenda 1, segunda lectura e informativos, a partir de las predicciones."""
    p = p.assign(MEZCLA_M_AE=0.5 * p.M_AE + 0.5 * p.IDW, **{f"MEZCLA_{c}": 0.5 * p[c] + 0.5 * p.IDW
                                                            for c in M.CANDIDATOS if c != "M_AE"})
    mez = [f"MEZCLA_{c}" for c in M.CANDIDATOS]
    metodos = M.CANDIDATOS + mez + ["IDW"]
    coh = p[p.target_ok & np.isfinite(p[metodos].to_numpy(float)).all(1)].assign(pm=lambda x: x.ET0_PM_FAO56_V1)
    W, filas, por_est = {}, [], []
    for per, (ini, fin) in M.PERIODOS.items():
        d = coh[(coh.date >= ini) & (coh.date <= fin)]
        w = M.semanas(d, metodos)
        W[per] = w
        for m in metodos:
            por = {c: M.mae_pct(w[w.region == c], m) for c in M.COMUNIDADES if (w.region == c).any()}
            for c, v in por.items():
                g = w[w.region == c]
                filas.append({"periodo": per, "region": c, "metodo": m, "mae_sem_pct": v,
                              "sesgo_mm_sem": float((g[m] - g.pm).mean()), "n_semanas": len(g),
                              "n_estaciones": g.station_code.nunique()})
            filas.append({"periodo": per, "region": "media_5", "metodo": m,
                          "mae_sem_pct": float(np.mean(list(por.values()))),
                          "sesgo_mm_sem": np.nan, "n_semanas": len(w), "n_estaciones": w.station_code.nunique()})
        for (s, reg), g in w.groupby(["station_code", "region"]):
            por_est += [{"periodo": per, "station_code": s, "region": reg, "metodo": m, "mae_sem_pct": M.mae_pct(g, m),
                         "n_semanas": len(g)} for m in metodos]
    sel = W["2017-2019"]
    medias = {c: M.media_comunidades(sel, c) for c in M.CANDIDATOS}
    p1 = {}
    for reg in M.COMUNIDADES:
        g = sel[sel.region == reg]
        h = M.jerarquico(g, "LOCAL", "M_AE")
        p1[reg] = {"jerarquico": h, "estacion_mes": M.estacion_mes(g, "LOCAL", "M_AE"),
                   "lectura": M.regla_p1(h) if reg in M.LOCALES else "sin regla (se informa)"}
    ad = {reg: M.adenda1(p1[reg]["lectura"], W["2020-2025"][W["2020-2025"].region == reg]) for reg in M.LOCALES}
    fin = M.finalista(medias)
    info = {"ALTURA_frente_a_M_AE_800m_o_mas": {}, "CV_por_debajo_de_200m": {}}
    for per, w in W.items():
        alto = w[w.station_code.map(p.groupby("station_code").altitude_m.first()) >= 800]
        bajo = w[(w.region == "CV") & (w.station_code.map(p.groupby("station_code").altitude_m.first()) < 200)]
        info["ALTURA_frente_a_M_AE_800m_o_mas"][per] = {
            "n_estaciones": int(alto.station_code.nunique()),
            **({m: M.mae_pct(alto, m) for m in ("ALTURA", "M_AE")} if len(alto) else {})}
        info["CV_por_debajo_de_200m"][per] = {
            "n_estaciones": int(bajo.station_code.nunique()),
            **({m: M.mae_pct(bajo, m) for m in M.CANDIDATOS} if len(bajo) else {})}
    out = {"error_medio_5_comunidades_2017_2019": medias, "finalista": fin, "P1": p1, "adenda_1": ad,
           "finalista_frente_a_M_AE_2017_2019": {"jerarquico": M.jerarquico(sel, fin, "M_AE"),
                                                 "estacion_mes": M.estacion_mes(sel, fin, "M_AE")},
           "informativo": info}
    return out, pd.DataFrame(filas), pd.DataFrame(por_est)


def mapa(s, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 7))
    for g, marca in zip(sorted(s.clima.unique()), "os^"):
        x = s[s.clima == g]
        ax.scatter(x.longitude_deg_derived, x.latitude_deg, marker=marca, s=22,
                   label=f"grupo {g} ({len(x)} estaciones)")
    ax.set_aspect(1.28)
    ax.set_xlabel("longitud")
    ax.set_ylabel("latitud")
    ax.set_title("Grupos de clima (Open-Meteo 2017-2019)")
    ax.legend()
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


def cmd_fase1(work, res=RES, om_cv=OM_CV):
    st = M.listas()
    om = cargar_om(om_cv)
    exigir_cv_completa(om, st)
    df = leer_panel(work)
    s, clima = montar(st, om)
    ev = filas_eval(df, st)
    ev["altitude_m"] = ev.station_code.map(s.altitude_m)
    p, marcas, n = predecir(s, ev, publicado=mstar_publicado())
    p.to_csv(Path(work) / "pred.csv.gz", index=False, float_format="%.6f")
    out, met, est = leer_resultados(p)
    out = {"estudio": "15, fase 1", "ajustes": n,
           "calculado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), **out}
    res = Path(res)
    res.mkdir(parents=True, exist_ok=True)
    met.to_csv(res / "metricas.csv", index=False, float_format="%.6f")
    est.to_csv(res / "por_estacion.csv", index=False, float_format="%.6f")
    s.to_csv(res / "grupos.csv", float_format="%.6f")
    pd.DataFrame(marcas).to_csv(res / "marcas.csv", index=False)
    (res / "clima.json").write_text(json.dumps(clima, indent=2) + "\n", encoding="utf-8")
    (res / "interpretation.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    mapa(s, res / "mapa_clima.png")
    print(json.dumps({"medias": out["error_medio_5_comunidades_2017_2019"], "finalista": out["finalista"]}, indent=1))


# ------------------------------------------------------------------------------------------------ congelar
def _guardar(modelo, nombre, estaciones, dest):
    import joblib
    p = dest / f"{nombre}.joblib"
    joblib.dump(modelo, p)
    return {"fichero": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            "n_estaciones": len(estaciones), "estaciones": sorted(estaciones)}


def congelar(s, ev, fin, clima, servir=(), dest=MODELO, ajustar_=ajustar):
    """El finalista ajustado con las 251 (y el LOCAL de cada comunidad que cumpla la adenda 1)."""
    ent = ficha_mstar()["entradas"]
    tr = filas_entreno(ev)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)

    def uno(nombre, codigos):
        t = tr[tr.station_code.isin(codigos)]
        return _guardar(ajustar_(t[ent].to_numpy(float), t.ET0_PM_FAO56_V1.to_numpy()), nombre, codigos, dest)

    modelos = {}
    todas = list(s.index)
    if fin == "NACIONAL":
        modelos["nacional"] = uno("finalista_nacional", todas)
        regla = "Un solo modelo para cualquier estacion."
    elif fin in ("CLIMA", "ALTURA"):
        col = fin.lower()
        for g in (0, 1, 2):
            cod = list(s[s[col] == g].index)
            nac = len(cod) < M.MIN_GRUPO
            modelos[f"{col}_{g}"] = uno(f"finalista_{col}_{g}", todas if nac else cod)
            modelos[f"{col}_{g}"]["usa_NACIONAL"] = nac
        regla = ("Banda de altura: 0 si < 200 m, 1 si < 500 m, 2 si >= 500 m." if fin == "ALTURA" else
                 "Seis medidas de Open-Meteo 2017-2019 (modelos.medidas_clima), tipificadas con 'clima'; "
                 "grupo = centro mas cercano (distancia euclidea).")
    else:
        regla = ("Bloques de la region nueva con modelos.bloques; centro = media de las medidas tipificadas del bloque; "
                 "modelo = la receta con las 60 estaciones mas cercanas (modelos.mas_cercanas) en 2017-2019.")
    locales = {reg: uno(f"local_{reg}", list(s[s.region == reg].index)) for reg in servir}
    now = datetime.now(timezone.utc)
    ficha = {"estudio": "15", "finalista": fin, "congelado_utc": now.strftime("%Y-%m-%dT%H:%MZ"),
             "receta": ficha_mstar()["hiperparametros"], "entradas": ent, "entrenamiento": ["2017-01-01", "2019-12-31"],
             "regla_estaciones_nuevas": regla, "clima": clima, "modelos": modelos, "locales_adenda_1": locales,
             "estaciones_251": {c: {"z": [float(s.loc[c, z]) for z in M.Z], "altitude_m": float(s.loc[c, "altitude_m"])}
                                for c in todas},
             "filas_entreno_251": int(len(tr)),
             "sha256_filas_entreno": hashlib.sha256(
                 tr[["station_code", "date", "ET0_PM_FAO56_V1"] + ent].sort_values(["date", "station_code"])
                 .to_csv(index=False, float_format="%.6f").encode()).hexdigest(),
             "salida": "ET0 mm/dia; recortar a >= 0", "fuentes": "SiAR (MAPA); Open-Meteo.com (CC BY 4.0)"}
    (dest / "ficha.json").write_text(json.dumps(ficha, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return ficha


def asignar(ficha, altitude_m=None, medidas=None):
    """Que modelo congelado toca a una estacion nueva (NACIONAL, CLIMA o ALTURA)."""
    fin = ficha["finalista"]
    if fin == "NACIONAL":
        return ficha["modelos"]["nacional"]["fichero"]
    if fin == "ALTURA":
        return ficha["modelos"][f"altura_{M.grupo_altura(altitude_m)}"]["fichero"]
    if fin == "CLIMA":
        c = ficha["clima"]
        z = (np.array([medidas[k] for k in c["medidas"]]) - c["media"]) / np.array(c["desviacion"])
        g = int(np.argmin(((np.array(c["centros_tipificados"]) - z) ** 2).sum(1)))
        return ficha["modelos"][f"clima_{g}"]["fichero"]
    raise ValueError("PARECIDAS se ajusta por bloque: ver regla_estaciones_nuevas")


def cmd_congelar(work, res=RES, dest=MODELO, om_cv=OM_CV):
    st = M.listas()
    inter = json.loads((Path(res) / "interpretation.json").read_text(encoding="utf-8"))
    s, clima = montar(st, cargar_om(om_cv))
    ev = filas_eval(leer_panel(work), st)
    servir = [reg for reg, v in inter["adenda_1"].items() if v["servir_local"]]
    f = congelar(s, ev, inter["finalista"], clima, servir, dest)
    print(f"finalista {f['finalista']} congelado {f['congelado_utc']}; locales: {servir}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("pm")
    s.add_argument("--capitulo1", required=True, type=Path)
    s.add_argument("--out", required=True, type=Path)
    s = sub.add_parser("preparar")
    s.add_argument("--pm06", required=True, type=Path)
    s.add_argument("--pm", required=True, type=Path)
    s.add_argument("--work", required=True, type=Path)
    for n in ("control", "fase1", "congelar"):
        sub.add_parser(n).add_argument("--work", required=True, type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "pm":
        cmd_pm(a.capitulo1, a.out)
    elif a.cmd == "preparar":
        cmd_preparar(a.pm06, a.pm, a.work)
    else:
        {"control": cmd_control, "fase1": cmd_fase1, "congelar": cmd_congelar}[a.cmd](a.work)


if __name__ == "__main__":
    main()
