"""Estudio 06.4, fase A (prerregistrada): prevision de la ET0 de D+1..D+7 en Andalucia y Extremadura.

    python fase_a.py bajar      --tars DIR                crudos de previous runs de la release datos-06-4 (con gh)
    python fase_a.py preparar   --tars DIR --datos DIR    comprueba SHA256 y hace las tablas diarias (normalize.py del 04)
    python fase_a.py cobertura  --datos DIR               solo cuenta dias; no usa la PM
    python fase_a.py control    --datos DIR               grupos y AHC 2017-2019 iguales que los de la web
    python fase_a.py calcular   --datos DIR [--salida DIR]  metodos, hipotesis, regla e informe
    python fase_a.py anadir-ifs --datos DIR [--salida DIR]  informativo HGB_PL_IFS cuando llegue; no toca los veredictos
    python fase_a.py simular    --datos DIR [--caso bueno|inutil|no_lineal]   datos inventados con el mismo formato

DIR de datos: reference_ae.csv.gz (release datos-06), openmeteo_archive.csv.gz (06), openmeteo_previous_runs.csv.gz y
openmeteo_previous_runs_ifs025.csv.gz (preparar). `calcular` se niega a usar datos reales mientras quede algun trozo
de best_match por descargar (ecmwf_ifs025, solo informativo, puede llegar despues), y a escribir en results/ datos simulados. Decisiones A1-A9 en el README.

Fuentes: SiAR (MAPA); Open-Meteo y ECMWF (CC BY 4.0).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tarfile
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


R = _load("estudio06_1_run", ROOT / "studies/06_1_limpieza_hgb/run061.py")
r4 = _load("estudio04_run", ROOT / "studies/04_prevision_et0/run.py")
dat = _load("estudio064_datos", HERE / "datos064.py")
est = _load("estudio064_estadistica", HERE / "estadistica064.py")
lc, lm, nw = R.lc, R.lm, R.r06.nw

THR = json.loads((ROOT / "config/thresholds_estudio_06_4.json").read_text(encoding="utf-8"))
ADENDA1 = json.loads((ROOT / "config/thresholds_estudio_06_4_adenda1.json").read_text(encoding="utf-8"))
assert ADENDA1["umbral_practico_puntos"] == est.UMBRAL_SERVICIO_PTS, "umbral distinto del de la adenda 1"
WEB = ROOT / "prototipo_web/modelo_peninsula"
MSTAR = ROOT / "studies/06_1_limpieza_hgb/modelo"
MODELO = "B6_SIN_ALT_2017"                       # columnas S0 sin altitud, las mismas de M*
TRAIN_END = "2024-12-31"
TEST = ("2025-01-01", "2026-10-31")
AHC_PERIODO = ("2017-01-01", "2019-12-31")
LEADS = list(range(1, 8))
METODOS = ["CLIMA", "PERS_Dm1", "RAW", "RAW_AHC", "HGB_PL", "MSTAR_PREV"]
PRODUCTOS = ["previous_runs", "previous_runs_ifs025"]
FC = r4.FC_COLS
MARCA = "SIMULADO.txt"


# ---------------------------------------------------------------- datos
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


@lru_cache(maxsize=1)
def ficha_web():
    return json.loads((WEB / "ficha.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def estaciones():
    st = pd.read_csv(dat.ESTACIONES).set_index("station_code")
    st["grupo"] = st.index.map(ficha_web()["grupos"]["por_estacion"])
    assert len(st) == 126 and st.grupo.notna().all(), "estaciones sin grupo de la web"
    return st


@lru_cache(maxsize=1)
def distancias():
    st = estaciones()
    la, lo, c = st.latitude_deg.to_numpy(float), st.longitude_deg_derived.to_numpy(float), list(st.index)
    d = lc.haversine_km(la[:, None], lo[:, None], la[None, :], lo[None, :])
    return {(a, b): float(d[i, j]) for i, a in enumerate(c) for j, b in enumerate(c)}


def cargar_pm(datos, hasta=TEST[1]):
    """PM ancha (fecha x estacion) con la regla del 06: PASS/WARN, finita y >= 0."""
    ref = pd.read_csv(Path(datos) / "reference_ae.csv.gz",
                      usecols=["station_code", "date", "ET0_PM_FAO56_V1", "quality_status"])
    ref = ref[ref.station_code.isin(estaciones().index) & (ref.date <= hasta)]
    pm = ref.ET0_PM_FAO56_V1
    ref = ref.assign(target_ok=pm.notna() & np.isfinite(pm) & (pm >= 0) & ref.quality_status.isin(["PASS", "WARN"]))
    return nw.pm_wide(ref).sort_index()


def con_calendario(d):
    st = estaciones()
    dt = pd.to_datetime(d.date)
    d = d.assign(doy=dt.dt.dayofyear, month=dt.dt.month, altitude_m=d.station_code.map(st.altitude_m).astype(float))
    d["Ra"] = lc.ra_fao56(d.station_code.map(st.latitude_deg).to_numpy(float), d.doy.to_numpy())
    return d


def con_pm(d, pmw):
    i, j = pmw.index.get_indexer(d.date), pmw.columns.get_indexer(d.station_code)
    v = np.where((i >= 0) & (j >= 0), pmw.to_numpy()[i, j], np.nan)
    return d.assign(pm=v)


def cargar_prevision(datos, producto, pmw):
    d = pd.read_csv(Path(datos) / f"openmeteo_{producto}.csv.gz", usecols=["station_code", "date", "lead_days"] + FC)
    d = d[d.lead_days.isin(LEADS) & (d.date <= TEST[1]) & d.station_code.isin(estaciones().index)]
    assert not d.duplicated(["station_code", "date", "lead_days"]).any(), "filas repetidas en la prevision"
    d = con_pm(con_calendario(d), pmw)
    dt = pd.to_datetime(d.date)
    d["issue_date"] = (dt - pd.to_timedelta(d.lead_days, "D")).dt.strftime("%Y-%m-%d")
    d["dm1"] = (dt - pd.to_timedelta(d.lead_days + 1, "D")).dt.strftime("%Y-%m-%d")
    d["entradas_ok"] = np.isfinite(R.features(MODELO, d)).all(1)
    return d.reset_index(drop=True)


# ---------------------------------------------------------------- metodos
def coeficientes_ahc(datos, pmw, fuera=()):
    """AHC mensual reanalisis -> PM en 2017-2019, media de las estaciones que no estan en `fuera` (A3)."""
    om = pd.read_csv(Path(datos) / "openmeteo_archive.csv.gz", usecols=["station_code", "date"] + FC)
    om = om[om.date.between(*AHC_PERIODO) & om.station_code.isin(estaciones().index)]
    om = con_pm(con_calendario(om), pmw)
    om = om[om.pm.notna() & np.isfinite(R.features(MODELO, om)).all(1)].rename(columns={"pm": "ET0_PM_FAO56_V1"})
    por = lc.ahc_by_station(om, "et0_om_mm", "monthly")
    return lambda sin=fuera: lc.mean_coefs(por, sorted(s for s in por if s not in set(sin)))


def filas_entrenamiento(d, grupo, lead):
    st = estaciones()
    tr = d[(d.lead_days == lead) & (d.date <= TRAIN_END) & d.pm.notna() & d.entradas_ok
           & (d.station_code.map(st.grupo) != grupo)]
    assert tr.date.max() <= TRAIN_END and grupo not in set(tr.station_code.map(st.grupo))
    return tr


def hgb_por_horizonte(d, te):
    """Un HGB por horizonte y grupo: entrena hasta 2024 sin el grupo y predice sus estaciones en el test."""
    g_te, out = te.station_code.map(estaciones().grupo), pd.Series(np.nan, index=te.index)
    for g in sorted(g_te.unique()):
        for L in LEADS:
            m = (g_te == g) & (te.lead_days == L) & te.entradas_ok
            if m.any():
                tr = filas_entrenamiento(d, g, L)
                out[m], _ = R.fit_predict(R.features(MODELO, tr), tr.pm.to_numpy(), R.features(MODELO, te[m]))
    return out


def _modelo(p, esperado):
    import joblib
    assert sha(p) == esperado, f"SHA256 distinto: {p}"
    return joblib.load(p)


def mstar(te, completo=False):
    """A4: M* sin reentrenar, en la version sin el grupo de la estacion (la del marcador); `completo`, el de la rejilla."""
    f, out = ficha_web(), pd.Series(np.nan, index=te.index)
    if completo:
        fs = json.loads((MSTAR / "ficha.json").read_text(encoding="utf-8"))
        partes = [(te.entradas_ok, _modelo(MSTAR / "m_estrella.joblib", fs["sha256"]))]
    else:
        g = te.station_code.map(estaciones().grupo)
        partes = [((g == int(k)) & te.entradas_ok, _modelo(ROOT / v["fichero"], v["sha256"]))
                  for k, v in f["modelos_sin_grupo"].items()]
    for m, mod in partes:
        if m.any():
            out[m] = np.maximum(mod.predict(R.features(MODELO, te[m])), 0)
    return out


def predicciones(datos, log=print):
    """Test de best_match con todos los metodos. Devuelve (predicciones de la cohorte, cuentas)."""
    st, pmw = estaciones(), cargar_pm(datos)
    d = cargar_prevision(datos, "previous_runs", pmw)
    te = d[d.date.between(*TEST)].copy()
    # CLIMA (A1): PM de la propia estacion 2004-2019, dias del anio a 7 o menos (15 dias); climatology del 04
    clima = {s: r4.climatology(pmw, [s], window=7) for s in st.index if s in pmw.columns}
    te["CLIMA"] = [clima.get(s, {}).get(k, np.nan) for s, k in zip(te.station_code, te.doy)]
    # PERS_Dm1 (A2): IDW de las otras 125 en D-1
    em = te[["station_code", "dm1"]].drop_duplicates().reset_index(drop=True)
    em["PERS_Dm1"] = nw.network_features(em.station_code, em.dm1, list(st.index), pmw, distancias()).IDW_PM.to_numpy()
    te = te.merge(em, on=["station_code", "dm1"], how="left", validate="many_to_one")
    te["RAW"] = te.et0_om_mm
    ahc = coeficientes_ahc(datos, pmw)
    te["RAW_AHC"] = np.nan
    for g in sorted(st.grupo.unique()):
        m = te.station_code.map(st.grupo) == g
        te.loc[m, "RAW_AHC"] = lc.apply_ahc(te[m], "et0_om_mm", ahc(st.index[st.grupo == g]), "monthly")
    t0 = time.time()
    te["HGB_PL"] = hgb_por_horizonte(d, te)
    log(f"HGB_PL: {time.time() - t0:.0f} s")
    te["MSTAR_PREV"], te["MSTAR_COMPLETO"] = mstar(te), mstar(te, completo=True)
    ok = te.pm.notna() & te[METODOS].notna().all(axis=1)
    cuentas = {"filas_test": len(te), "sin_pm": int(te.pm.isna().sum()), "entradas_incompletas": int((~te.entradas_ok).sum()),
               "sin_algun_metodo_con_pm": int((te.pm.notna() & ~ok).sum()), "cohorte": int(ok.sum()),
               "estaciones": int(te[ok].station_code.nunique()),
               "filas_entrenamiento_L1": int(((d.lead_days == 1) & (d.date <= TRAIN_END) & d.pm.notna() & d.entradas_ok).sum())}
    cols = ["station_code", "issue_date", "date", "lead_days", "pm"]
    return te[ok][cols + METODOS + ["MSTAR_COMPLETO"]].reset_index(drop=True), cuentas


def predicciones_ifs(datos, te):
    """HGB_PL_IFS (informativo) en las filas de la cohorte principal que tambien tienen IFS."""
    di = cargar_prevision(datos, "previous_runs_ifs025", cargar_pm(datos))
    ti = di[di.date.between(*TEST)].copy()
    ti["HGB_PL_IFS"] = hgb_por_horizonte(di, ti)
    k = ["station_code", "issue_date", "date", "lead_days"]
    return te.merge(ti[ti.HGB_PL_IFS.notna()][k + ["HGB_PL_IFS"]], on=k, how="inner", validate="one_to_one")


# ---------------------------------------------------------------- informe
PENDIENTE_IFS = "pendiente: ecmwf_ifs025 sin descargar"


def informativo_ifs(ifs, reps=est.REPS):
    w = est.semanas(ifs, ["HGB_PL_IFS", "HGB_PL"])
    return est.comparar(w, "HGB_PL_IFS", "HGB_PL", reps=reps), est.tabla_semanal(w, ["HGB_PL_IFS", "HGB_PL"], "comun con IFS")


def analizar(te, cuentas, reps=est.REPS):
    st = estaciones()
    todos = METODOS + ["MSTAR_COMPLETO"]
    w = est.semanas(te, todos)
    w["banda"] = pd.cut(w.station_code.map(st.altitude_m).astype(float), est.ALT_BINS, labels=est.ALT_LABELS,
                        right=False).astype(str)
    w["region"] = w.station_code.map(st.region)
    h = est.hipotesis(w, reps=reps)
    reg, serv = est.regla(h), est.regla_servicio(h)
    tab = [est.tabla_semanal(w, todos)]
    for c in ("estacion_anio", "banda", "region"):
        tab += [est.tabla_semanal(x, todos, f"{c}: {k}") for k, x in w.groupby(c)]
    inf = {"HGB_PL_vs_PERS_Dm1": est.comparar(w, "HGB_PL", "PERS_Dm1", reps=reps),
           "RAW_AHC_vs_PERS_Dm1": est.comparar(w, "RAW_AHC", "PERS_Dm1", reps=reps),
           "MSTAR_PREV_vs_HGB_PL": est.comparar(w, "MSTAR_PREV", "HGB_PL", reps=reps),
           "HGB_PL_IFS_vs_HGB_PL": PENDIENTE_IFS}
    b = pd.read_csv(ROOT / "studies/04_prevision_et0/results/previous_runs/metrics_weekly.csv").set_index("method")
    inf["baleares_04_fase_A_mae_pct"] = {m: float(b.loc[m, "rel_mae_pct"]) for m in METODOS if m in b.index}
    est_t = pd.concat([est.tabla_semanal(x, METODOS, s) for s, x in w.groupby("station_code")]).rename(
        columns={"ambito": "station_code"}).drop(columns="estaciones")
    res = {"estudio": "06.4 fase A", "criterios": ["config/thresholds_estudio_06_4.json",
           "config/thresholds_estudio_06_4_adenda1.json"], "cuentas": cuentas,
           "semanas": int(len(w)), "hipotesis": h, "regla_servicio": serv, "regla_original": reg, "informativos": inf,
           "error_para_la_web": {m: est.error_para_la_web(w, m, reps=reps) for m in ("RAW_AHC", "HGB_PL", "CLIMA")}}
    return res, {"semanal": pd.concat(tab, ignore_index=True), "horizonte": est.tabla_horizonte(te, todos),
                 "por_estacion": est_t}


def _f(x, n=1):
    return f"{x:.{n}f}".replace(".", ",")


def _ic(v):
    return f"[{_f(v[0])}; {_f(v[1])}]"


def markdown(res, tab):
    """Tablas del informe. La lectura se escribe a mano despues."""
    h, r, v = res["hipotesis"], res["regla_original"], res["regla_servicio"]
    L = ["| | a − b (puntos de %) | IC95 estación-mes | IC95 semana de red | IC95 jerárquico | Se cumple | Sólida |",
         "|---|---|---|---|---|---|---|"]
    for k, x in h.items():
        c, q = x["comparacion"], "ic90" if k == "H64_3" else "ic95"
        L.append(f"| {k.replace('_', '.')} {c['a']} − {c['b']}{' (IC90, margen ±5)' if q == 'ic90' else ''} | {_f(c['delta_pts'])} | "
                 + " | ".join(_ic(c[e][q]) for e in est.ESQUEMAS)
                 + f" | {'sí' if x['cumple'] else 'no'} | {'sí' if x['solida'] else 'no'} |")
    L += ["", f"**Qué se sirve (adenda 1, punto {v['punto']}): {v['sirve']}.** {v['texto']}", "",
          f"Con la regla original (parte {r['parte']}) habría salido {r['sirve']}."] + [f"- Aviso: {a}" for a in r["avisos"]]
    s = tab["semanal"]
    bal = res["informativos"]["baleares_04_fase_A_mae_pct"]
    L += ["", "| Método | MAE semanal (mm) | MAE semanal (%) | Sesgo (%) | Baleares 04 (%) |", "|---|---|---|---|---|"]
    for _, x in s[s.ambito == "todas"].iterrows():
        L.append(f"| {x.metodo} | {_f(x.mae_mm, 2)} | {_f(x.mae_pct)} | {_f(x.sesgo_pct)} | "
                 f"{_f(bal[x.metodo]) if x.metodo in bal else '—'} |")
    p = s[s.ambito != "todas"].pivot_table(index="ambito", columns="metodo", values="mae_pct", sort=False)
    p = p[[m for m in METODOS + ["HGB_PL_IFS"] if m in p]]
    L += ["", "| MAE semanal (%) | " + " | ".join(p.columns) + " |", "|---" * (len(p.columns) + 1) + "|"]
    L += [f"| {i} | " + " | ".join("—" if np.isnan(v) else _f(v) for v in x) + " |" for i, x in zip(p.index, p.to_numpy())]
    z = tab["horizonte"].pivot(index="lead", columns="metodo", values="mae_mm")[METODOS]
    L += ["", "| MAE diario (mm) | " + " | ".join(z.columns) + " |", "|---" * (len(z.columns) + 1) + "|"]
    L += [f"| D+{i} | " + " | ".join(_f(v, 2) for v in x) + " |" for i, x in zip(z.index, z.to_numpy())]
    return "\n".join(L) + "\n"


def cmd_calcular(datos, salida, reps=est.REPS):
    datos, salida = Path(datos), Path(salida)
    sim = (datos / MARCA).exists()
    if sim and salida.resolve().is_relative_to(HERE.resolve()):
        raise SystemExit("datos simulados: la salida no puede estar dentro del estudio")
    if not sim:
        falta = len(dat.pendientes("previous_runs"))
        if falta:
            raise SystemExit(f"descarga incompleta (best_match: {falta} trozos): no se calcula nada con datos reales")
        if subprocess.run(["git", "status", "--porcelain", "--", "*.py", "config"], cwd=ROOT, capture_output=True,
                          text=True).stdout.strip():
            raise SystemExit("hay codigo o criterios sin confirmar en git: se para")
        control(datos)
    te, cuentas = predicciones(datos)
    res, tab = analizar(te, cuentas, reps)
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    res["procedencia"] = {"simulado": sim, "git": git, "env": R.r32.env_info(),
                          "entradas_sha256": {p.name: sha(p) for p in sorted(datos.glob("*.csv.gz"))}}
    salida.mkdir(parents=True, exist_ok=True)
    te.to_csv(salida / "predictions.csv.gz", index=False, float_format="%.4f")
    res["procedencia"]["predictions_sha256"] = sha(salida / "predictions.csv.gz")
    for k, t in tab.items():
        t.to_csv(salida / f"{k}.csv", index=False, float_format="%.4f")
    _escribir(res, tab, salida)
    return res


def _escribir(res, tab, salida):
    (salida / "interpretation.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md = ("> **DATOS SIMULADOS: no son resultados.**\n\n" if res["procedencia"]["simulado"] else "") + markdown(res, tab)
    (salida / "tablas.md").write_text(md, encoding="utf-8")


def cmd_anadir_ifs(datos, salida, reps=est.REPS):
    """Anade HGB_PL_IFS a un calculo ya hecho. Hipotesis, reglas y demas informativos se copian tal cual."""
    datos, salida = Path(datos), Path(salida)
    sim = (datos / MARCA).exists()
    res = json.loads((salida / "interpretation.json").read_text(encoding="utf-8"))
    if sim != res["procedencia"]["simulado"]:
        raise SystemExit("datos y resultados no son del mismo tipo (reales o simulados)")
    if not sim and dat.pendientes("previous_runs_ifs025"):
        raise SystemExit("descarga incompleta de ecmwf_ifs025")
    p = salida / "predictions.csv.gz"
    if sha(p) != res["procedencia"]["predictions_sha256"]:
        raise SystemExit("predictions.csv.gz no es el del calculo")
    ifs = predicciones_ifs(datos, pd.read_csv(p))
    c, t = informativo_ifs(ifs, reps)
    res["informativos"]["HGB_PL_IFS_vs_HGB_PL"] = c
    res["procedencia"]["ifs"] = {"sha256": sha(datos / "openmeteo_previous_runs_ifs025.csv.gz"), "filas_comunes": len(ifs)}
    tab = {"semanal": pd.read_csv(salida / "semanal.csv"), "horizonte": pd.read_csv(salida / "horizonte.csv")}
    s = tab["semanal"]
    tab["semanal"] = pd.concat([s[s.ambito != "comun con IFS"], t], ignore_index=True)
    tab["semanal"].to_csv(salida / "semanal.csv", index=False, float_format="%.4f")
    _escribir(res, tab, salida)
    return res


# ---------------------------------------------------------------- preparacion
def bajar(tars):
    """Crudos openmeteo_*.tar por la API REST (gh release download falla en este entorno)."""
    tars = Path(tars)
    tars.mkdir(parents=True, exist_ok=True)
    api = "repos/lependens/capitulo-2/releases"
    rid = subprocess.check_output(["gh", "api", f"{api}/tags/datos-06-4", "--jq", ".id"], text=True).strip()
    ids = dict(x.split("\t")[::-1] for x in subprocess.check_output(
        ["gh", "api", "--paginate", f"{api}/{rid}/assets?per_page=100", "--jq", '.[]|"\\(.id)\\t\\(.name)"'],
        text=True).split("\n") if x)
    esperado = {r.asset: r.sha256 for r in pd.read_csv(dat.ASSETS).itertuples() if r.asset.startswith("openmeteo_")}
    for a, h in esperado.items():
        p = tars / a
        if p.exists() and sha(p) == h:
            continue
        with open(p, "wb") as f:
            subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream", f"{api}/assets/{ids[a]}"], stdout=f, check=True)
    print(f"{len(esperado)} tar en {tars}")


def tabla_diaria(producto, raw_dir):
    """parse_previous_runs del 04, fichero a fichero (la version en lista de dicts no cabe comoda con 126 estaciones)."""
    from openmeteo_et0 import normalize, store
    partes = []
    for r in sorted((r for r in store.read_manifest(raw_dir) if r["product"] == producto), key=lambda r: r["fetched_at_utc"]):
        cuerpo = store.load_raw(r["file"], raw_dir)
        if hashlib.sha256(cuerpo).hexdigest() != r["sha256_response"]:
            raise SystemExit(f"hash distinto: {r['file']}")
        filas, _ = normalize.parse_previous_runs(cuerpo)
        partes.append(pd.DataFrame([{"station_code": r["station_code"], "date": d, "lead_days": L, **v}
                                    for (d, L), v in filas.items()]))
    t = pd.concat(partes, ignore_index=True).drop_duplicates(["station_code", "date", "lead_days"], keep="last")
    return t.sort_values(["station_code", "date", "lead_days"])


def preparar(tars, datos, productos=PRODUCTOS):
    errs = dat._descarga06().check_assets(tars, assets_csv=dat.ASSETS, prefix="openmeteo_")
    if errs:
        raise SystemExit("\n".join(errs))
    datos = Path(datos)
    raw = datos / "raw_om"
    raw.mkdir(parents=True, exist_ok=True)
    for r in pd.read_csv(dat.ASSETS).itertuples():
        if r.asset.startswith("openmeteo_"):
            with tarfile.open(Path(tars) / r.asset) as t:
                t.extractall(raw, filter="data")
    shutil.copy(dat.RAWS["om"] / "manifest.csv", raw / "manifest.csv")
    shutil.copy(ROOT / "studies/06_andalucia_extremadura/data/openmeteo_archive.csv.gz", datos)
    for p in productos:
        t = tabla_diaria(p, raw)
        t.to_csv(datos / f"openmeteo_{p}.csv.gz", index=False)
        print(p, len(t), "filas")


def cobertura(datos, productos=PRODUCTOS):
    """Dias con dato por horizonte y huecos. No abre la PM."""
    out = {}
    for p in productos:
        f = Path(datos) / f"openmeteo_{p}.csv.gz"
        if not f.exists():
            continue
        t = pd.read_csv(f, usecols=["station_code", "date", "lead_days"] + FC)
        dias = pd.date_range(*dat.PERIODOS[p]).strftime("%Y-%m-%d")
        n = t[t.lead_days.isin(LEADS)].groupby("date").size().reindex(dias, fill_value=0)
        out[p] = {"filas": len(t), "estaciones": int(t.station_code.nunique()), "desde": t.date.min(), "hasta": t.date.max(),
                  "por_horizonte": {int(k): int(v) for k, v in t.groupby("lead_days").size().items()},
                  "no_finitas": int((~np.isfinite(t[FC])).any(axis=1).sum()),
                  "dias_sin_ninguna_estacion": [x for x in dias if n[x] == 0]}
    return out


def control(datos):
    """Con todo el pool, el AHC 2017-2019 debe dar el de la web, y los grupos salir del mismo KMeans."""
    from sklearn.cluster import KMeans
    st, f = estaciones().sort_index(), ficha_web()
    ref = json.loads((ROOT / "studies/06_andalucia_extremadura/data/lista.manifest.json").read_text(encoding="utf-8"))
    with gzip.open(Path(datos) / "reference_ae.csv.gz", "rb") as g:
        h = hashlib.sha256(g.read()).hexdigest()
    assert h == ref["pm_fuera_del_repo"]["reference_ae.csv"], "la PM no es la del 06"
    lab = KMeans(10, random_state=20261201, n_init=10).fit(st[["latitude_deg", "longitude_deg_derived"]].to_numpy(float)).labels_
    assert (lab == st.grupo.to_numpy()).all(), "grupos distintos de los de la web"
    c = coeficientes_ahc(datos, cargar_pm(datos, hasta=AHC_PERIODO[1]))()
    dif = max(abs(c[int(k)] - v) for k, v in f["ahc_mensual"]["valores"].items())
    assert dif < 1e-5, f"AHC distinto del de la web ({dif})"
    print(f"control correcto: PM del 06, 10 grupos iguales, AHC igual (dif {dif:.1e})")


# ---------------------------------------------------------------- simulacion
def simular(datos, caso="bueno", codigos=None, semilla=1, desde_clima="2004-01-01"):
    """Datos INVENTADOS con el formato real. bueno: la prevision acierta y basta el coeficiente mensual. inutil: la
    prevision no sabe nada del tiempo. no_lineal: el fallo de la prevision depende del viento (solo lo arregla HGB)."""
    datos = Path(datos)
    datos.mkdir(parents=True, exist_ok=True)
    (datos / MARCA).write_text("Datos inventados por fase_a.py simular. No son resultados.\n", encoding="utf-8")
    st = estaciones()
    codigos = list(codigos or st.index)
    rng = np.random.default_rng(semilla)
    dias = pd.date_range(desde_clima, TEST[1])
    n, k, doy = len(dias), len(codigos), dias.dayofyear.to_numpy()
    ciclo = 3.6 + 2.6 * np.sin(2 * np.pi * (doy - 105) / 365.25)

    def ar(rho, sd, m):
        e = rng.normal(0, sd * np.sqrt(1 - rho ** 2), (n, m))
        for i in range(1, n):
            e[i] += rho * e[i - 1]
        return e
    tiempo = (ar(.85, .6, 1) + ar(.6, .35, k)) * (ciclo / 3.6)[:, None]
    pm = np.clip(ciclo[:, None] + tiempo + rng.normal(0, .15, k), .1, None)
    viento = np.exp(rng.normal(.8, .4, (n, k)))
    coef = 1 / np.array([ficha_web()["ahc_mensual"]["valores"][str(m)] for m in dias.month])

    def entradas(verdad, v):
        et0 = np.clip(verdad * coef[:, None] + (4.5 * (v > 2.6) - 1.4 if caso == "no_lineal" else 0), 0.05, None)
        t = 8 + 4 * verdad
        return {"et0_om_mm": et0, "tmax_c": t + 5, "tmin_c": t - 5, "shortwave_sum_mj_m2": 4 * verdad + 2,
                "wind10_max_ms": 1.8 * v, "wind10_mean_ms": v, "rh_max_pct": 90 - 3 * verdad, "rh_min_pct": 50 - 4 * verdad,
                "rh_mean_pct": 70 - 4 * verdad}
    fechas = dias.strftime("%Y-%m-%d").to_numpy()

    def larga(cols, sel):
        t = {"station_code": np.tile(codigos, sel.sum()), "date": np.repeat(fechas[sel], k)}
        return pd.DataFrame({**t, **{c: np.round(v[sel].ravel(), 4) for c, v in cols.items()}})
    todo = np.ones(n, bool)
    ref = larga({"ET0_PM_FAO56_V1": pm}, todo)
    ref["quality_status"] = np.where(rng.random(len(ref)) < .01, "FAIL", "PASS")
    ref.to_csv(datos / "reference_ae.csv.gz", index=False)
    a = (fechas >= AHC_PERIODO[0]) & (fechas <= AHC_PERIODO[1])
    larga(entradas(np.clip(pm + rng.normal(0, .2, pm.shape), .05, None), viento), a).to_csv(
        datos / "openmeteo_archive.csv.gz", index=False)
    for p in PRODUCTOS:
        sel, partes = fechas >= dat.PERIODOS[p][0], []
        for L in range(0, 8):
            if caso == "inutil":
                falsa = (ar(.85, .9, 1) + ar(.6, .5, k)) * (ciclo / 3.6)[:, None]
                prev = np.clip(ciclo[:, None] + falsa, .05, None)
            else:
                prev = np.clip(pm + ar(.4, .12 + .06 * L, k), .05, None)
            t = larga(entradas(prev, viento), sel)
            t.insert(2, "lead_days", L)
            partes.append(t)
        pd.concat(partes).to_csv(datos / f"openmeteo_{p}.csv.gz", index=False)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("bajar", "preparar", "cobertura", "control", "calcular", "anadir-ifs", "simular"):
        q = sub.add_parser(c)
        if c in ("bajar", "preparar"):
            q.add_argument("--tars", required=True)
        if c != "bajar":
            q.add_argument("--datos", required=True)
        if c in ("calcular", "anadir-ifs"):
            q.add_argument("--salida", default=str(HERE / "results/fase_a"))
        if c == "preparar":
            q.add_argument("--productos", nargs="+", default=PRODUCTOS, choices=PRODUCTOS)
        if c == "simular":
            q.add_argument("--caso", default="bueno", choices=["bueno", "inutil", "no_lineal"])
    a = ap.parse_args(argv)
    if a.cmd == "bajar":
        bajar(a.tars)
    elif a.cmd == "preparar":
        preparar(a.tars, a.datos, a.productos)
    elif a.cmd == "cobertura":
        print(json.dumps(cobertura(a.datos), indent=1))
    elif a.cmd == "control":
        control(a.datos)
    elif a.cmd == "simular":
        simular(a.datos, a.caso)
    elif a.cmd == "anadir-ifs":
        print(json.dumps(cmd_anadir_ifs(a.datos, a.salida)["informativos"]["HGB_PL_IFS_vs_HGB_PL"], indent=1))
    else:
        print(cmd_calcular(a.datos, a.salida)["regla_servicio"]["texto"])


if __name__ == "__main__":
    main()
