"""Estudio 06.4, fase B: modelos congelados, seguimiento semanal y lecturas trimestrales (adenda 2).

    python fase_b.py congelar --datos DIR     una vez: 70 HGB_PL de la fase A, coeficientes y climatologias, con SHA256
    python fase_b.py seguimiento [--hoy F]    DESCRIPTIVO: error de cada semana lunes-domingo ya cerrada
    python fase_b.py lectura --corte F        H64_1-H64_6 hasta el corte; se niega antes de que el trimestre acabe

Emision = primera descarga diaria de la web del dia local (data/raw_om_diario), L = fecha prevista - fecha de emision.
Verdad = PM_FAO56_V1 de data/referencia_fase_b/*.csv (referencia_b.py); en los dias que ese fichero aun no cubre, la ET0
que publica SIAR (EtPMon), marcada.
Decisiones B1-B7 en el README. Fuentes: SiAR (MAPA); Open-Meteo (CC BY 4.0).
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


A = _load("estudio064_fase_a", HERE / "fase_a.py")
est = A.est
MODELOS = HERE / "modelos_fase_b"
EMISIONES = HERE / "data/raw_om_diario"
REFERENCIA = HERE / "data/referencia_fase_b"
CAPTURAS = ROOT / "data/raw/siar_peninsula/capturas"
SALIDA = HERE / "results/fase_b"
INICIO = "2027-01-04"                                     # B1: primera emision que cuenta
CORTES = ["2027-03-31", "2027-06-30", "2027-09-30", "2027-11-30"]
PRIMER_DOMINGO = date(2027, 1, 3)
UMBRAL_MEZCLA_PTS = 0.5
METODOS = ["CLIMA", "CLIMA_IDW", "RAW", "RAW_AHC", "RAW_AHC_GRUPO", "HGB_PL", "MEZCLA", "MSTAR_PREV"]
AVISO = ("Seguimiento descriptivo de la fase B del 06.4: no decide nada. Las hipotesis se leen cada trimestre y el "
         "veredicto es el 2027-11-30.")


# ---------------------------------------------------------------- congelar
def _modelo_nuevo(X, y):
    from sklearn.ensemble import HistGradientBoostingRegressor
    return HistGradientBoostingRegressor(max_iter=500, early_stopping=False, random_state=0, **A.R.PARAMS).fit(X, y)


def climatologias(pmw):
    """(propia, IDW de las otras 125) por dia del anio: 366 filas x 126 estaciones."""
    st, d = A.estaciones(), A.distancias()
    c = pd.DataFrame({s: A.r4.climatology(pmw, [s], window=7) for s in st.index}).rename_axis("doy")
    idw = {}
    for s in st.index:
        o = [t for t in st.index if t != s]
        w = np.array([1 / d[(s, t)] ** 2 for t in o])
        idw[s] = (c[o] * w).sum(axis=1) / w.sum()
    return c, pd.DataFrame(idw).rename_axis("doy")


def congelar(datos, out=MODELOS):
    import joblib
    A.control(datos)
    st, pmw = A.estaciones(), A.cargar_pm(datos)
    d = A.cargar_prevision(datos, "previous_runs", pmw)
    fa = HERE / "results/fase_a"
    ref = json.loads((fa / "interpretation.json").read_text(encoding="utf-8"))["procedencia"]
    assert A.sha(fa / "predictions.csv.gz") == ref["predictions_sha256"]
    pred = pd.read_csv(fa / "predictions.csv.gz")
    te = d[d.date.between(*A.TEST)]
    out.mkdir(parents=True, exist_ok=True)
    modelos, peor = [], 0.0
    for g in sorted(st.grupo.unique()):
        fuera = set(st.index[st.grupo == g])
        for L in A.LEADS:
            tr = A.filas_entrenamiento(d, g, L)
            m = _modelo_nuevo(A.R.features(A.MODELO, tr), tr.pm.to_numpy())
            q = pred[(pred.lead_days == L) & pred.station_code.isin(fuera)].merge(
                te[te.lead_days == L], on=["station_code", "date"], validate="one_to_one")
            dif = float(np.abs(np.maximum(m.predict(A.R.features(A.MODELO, q)), 0) - q.HGB_PL).max())
            assert dif < 6e-5, f"grupo {g}, L {L}: no reproduce la fase A ({dif})"      # predictions va a 4 decimales
            peor = max(peor, dif)
            f = out / f"hgb_sin_grupo_{g}_L{L}.joblib"
            joblib.dump(m, f, compress=("xz", 3))
            modelos.append({"grupo": int(g), "lead": L, "fichero": f.name, "sha256": A.sha(f), "filas": len(tr),
                            "desde": tr.date.min(), "hasta": tr.date.max()})
    ahc = A.coeficientes_ahc(datos, pmw)
    red = lambda c: {int(k): round(v, 6) for k, v in c.items()}  # noqa: E731
    coef = {"sin_estacion": {s: red(ahc([s])) for s in st.index},
            "sin_grupo": {int(g): red(ahc(st.index[st.grupo == g])) for g in sorted(st.grupo.unique())}}
    web = json.loads((ROOT / "prototipo_web/datos/ahc_sin_estacion_peninsula.json").read_text(encoding="utf-8"))["ahc"]
    assert all(abs(web[s][str(k)] - v) < 2e-6 for s, c in coef["sin_estacion"].items() for k, v in c.items())
    (out / "ahc.json").write_text(json.dumps(coef, indent=1) + "\n", encoding="utf-8")
    for n, t in zip(("clima_propia.csv", "clima_idw.csv"), climatologias(pmw)):
        t.to_csv(out / n, float_format="%.4f", lineterminator="\n")
    fw = A.ficha_web()["modelos_sin_grupo"]
    man = {"estudio": "06.4 fase B", "congelado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "criterios": ["config/thresholds_estudio_06_4.json", "config/thresholds_estudio_06_4_adenda1.json",
                         "config/thresholds_estudio_06_4_adenda2.json"],
           "entradas": A.R.CANDIDATES[A.MODELO], "hiperparametros": A.R.PARAMS, "entrenamiento_hasta": A.TRAIN_END,
           "reproduce_fase_A_dif_max_mm": peor, "HGB_PL": modelos,
           "tablas": {n: A.sha(out / n) for n in ("ahc.json", "clima_propia.csv", "clima_idw.csv")},
           "MSTAR_PREV": {g: {"fichero": v["fichero"], "sha256": v["sha256"]} for g, v in fw.items()},
           "datos_sha256": {n: A.sha(Path(datos) / n) for n in ("reference_ae.csv.gz", "openmeteo_archive.csv.gz",
                                                                 "openmeteo_previous_runs.csv.gz")},
           "entorno": A.R.r32.env_info(), "fuentes": "SiAR (MAPA); Open-Meteo (CC BY 4.0)"}
    (out / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(modelos)} modelos; reproducen la fase A (dif max {peor:.1e} mm)")


@lru_cache(maxsize=1)
def congelados():
    man = json.loads((MODELOS / "manifest.json").read_text(encoding="utf-8"))
    for n, h in man["tablas"].items():
        assert A.sha(MODELOS / n) == h, f"SHA256 distinto: {n}"
    hgb = {(m["grupo"], m["lead"]): A._modelo(MODELOS / m["fichero"], m["sha256"]) for m in man["HGB_PL"]}
    for g, v in man["MSTAR_PREV"].items():
        assert A.ficha_web()["modelos_sin_grupo"][g]["sha256"] == v["sha256"], "M* sin grupo distinto del congelado"
    tab = [pd.read_csv(MODELOS / n, index_col="doy") for n in ("clima_propia.csv", "clima_idw.csv")]
    return hgb, json.loads((MODELOS / "ahc.json").read_text(encoding="utf-8")), tab[0], tab[1]


# ---------------------------------------------------------------- emisiones
def _estaciones_de_la_url(url):
    """Codigos en el orden de la respuesta, por coordenadas (no se supone el orden de los lotes)."""
    st = A.estaciones()
    idx = {(f"{a:.4f}", f"{b:.4f}"): s for s, a, b in zip(st.index, st.latitude_deg, st.longitude_deg_derived)}
    q = parse_qs(urlparse(url).query)
    return [idx[(f"{float(a):.4f}", f"{float(b):.4f}")]
            for a, b in zip(q["latitude"][0].split(","), q["longitude"][0].split(","))]


def leer_emisiones(raw_dir=EMISIONES, fechas=None):
    """Filas (estacion, emision, fecha, L = 1..7). La primera descarga de cada lote y dia, hecha ese mismo dia local."""
    from openmeteo_et0 import normalize, store
    visto, out = set(), []
    for r in sorted(store.read_manifest(Path(raw_dir)), key=lambda r: r["fetched_at_utc"]):
        k = (r["station_code"], r["tag"])
        if k in visto or (fechas is not None and r["tag"] not in fechas):
            continue
        local = datetime.fromisoformat(r["fetched_at_utc"].replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Madrid"))
        if local.date().isoformat() != r["tag"]:
            continue
        cuerpo = store.load_raw(r["file"], Path(raw_dir))
        assert A.hashlib.sha256(cuerpo).hexdigest() == r["sha256_response"], r["file"]
        items = json.loads(cuerpo)
        items = items if isinstance(items, list) else [items]
        cod = _estaciones_de_la_url(r["url"])
        assert len(cod) == len(items), r["file"]
        visto.add(k)
        for s, it in zip(cod, items):
            for f, v in normalize.parse_response(json.dumps(it).encode())[0].items():
                L = (date.fromisoformat(f) - date.fromisoformat(r["tag"])).days
                if 1 <= L <= 7:
                    out.append({"station_code": s, "issue_date": r["tag"], "date": f, "lead_days": L,
                                **{c: v.get(c, "") for c in A.FC}})
    d = pd.DataFrame(out, columns=["station_code", "issue_date", "date", "lead_days"] + A.FC)
    for c in A.FC:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    return d


def predecir(d):
    hgb, ahc, propia, idw = congelados()
    d = A.con_calendario(d.reset_index(drop=True))
    g = d.station_code.map(A.estaciones().grupo)
    d["entradas_ok"] = np.isfinite(A.R.features(A.MODELO, d)).all(1)
    i, j = propia.index.get_indexer(d.doy), propia.columns.get_indexer(d.station_code)
    d["CLIMA"], d["CLIMA_IDW"] = propia.to_numpy()[i, j], idw[propia.columns].to_numpy()[i, j]
    d["RAW"] = d.et0_om_mm
    d["RAW_AHC"] = d.RAW * [ahc["sin_estacion"][s][str(m)] for s, m in zip(d.station_code, d.month)]
    d["RAW_AHC_GRUPO"] = d.RAW * [ahc["sin_grupo"][str(k)][str(m)] for k, m in zip(g, d.month)]
    d["MEZCLA"] = 0.5 * d.RAW_AHC + 0.5 * d.CLIMA_IDW
    d["HGB_PL"] = np.nan
    for (gr, L), m in hgb.items():
        s = (g == gr) & (d.lead_days == L) & d.entradas_ok
        if s.any():
            d.loc[s, "HGB_PL"] = np.maximum(m.predict(A.R.features(A.MODELO, d[s])), 0)
    d["MSTAR_PREV"] = A.mstar(d)
    return d[["station_code", "issue_date", "date", "lead_days"] + METODOS]


# ---------------------------------------------------------------- verdad
def verdad(desde, referencia=REFERENCIA, capturas=CAPTURAS):
    """DataFrame (estacion, fecha, pm, fuente). Entre el primer y el ultimo dia de la PM solo vale la PM: un dia sin PM
    valida queda sin verdad, como en la fase A, y no se rellena con la EtPMon."""
    V = _load("prototipo_verdad", ROOT / "prototipo_web/verdad.py")
    est_ = set(A.estaciones().index)
    out = {k: (v["et0"], "EtPMon SIAR") for k, v in V.leer_capturas(capturas, est_, date.fromisoformat(desde)).items()}
    for p in sorted(Path(referencia).glob("*.csv")):
        r = pd.read_csv(p)
        out = {k: v for k, v in out.items() if v[1] != "EtPMon SIAR" or not r.date.min() <= k[1] <= r.date.max()}
        r = r[r.station_code.isin(est_) & (r.date >= desde) & r.quality_status.isin(["PASS", "WARN"])
              & (r.ET0_PM_FAO56_V1 >= 0)]
        out.update({(s, f): (float(v), "PM_FAO56_V1") for s, f, v in zip(r.station_code, r.date, r.ET0_PM_FAO56_V1)})
    return pd.DataFrame([(s, f, v, fu) for (s, f), (v, fu) in sorted(out.items())],
                        columns=["station_code", "date", "pm", "fuente"])


# ---------------------------------------------------------------- seguimiento semanal (descriptivo)
def seguimiento(hoy, raw_dir=EMISIONES, out=SALIDA, **kv):
    """Semana lunes-domingo con la emision del domingo anterior (D+1..D+7). Solo HGB_PL, RAW_AHC y RAW; sin IC (B6)."""
    doms, D = [], PRIMER_DOMINGO
    while D + timedelta(days=7) < hoy:
        doms.append(D.isoformat())
        D += timedelta(days=7)
    m = ["HGB_PL", "RAW_AHC", "RAW"]
    filas, res = [], []
    if doms:
        p = predecir(leer_emisiones(raw_dir, set(doms))).merge(verdad(doms[0], **kv), on=["station_code", "date"], how="left")
    for e in doms:
        x = p[p.issue_date == e]
        r = {"semana": (date.fromisoformat(e) + timedelta(days=1)).isoformat(), "emision": e}
        g = x.groupby("station_code")
        con = g[m].count().min(axis=1).eq(7) if len(x) else pd.Series(dtype=bool)
        cierra = con & g.pm.count().eq(7) if len(x) else con
        r.update({"estaciones_con_prevision": int(con.sum()), "estaciones_cerradas": int(cierra.sum())})
        r["estado"] = "sin_prevision" if not con.any() else "pendiente" if not cierra.any() else "cerrada"
        if cierra.any():
            s = g[m + ["pm"]].sum()[cierra]
            r["fuente_real"] = sorted(x[x.station_code.isin(s.index)].fuente.unique())
            r["suma_real_media_mm"] = round(float(s.pm.mean()), 2)
            for k in m:
                r[f"mae_pct_{k}"] = round(float(100 * (s[k] - s.pm).abs().sum() / s.pm.sum()), 1)
                r[f"sesgo_pct_{k}"] = round(float(100 * (s[k] - s.pm).sum() / s.pm.sum()), 1)
            filas += [[r["semana"], c, *(round(float(v), 2) for v in s.loc[c, ["pm"] + m])] for c in s.index]
        res.append(r)
    out.mkdir(parents=True, exist_ok=True)
    (out / "seguimiento.json").write_text(json.dumps({"aviso": AVISO, "semanas": res}, indent=1, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
    with open(out / "seguimiento_estaciones.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["semana", "station_code", "real_mm"] + [f"{k}_mm" for k in m])
        w.writerows(filas)
    return res


# ---------------------------------------------------------------- lectura trimestral
def hipotesis_b(w, reps=est.REPS):
    """H64_1-H64_3 con los metodos de la fase A (AHC sin el grupo) y H64_4-H64_6 de la adenda 2 (AHC sin la estacion)."""
    h = est.hipotesis(w.assign(ae_RAW_AHC=w.ae_RAW_AHC_GRUPO), reps=reps)
    for k, a, b in (("H64_4", "RAW_AHC", "CLIMA_IDW"), ("H64_5", "HGB_PL", "CLIMA_IDW"), ("H64_6", "MEZCLA", "RAW_AHC")):
        c = est.comparar(w, a, b, reps=reps)
        v = est.mejor(c)
        cumple = v["solida"] and (k != "H64_6" or c["delta_pts"] <= -UMBRAL_MEZCLA_PTS)
        h[k] = {"cumple": cumple, "solida": v["solida"], "por_esquema": v["por_esquema"], "comparacion": c}
    return h


def analizar(pred, ver, corte, reps=est.REPS):
    p = pred.merge(ver, on=["station_code", "date"], how="inner")
    p = p[(p.issue_date >= INICIO) & (p.date <= corte) & p[METODOS].notna().all(axis=1)]
    w = est.semanas(p, METODOS)
    h = hipotesis_b(w, reps)
    final = corte == CORTES[-1]
    provisional = bool((p.fuente != "PM_FAO56_V1").any())
    return {"estudio": "06.4 fase B", "corte": corte, "emisiones_desde": INICIO, "semanas": len(w),
            "estaciones": int(w.station_code.nunique()), "dias_por_fuente": p.drop_duplicates(["station_code", "date"]).fuente.value_counts().to_dict(),
            "caracter": ("PROVISIONAL: falta PM_FAO56_V1" if provisional else "VEREDICTO") if final
            else "lectura intermedia: se informa, no decide",
            "hipotesis": h, "regla_servicio_adenda_1": est.regla_servicio(h),
            "mae_semanal_pct": est.tabla_semanal(w, METODOS).set_index("metodo").mae_pct.round(3).to_dict(),
            "informativo": {"MSTAR_PREV_vs_HGB_PL": est.comparar(w, "MSTAR_PREV", "HGB_PL", reps=reps)}}


def lectura(corte, hoy, raw_dir=EMISIONES, out=SALIDA, **kv):
    if corte not in CORTES:
        raise SystemExit(f"los cortes son {CORTES}")
    if hoy <= date.fromisoformat(corte):
        raise SystemExit(f"el corte {corte} no ha llegado: no se calcula ninguna hipotesis")
    r = analizar(predecir(leer_emisiones(raw_dir)), verdad(INICIO, **kv), corte)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"lectura_{corte}.json").write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("congelar").add_argument("--datos", required=True)
    sub.add_parser("seguimiento").add_argument("--hoy", default="")
    sub.add_parser("lectura").add_argument("--corte", required=True)
    a = ap.parse_args(argv)
    hoy = datetime.now(ZoneInfo("Europe/Madrid")).date()
    if a.cmd == "congelar":
        congelar(a.datos)
    elif a.cmd == "seguimiento":
        for r in seguimiento(date.fromisoformat(a.hoy) if a.hoy else hoy):
            print(json.dumps(r, ensure_ascii=False))
    else:
        r = lectura(a.corte, hoy)
        print(json.dumps({"caracter": r["caracter"], **{k: v["cumple"] for k, v in r["hipotesis"].items()}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
