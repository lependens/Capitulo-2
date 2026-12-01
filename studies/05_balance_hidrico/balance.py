"""Estudio 05: balance hidrico diario de la zona radicular (FAO-56, cap. 8) con cada fuente de ET0.

Criterios congelados en config/thresholds_v5.json (PR #35). El nucleo (curva de Kc y balance) es Python puro para que
los tests corran sin dependencias; el montaje de datos y la ejecucion usan pandas.

Balance (FAO-56 ec. 85-88), por dia i y con Ks = 1:
    riego I_i = Dr_(i-1) si Dr_(i-1) >= RAW (si no, 0)            -> el riego devuelve Dr a 0
    x = Dr_(i-1) - P_i - I_i + ETc_i ;  DP_i = max(-x, 0) ;  Dr_i = max(x, 0)
Por anio natural: R = I + Dr(31-dic) - Dr(31-dic anterior) = sum(ETc - P + DP), el riego neto que cierra el balance.

Uso:
    python studies/05_balance_hidrico/balance.py run     # escribe results/units.csv.gz (~1 min)
"""

import argparse
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG = ROOT / "config" / "thresholds_v5.json"
RESULTS = HERE / "results"

PRED_032 = ROOT / "studies/03_2_loso_openmeteo_ml/results/predictions_test.csv.gz"
PRED_033 = ROOT / "studies/03_3_om_red_residual/results/predictions_test.csv.gz"
REFERENCE = ROOT / "data/reference/reference_2020_2025.csv"
RAIN_SIAR = ROOT / "data/reference/siar_lluvia_2020_2025.csv"
RAIN_OM = ROOT / "data/processed/openmeteo_archive_lluvia.csv"
STATIONS = ROOT / "config/stations.csv"

START, END = date(2020, 1, 1), date(2025, 12, 31)
YEARS = list(range(2020, 2026))

# Fuente -> como se obtiene (columnas del 03.2 salvo indicacion). "PM" es la referencia.
SOURCES = [
    "PM",
    "OM_crudo",
    "PM_estacion_mas_cercana_mismo_dia",
    "OM_AHC_mensual_medio_entrenamiento",
    "PM_IDW_estaciones_entrenamiento_mismo_dia",
    "S0|HGB",
    "S2|HGB",
    "L2|HGB",
    "media_S0",      # 03.3 media_fija = 0,5 HGB-S0 + 0,5 IDW
    "media_S2",      # 0,5 HGB-S2 + 0,5 IDW (03.2)
    "residuo_IDW",   # 03.3
]
CORRECTED = ["OM_AHC_mensual_medio_entrenamiento", "PM_estacion_mas_cercana_mismo_dia",
             "PM_IDW_estaciones_entrenamiento_mismo_dia", "S0|HGB", "S2|HGB"]


def load_config(path=CONFIG):
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    crops = {k: v for k, v in cfg["model"]["crops"].items() if not k.startswith("_") and k != "common_decisions"}
    soils = {k: v for k, v in cfg["model"]["soils"].items() if not k.startswith("_")}
    return cfg, crops, soils


def dates_between(a=START, b=END):
    return [a + timedelta(days=i) for i in range((b - a).days + 1)]


# --------------------------------------------------------------------------------------------- Kc
def _season_kc(crop, k):
    """Kc del dia k (1 = primer dia) de la temporada segun FAO-56 ec. 66; None si k esta fuera de la temporada."""
    li, ld, lm, ll = crop["fases_dias"]
    ki, km, ke = crop["Kc_ini"], crop["Kc_mid"], crop["Kc_end"]
    if k < 1:
        return None
    if k <= li:
        return ki
    if k <= li + ld:
        return ki + (k - li) / ld * (km - ki)
    if k <= li + ld + lm:
        return km
    if k <= li + ld + lm + ll:
        return km + (k - li - ld - lm) / ll * (ke - km)
    return None


def kc_series(crop, days):
    """Devuelve (kc, activo, inicio) por dia. activo=False: sin cultivo ni balance (horticola fuera de ciclo).
    inicio=True el dia de trasplante de un cultivo no permanente (Dr se pone a 0)."""
    kc, act, ini = [], [], []
    if crop.get("fases_dias") is None:  # permanente con Kc constante (cesped)
        return [crop["Kc_mid"]] * len(days), [True] * len(days), [False] * len(days)
    mm, dd = (int(x) for x in crop["inicio"].split("-"))
    permanent = crop.get("Kc_fuera_temporada") is not None or sum(crop["fases_dias"]) >= 365
    for d in days:
        k = (d - date(d.year, mm, dd)).days + 1
        v = _season_kc(crop, k)
        if v is not None:
            kc.append(v); act.append(True); ini.append(k == 1 and not permanent)
        elif crop.get("Kc_fuera_temporada") is not None:
            kc.append(crop["Kc_fuera_temporada"]); act.append(True); ini.append(False)
        elif permanent:  # ciclo de 365 d en anio bisiesto: el dia que sobra se queda con Kc_end
            kc.append(crop["Kc_end"]); act.append(True); ini.append(False)
        else:
            kc.append(0.0); act.append(False); ini.append(False)
    return kc, act, ini


# --------------------------------------------------------------------------------------- balance
def water_balance(et0, rain, kc, active, start, taw, raw, dr0=0.0):
    """Balance diario FAO-56 (ec. 85-88). Devuelve listas por dia: I, DP, Dr, ETc (0 en dias inactivos)."""
    n = len(et0)
    I, DP, DR, ETC = [0.0] * n, [0.0] * n, [0.0] * n, [0.0] * n
    dr = dr0
    for i in range(n):
        if not active[i]:
            DR[i] = dr
            continue
        if start[i]:
            dr = 0.0
        etc = kc[i] * max(et0[i], 0.0)
        irr = dr if dr >= raw and dr > 0 else 0.0
        x = dr - rain[i] - irr + etc
        if x < 0:
            DP[i] = -x
            x = 0.0
        if x > taw:  # no ocurre si se puede regar (RAW + ETc diaria < TAW); se deja como salvaguarda
            x = taw
        dr = x
        I[i], DR[i], ETC[i] = irr, dr, etc
    return {"I": I, "DP": DP, "Dr": DR, "ETc": ETC}


def annual(days, out, active):
    """Resumen por anio natural: I, numero de riegos, DP, ETc, P efectiva implicita y R corregido por almacenamiento.
    Permanentes: R = I + Dr(fin) - Dr(fin del anio anterior; 0 al empezar). Horticola: R = I + Dr al final del ciclo."""
    res, prev_end = {}, 0.0
    for y in sorted({d.year for d in days}):
        idx = [i for i, d in enumerate(days) if d.year == y]
        act = [i for i in idx if active[i]]
        I = sum(out["I"][i] for i in idx)
        if act and not all(active[i] for i in idx):  # ciclo dentro del anio: empieza con Dr = 0
            dr_start, dr_end = 0.0, out["Dr"][act[-1]]
        else:
            dr_start, dr_end = prev_end, out["Dr"][idx[-1]]
        prev_end = out["Dr"][idx[-1]]
        res[y] = {
            "I": I,
            "n_riegos": sum(1 for i in idx if out["I"][i] > 0),
            "DP": sum(out["DP"][i] for i in idx),
            "ETc": sum(out["ETc"][i] for i in idx),
            "Dr_end": dr_end,
            "R": I + dr_end - dr_start,
        }
    return res


# ---------------------------------------------------------------------------- Kc dual (estudio 05.1)
# FAO-56 cap. 7 con los parametros de config/thresholds_v5_1.json -> kc_dual_tabla (aprobada en el PR #46).
# No cambia nada del modo simple: water_balance y kc_series siguen igual.

def dual_crop(crop, dual):
    """Cultivo del 05 con los Kc sustituidos por los Kcb de la tabla dual (mismas fases, inicio y reglas)."""
    c = dict(crop)
    c["Kc_ini"], c["Kc_mid"], c["Kc_end"] = dual["Kcb_ini"], dual["Kcb_mid"], dual["Kcb_end"]
    if crop.get("Kc_fuera_temporada") is not None:
        c["Kc_fuera_temporada"] = dual["Kcb_fuera_temporada"]
    return c


def kcb_fc_series(crop, dual, days, kc_min=0.15, kc_max=1.2):
    """(kcb, fc, activo, inicio) por dia. fc segun la regla de la tabla dual:
    - cesped: fc constante; perennes: fc_mid todo el anio;
    - caducifolios (fc_mid y Kcb_fuera_temporada): 0 fuera de temporada, lineal de 0 a fc_mid hasta el final del
      desarrollo y fc_mid en mitad y final de temporada;
    - tomate (h_m): ec. 76 con el Kcb del dia."""
    kcb, act, ini = kc_series(dual_crop(crop, dual), days)
    n = len(days)
    if "fc" in dual:
        return kcb, [dual["fc"]] * n, act, ini
    if "h_m" in dual:
        e = 1 + 0.5 * dual["h_m"]
        fc = [min(max((k - kc_min) / (kc_max - kc_min), 0.0), 1.0) ** e if a else 0.0 for k, a in zip(kcb, act)]
        return kcb, fc, act, ini
    fmid = dual["fc_mid"]
    if "caducifolio" not in dual.get("fc_regla", ""):  # perenne de hoja persistente (olivo, citricos)
        return kcb, [fmid] * n, act, ini
    mm, dd = (int(x) for x in crop["inicio"].split("-"))
    li, ld, lm, ll = crop["fases_dias"]
    fc = []
    for d in days:
        k = (d - date(d.year, mm, dd)).days + 1
        fc.append(fmid * min(k / (li + ld), 1.0) if 1 <= k <= li + ld + lm + ll else 0.0)
    return kcb, fc, act, ini


def water_balance_dual(et0, rain, kcb, fc, active, start, taw, raw, tew, rew, kc_max, fw_irr, drip,
                       wet_mm=3.5, dr0=0.0, de0=0.0):
    """Balance diario con Kc dual (FAO-56 ec. 69-79) y la zona radicular del 05 (ec. 85-88), Ks = 1.

    Por dia: riego I del 05 (Dr previo >= RAW); fw: riego -> fw_irr, lluvia > wet_mm -> 1, los dos -> media ponderada
    por laminas, nada -> el de ayer; few = min(1 - fc, fw (1 - 2/3 fc) si el ultimo evento fue riego por goteo, si no fw),
    con few >= 0,01; Kr con De del dia anterior (ec. 74); Ke = min(Kr (Kc_max - Kcb), few Kc_max) (ec. 71);
    De = De_prev - P - I/fw_irr + E/few, DPe = exceso, 0 <= De <= TEW (ec. 77-79, Tew = 0, sin escorrentia).
    Devuelve I, DP (zona radicular), Dr, ETc, Ke, E, De, DPe por dia (0 o el estado en dias inactivos)."""
    n = len(et0)
    out = {k: [0.0] * n for k in ("I", "DP", "Dr", "ETc", "Ke", "E", "De", "DPe")}
    dr, de, fw, last_drip = dr0, de0, 1.0, False
    for i in range(n):
        if not active[i]:
            out["Dr"][i], out["De"][i] = dr, de
            continue
        if start[i]:  # trasplante con riego de plantacion: perfil y capa a capacidad de campo
            dr, de = 0.0, 0.0
            fw, last_drip = fw_irr, drip
        e0 = max(et0[i], 0.0)
        p = rain[i]
        irr = dr if dr >= raw and dr > 0 else 0.0
        wet = p > wet_mm
        if irr > 0 and wet:
            fw, last_drip = (p * 1.0 + irr * fw_irr) / (p + irr), False
        elif irr > 0:
            fw, last_drip = fw_irr, drip
        elif wet:
            fw, last_drip = 1.0, False
        f = fc[i]
        few = min(1.0 - f, fw * (1.0 - 2.0 / 3.0 * f) if last_drip else fw)
        few = max(few, 0.01)
        kr = 1.0 if de <= rew else max((tew - de) / (tew - rew), 0.0)
        ke = max(min(kr * (kc_max - kcb[i]), few * kc_max), 0.0)
        ev = ke * e0
        etc = (kcb[i] + ke) * e0
        # capa evaporable (ec. 77-79)
        y = de - p - (irr / fw_irr if irr > 0 else 0.0) + ev / few
        dpe = 0.0
        if y < 0:
            dpe, y = -y, 0.0
        de = min(y, tew)
        # zona radicular (igual que el 05)
        x = dr - p - irr + etc
        if x < 0:
            out["DP"][i] = -x
            x = 0.0
        if x > taw:
            x = taw
        dr = x
        out["I"][i], out["Dr"][i], out["ETc"][i] = irr, dr, etc
        out["Ke"][i], out["E"][i], out["De"][i], out["DPe"][i] = ke, ev, de, dpe
    return out


# ------------------------------------------------------------------------------------ montaje (pandas)
def _haversine(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def neighbours():
    import pandas as pd
    st = pd.read_csv(STATIONS)
    pos = {r.station_code: (r.latitude_deg, r.longitude_deg_derived) for r in st.itertuples()}
    return {s: sorted((o for o in pos if o != s), key=lambda o: _haversine(pos[s], pos[o])) for s in pos}


def _fill_nearest(wide, station, order):
    """Serie de la estacion con los huecos rellenados por la estacion mas cercana con dato ese dia."""
    s = wide[station].copy()
    for o in order:
        s = s.fillna(wide[o])
    return s


def build_inputs():
    """Tabla diaria completa 2020-2025 por (scheme, fold, station) con todas las fuentes, la lluvia y los contadores de relleno."""
    import pandas as pd
    p2 = pd.read_csv(PRED_032)
    p3 = pd.read_csv(PRED_033, usecols=["fold", "station_code", "date", "media_fija", "residuo_IDW",
                                        "HGB-S0 (03.2)", "PM_IDW_mismo_dia"])
    d = p2.merge(p3, on=["fold", "station_code", "date"], how="left", validate="one_to_one")
    d["media_S0"] = d["media_fija"]
    d["media_S2"] = 0.5 * d["S2|HGB"] + 0.5 * d["PM_IDW_estaciones_entrenamiento_mismo_dia"]
    d["PM"] = d["pm"]

    ref = pd.read_csv(REFERENCE, usecols=["station_code", "date", "ET0_PM_FAO56_V1"])
    ref_w = ref.pivot(index="date", columns="station_code", values="ET0_PM_FAO56_V1")
    rain = pd.read_csv(RAIN_SIAR).pivot(index="date", columns="station_code", values="precip_mm")
    om = None
    if RAIN_OM.exists():
        om = pd.read_csv(RAIN_OM).pivot(index="date", columns="station_code", values="precip_mm")
    cal = pd.Index([x.isoformat() for x in dates_between()], name="date")
    ref_w, rain = ref_w.reindex(cal), rain.reindex(cal)
    om = om.reindex(cal) if om is not None else None
    nb = neighbours()

    frames = []
    for (scheme, fold, st), g in d.groupby(["scheme", "fold", "station_code"]):
        g = g.set_index("date").reindex(cal)
        out = pd.DataFrame(index=cal)
        out["scheme"], out["fold"], out["station_code"] = scheme, fold, st
        out["en_cohorte"] = g["pm"].notna()
        et_fill = _fill_nearest(ref_w, st, nb[st])
        out["et_rellena"] = ~out["en_cohorte"]
        n_src = 0
        for s in SOURCES:
            v = g[s].where(out["en_cohorte"])
            miss = out["en_cohorte"] & v.isna()
            n_src += int(miss.sum())
            v = v.fillna(g["pm"])        # dentro de la cohorte: falta una fuente -> PM de la estacion
            out[s] = v.fillna(et_fill)   # fuera de la cohorte: misma ET0 para todas las fuentes
        out.attrs["n_fuente_rellena"] = n_src
        out["fuente_rellena_dias"] = n_src
        out["lluvia_siar"] = _fill_nearest(rain, st, nb[st])
        out["lluvia_siar_rellena"] = rain[st].isna()
        if om is not None:
            out["lluvia_om"] = _fill_nearest(om, st, nb[st])
            out["lluvia_om_rellena"] = om[st].isna()
        frames.append(out.reset_index())
    return pd.concat(frames, ignore_index=True)


def run(out_path=None):
    import pandas as pd
    cfg, crops, soils = load_config()
    inp = build_inputs()
    days = dates_between()
    rains = ["siar"] + (["om"] if "lluvia_om" in inp else [])
    rows = []
    for (scheme, fold, st), g in inp.groupby(["scheme", "fold", "station_code"], sort=True):
        g = g.sort_values("date")
        assert len(g) == len(days)
        year = g["date"].str[:4].astype(int)
        coh = g.groupby(year)["en_cohorte"].sum()
        rfill = g.groupby(year)["lluvia_siar_rellena"].sum()
        for rv in rains:
            p = g[f"lluvia_{rv}"].tolist()
            if any(x != x for x in p):
                raise ValueError(f"lluvia {rv} sin rellenar en {fold} {st}")
            for cname, crop in crops.items():
                kc, act, ini = kc_series(crop, days)
                for sname, soil in soils.items():
                    taw = soil["agua_disponible_mm_por_m"] * crop["Zr_m"]
                    raw = crop["p"] * taw
                    for src in SOURCES:
                        res = annual(days, water_balance(g[src].tolist(), p, kc, act, ini, taw, raw), act)
                        for y, r in res.items():
                            ndays = 366 if y % 4 == 0 else 365
                            rows.append({
                                "scheme": scheme, "fold": fold, "station_code": st, "year": y,
                                "rain": rv, "crop": cname, "soil": sname, "source": src,
                                "TAW": taw, "RAW": raw, **r,
                                "dias_fuera_cohorte": ndays - int(coh[y]),
                                "dias_lluvia_rellena": int(rfill[y]),
                            })
    df = pd.DataFrame(rows)
    out_path = out_path or RESULTS / "units.csv.gz"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".tmp")
    df.to_csv(tmp, index=False, compression="gzip", float_format="%.4f")
    tmp.replace(out_path)
    print(f"{out_path}: {len(df)} filas; lluvias {rains}")
    return df


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run"])
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
