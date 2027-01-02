"""Prototipo web, fases 1 y 1c: descarga y calculo diario («cuanto regar esta semana»).

Fase 1c (2026-12-08): se ejecuta cada dia; descarga tambien las 9 estaciones SIAR (lote «estaciones»); guarda la
emision del dia en el registro (registro.py, nunca se borra); ultimo.json lleva la semana pasada ISO (la estimacion
mas reciente de cada dia), «esta semana» (la del lunes y la de hoy: dias pasados estimados + resto previsto x AHC),
la climatologia y, en las estaciones, los datos SIAR de la semana pasada (verdad.py). El marcador va en marcador.py.

Producto, no estudio: aplica el modelo de servicio (prototipo_web/modelo/, HGB-S0 del 03.2) a la Open-Meteo de la
rejilla y escribe ficheros pequenos para la pagina. No recalcula errores: los publicados estan en la ficha del modelo.

    python prototipo_web/semanal.py descargar [--fecha AAAA-MM-DD]   # Open-Meteo forecast, crudo + manifiesto
    python prototipo_web/semanal.py calcular  [--fecha AAAA-MM-DD]   # registro/<fecha>.json + ultimo.json
    python prototipo_web/semanal.py marcador  [--fecha AAAA-MM-DD]   # site/data/marcador.json

Semanas: con la fecha F de la ejecucion (dia local de Europe/Madrid; el lunes en el workflow), «semana pasada» son
F-7 .. F-1 y «semana proxima» F .. F+6. Un lunes coinciden con las semanas ISO (lunes-domingo).

Descarga: api.open-meteo.com/v1/forecast con past_days=7 y forecast_days=7, las variables diarias y horarias de S0
(las mismas que el producto archive con el que se entreno, client.DAILY_VARS y client.HOURLY_VARS) mas
precipitation_sum, timezone Europe/Madrid, viento en m/s y elevation = altitud del DEM del punto (como el 03.2 pasaba
la altitud de la estacion). Por lotes de LOTE coordenadas. Las respuestas se guardan tal cual en
prototipo_web/datos/semanas/ con el manifiesto de src/openmeteo_et0/store.py (igual que las capturas).

Calculo por punto y dia: entradas S0 (normalize.parse_response y run.features del 03.2), HGB-S0, recorte a 0.
- ET0 corregida de la semana pasada y de la proxima (la proxima es prevision: EXPERIMENTAL hasta que el 04 la valide).
- ET0 de Open-Meteo cruda (para el aviso de +19 %).
- Lluvia de la semana pasada (precipitation_sum de Open-Meteo, con el aviso del 05.1).
- Prevision de la semana proxima (2026-12-07, tras la fase A del 04): ET0 prevista de Open-Meteo x coeficiente mensual
  AHC (media de las 9 estaciones de Baleares en 2004-2019, como RAW_AHC del 04). Fase A: error semanal ~8,6 % (MAE de
  la suma D+1..D+7). Se sigue guardando la del HGB-S0 del reanalisis (et0_proxima) para comparar, pero no se muestra:
  se degrada desde D+4.
- Referencia de la semana proxima: climatologia (media de la PM_FAO56_V1 de la estacion SIAR mas cercana en esa
  semana ISO, 2004-2019); fase A: ~12,5 %. La mezcla con la semana pasada (ref_proxima) se guarda, no se muestra.
- Kc de cada cultivo y dia segun el calendario de config/thresholds_v5.json (balance.kc_series del 05).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import client, normalize, store  # noqa: E402

REJILLA = HERE / "datos" / "rejilla.csv"
RAW_DIR = HERE / "datos" / "semanas"
SITE_DATA = HERE / "site" / "data"
MODEL_DIR = HERE / "modelo"
PRODUCT = "forecast_rejilla"
URL = client.PRODUCTS["forecast"]["url"]
DAILY = client.DAILY_VARS + ["precipitation_sum"]
HOURLY = client.HOURLY_VARS
PAST_DAYS, FORECAST_DAYS = 7, 7
LOTE = 50
MAX_PESO = 1000          # tope de llamadas ponderadas por ejecucion (la rejilla pesa ~200; el 06 comparte la cuota)
PAUSA_S = 3.0
TZ = "Europe/Madrid"
ARCHIVE_EJEMPLO = ROOT / "data" / "raw"   # una respuesta de archive del repo para comparar variables y unidades


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def balance05():
    return _load("estudio05_balance", ROOT / "studies/05_balance_hidrico/balance.py")


# ---------------------------------------------------------------- fechas y rejilla (sin dependencias)

def hoy_local():
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo(TZ)).date()


def ventanas(f: date):
    """(dias de la semana pasada, dias de la proxima) para la fecha de ejecucion f."""
    return [f - timedelta(days=7 - i) for i in range(7)], [f + timedelta(days=i) for i in range(7)]


def leer_rejilla(path=REJILLA):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def lotes(puntos, n=LOTE):
    return [puntos[i:i + n] for i in range(0, len(puntos), n)]


LOTE_ESTACIONES = "estaciones"


def puntos_estaciones():
    """Las 9 estaciones SIAR como puntos (su posicion y altitud), para el marcador y la ficha de la estacion."""
    R = _load("prototipo_rejilla", HERE / "rejilla.py")
    amin, amax = R.altitude_range()
    return [{"punto_id": s["code"], "lat": f"{s['lat']:.4f}", "lon": f"{s['lon']:.4f}", "altitud_m": s["alt"],
             "estacion_cercana": s["code"], "dist_estacion_km": 0.0, "dominio": R.domain_flag(s["alt"], amin, amax)}
            for s in R.load_stations()]


def grupos(puntos_rejilla, estaciones=True):
    """[(codigo de lote, puntos)]: los lotes de la rejilla (loteNN) y, desde la fase 1c, uno con las estaciones."""
    out = [(f"lote{k:02d}", l) for k, l in enumerate(lotes(puntos_rejilla))]
    if estaciones:
        out.append((LOTE_ESTACIONES, puntos_estaciones()))
    return out


def params_lote(lote):
    return {"latitude": ",".join(f"{float(p['lat']):.4f}" for p in lote),
            "longitude": ",".join(f"{float(p['lon']):.4f}" for p in lote),
            "elevation": ",".join(f"{float(p['altitud_m']):g}" for p in lote),
            "timezone": TZ, "wind_speed_unit": "ms", "daily": ",".join(DAILY), "hourly": ",".join(HOURLY),
            "past_days": str(PAST_DAYS), "forecast_days": str(FORECAST_DAYS)}


def peso_lote(params):
    """Peso en la cuota de Open-Meteo: el de una localizacion (client.call_weight) por el numero de localizaciones."""
    n = len(params["latitude"].split(","))
    uno = dict(params, latitude="0", longitude="0")
    return n * client.call_weight(uno)


def respuestas_por_punto(body: bytes, n: int):
    """Open-Meteo devuelve una lista con varias coordenadas y un objeto con una sola."""
    data = json.loads(body)
    items = data if isinstance(data, list) else [data]
    if len(items) != n:
        raise ValueError(f"se esperaban {n} localizaciones y llegan {len(items)}")
    return items


def comprobar_variables(item_forecast: dict, item_archive: dict):
    """Compara nombres y unidades de las variables de S0 entre forecast y archive. Devuelve lista de diferencias."""
    dif = []
    for bloque, vars_ in (("daily", client.DAILY_VARS), ("hourly", client.HOURLY_VARS)):
        uf, ua = item_forecast.get(f"{bloque}_units", {}), item_archive.get(f"{bloque}_units", {})
        for v in vars_:
            if v not in uf:
                dif.append(f"{bloque}.{v}: falta en forecast")
            elif v not in ua:
                dif.append(f"{bloque}.{v}: falta en archive")
            elif uf[v] != ua[v]:
                dif.append(f"{bloque}.{v}: unidad {uf[v]} (forecast) frente a {ua[v]} (archive)")
    return dif


def archive_de_ejemplo(raw_dir=ARCHIVE_EJEMPLO):
    for r in store.read_manifest(raw_dir):
        if r["product"] == "archive":
            return json.loads(store.load_raw(r["file"], raw_dir)), r["file"]
    return None, None


# ---------------------------------------------------------------- climatologia y agregados (sin dependencias)

def climatologia_iso(path=ROOT / "data/reference/reference_2004_2019.csv", desde="2004-01-01", hasta="2019-12-31"):
    """{estacion: {semana ISO: media diaria de ET0_PM_FAO56_V1}} con la regla de objetivo valido del 03.2 (PM finita
    y >= 0). La semana 53 se completa con la 52 si una estacion no la tiene."""
    acc = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if not (desde <= r["date"] <= hasta):
                continue
            try:
                v = float(r["ET0_PM_FAO56_V1"])
            except ValueError:
                continue
            if not (v >= 0) or v != v or v == float("inf"):
                continue
            w = date.fromisoformat(r["date"]).isocalendar()[1]
            a = acc.setdefault(r["station_code"], {}).setdefault(w, [0.0, 0])
            a[0] += v
            a[1] += 1
    out = {}
    for s, ws in acc.items():
        out[s] = {w: round(t / n, 4) for w, (t, n) in ws.items() if n}
        if 53 not in out[s] and 52 in out[s]:
            out[s][53] = out[s][52]
    return out


def referencia(et0_pasada, clim_dias):
    """Por dia de la semana proxima: 0,5 x media diaria de la semana pasada + 0,5 x climatologia de ese dia."""
    if any(v is None for v in et0_pasada):
        return [None] * len(clim_dias)
    m = sum(et0_pasada) / len(et0_pasada)
    return [round(0.5 * m + 0.5 * c, 3) for c in clim_dias]


def ahc_mensual():
    """Coeficiente AHC mensual medio de las 9 estaciones (DESARROLLO 2004-2019), como RAW_AHC del estudio 04."""
    import numpy as np
    r03 = _load("estudio03_2_run", ROOT / "studies/03_2_loso_openmeteo_ml/run.py")
    lc = r03.lc
    arch = lc.load_panel()
    dev = arch[(arch.period == "DEV") & arch.target_ok]
    dev = dev[np.isfinite(r03.features("S0", dev)).all(1)]
    est = sorted(dev.station_code.unique())
    return {int(k): v for k, v in lc.mean_coefs(lc.ahc_by_station(dev, "et0_om_mm", "monthly"), est).items()}


AHC_SIN = HERE / "datos" / "ahc_sin_estacion.json"
# Topónimos oficiales para mostrar (Nomenclàtor de les Illes Balears); los códigos SIAR no cambian.
TOPONIMOS = {"Santa Eulalia": "Santa Eulària des Riu", "Calviá": "Calvià", "S' Estany des Peix": "s'Estany des Peix"}


def ahc_mensual_sin():
    """{estacion: {mes: coef}}: el AHC mensual medio de las otras 8 estaciones (lc.mean_coefs sin la evaluada).
    Solo para el marcador: la prevision de cada estacion se puntua con un AHC que no la ha visto."""
    import numpy as np
    r03 = _load("estudio03_2_run", ROOT / "studies/03_2_loso_openmeteo_ml/run.py")
    lc = r03.lc
    arch = lc.load_panel()
    dev = arch[(arch.period == "DEV") & arch.target_ok]
    dev = dev[np.isfinite(r03.features("S0", dev)).all(1)]
    est = sorted(dev.station_code.unique())
    por = lc.ahc_by_station(dev, "et0_om_mm", "monthly")
    return {s: {int(k): round(float(v), 6) for k, v in lc.mean_coefs(por, [x for x in est if x != s]).items()}
            for s in est}


def cmd_ahc_sin(out=AHC_SIN):
    tabla = ahc_mensual_sin()
    Path(out).write_text(json.dumps({"descripcion": "AHC mensual (Open-Meteo -> PM, DESARROLLO 2004-2019) medio de las "
                                     "estaciones de Baleares sin la evaluada; marcador de la prevision",
                                     "ahc": tabla}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"AHC sin estacion: {len(tabla)} estaciones -> {out}")


def suma(vals, n=7):
    """Total semanal: None si la serie no tiene exactamente n valores numericos."""
    t = _reg().suma(vals, n)
    return None if t is None else round(t, 2)


def cultivos_json():
    """Tabla de cultivos y suelos de thresholds_v5.json (Kc FAO-56) tal cual la usa el 05."""
    _, crops, soils = balance05().load_config()
    keep = ("tipo", "Kc_ini", "Kc_mid", "Kc_end", "fases_dias", "inicio", "Kc_fuera_temporada", "Zr_m", "p")
    return ({k: {c: v.get(c) for c in keep} for k, v in crops.items()},
            {k: {"agua_disponible_mm_por_m": v["agua_disponible_mm_por_m"], "clase_T19": v["T19_clase"]}
             for k, v in soils.items()})


def kc_semanas(pasada, proxima):
    """Kc por cultivo y dia (balance.kc_series del 05) y fase de cada dia."""
    B = balance05()
    _, crops, _ = B.load_config()
    out = {}
    for name, crop in crops.items():
        o = {}
        for lab, dias in (("pasada", pasada), ("proxima", proxima)):
            kc, act, _ = B.kc_series(crop, dias)
            o[lab] = [round(k, 4) if a else None for k, a in zip(kc, act)]
            o[f"fase_{lab}"] = [fase_del_dia(crop, d) for d in dias]
        out[name] = o
    return out


def fase_del_dia(crop, d: date):
    if crop.get("fases_dias") is None:
        return "permanente"
    mm, dd = (int(x) for x in crop["inicio"].split("-"))
    k = (d - date(d.year, mm, dd)).days + 1
    li, ld, lm, ll = crop["fases_dias"]
    for lim, nombre in ((li, "inicial"), (li + ld, "desarrollo"), (li + ld + lm, "media"), (li + ld + lm + ll, "final")):
        if 1 <= k <= lim:
            return nombre
    if sum(crop["fases_dias"]) >= 365:
        return "final"
    return "fuera" if crop.get("Kc_fuera_temporada") is not None else "sin_cultivo"


# ---------------------------------------------------------------- descarga

def cmd_descargar(f: date, fetcher=client.fetch, sleep=time.sleep, raw_dir=RAW_DIR, rejilla=REJILLA):
    tag = f.isoformat()
    usados, fallos = 0.0, []
    for code, lote in grupos(leer_rejilla(rejilla)):
        if store.already_fetched(PRODUCT, code, tag, raw_dir):
            print(f"= {code} {tag}: ya descargado")
            continue
        p = params_lote(lote)
        w = peso_lote(p)
        if usados + w > MAX_PESO:
            raise SystemExit(f"tope de cuota alcanzado ({usados:.0f} + {w:.0f} > {MAX_PESO})")
        url = URL + "?" + __import__("urllib.parse").parse.urlencode(p, safe=",")
        try:
            body = fetcher(url)
            respuestas_por_punto(body, len(lote))
            store.save_raw(PRODUCT, code, tag, url, body, raw_dir)
            usados += w
            print(f"+ {code} {tag}: {len(lote)} puntos, {len(body)} bytes (peso {w:.0f}, acumulado {usados:.0f})")
        except Exception as e:  # noqa: BLE001
            fallos.append(f"{code}: {e}")
            print(f"! {code}: {e}", file=sys.stderr)
        sleep(PAUSA_S)
    if fallos:
        raise SystemExit("fallos: " + "; ".join(fallos))


# ---------------------------------------------------------------- calculo

def _modelo():
    import joblib
    import sklearn
    ficha = json.loads((MODEL_DIR / "ficha.json").read_text(encoding="utf-8"))
    path = ROOT / ficha["fichero"]
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != ficha["sha256"]:
        raise SystemExit(f"SHA256 del modelo distinto del de la ficha: {sha}")
    if sklearn.__version__ != ficha["entorno"]["scikit-learn"]:
        raise SystemExit(f"scikit-learn {sklearn.__version__} distinto del del modelo ({ficha['entorno']['scikit-learn']})")
    return joblib.load(path), ficha


def _modelos_loso():
    """{estacion: modelo HGB-S0 entrenado sin ella}, comprobando SHA256 y version (modelo/loso/ficha.json)."""
    import joblib
    import sklearn
    fp = MODEL_DIR / "loso" / "ficha.json"
    if not fp.exists():
        return {}
    ficha = json.loads(fp.read_text(encoding="utf-8"))
    if sklearn.__version__ != ficha["entorno"]["scikit-learn"]:
        raise SystemExit("scikit-learn distinto del de los modelos sin estacion")
    out = {}
    for est, m in ficha["modelos"].items():
        path = ROOT / m["fichero"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != m["sha256"]:
            raise SystemExit(f"SHA256 distinto en {path.name}")
        out[est] = joblib.load(path)
    return out


AYER_MIN_FRAC_BALEARES = 0.5   # 03.6, regla 2 (config/thresholds_v3_6.json): medido solo en Baleares


def anadir_media_idw(d, f: date, ver: dict, estaciones: list, ayer_min_frac=None):
    """Dias pasados: et0_media = 0,5 x HGB-S0 + 0,5 x IDW de la EtPMon SIAR del dia (05.1); en las estaciones,
    et0_media_sin = 0,5 x HGB-S0 sin la estacion + 0,5 x IDW sin la estacion (para el marcador).
    ayer_min_frac (03.6, regla 2): si el dia f-1 tiene menos de esa fraccion de estaciones con dato, ese dia queda
    HGB-S0 solo; la emision de un dia posterior lo sustituye por la media cuando llega el dato. None: sin umbral."""
    I = _load("prototipo_idw", HERE / "idw.py")
    pos = {s["punto_id"]: (float(s["lat"]), float(s["lon"])) for s in estaciones}
    por_dia = {}
    for (est, dia), v in ver.items():
        if est in pos:
            por_dia.setdefault(dia, {})[est] = v["et0"]
    ayer = (f - timedelta(days=1)).isoformat()
    if ayer_min_frac is not None and pos:
        n = sum(v is not None for v in por_dia.get(ayer, {}).values())
        if n < ayer_min_frac * len(pos):
            por_dia[ayer] = {}
    idw_, med, sin_ = [], [], []
    for r in d.itertuples(index=False):
        if r.date >= f.isoformat():
            idw_.append(None); med.append(None); sin_.append(None)
            continue
        vals = por_dia.get(r.date, {})
        h = None if r.et0_corr != r.et0_corr else float(r.et0_corr)
        v = I.idw(r.lat, r.lon, vals, pos)
        idw_.append(v)
        med.append(I.media(h, v))
        if r.punto_id in pos:
            hl = None if r.et0_loso != r.et0_loso else float(r.et0_loso)
            sin_.append(I.media(hl, I.idw(r.lat, r.lon, vals, pos, excluir=r.punto_id)))
        else:
            sin_.append(None)
    d["et0_idw"], d["et0_media"], d["et0_media_sin"] = idw_, med, sin_
    return d


def filas_semana(f: date, raw_dir=RAW_DIR, rejilla=REJILLA):
    """Filas diarias (punto, fecha, entradas de Open-Meteo, lluvia) de la descarga de la fecha f. Devuelve tambien la
    comprobacion de variables con archive."""
    por_lote = dict(grupos(leer_rejilla(rejilla)))
    man = [r for r in store.read_manifest(raw_dir) if r["product"] == PRODUCT and r["tag"] == f.isoformat()]
    man.sort(key=lambda r: r["fetched_at_utc"])   # si se repitio un lote, gana la ultima descarga
    ultimos = {r["station_code"]: r for r in man if r["station_code"] in por_lote}
    faltan = sorted(set(por_lote) - set(ultimos) - {LOTE_ESTACIONES})   # antes de la fase 1c no habia estaciones
    if faltan:
        raise SystemExit(f"faltan lotes de {f}: {faltan}")
    arch, arch_file = archive_de_ejemplo()
    check = None
    filas = []
    for code, r in sorted(ultimos.items()):
        items = respuestas_por_punto(store.load_raw(r["file"], raw_dir), len(por_lote[code]))
        if check is None and arch is not None:
            check = {"archive_de_referencia": arch_file, "diferencias": comprobar_variables(items[0], arch),
                     "forecast_daily_units": items[0].get("daily_units"),
                     "forecast_hourly_units": items[0].get("hourly_units")}
        for p, it in zip(por_lote[code], items):
            rows, elev = normalize.parse_response(json.dumps(it).encode())
            for d, v in rows.items():
                filas.append({"punto_id": p["punto_id"], "lat": float(p["lat"]), "lon": float(p["lon"]),
                              "altitude_m": float(p["altitud_m"]), "api_elevation_m": elev, "date": d, **v})
    return filas, check


def _reg():
    return _load("prototipo_registro", HERE / "registro.py")


def _verdad():
    return _load("prototipo_verdad", HERE / "verdad.py")


def entrada_registro(f: date, d, ficha, ahc, n_rej):
    """Emision del dia f para el registro (registro.py): por punto, estimados de f-7..f-1 y previstos de f..f+6."""
    import pandas as pd
    pasada, proxima = ventanas(f)

    def serie(g, col, dias_, nd):
        m = dict(zip(g.date, g[col]))
        return [None if (x.isoformat() not in m or pd.isna(m[x.isoformat()])) else round(float(m[x.isoformat()]), nd)
                for x in dias_]

    puntos = {}
    for pid, g in d.groupby("punto_id", sort=True):
        puntos[pid] = {"e": serie(g, "et0_media", pasada, 3), "eH": serie(g, "et0_corr", pasada, 3),
                       "eI": serie(g, "et0_idw", pasada, 3), "oe": serie(g, "et0_om_mm", pasada, 2),
                       "l": serie(g, "precip_mm", pasada, 1), "p": serie(g, "et0_ahc", proxima, 3),
                       "o": serie(g, "et0_om_mm", proxima, 2), "h": serie(g, "et0_corr", proxima, 3)}
        if g["et0_media_sin"].notna().any():
            puntos[pid]["eL"] = serie(g, "et0_media_sin", pasada, 3)
    return {"emision": f.isoformat(), "generado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "dias_est": [x.isoformat() for x in pasada], "dias_prev": [x.isoformat() for x in proxima],
            "campos": {"e": "ET0 estimada: 0,5 x HGB-S0 + 0,5 x IDW de la EtPMon SIAR del dia (05.1); sin IDW, HGB-S0",
                       "eH": "HGB-S0 (dias pasados)", "eI": "IDW de la EtPMon SIAR (dias pasados)",
                       "eL": "estaciones: la estimacion sin la propia estacion (modelo y IDW), para el marcador", "oe": "ET0 Open-Meteo cruda (dias pasados)",
                       "l": "lluvia Open-Meteo (dias pasados)", "p": "ET0 prevista x AHC mensual (la prevision)",
                       "o": "ET0 prevista cruda", "h": "HGB-S0 sobre la prevision (no se muestra)"},
            "modelo_sha256": ficha["sha256"], "ahc_mensual": {str(k): round(v, 4) for k, v in ahc.items()},
            "puntos_rejilla": n_rej, "puntos": puntos}


def modelo_sobre_descarga(f: date, raw_dir=RAW_DIR, rejilla=REJILLA):
    """DataFrame por punto y dia con et0_corr (HGB-S0), et0_ahc (prevista x AHC), Open-Meteo cruda y lluvia."""
    import numpy as np
    import pandas as pd

    r03 = _load("estudio03_2_run", ROOT / "studies/03_2_loso_openmeteo_ml/run.py")
    model, ficha = _modelo()
    pasada, proxima = ventanas(f)
    filas, check = filas_semana(f, raw_dir, rejilla)
    d = pd.DataFrame(filas)
    d = d[d.date.isin([x.isoformat() for x in pasada + proxima])].copy()
    for c in r03.OM_COLS + ["precip_mm"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    dt = pd.to_datetime(d.date)
    d["doy"] = dt.dt.dayofyear
    d["Ra"] = r03.lc.ra_fao56(d.lat.to_numpy(), d.doy.to_numpy())
    X = r03.features("S0", d)
    ok = np.isfinite(X).all(1)
    pred = np.full(len(d), np.nan)
    if ok.any():
        pred[ok], _ = r03.lm.clip_negative(model.predict(X[ok]))
    d["et0_corr"] = pred
    # estaciones: tambien HGB-S0 sin la propia estacion (modelo/loso), solo para el marcador
    d["et0_loso"] = np.nan
    for est, m_ in _modelos_loso().items():
        sel = ok & (d.punto_id.to_numpy() == est)
        if sel.any():
            d.loc[sel, "et0_loso"], _ = r03.lm.clip_negative(m_.predict(X[sel]))
    ahc = ahc_mensual()
    d["et0_ahc"] = d["et0_om_mm"] * dt.dt.month.map(ahc)
    return d, ficha, ahc, check


def ficha_punto(p, reg, R, M, f, clim, siar, lluvia=None):
    """Lo que la pagina necesita de un punto: semana pasada (ISO), esta semana (lunes y hoy) y referencia.
    lluvia (lluvia.Lluvia: Baleares, Andalucia y Extremadura): los dias pasados con pluviometros en vez de Open-Meteo, y su fuente."""
    pid = p["punto_id"]
    pasada_iso, actual = R.dias(M - timedelta(days=7)), R.dias(M)
    hoy_vals, hoy_tipos = R.ensamblar(reg[f], pid, M) if f in reg else ([None] * 7, [None] * 7)
    lun = reg.get(M)
    lun_vals = R.ensamblar(lun, pid, M)[0] if lun and pid in lun["puntos"] else None
    # lluvia ya caida esta semana (dias estimados de la emision de hoy)
    ll_actual = [R.valor(reg[f], pid, d, "l", "_")[0] if (f in reg and d < f) else None for d in actual]
    est = p["estacion_cercana"]
    out = {"id": pid, "lat": float(p["lat"]), "lon": float(p["lon"]), "alt": float(p["altitud_m"]),
           "dominio": p["dominio"], "est": est, "dist_km": float(p["dist_estacion_km"]),
           "et0_pasada": R.ultima_estimacion(reg, pid, pasada_iso, "e"),
           "om_pasada": R.ultima_estimacion(reg, pid, pasada_iso, "oe"),
           "lluvia_pasada": R.ultima_estimacion(reg, pid, pasada_iso, "l"),
           "semana_hoy": hoy_vals, "semana_hoy_tipo": hoy_tipos, "semana_lunes": lun_vals,
           "lluvia_semana": ll_actual,
           # prevista x AHC de los dias posteriores al domingo que ya trae la descarga de hoy (Josep, 2027-01-01)
           "et0_despues": [R.valor(reg[f], pid, d)[0] for d in R.despues(f, M)] if f in reg else [],
           "clim_semana": [clim[est][d.isocalendar()[1]] for d in actual]}
    if lluvia is not None:
        for campo, fuente, dias_ in (("lluvia_pasada", "lluvia_pasada_fuente", pasada_iso),
                                     ("lluvia_semana", "lluvia_semana_fuente", actual)):
            out[campo], out[fuente] = lluvia.serie(out["lat"], out["lon"], dias_, out[campo], f)
    if pid in siar:
        out["siar_pasada"] = siar[pid]
    # 03.6, regla 3: si la semana pasada ha cambiado mas de un 1 % desde la emision del lunes (SIAR reviso o llego un
    # dato que faltaba), la pagina lo indica. La semana se recalcula sola: cada emision usa la ultima captura de SIAR.
    if lun:
        s_lun = R.suma(R.ultima_estimacion({M: lun}, pid, pasada_iso, "e"))
        s_hoy = R.suma(out["et0_pasada"])
        if s_lun and s_hoy is not None and abs(s_hoy / s_lun - 1) > REVISION_SEMANA_FRAC:
            out["et0_pasada_lunes"] = round(s_lun, 2)
    return out


REVISION_SEMANA_FRAC = 0.01   # 03.6, regla 3 (config/thresholds_v3_6.json)


def cmd_calcular(f: date, raw_dir=RAW_DIR, out_dir=SITE_DATA, rejilla=REJILLA, reg_dir=None, capturas=None,
                 aemet_dir=None):
    """Emision del dia f: la guarda en el registro (una vez) y escribe ultimo.json (y semana_<lunes>.json los lunes)."""
    R, V = _reg(), _verdad()
    reg_dir = reg_dir or R.REG_DIR
    d, ficha, ahc, check = modelo_sobre_descarga(f, raw_dir, rejilla)
    rej = leer_rejilla(rejilla)
    estaciones = puntos_estaciones()
    ver_idw = V.cargar([s_["punto_id"] for s_ in estaciones], f - timedelta(days=7), capturas or V.CAPTURAS)
    d = anadir_media_idw(d, f, ver_idw, estaciones, ayer_min_frac=AYER_MIN_FRAC_BALEARES)
    escrita = R.escribir(entrada_registro(f, d, ficha, ahc, len(rej)), reg_dir)
    reg = R.cargar(reg_dir)
    M = R.lunes(f)
    pasada_iso, actual = R.dias(M - timedelta(days=7)), R.dias(M)
    clim = climatologia_iso()
    codes = [s["punto_id"] for s in estaciones]
    ver = V.cargar(codes, M - timedelta(days=7), capturas or V.CAPTURAS)
    siar = {}
    for c in codes:
        et0, ll, fu = V.semana(ver, c, pasada_iso)
        siar[c] = {"et0": et0, "lluvia": ll, "fuentes": fu, "completa": V.completa(et0)}
    hay = set(reg[f]["puntos"]) if f in reg else set()
    # lluvia de los dias pasados: SIAR + AEMET (05.2, R4). El registro guarda la de Open-Meteo, que queda de reserva.
    L = _load("prototipo_lluvia", HERE / "lluvia.py")
    lluvia = L.cargar(ver, estaciones, M - timedelta(days=7), aemet_dir or L.RAW_DIR)
    puntos = [ficha_punto(p, reg, R, M, f, clim, siar, lluvia) for p in rej + estaciones if p["punto_id"] in hay]
    crops, soils = cultivos_json()
    out = {
        "version": 3, "fecha_calculo": f.isoformat(), "lunes": M.isoformat(),
        "generado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dias_pasada": [x.isoformat() for x in pasada_iso], "dias_semana": [x.isoformat() for x in actual],
        "dias_despues": [x.isoformat() for x in R.despues(f, M)],
        # de que sale la ET0 de cada dia (Josep, 2027-01-01): modelo y estaciones, solo modelo o prevision
        "et0_pasada_origen": R.origen(reg, codes, pasada_iso),
        "semana_hoy_origen": R.origen({f: reg[f]} if f in reg else {}, codes, actual),
        "hay_lunes": M in reg, "ahc_mensual": {str(k): round(v, 4) for k, v in ahc.items()},
        "modelo": {"sha256": ficha["sha256"], "hiperparametros": ficha["hiperparametros"],
                   "dominio_altitud_m": [ficha["dominio"]["altitud_m"]["min"], ficha["dominio"]["altitud_m"]["max"]]},
        "errores_publicados": ficha["errores_publicados"],
        "comprobacion_variables": check,
        "cultivos": crops, "suelos": soils, "kc": kc_semanas(pasada_iso, actual),
        "estaciones": {s["code"]: {"nombre": TOPONIMOS.get(s["name"], s["name"]), "lat": s["lat"], "lon": s["lon"], "alt": s["alt"]}
                       for s in _load("prototipo_rejilla", HERE / "rejilla.py").load_stations()},
        "fuente_siar": V.FUENTE_CAP,
        "lluvia_aemet_hasta": max((d for d, e in lluvia.aemet.items() if e), default=None),
        "puntos": puntos,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    txt = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    if f == M:
        (out_dir / f"semana_{f.isoformat()}.json").write_text(txt, encoding="utf-8")
    (out_dir / "ultimo.json").write_text(txt, encoding="utf-8")
    semanas = sorted(p.name[7:17] for p in out_dir.glob("semana_*.json"))
    (out_dir / "semanas.json").write_text(json.dumps(semanas) + "\n", encoding="utf-8")
    print(json.dumps({"fecha": f.isoformat(), "registro_nuevo": escrita, "puntos": len(puntos),
                      "estaciones": sum(p["id"].startswith("IB") for p in puntos), "hay_lunes": M in reg,
                      "siar_completas": sum(v["completa"] for v in siar.values()),
                      "diferencias_variables": check and check["diferencias"], "bytes": len(txt)}, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("etapa", choices=["descargar", "calcular", "marcador", "ahc-sin"])
    ap.add_argument("--fecha", default="", help="fecha de ejecucion (por defecto hoy en Europe/Madrid)")
    a = ap.parse_args()
    fecha = date.fromisoformat(a.fecha) if a.fecha else hoy_local()
    if a.etapa == "ahc-sin":
        cmd_ahc_sin()
    elif a.etapa == "marcador":
        _load("prototipo_marcador", HERE / "marcador.py").main(fecha)
    else:
        (cmd_descargar if a.etapa == "descargar" else cmd_calcular)(fecha)
