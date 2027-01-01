"""Prototipo web, peninsula (Andalucia y Extremadura, EXPERIMENTAL): descarga y calculo diario.

Decisiones del director (2026-12-11, 12 y 17; README, «Peninsula»):
- Modelo: M* del 06.1 (B6_SIN_ALT_2017), confirmado a ciegas por el 07. Dias pasados: 0,5 x M* + 0,5 x IDW de la
  EtPMon SIAR del dia (potencia 2, todas las estaciones con dato salvo J01); sin dato SIAR ese dia, M* solo.
- Error publicado: el del 06.1 (MAE semanal ~9 %, tambien lejos de las estaciones). Por encima de 800 m, nota de las
  7 estaciones. Prevision: Open-Meteo x AHC mensual de la peninsula, experimental, 10,5 % de error semanal (06.4, fase A).
- Marcador: en cada estacion, el modelo entrenado sin su grupo KMeans (10 grupos, semilla 20261201) y la IDW sin la
  estacion. La prevision, la cruda x el AHC de las otras 125 (como en Baleares; auditoria 10, director 17-12).

Producto, no estudio: aplica los modelos de prototipo_web/modelo_peninsula/ (SHA256 comprobado) y no recalcula
errores.

    python prototipo_web/semanal_peninsula.py descargar [--fecha F]   # Open-Meteo; NO se guarda en el repo
    python prototipo_web/semanal_peninsula.py calcular  [--fecha F]   # registro_peninsula/<F>.json (una vez)
    python prototipo_web/semanal_peninsula.py pagina    [--fecha F]   # site/data/peninsula/ultimo.json (del registro)
    python prototipo_web/semanal_peninsula.py marcador  [--fecha F]   # site/data/peninsula/marcador.json
    python prototipo_web/semanal_peninsula.py clima                   # datos/clima_peninsula.json (una vez)

Tamano: la descarga cruda (~1.450 localizaciones) no se sube al repo (.gitignore); el workflow la guarda 7 dias como
artefacto. El registro guarda en la rejilla solo lo que usa la pagina (e, oe, l, p) y en las estaciones todo.
ultimo.json se rehace en cada ejecucion desde el registro y tampoco se sube.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shutil
import sys
import tempfile
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import client, store  # noqa: E402


def _semanal_baleares():
    """semanal.py de Baleares con un nombre unico (el 03.6 tiene otro modulo «semanal»)."""
    import importlib.util
    if "prototipo_semanal" in sys.modules:
        return sys.modules["prototipo_semanal"]
    spec = importlib.util.spec_from_file_location("prototipo_semanal", HERE / "semanal.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["prototipo_semanal"] = mod
    spec.loader.exec_module(mod)
    return mod


S = _semanal_baleares()

FICHA = HERE / "modelo_peninsula" / "ficha.json"
REJILLA = HERE / "datos" / "rejilla_peninsula.csv"
RAW_DIR = HERE / "datos" / "semanas_peninsula"
CLIMA = HERE / "datos" / "clima_peninsula.json"
AHC_SIN = HERE / "datos" / "ahc_sin_estacion_peninsula.json"   # modelo_peninsula/ahc_sin_estacion.py
SITE_DATA = HERE / "site" / "data" / "peninsula"
REG_DIR = SITE_DATA / "registro"
CAPTURAS = ROOT / "data" / "raw" / "siar_peninsula" / "capturas"
CAPTURAS_MC = ROOT / "data" / "raw" / "siar_murcia_clm" / "capturas"   # pluviometros SIAR vecinos (05.3)
FUENTE_CAP = "SIAR (MAPA), API; captura diaria del servidor (data/raw/siar_peninsula/capturas)"
PRODUCT = "forecast_rejilla_peninsula"
LOTE_EST = "estaciones"
DIAS_PREV_EST = 8          # 06.4, fase B: en las 126 estaciones, hoy y D+1..D+7 (la web usa hasta D+6 y descarta el resto)
EXCLUIR_IDW = {"J01"}
MAX_PESO = 1700            # ~1.454 localizaciones de peso 1; tope por ejecucion (el 06.4 comparte la cuota diaria)
TIMEOUT_S = 20             # espera por peticion
PAUSA_S = 6.0              # 50 localizaciones por lote: ~500 por minuto (el limite gratuito es 600)
MAX_FALLOS = 3             # si fallan tantos lotes, se para: sin todos los lotes no hay calculo
CAMPOS_REJILLA = ("e", "oe", "l", "p")
MODELO = "B6_SIN_ALT_2017"
# Lo que cambia de una zona a otra (semanal_zonas.py usa este mismo codigo para Murcia y Castilla-La Mancha)
REGION = "peninsula"
CAMPO_E = "ET0 estimada: 0,5 x M* + 0,5 x IDW de la EtPMon SIAR del dia (sin J01); sin IDW, M*"
CAMPO_EL = "estaciones: modelo sin el grupo KMeans de la estacion + IDW sin la estacion (marcador)"
ERRORES = {"estimacion": "06.1: error medio de la ET0 semanal ~9 %, tambien lejos de las "
                         "estaciones; confirmado a ciegas en otras regiones (07)",
           "prevision": "experimental: 10,5 % de error medio semanal (06.4, fase A, 2025-01 a 2026-10)",
           "lluvia": "05.3: error absoluto medio de la lluvia semanal 2,6 mm con SIAR + AEMET y 2,9 mm solo con SIAR (2020-2025)"}
MARCADOR_TXT = {"aviso": "Descriptivo y experimental; el error publicado de la estimacion es el del 06.1.",
                "que": "ET0 que publica SIAR (EtPMon) en las 126 estaciones de M*",
                "estimacion_sin": "modelo sin el grupo KMeans de la estacion + IDW sin la estacion",
                "prevision_ahc": "prevision cruda x AHC mensual de las otras 125 estaciones (sin la evaluada)"}


def ficha():
    return json.loads(FICHA.read_text(encoding="utf-8"))


def puntos_estaciones(f=None):
    f = f or ficha()
    R = S._load("prototipo_rejilla_peninsula", HERE / "rejilla_peninsula.py")
    return [{"punto_id": c, "lat": f"{v['lat']:.4f}", "lon": f"{v['lon']:.4f}", "altitud_m": v["alt"],
             "estacion_cercana": c, "dist_estacion_km": 0.0, "dominio": R.dominio(v["alt"], 0.0, f["dominio"]),
             "provincia": ""}
            for c, v in sorted(f["estaciones"].items())]


def grupos(puntos_rejilla, f=None):
    est = puntos_estaciones(f)
    return ([(f"lote{k:02d}", l) for k, l in enumerate(S.lotes(puntos_rejilla))] +
            [(f"{LOTE_EST}{k}", l) for k, l in enumerate(S.lotes(est))])


# ---------------------------------------------------------------- descarga

def params(code, lote):
    """Los de la web; en las estaciones de la peninsula, un dia mas de prevision (~9 llamadas ponderadas al dia)."""
    p = S.params_lote(lote)
    if REGION == "peninsula" and code.startswith(LOTE_EST):
        p["forecast_days"] = str(DIAS_PREV_EST)
    return p


def pedir(url):
    """client.fetch con espera corta: alguna peticion se queda sin respuesta y agota la espera (22-12: 6 x 95 s);
    las que contestan tardan menos de 1 s."""
    return client.fetch(url, timeout=TIMEOUT_S)


def fuera_de_hora(ahora=None):
    """True si en Madrid ya es el dia siguiente pero en UTC no: la cuota de Open-Meteo va por dia UTC, y descargar
    entonces sumaria dos dias de peninsula en el mismo dia de cuota. Lo hace la siguiente ejecucion."""
    from zoneinfo import ZoneInfo
    ahora = ahora or datetime.now(timezone.utc)
    return ahora.astimezone(ZoneInfo(S.TZ)).date() != ahora.date()


def cmd_descargar(f: date, fetcher=pedir, sleep=time.sleep, raw_dir=RAW_DIR, rejilla=REJILLA, reg_dir=REG_DIR):
    import urllib.parse
    if (Path(reg_dir) / f"{f.isoformat()}.json").exists():      # lo crudo no va al repo: el registro dice si ya se hizo
        print(f"{REGION} {f}: ya esta en el registro, no se descarga otra vez")
        return
    tag = f.isoformat()
    usados, fallos = 0.0, []
    for code, lote in grupos(S.leer_rejilla(rejilla)):
        if store.already_fetched(PRODUCT, code, tag, raw_dir):
            print(f"= {code} {tag}: ya descargado")
            continue
        p = params(code, lote)
        w = S.peso_lote(p)
        if usados + w > MAX_PESO:
            raise SystemExit(f"tope de cuota alcanzado ({usados:.0f} + {w:.0f} > {MAX_PESO})")
        url = S.URL + "?" + urllib.parse.urlencode(p, safe=",")
        t0 = time.monotonic()
        try:
            body = fetcher(url)
            S.respuestas_por_punto(body, len(lote))
            store.save_raw(PRODUCT, code, tag, url, body, raw_dir)
            usados += w
            print(f"+ {code} {tag}: {len(lote)} puntos (peso {w:.0f}, acumulado {usados:.0f}, {time.monotonic() - t0:.0f} s)")
        except Exception as e:  # noqa: BLE001
            fallos.append(f"{code}: {e}")
            print(f"! {code}: {e}", file=sys.stderr)
        if len(fallos) >= MAX_FALLOS:
            break
        sleep(PAUSA_S)
    if fallos:
        raise SystemExit("fallos: " + "; ".join(fallos))
    print(f"descarga {REGION} {tag}: peso {usados:.0f}")


def filas(f: date, raw_dir=RAW_DIR, rejilla=REJILLA):
    from openmeteo_et0 import normalize
    por_lote = dict(grupos(S.leer_rejilla(rejilla)))
    man = [r for r in store.read_manifest(raw_dir) if r["product"] == PRODUCT and r["tag"] == f.isoformat()]
    man.sort(key=lambda r: r["fetched_at_utc"])
    ultimos = {r["station_code"]: r for r in man if r["station_code"] in por_lote}
    faltan = sorted(set(por_lote) - set(ultimos))
    if faltan:
        raise SystemExit(f"faltan lotes de {f}: {faltan}")
    out = []
    for code, r in sorted(ultimos.items()):
        items = S.respuestas_por_punto(store.load_raw(r["file"], raw_dir), len(por_lote[code]))
        for p, it in zip(por_lote[code], items):
            rows, elev = normalize.parse_response(json.dumps(it).encode())
            for d, v in rows.items():
                out.append({"punto_id": p["punto_id"], "lat": float(p["lat"]), "lon": float(p["lon"]),
                            "altitude_m": float(p["altitud_m"]), "api_elevation_m": elev, "date": d, **v})
    return out


# ---------------------------------------------------------------- modelos

def _cargar(path, sha, fi):
    import joblib
    import sklearn
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != sha:
        raise SystemExit(f"SHA256 distinto en {Path(path).name}")
    if sklearn.__version__ != fi["entorno"]["scikit-learn"]:
        raise SystemExit(f"scikit-learn {sklearn.__version__} distinto del de los modelos ({fi['entorno']['scikit-learn']})")
    return joblib.load(path)


def modelos(fi):
    m = fi["m_estrella"]
    star = _cargar(ROOT / m["fichero"], m["sha256"], fi)
    por_grupo = {int(g): _cargar(ROOT / v["fichero"], v["sha256"], fi) for g, v in fi["modelos_sin_grupo"].items()}
    return star, por_grupo


def matriz(d):
    """Entradas de M* (las de S0 sin la altitud), con las mismas funciones del 03.2 que la web de Baleares."""
    import numpy as np
    r03 = S._load("estudio03_2_run", ROOT / "studies/03_2_loso_openmeteo_ml/run.py")
    cols = ficha()["m_estrella"]["entradas"]
    cal = r03.lc.calendar_inputs(d)
    base = {"doy_sin": cal[:, 0], "doy_cos": cal[:, 1]}
    return np.column_stack([base[c] if c in base else d[c].to_numpy(dtype=float) for c in cols]).astype(float), r03


def modelo_sobre_descarga(f: date, raw_dir=RAW_DIR, rejilla=REJILLA, fi=None):
    import numpy as np
    import pandas as pd
    fi = fi or ficha()
    star, por_grupo = modelos(fi)
    pasada, proxima = S.ventanas(f)
    d = pd.DataFrame(filas(f, raw_dir, rejilla))
    d = d[d.date.isin([x.isoformat() for x in pasada + proxima])].copy()
    r03 = S._load("estudio03_2_run", ROOT / "studies/03_2_loso_openmeteo_ml/run.py")
    for c in r03.OM_COLS + ["precip_mm"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    dt = pd.to_datetime(d.date)
    d["doy"] = dt.dt.dayofyear
    d["Ra"] = r03.lc.ra_fao56(d.lat.to_numpy(), d.doy.to_numpy())
    X, _ = matriz(d)
    ok = np.isfinite(X).all(1)
    pred = np.full(len(d), np.nan)
    if ok.any():
        pred[ok], _ = r03.lm.clip_negative(star.predict(X[ok]))
    d["et0_corr"] = pred
    d["et0_loso"] = np.nan
    grupo = fi["grupos"]["por_estacion"]
    for est, g in grupo.items():
        sel = ok & (d.punto_id.to_numpy() == est)
        if sel.any():
            d.loc[sel, "et0_loso"], _ = r03.lm.clip_negative(por_grupo[int(g)].predict(X[sel]))
    ahc = {int(k): v for k, v in fi["ahc_mensual"]["valores"].items()}
    d["et0_ahc"] = d["et0_om_mm"] * dt.dt.month.map(ahc)
    return d, ahc


def verdad(estaciones, desde, capturas=CAPTURAS):
    V = S._verdad()
    ver = V.cargar(estaciones, desde, capturas)
    for v in ver.values():
        v["fuente"] = FUENTE_CAP
    return ver


def red_idw(fi, f, capturas):
    """(estaciones de la IDW, EtPMon de los dias pasados)."""
    est = [p for p in puntos_estaciones(fi) if p["punto_id"] not in EXCLUIR_IDW]
    return est, verdad([p["punto_id"] for p in est], f - timedelta(days=7), capturas)


def pluviometros(desde, capturas, aemet_dir=None):
    """Lluvia de los dias pasados con SIAR + AEMET a 50 km como maximo (05.3). None (otras zonas): la de Open-Meteo."""
    L = S._load("prototipo_lluvia", HERE / "lluvia.py")
    return L.cargar_peninsula(desde, (capturas, CAPTURAS_MC), aemet_dir or L.RAW_DIR_PEN)


def tabla_ahc_sin(Mk):
    return Mk.cargar_ahc_sin(AHC_SIN)


def entrada_registro(f, d, fi, ahc, n_rej):
    """Como la de Baleares; en la rejilla solo los campos que usa la pagina."""
    e = S.entrada_registro(f, d, {"sha256": fi["m_estrella"]["sha256"]}, ahc, n_rej)
    est = set(fi["estaciones"])
    def corto(v):                                  # rejilla: 2 decimales bastan para la pagina (el repo crece menos)
        return {k: [None if x is None else round(x, 2) for x in v[k]] for k in CAMPOS_REJILLA}
    e["puntos"] = {p: (v if p in est else corto(v)) for p, v in e["puntos"].items()}
    e["modelo"] = MODELO
    e["campos"]["e"] = CAMPO_E
    e["campos"]["eH"] = "M* (dias pasados; solo estaciones)"
    e["campos"]["eL"] = CAMPO_EL
    return e


def cmd_calcular(f: date, raw_dir=RAW_DIR, rejilla=REJILLA, reg_dir=REG_DIR, capturas=CAPTURAS):
    R = S._reg()
    if (Path(reg_dir) / f"{f.isoformat()}.json").exists():
        print(f"registro de {REGION} {f}: ya existe")
        return False
    fi = ficha()
    d, ahc = modelo_sobre_descarga(f, raw_dir, rejilla, fi)
    est, ver = red_idw(fi, f, capturas)
    d = S.anadir_media_idw(d, f, ver, est)
    escrita = R.escribir(entrada_registro(f, d, fi, ahc, len(S.leer_rejilla(rejilla))), reg_dir)
    print(json.dumps({"fecha": f.isoformat(), "registro_nuevo": escrita, "puntos": int(d.punto_id.nunique()),
                      "dias_con_idw": int(d.et0_idw.notna().groupby(d.date).any().sum())}, ensure_ascii=False))
    return escrita


# ---------------------------------------------------------------- climatologia (una vez, de la referencia del 06)

def cmd_clima(ref=ROOT / "studies/06_andalucia_extremadura/data/reference_ae.csv.gz", out=CLIMA):
    """Media diaria por semana ISO 2004-2019 de la PM_FAO56_V1 de cada estacion (como climatologia_iso de Baleares).
    La referencia del 06 esta en la release datos-06; el resultado (pequeno) si va al repo."""
    with tempfile.TemporaryDirectory() as t:
        plano = Path(t) / "ref.csv"
        with gzip.open(ref, "rb") as a, open(plano, "wb") as b:
            shutil.copyfileobj(a, b)
        clim = S.climatologia_iso(plano)
    est = set(ficha()["estaciones"])
    clim = {s: v for s, v in clim.items() if s in est}
    Path(out).write_text(json.dumps({"que": "media diaria de ET0_PM_FAO56_V1 por semana ISO, 2004-2019 "
                                     "(studies/06_andalucia_extremadura/data/reference_ae.csv.gz)",
                                     "clima": clim}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"climatologia: {len(clim)} estaciones -> {out}")


def clima():
    c = json.loads(CLIMA.read_text(encoding="utf-8"))["clima"]
    return {s: {int(w): v for w, v in ws.items()} for s, ws in c.items()}


# ---------------------------------------------------------------- pagina y marcador

def cmd_pagina(f: date, reg_dir=REG_DIR, out_dir=SITE_DATA, rejilla=REJILLA, capturas=CAPTURAS, aemet_dir=None):
    """ultimo.json de la peninsula desde el registro (no hace falta la descarga del dia)."""
    R = S._reg()
    reg = R.cargar(reg_dir)
    if not reg:
        print(f"{REGION}: registro vacio, sin pagina")
        return None
    fi = ficha()
    f = max(d for d in reg if d <= f)            # la ultima emision disponible
    M = R.lunes(f)
    pasada_iso, actual = R.dias(M - timedelta(days=7)), R.dias(M)
    cl = clima()
    est = puntos_estaciones(fi)
    codes = [p["punto_id"] for p in est]
    V = S._verdad()
    ver = verdad(codes, M - timedelta(days=7), capturas)
    siar = {}
    for c in codes:
        et0, ll, fu = V.semana(ver, c, pasada_iso)
        siar[c] = {"et0": et0, "lluvia": ll, "fuentes": fu, "completa": V.completa(et0)}
    hay = set(reg[f]["puntos"])
    rej = S.leer_rejilla(rejilla)
    lluvia = pluviometros(M - timedelta(days=7), capturas, aemet_dir)     # el registro guarda la de Open-Meteo, de reserva
    puntos = [S.ficha_punto(p, reg, R, M, f, cl, siar, lluvia) for p in rej + est if p["punto_id"] in hay]
    crops, soils = S.cultivos_json()
    dom = fi["dominio"]
    doc = {
        "version": 1, "region": REGION, "experimental": True,
        "fecha_calculo": f.isoformat(), "lunes": M.isoformat(),
        "generado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dias_pasada": [x.isoformat() for x in pasada_iso], "dias_semana": [x.isoformat() for x in actual],
        "dias_despues": [x.isoformat() for x in R.despues(f, M)],
        # de que sale la ET0 de cada dia (Josep, 2027-01-01): modelo y estaciones, solo modelo o prevision
        "et0_pasada_origen": R.origen(reg, codes, pasada_iso),
        "semana_hoy_origen": R.origen({f: reg[f]} if f in reg else {}, codes, actual),
        "hay_lunes": M in reg, "ahc_mensual": fi["ahc_mensual"]["valores"],
        "modelo": {"nombre": MODELO, "sha256": fi["m_estrella"]["sha256"],
                   "dominio_altitud_m": [dom["altitud_min_m"], dom["altitud_max_m"]],
                   "estaciones_sobre_800_m": dom["estaciones_sobre_800_m"]},
        "errores_publicados": ERRORES,
        "cultivos": crops, "suelos": soils, "kc": S.kc_semanas(pasada_iso, actual),
        "estaciones": {c: {"nombre": v["nombre"], "lat": v["lat"], "lon": v["lon"], "alt": v["alt"]}
                       for c, v in fi["estaciones"].items()},
        "fuente_siar": FUENTE_CAP,
        "lluvia_aemet_hasta": max((d for d, e in lluvia.aemet.items() if e), default=None) if lluvia else None,
        "puntos": puntos,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    txt = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    (out_dir / "ultimo.json").write_text(txt, encoding="utf-8")
    print(json.dumps({f"{REGION}_pagina": f.isoformat(), "puntos": len(puntos), "bytes": len(txt)}))
    return doc


def cmd_marcador(hoy: date, reg_dir=REG_DIR, out=SITE_DATA / "marcador.json", capturas=CAPTURAS):
    R = S._reg()
    Mk = S._load("prototipo_marcador", HERE / "marcador.py")
    reg = R.cargar(reg_dir)
    codes = sorted(ficha()["estaciones"])
    desde = (R.lunes(min(reg)) - timedelta(days=7)) if reg else hoy
    ver = verdad(codes, desde, capturas)
    ahc_sin = tabla_ahc_sin(Mk)
    res = Mk.calcular(reg, ver, clima(), hoy, estaciones=codes, ahc_sin=ahc_sin)
    doc = {"generado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "hoy": hoy.isoformat(),
           "region": REGION, "experimental": True,
           "aviso": MARCADOR_TXT["aviso"],
           "verdad": {"que": MARCADOR_TXT["que"],
                      "fuentes_usadas": sorted({v["fuente"] for v in ver.values()}),
                      "regla": "ultima captura de cada estacion y fecha civil",
                      "ultimo_dia": max((k[1] for k in ver), default=None)},
           "estimacion_sin": MARCADOR_TXT["estimacion_sin"], "prevision_ahc": MARCADOR_TXT["prevision_ahc"],
           "metodos": Mk.METODOS, "registro_desde": min(reg).isoformat() if reg else None,
           "sin_propia_estacion_desde": Mk.sin_propia_desde(reg), "prevision_ahc_sin_estacion": bool(ahc_sin), **res}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({f"{REGION}_marcador": len(res["semanas"]), "acumulado": res["acumulado"]}, ensure_ascii=False))
    return doc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("etapa", choices=["descargar", "calcular", "pagina", "marcador", "clima"])
    ap.add_argument("--fecha", default="")
    a = ap.parse_args()
    fecha = date.fromisoformat(a.fecha) if a.fecha else S.hoy_local()
    if a.etapa in ("descargar", "calcular") and not a.fecha and fuera_de_hora():
        print("peninsula: en UTC todavia es el dia anterior; lo hace la siguiente ejecucion")
        raise SystemExit(0)
    {"descargar": cmd_descargar, "calcular": cmd_calcular, "pagina": cmd_pagina,
     "marcador": cmd_marcador, "clima": lambda _f: cmd_clima()}[a.etapa](fecha)
