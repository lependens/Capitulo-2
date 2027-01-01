"""Estudio 12, fase 1: ¿se parecen MeteoGalicia y SIAR? Calculo completo segun config/thresholds_v12_1.json y su
adenda 1, config/thresholds_v12_1_1.json.

    python studies/12_galicia/fase1.py control    --capitulo1 C1   # C1: 19061 a 19064 frente a su estacion SIAR
    python studies/12_galicia/fase1.py referencia --capitulo1 C1   # parejas SIAR vecinas (solo si C1 se cumple)
    python studies/12_galicia/fase1.py veredicto  --capitulo1 C1   # Monforte, Castro R. de Lea, Rozas y diagnostico

Lo que el JSON no fija, decidido aqui ANTES de ver ningun valor (2026-12-31):
 1. PM: `calculate` de siar_science (PM_FAO56_V1 de Capitulo-1) para las dos redes, con sus mismas reglas de validez.
    Latitud y altitud de SIAR, del catalogo guardado; las de MeteoGalicia, de su lista de estaciones.
 2. Dia comun de una comparacion: las dos estaciones tienen todas las variables que se comparan; si entra la PM, ademas
    las dos PM son finitas y >= 0 (como `valid_counts` del 06).
 3. Anio que cuenta: >= 300 dias comunes de ESA comparacion. Los resultados usan solo los dias de los anios que cuentan.
    Al lado se da la cuenta con todos los dias del periodo.
 4. Semana: lunes a domingo, con los 7 dias comunes. Pertenece al anio, trimestre y mes de su jueves.
 5. Sesgo semanal % = (media MeteoGalicia - media SIAR) / media SIAR. MAE % = media de |diferencia| / media SIAR.
 6. C1: los dias comunes tienen las seis variables (viento a 2 m) en las dos. Los limites incluyen el igual, con 1e-6 de
    holgura por el redondeo. Adenda 1: solo dias con codigo 1 en las seis, y evaluable con >= 300 dias comunes en todo
    el periodo; si una no llega, C1 no se cumple. Al lado, sin decidir, la regla original (codigos 1 y 5, 3 anios).
    El mejor desplazamiento es el de mayor porcentaje de dias que cumplen; si empatan, no se cumple.
 7. Castro R. de Lea: sesgo = media de (MeteoGalicia - SIAR) en los dias comunes; en radiacion, dividido por la media de
    SIAR. Con menos de 3 anios que cuenten no puede dar SIGUE: se aplica la regla siguiente.
 8. Parejas SIAR: sesgo y MAE respecto a la media de las dos, porque ninguna es la de referencia. El sesgo, sin signo.
 9. Adenda 1: el veredicto se calcula con los codigos 1 y 5 y solo con codigo 1 (se quita la medida que lleve un 5), y
    vale el mas desfavorable. Orden, de mejor a peor: SIGUE, SIGUE_CON_AVISO, DESCRIPTIVA, PARA. DESCRIPTIVA va ahi
    porque deja la decision a Josep, pero no puede tapar un PARA. Los desgloses usan los codigos 1 y 5.
10. Una variable cada vez: PM de LU02 (con su latitud y altitud) poniendo la de Monforte en un solo grupo. Temperatura es
    Tmax y Tmin; humedad, HRmax y HRmin. Se compara con la PM de LU02 sin tocar.
11. Rs/Rso con la Rso de siar_science (ecuacion 37) para la latitud y altitud de cada estacion.
12. Unidades: las que trae la respuesta. Solo se aceptan las de UNIDADES; con otra, se para.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
import itertools
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import utm  # noqa: E402
from openmeteo_et0.pm import WIND_10M_TO_2M  # noqa: E402

DATA = HERE / "data" / "fase1"
RESULTS = HERE / "results" / "fase1"
CONFIG = json.loads((ROOT / "config" / "thresholds_v12_1.json").read_text(encoding="utf-8"))
ADENDA = json.loads((ROOT / "config" / "thresholds_v12_1_1.json").read_text(encoding="utf-8"))
MIN_DIAS, MIN_ANIOS = 300, 3
ORDEN = ("SIGUE", "SIGUE_CON_AVISO", "DESCRIPTIVA", "PARA")
VARS = ["tmax", "tmin", "hrmax", "hrmin", "rs", "u2"]
SIAR_COL = {"tmax": "TempMax", "tmin": "TempMin", "hrmax": "HumedadMax", "hrmin": "HumedadMin", "rs": "Radiacion",
            "u2": "VelViento"}
MG_PAR = {"tmax": "TA_MAX_1.5m", "tmin": "TA_MIN_1.5m", "hrmax": "HR_MAX_1.5m", "hrmin": "HR_MIN_1.5m",
          "rs": "IRD_SUM_1.5m", "u_2m": "VV_AVG_2m", "u_10m": "VV_AVG_10m"}
GRUPOS = {"temperatura": ["tmax", "tmin"], "humedad": ["hrmax", "hrmin"], "radiacion": ["rs"], "viento": ["u2"]}
# (magnitud, unidad normalizada) -> factor a °C, %, MJ/m2/dia y m/s
UNIDADES = {("t", "ºc"): 1.0, ("t", "°c"): 1.0, ("hr", "%"): 1.0, ("rs", "10kj/(m2.día)"): 0.01,
            ("rs", "10kj/(m2.dia)"): 0.01, ("rs", "10kj/m2"): 0.01, ("u", "m/s"): 1.0}
LIM_C1 = {"tmax": 0.3, "tmin": 0.3, "hrmax": 2.0, "hrmin": 2.0, "rs": 0.5, "u2": 0.2}
EPS = 1e-6


def _modulo(nombre, ruta):
    s = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def ref06():
    return _modulo("s06_referencia_f1", ROOT / "studies/06_andalucia_extremadura/referencia.py")


# ------------------------------------------------------------------ entradas

def factor(parametro, unidad):
    mag = {"T": "t", "H": "hr", "I": "rs", "V": "u"}[parametro[0]]
    k = (mag, unidad.lower().replace(" ", "").replace("²", "2"))
    if k not in UNIDADES:
        raise SystemExit(f"Unidad no prevista en {parametro}: {unidad!r}. Se para.")
    return UNIDADES[k]


def leer_mg(ruta, codigos=("1", "5")):
    """{estacion: tabla por fecha con tmax..rs, u_2m, u_10m y u2}. Solo codigos aceptados; unidades del proyecto."""
    d = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    d = d[d.codigo.isin(codigos) & (d.valor != "")].copy()
    inv = {v: k for k, v in MG_PAR.items()}
    d["var"] = d.parametro.map(inv)
    d["x"] = d.valor.astype(float) * [factor(p, u) for p, u in zip(d.parametro, d.unidad)]
    out = {}
    for est, g in d.groupby("idEstacion"):
        t = g.pivot(index="fecha", columns="var", values="x").reindex(columns=list(MG_PAR))
        t["u2"] = t.u_2m.where(t.u_2m.notna(), t.u_10m * WIND_10M_TO_2M)
        out[est] = t.sort_index()
    return out


def leer_siar(c1, codigo, ini, fin, raw="datos_siar_v3"):
    r = ref06()
    _, _, columns, _ = r.br.load_siar_science(c1)
    rows, hashes, prob = r.br.raw_rows(c1, raw, ini, fin, columns, {codigo: "PASS"}, stations=[codigo])
    if prob:
        raise SystemExit(f"{codigo}: comprobaciones estructurales fallidas: {prob[:3]}")
    t = pd.DataFrame([{"fecha": x["date"], **{k: x["values"][c] for k, c in SIAR_COL.items()}} for x in rows])
    return t.set_index("fecha").astype(float).sort_index(), hashes


def meta_siar(codigos):
    return {c: (m["latitude_deg"], m["altitude_m"]) for c, m in ref06().catalog_metadata(codigos).items()}


def meta_mg(ids):
    with open(HERE / "data" / "estaciones_meteogalicia.csv", encoding="utf-8") as fh:
        e = {f["idEstacion"]: f for f in csv.DictReader(fh)}
    return {i: (float(e[i]["lat"]), float(e[i]["altitud_m"])) for i in ids}


def pm(c1, t, lat, alt):
    """PM_FAO56_V1 de una tabla (VARS) con la funcion de Capitulo-1; NaN si el dia no es apto o la PM es negativa."""
    calculate, _, columns, _ = ref06().br.load_siar_science(c1)
    man = json.loads((Path(c1) / ref06().br.DATASET_MANIFEST).read_text(encoding="utf-8"))
    rows = []
    for i, (f, x) in enumerate(t[VARS].iterrows(), 2):
        v = {k: None for k in columns}
        v.update({SIAR_COL[k]: (None if pd.isna(x[k]) else float(x[k])) for k in VARS})
        v.update({"Fecha": f, "Estacion": "X01"})
        if v["TempMax"] is not None and v["TempMin"] is not None:
            v["TempMedia"] = (v["TempMax"] + v["TempMin"]) / 2
        rows.append({"station_code": "X01", "date": f, "values": v, "observation_status": "OBSERVED",
                     "quality_status": "PASS", "quality_flags": [], "source_data_sha": "0" * 64,
                     "provenance": {"source_file": "X01", "source_row": i}})
    ds = {"schema_version": "observational-v1", "dataset_id": "capitulo2-12-fase1",
          "source_repo_sha": man["source_repo_sha"], "audit_source_repo_sha": man["audit_source_repo_sha"],
          "source_data_hashes": {"X01": "0" * 64},
          "quality_post": {"id": man["quality_post"]["id"], "sha256": man["quality_post"]["sha256"]},
          "units": man["units"], "rows": rows, "missing_days": [],
          "stations": {"X01": {"latitude_deg": lat, "altitude_m": alt, "wind_height_m": 2.0,
                               "wind_height_basis": "SIAR convention accepted for v1",
                               "station_period_provenance": "catalogo"}}}
    s = pd.Series({r["date"]: r["ET0_FAO56"] for r in calculate(ds, methods=("pm",))["rows"]}, dtype=float)
    return s.where(s >= 0)


# ------------------------------------------------------------------ comparaciones

def recorte(t, ini, fin):
    return t[(t.index >= ini) & (t.index <= fin)]


def anios_que_cuentan(fechas):
    n = pd.Series([f[:4] for f in fechas], dtype=str).value_counts()
    return sorted(int(a) for a, k in n.items() if k >= MIN_DIAS)


def comunes(a, b, cols):
    """Dias en que las dos tienen todas las columnas. Devuelve las dos tablas con el mismo indice."""
    idx = a.index[a[cols].notna().all(axis=1)].intersection(b.index[b[cols].notna().all(axis=1)]).sort_values()
    return a.loc[idx], b.loc[idx]


def semanas(x, y):
    """Sumas de lunes a domingo con los 7 dias, y el jueves de cada una."""
    f = pd.to_datetime(pd.Index(x.index))
    lunes = f - pd.to_timedelta(f.weekday, unit="D")
    s = pd.DataFrame({"x": x.values, "y": y.values, "lunes": lunes}).groupby("lunes").agg(
        x=("x", "sum"), y=("y", "sum"), n=("x", "size"))
    s = s[s.n == 7].drop(columns="n")
    s["jueves"] = s.index + pd.Timedelta(days=3)
    return s


def errores(s, base="y"):
    """Sesgo y MAE en %. base: 'y' (la segunda) o 'media' (de las dos)."""
    if len(s) == 0:
        return {"semanas": 0, "sesgo_pct": None, "mae_pct": None}
    ref = s.y.mean() if base == "y" else (s.x.mean() + s.y.mean()) / 2
    return {"semanas": int(len(s)), "sesgo_pct": round(100 * (s.x - s.y).mean() / ref, 3),
            "mae_pct": round(100 * (s.x - s.y).abs().mean() / ref, 3)}


def comparar_pm(x, y):
    """x, y: series diarias de PM. Dias comunes, anios que cuentan y error semanal."""
    idx = x.index[x.notna()].intersection(y.index[y.notna()]).sort_values()
    an = anios_que_cuentan(idx)
    dentro = [f for f in idx if int(f[:4]) in an]
    s = semanas(x[dentro], y[dentro])
    return {"dias_comunes": len(idx), "anios_que_cuentan": an, "evaluable": len(an) >= MIN_ANIOS, **errores(s)}, s, idx


def cumple_c1(a, b):
    """Porcentaje de dias comunes en que las seis variables cumplen a la vez, y el de cada una."""
    a, b = comunes(a, b, VARS)
    if len(a) == 0:
        return None, {}, a.index
    ok = pd.DataFrame({v: (a[v] - b[v]).abs() <= LIM_C1[v] + EPS for v in VARS})
    return 100 * ok.all(axis=1).mean(), {v: round(100 * ok[v].mean(), 2) for v in VARS}, a.index


def desplazar(t, n):
    """La tabla con las fechas movidas n dias."""
    u = t.copy()
    u.index = [str(dt.date.fromisoformat(f) + dt.timedelta(days=n)) for f in t.index]
    return u


def control_c1(mg, siar, original=False):
    """mg y siar: {codigo MeteoGalicia: tabla}. Adenda 1: mg solo con codigo 1 y 300 dias comunes en total.
    original=True: la regla sin adenda (mg con codigos 1 y 5, y 3 anios de 300 dias)."""
    out = {}
    for i in sorted(siar):
        a = mg.get(i, pd.DataFrame(columns=VARS, dtype=float)).copy()
        if "u_2m" in a:
            a["u2"] = a.u_2m  # solo el viento medido a 2 m
        p, por, idx = cumple_c1(a, siar[i])
        an = anios_que_cuentan(idx)
        desp = {n: cumple_c1(desplazar(a, n), siar[i])[0] if len(a) else None for n in (-1, 1)}
        evaluable = len(an) >= MIN_ANIOS if original else len(idx) >= MIN_DIAS
        mejor = p is not None and all(q is None or p > q for q in desp.values())
        x, y = comunes(a, siar[i], VARS) if len(a) else (a, a)
        out[i] = {"dias_comunes": len(idx), "anios_que_cuentan": an, "evaluable": evaluable, "pct_cumplen": None if p is None else round(p, 2),
                  "pct_por_variable": por, "pct_un_dia_antes": desp[-1], "pct_un_dia_despues": desp[1],
                  "mediana_diferencia": {v: round(float((x[v] - y[v]).median()), 4) for v in VARS} if len(x) else {},
                  "mismo_dia_es_el_mejor": bool(mejor),
                  "cumple": bool(p is not None and p >= 90 and mejor and evaluable)}
    return {"cumple": all(v["cumple"] for v in out.values()) and len(out) == 4, "estaciones": out}


def sesgos_castro(a, b):
    """Castro R. de Lea frente a LU01, sin viento."""
    cols = VARS[:5]
    a, b = comunes(a, b, cols)
    an = anios_que_cuentan(a.index)
    d = [f for f in a.index if int(f[:4]) in an]
    x, y = a.loc[d], b.loc[d]
    out = {"dias_comunes": len(a), "anios_que_cuentan": an, "evaluable": len(an) >= MIN_ANIOS}
    if d:
        out.update({v: round(float((x[v] - y[v]).mean()), 4) for v in cols[:4]})
        out["rs_pct"] = round(float(100 * (x.rs - y.rs).mean() / y.rs.mean()), 3)
    out["cumple"] = bool(out["evaluable"] and all(abs(out[v]) <= 0.5 for v in ("tmax", "tmin"))
                         and all(abs(out[v]) <= 5 for v in ("hrmax", "hrmin")) and abs(out["rs_pct"]) <= 5)
    return out


def veredicto(monforte, castro):
    """decision_rules, literal."""
    if not monforte["evaluable"]:
        return "DESCRIPTIVA"
    s, m = abs(monforte["sesgo_pct"]), monforte["mae_pct"]
    if s <= 5 and m <= 8 and castro["cumple"]:
        return "SIGUE"
    return "SIGUE_CON_AVISO" if s <= 10 and m <= 12 else "PARA"


def peor(a, b):
    return max(a, b, key=ORDEN.index)


# ------------------------------------------------------------------ diagnostico

def desglose(s):
    """Error por anio, por trimestre y de abril a septiembre (por el jueves de la semana)."""
    j = s.jueves.dt
    f = [("total", "todo", s)] + [("anio", str(a), g) for a, g in s.groupby(j.year)]
    f += [("trimestre", f"T{q}", g) for q, g in s.groupby(j.quarter)]
    f += [("temporada", "abril-septiembre", s[j.month.between(4, 9)]),
          ("temporada", "octubre-marzo", s[~j.month.between(4, 9)])]
    return [{"corte": c, "valor": v, **errores(g)} for c, v, g in f]


def una_a_una(calc, siar, mg, dias_):
    """PM de SIAR con un solo grupo de variables de MeteoGalicia. calc(tabla) -> PM."""
    base = calc(siar.loc[dias_])
    out = []
    for g, cols in {**GRUPOS, "todas": VARS}.items():
        t = siar.loc[dias_, VARS].copy()
        t[cols] = mg.loc[dias_, cols]
        x = calc(t)
        ok = x.index[x.notna() & base.notna()]
        s = semanas(x[ok], base[ok])
        out.append({"cambia": g, **errores(s)})
    return out


def cociente_viento(siar_u2, mg_u10):
    idx = siar_u2.dropna().index.intersection(mg_u10.dropna().index)
    d = pd.DataFrame({"s": siar_u2[idx], "m": mg_u10[idx]})
    g = d.groupby(d.index.str[5:7]).agg(s=("s", "mean"), m=("m", "mean"), dias=("s", "size"))
    return [{"mes": m, "dias": int(r.dias), "siar_entre_mg10": round(r.s / r.m, 3)} for m, r in g.iterrows()] + (
        [{"mes": "todo", "dias": len(d), "siar_entre_mg10": round(d.s.mean() / d.m.mean(), 3)}] if len(d) else [])


def cielo_despejado(c1, rs, lat, alt):
    ref06().br.load_siar_science(c1)
    from siar_science.solar import clear_sky_radiation, extraterrestrial_radiation
    rs = rs.dropna()
    q = pd.Series({f: r / clear_sky_radiation(extraterrestrial_radiation(
        lat, dt.date.fromisoformat(f).timetuple().tm_yday), alt) for f, r in rs.items()}, dtype=float)
    return [{"anio": a, "dias": len(g), "dias_sobre_rso": int((g > 1).sum()), "p95_rs_rso": round(g.quantile(.95), 3)}
            for a, g in q.groupby(q.index.str[:4])]


# ------------------------------------------------------------------ parejas SIAR

def parejas():
    """reference_step: listas del 06.1 y del 07 a <= 10 km y <= 100 m, sin J01."""
    cat = {}
    for p in ("06_andalucia_extremadura", "07_validacion_externa"):
        with open(ROOT / "studies" / p / "data/catalogo_descarga.csv", encoding="utf-8") as fh:
            cat.update({f["station_code"]: f for f in csv.DictReader(fh)})
    out = []
    for lista, ruta in (("06.1", "06_1_limpieza_hgb/data/limpieza.csv"),
                        ("07", "07_validacion_externa/data/estaciones_incluidas.csv")):
        with open(ROOT / "studies" / ruta, encoding="utf-8") as fh:
            cs = [f["station_code"] for f in csv.DictReader(fh) if f["station_code"] != "J01"]
        for a, b in itertools.combinations(sorted(cs), 2):
            p, q = cat[a], cat[b]
            km = utm.distancia_km(*(float(z[k]) for z in (p, q) for k in ("latitude_deg", "longitude_deg_derived")))
            dz = abs(float(p["altitude_m"]) - float(q["altitude_m"]))
            if km <= 10 and dz <= 100:
                out.append({"lista": lista, "a": a, "b": b, "km": round(km, 1), "desnivel_m": dz})
    return out


# ------------------------------------------------------------------ ordenes

def guardar_csv(ruta, filas):
    pd.DataFrame(filas).to_csv(ruta, index=False, lineterminator="\n")


def guardar_json(ruta, d):
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def cmd_control(c1):
    ini, fin = CONFIG["period"]["main"]
    s = CONFIG["stations_allowed"]
    ctl = [i for i in s if s[i]["papel"] == "CONTROL"]
    ruta = DATA / "valores_control.csv.gz"
    siar, hs = {}, {}
    for i in ctl:
        siar[i], h = leer_siar(c1, s[i]["siar"], ini, fin)
        hs.update(h)
    tablas = lambda cods: {i: recorte(t, ini, fin) for i, t in leer_mg(ruta, cods).items()}
    r = control_c1(tablas(("1",)), siar)
    r["regla"] = "adenda 1: solo codigo 1 y >= 300 dias comunes"
    r["regla_original_sin_decidir"] = control_c1(tablas(("1", "5")), siar, original=True)
    r.update(capitulo1_git_sha=ref06().br.git_sha(c1), siar_sha256=hs)
    guardar_json(RESULTS / "control_C1.json", r)
    print(json.dumps(r, indent=1, ensure_ascii=False))
    if not r["cumple"]:
        raise SystemExit("C1 NO SE CUMPLE: se para. No se abren 10171, 10146 y 10505.")


def exigir_c1():
    p = RESULTS / "control_C1.json"
    if not p.exists() or json.loads(p.read_text(encoding="utf-8"))["cumple"] is not True:
        raise SystemExit("C1 no esta cumplido: se para.")


def cmd_referencia(c1):
    exigir_c1()
    ini, fin = CONFIG["period"]["main"]
    ps = parejas()
    codigos = sorted({p[k] for p in ps for k in "ab"})
    meta = meta_siar(codigos)
    serie = {c: pm(c1, leer_siar(c1, c, ini, fin)[0], *meta[c]) for c in codigos}
    out = []
    for p in ps:
        r, s, _ = comparar_pm(serie[p["a"]], serie[p["b"]])
        e = errores(s, "media")
        out.append({**p, "dias_comunes": r["dias_comunes"], "anios_que_cuentan": len(r["anios_que_cuentan"]),
                    "evaluable": r["evaluable"], "semanas": e["semanas"],
                    "sesgo_abs_pct": None if e["sesgo_pct"] is None else abs(e["sesgo_pct"]), "mae_pct": e["mae_pct"]})
    guardar_csv(RESULTS / "referencia_parejas.csv", out)
    print(pd.DataFrame(out).to_string())


def cmd_veredicto(c1):
    exigir_c1()
    if not (RESULTS / "referencia_parejas.csv").exists():
        raise SystemExit("Falta la referencia de parejas: se para.")
    ini, fin = CONFIG["period"]["main"]
    ruta = DATA / "valores_resto.csv.gz"
    mg, mg1 = leer_mg(ruta), leer_mg(ruta, ("1",))
    msi, mmg = meta_siar(["LU01", "LU02"]), meta_mg(["10171", "10146", "10505"])
    lu02, h2 = leer_siar(c1, "LU02", ini, fin)
    lu01, h1 = leer_siar(c1, "LU01", CONFIG["period"]["rozas"][0], fin)
    mon, cas = recorte(mg["10171"], ini, fin), recorte(mg["10146"], ini, fin)
    pm_lu02, pm_mon = pm(c1, lu02, *msi["LU02"]), pm(c1, mon, *mmg["10171"])
    monforte, sem, dias_ = comparar_pm(pm_mon, pm_lu02)
    monforte["todos_los_dias"] = errores(semanas(pm_mon[dias_], pm_lu02[dias_]))
    castro = sesgos_castro(cas, recorte(lu01, ini, fin))
    monforte1 = comparar_pm(pm(c1, recorte(mg1["10171"], ini, fin), *mmg["10171"]), pm_lu02)[0]
    castro1 = sesgos_castro(recorte(mg1["10146"], ini, fin), recorte(lu01, ini, fin))
    v15, v1 = veredicto(monforte, castro), veredicto(monforte1, castro1)
    r0, r1 = CONFIG["period"]["rozas"]
    roz = recorte(mg["10505"], r0, r1) if "10505" in mg else None
    rozas = None
    if roz is not None:
        rozas = comparar_pm(pm(c1, roz, *mmg["10505"]), pm(c1, recorte(lu01, r0, r1), *msi["LU01"]))[0]
    res = {"veredicto": peor(v15, v1), "veredicto_codigos_1_y_5": v15, "veredicto_solo_codigo_1": v1,
           "monforte": monforte, "castro_r_de_lea": castro, "monforte_solo_codigo_1": monforte1,
           "castro_r_de_lea_solo_codigo_1": castro1,
           "rozas_informativa": rozas, "factor_viento_10_a_2": WIND_10M_TO_2M,
           "capitulo1_git_sha": ref06().br.git_sha(c1), "siar_sha256": {**h1, **h2}}
    guardar_json(RESULTS / "veredicto.json", res)
    guardar_csv(RESULTS / "monforte_por_periodo.csv", desglose(sem))
    dd = [f for f in dias_ if int(f[:4]) in monforte["anios_que_cuentan"]]
    guardar_csv(RESULTS / "monforte_una_variable.csv",
                una_a_una(lambda t: pm(c1, t, *msi["LU02"]), lu02, mon, dd))
    v = [{"pareja": "Monforte-LU02", **x} for x in cociente_viento(lu02.u2, mon.u_10m)]
    if roz is not None:
        v += [{"pareja": "Rozas-LU01", **x} for x in cociente_viento(recorte(lu01, r0, r1).u2, roz.u_10m)]
    guardar_csv(RESULTS / "viento_cociente.csv", v)
    guardar_csv(RESULTS / "cielo_despejado.csv", [
        {"estacion": n, **x} for n, rs, m in (("LU02", lu02.rs, msi["LU02"]), ("10171", mon.rs, mmg["10171"]))
        for x in cielo_despejado(c1, rs, *m)])
    print(json.dumps(res, indent=1, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("orden", choices=("control", "referencia", "veredicto"))
    ap.add_argument("--capitulo1", required=True, type=Path)
    a = ap.parse_args(argv)
    RESULTS.mkdir(parents=True, exist_ok=True)
    {"control": cmd_control, "referencia": cmd_referencia, "veredicto": cmd_veredicto}[a.orden](a.capitulo1)


if __name__ == "__main__":
    main()
