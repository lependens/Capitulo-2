"""Estudio 08.3: analisis pedidos por la revision externa 4 (POST HOC declarado, 2026-12-16).

Uso (desde la raiz del repo):
    python studies/08_3_revision_externa_4/run.py            # comprobacion, E25-E29 y E31 -> results/ (~15 s)

Criterios: config/thresholds_v8_3.json (congelado antes de calcular) y decisiones de implementacion del README.
Nada de aqui cambia una hipotesis ni un veredicto prerregistrado. Solo Baleares (SiAR, MAPA; Open-Meteo), con datos y
predicciones ya guardados: ni descargas ni reajustes.

Codigo importado sin copiar: el 08.1 (que importa 08, 03.2, 03.3, 03.5, 05 y 05.1): series diarias y semanales,
PM con el viento calibrado, OM x AHC, IDW, bloques, remuestreos, contribuciones y valores del motor de IC. Lo nuevo es
`ci_k`, el mismo motor para un numero cualquiera de estaciones, con IC 90 % (TOST) y peso igual por estacion; se
comprueba que con 9 estaciones da lo mismo que `ci_all` del 08.1.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parent
ROOT = STUDIES.parent


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


r81 = _load("estudio08_1_run", STUDIES / "08_1_robustez_2/run.py")
r08, r35, lc, B, rep05 = r81.r08, r81.r35, r81.lc, r81.B, r81.rep05
from openmeteo_et0 import metrics as M01  # noqa: E402  (src en sys.path via el 08)

THR = json.loads((ROOT / "config/thresholds_v8_3.json").read_text(encoding="utf-8"))
RES = Path(os.environ.get("E083_RES_DIR", HERE / "results"))
HGB, IDW, MEDIA, AHC, PMV = r81.HGB, r81.IDW, r81.MEDIA, r81.AHC, r81.PMV
MIX_FIS, MIX_AHC = "MIX_FIS", "MIX_AHC"
STATIONS = r81.STATIONS
LABELS = ("2020-2025", "2026")
MARGIN = 0.05
KEY = ["station_code", "date"]


# ===================================================================================== motor de IC
def ci_k(df, a, b, kind, blocks, equal=False):
    """A - B con IC de bloques, bootstrap de estaciones y jackknife (t con k-1 g.l.), 95 % y 90 %, para las k
    estaciones presentes en df. equal=True: media de los errores por estacion (E26a). kind: 'rmse' (mm/dia) o
    'mae_mm' (MAE de la suma semanal, mm/semana)."""
    from scipy.stats import t as tdist
    base = "rmse" if kind == "rmse" else "mae"
    M = r81._contrib(df, a, b, base)
    val = lambda S: r81._value(S, base, False, 1.0)  # noqa: E731  (escala 1: mm)
    st_names, st = np.unique(df.station_code.to_numpy(), return_inverse=True)
    k = len(st_names)
    ub, bl = np.unique(blocks, return_inverse=True)
    nb = len(ub)
    Gs = np.stack([np.bincount(st, M[:, j], k) for j in range(3)], 1)
    Gb = np.stack([np.bincount(bl, M[:, j], nb) for j in range(3)], 1)
    per = val(Gs)
    draws, sdraws = lc.boot_draws(nb), lc.boot_draws(k)
    if equal:
        owner = np.zeros(nb, int)
        owner[bl] = st                                             # cada bloque es de una sola estacion
        v0 = float(per.mean())
        S = np.zeros((len(draws), k, 3))
        for i in range(k):
            S[:, i] = np.where((owner[draws] == i)[..., None], Gb[draws], 0.0).sum(1)
        with np.errstate(invalid="ignore", divide="ignore"):
            vb = np.nanmean(val(S), axis=1)                        # replica sin alguna estacion: media de las demas
        vs = per[sdraws].mean(1)
        th = np.array([np.delete(per, i).mean() for i in range(k)])
    else:
        tot = M.sum(0)
        v0 = float(val(tot))
        vb = val(Gb[draws].sum(1))
        vs = val(Gs[sdraws].sum(1))
        th = np.array([float(val(tot - Gs[i])) for i in range(k)])
    se = math.sqrt((k - 1) / k * float(np.sum((th - th.mean()) ** 2)))
    w, n, p = r08.sign_test(per)
    out = {"A": a, "B": b, "n": len(df), "n_estaciones": k, "n_bloques": nb, "valor": v0}
    for lev, (lo, hi) in {"95": (2.5, 97.5), "90": (5, 95)}.items():
        q = float(tdist.ppf(hi / 100, k - 1))
        out.update({f"ic{lev}_bloques_lo": float(np.percentile(vb, lo)), f"ic{lev}_bloques_hi": float(np.percentile(vb, hi)),
                    f"ic{lev}_estacion_boot_lo": float(np.percentile(vs, lo)),
                    f"ic{lev}_estacion_boot_hi": float(np.percentile(vs, hi)),
                    f"ic{lev}_jackknife_lo": v0 - q * se, f"ic{lev}_jackknife_hi": v0 + q * se})
    out.update({"estaciones_gana_A": w, "estaciones_con_signo": n, "p_signos": p})
    return out


def daily(lab):
    """Serie diaria del 08.1 con las dos mezclas (mismos componentes, sin la estacion evaluada)."""
    d = r81.daily(lab)[0].copy()
    d[MIX_FIS] = 0.5 * d[PMV] + 0.5 * d[IDW]
    d[MIX_AHC] = 0.5 * d[AHC] + 0.5 * d[IDW]
    return d


def weekly(lab):
    s = r81.weekly(lab).copy()
    s[MIX_FIS] = 0.5 * s[PMV] + 0.5 * s[IDW]
    s[MIX_AHC] = 0.5 * s[AHC] + 0.5 * s[IDW]
    return s


def blocks_of(df, lab, week=False):
    return (r81._blocks_weekly(df, lab) if week else r81._blocks_daily(df, lab))[0]


# ===================================================================================== E25
def cohort_check():
    """Antes de E25: cada componente, leido de su fichero o funcion de origen, tiene una prediccion valida en las
    mismas filas estacion-dia que la media, con la misma particion (estacion evaluada fuera) y la misma PM."""
    def h(df):
        return M01.cohort_hash(df[KEY].to_dict("records"))
    rows, ok = [], {}
    p33 = pd.read_csv(r08.PRED_033, usecols=["scheme", "fold", *KEY, "en_cohorte", "media_fija"])
    p33 = p33[(p33.scheme == "F1_loso") & p33.en_cohorte.astype(bool)]
    p32 = r08.pred032_f1()
    p26 = pd.read_csv(r08.PRED_035)
    p26 = p26[(p26.scheme == "F1_loso") & p26.en_cohorte.astype(bool) & p26.pm.notna()]
    src = {"2020-2025": {"media HGB + IDW": (p33, "media_fija", "03.3 predictions_test"),
                         "HGB-S0": (p32, HGB, "03.2 predictions_test"), "IDW": (p32, IDW, "03.2 predictions_test"),
                         "OM x AHC": (p32, AHC, "03.2 predictions_test"),
                         "correccion fisica": (r08.e4_7_predictions(), PMV, "08 E4.7 (la del 08.1)")},
           "2026": {"media HGB + IDW": (p26, "media_S0", "03.5 predictions_2026"),
                    "HGB-S0": (p26, "HGB-S0", "03.5 predictions_2026"),
                    "IDW": (p26, "PM_IDW_mismo_dia", "03.5 predictions_2026"),
                    "OM x AHC": (p26, AHC, "03.5 predictions_2026"),
                    "correccion fisica": (r81.new_comparators()[1], PMV, "08.1 new_comparators (todo 2026)")}}
    for lab, comp in src.items():
        ref = comp["media HGB + IDW"][0]
        href, col = h(ref), comp["media HGB + IDW"][1]
        m = ref[["fold", *KEY, col]].rename(columns={col: "_media"})
        for name, (df, c, origin) in comp.items():
            j = m.merge(df[["fold", *KEY, c]].rename(columns={c: "_c"}), on=["fold", *KEY], how="left", validate="one_to_one")
            good = j["_c"].notna()
            rows.append({"periodo": lab, "componente": name, "origen": origin, "filas_origen": len(df),
                         "filas_media": len(m), "filas_comunes_con_prediccion": int(good.sum()),
                         "sha256_filas": h(j[good]), "mismas_filas_que_media": bool(good.all() and h(j[good]) == href)})
        d = daily(lab)
        ok[lab] = {"n": len(d), "mismas_filas": all(r["mismas_filas_que_media"] for r in rows if r["periodo"] == lab),
                   "serie_analizada_igual": h(d) == href,
                   "dif_max_media_vs_0.5HGB+0.5IDW": float((d[MEDIA] - 0.5 * d[HGB] - 0.5 * d[IDW]).abs().max()),
                   "una_particion_por_estacion": bool((d.fold == "F1_" + d.station_code).all())}
        assert ok[lab]["mismas_filas"] and ok[lab]["serie_analizada_igual"] and ok[lab]["una_particion_por_estacion"]
        assert ok[lab]["dif_max_media_vs_0.5HGB+0.5IDW"] < 2e-5
    return pd.DataFrame(rows), ok


def e25():
    rows, lev, per = [], [], []
    for lab in LABELS:
        d, s = daily(lab), weekly(lab)
        sa = r81.abr_sep_weekly(s)
        for mix in (MIX_FIS, MIX_AHC):
            for a, b in ((mix, MEDIA), (mix, HGB), (mix, IDW)):
                rows.append({"periodo": lab, "metrica": "RMSE diario (mm/dia)", **ci_k(d, a, b, "rmse", blocks_of(d, lab))})
            for met, x in (("MAE semanal (mm/semana)", s), ("MAE semanal abr-sep (mm/semana)", sa)):
                rows.append({"periodo": lab, "metrica": met, **ci_k(x, mix, MEDIA, "mae_mm", blocks_of(x, lab, True))})
        for c in (MEDIA, MIX_FIS, MIX_AHC, HGB, IDW, PMV, AHC):
            f = lambda x: float((x[c] - x.pm).abs().mean())  # noqa: E731
            lev.append({"periodo": lab, "fuente": c, "n_dias": len(d), **{k: v for k, v in lc.metrics(d[c], d.pm).items()
                                                                        if k in ("rmse", "bias", "mae")},
                        "mae_semanal_mm": f(s), "mae_semanal_pct": 100 * f(s) / s.pm.mean(), "n_semanas": len(s),
                        "mae_semanal_abr_sep_mm": f(sa), "mae_semanal_abr_sep_pct": 100 * f(sa) / sa.pm.mean(),
                        "n_semanas_abr_sep": len(sa)})
        per += r81.per_station(d, [MEDIA, MIX_FIS, MIX_AHC, HGB, IDW], "rmse", lab)
    t = pd.DataFrame(rows)
    for lev_ in ("bloques", "estacion_boot", "jackknife"):
        t[f"tost_{lev_}"] = ((t[f"ic90_{lev_}_lo"] > -MARGIN) & (t[f"ic90_{lev_}_hi"] < MARGIN)
                             ).where(t.metrica.str.startswith("RMSE"))
    return t, pd.DataFrame(lev), pd.DataFrame(per), e25_rule(t)


def e25_without():
    """Anadido (no lo pide el JSON, no entra en la regla): mezcla - media sin las filas de IB08 ni IB10."""
    rows = []
    for lab in LABELS:
        d = daily(lab)
        d = d[~d.station_code.isin(["IB08", "IB10"])].reset_index(drop=True)
        rows += [{"periodo": lab, "subconjunto": "sin IB08 ni IB10", **ci_k(d, m, MEDIA, "rmse", blocks_of(d, lab))}
                 for m in (MIX_FIS, MIX_AHC)]
    return pd.DataFrame(rows)


def e25_rule(t):
    out = {}
    x = t[(t.B == MEDIA) & t.metrica.str.startswith("RMSE")].set_index(["periodo", "A"])
    for lab in LABELS:
        r = {m: x.loc[(lab, m)] for m in (MIX_FIS, MIX_AHC)}
        eq = {m: bool(v.tost_bloques) for m, v in r.items()}
        # diferencia = mezcla - media: la media gana si el IC95 queda por encima de 0
        win = {m: bool(v.ic95_bloques_lo > 0) for m, v in r.items()}
        win_st = {m: bool(v.ic95_estacion_boot_lo > 0 and v.ic95_jackknife_lo > 0) for m, v in r.items()}
        if any(eq.values()):
            branch = "1: combinar una correccion del sesgo con la red, no HGB en particular"
        elif all(win.values()) and all(win_st.values()):
            branch = "2: HGB aporta algo frente a las mezclas sencillas"
        else:
            branch = "3: sin diferencia concluyente"
        out[lab] = {"equivalente_TOST_bloques": eq,
                    "equivalente_TOST_boot_estacion": {m: bool(v.tost_estacion_boot) for m, v in r.items()},
                    "equivalente_TOST_jackknife": {m: bool(v.tost_jackknife) for m, v in r.items()},
                    "media_gana_IC95_bloques": win, "media_gana_IC95_por_estacion": win_st, "rama": branch}
    return out


# ===================================================================================== E26
HYP = {"C1": (MEDIA, HGB), "C2": (MEDIA, IDW)}


def e26_variants(d, lab):
    """(tipo, nombre, filas, peso igual). La de tipo 'base' no cuenta como variante."""
    out = [("base", "todas las filas", d, False), ("a", "peso igual por estacion", d, True),
           ("b", "sin IB08", d[d.station_code != "IB08"], False), ("b", "sin IB10", d[d.station_code != "IB10"], False),
           ("b", "sin IB08 ni IB10", d[~d.station_code.isin(["IB08", "IB10"])], False)]
    per = d.date.str[:7] if lab == "2026" else d.date.str[:4]
    out += [("c", f"sin {p}", d[per != p], False) for p in sorted(per.unique())]
    return out


def e26():
    rows = []
    for lab in LABELS:
        d = daily(lab)
        for tipo, name, x, eq in e26_variants(d, lab):
            x = x.reset_index(drop=True)
            for h, (a, b) in HYP.items():
                r = ci_k(x, a, b, "rmse", blocks_of(x, lab), eq)
                rows.append({"periodo": lab, "hipotesis": h, "tipo": tipo, "variante": name, **r,
                             "signo_negativo": r["valor"] < 0, "ic95_bloques_bajo_0": r["ic95_bloques_hi"] < 0,
                             "ic95_estacion_boot_bajo_0": r["ic95_estacion_boot_hi"] < 0,
                             "ic95_jackknife_bajo_0": r["ic95_jackknife_hi"] < 0})
    t = pd.DataFrame(rows)
    out = {}
    for (lab, h), g in t[t.tipo != "base"].groupby(["periodo", "hipotesis"]):
        out[f"{h}|{lab}"] = {"variantes": len(g), "mantienen_signo": int(g.signo_negativo.sum()),
                             "ic95_bloques_bajo_0": int(g.ic95_bloques_bajo_0.sum()),
                             "ic95_boot_estacion_bajo_0": int(g.ic95_estacion_boot_bajo_0.sum()),
                             "ic95_jackknife_bajo_0": int(g.ic95_jackknife_bajo_0.sum()),
                             "valor_min": float(g.valor.min()), "valor_max": float(g.valor.max()),
                             "variante_mas_debil": g.loc[g.valor.idxmax(), "variante"],
                             "alguna_invierte": bool((g.valor >= 0).any())}
    return t, out


# ===================================================================================== E27
def e27():
    rows = []
    for lab in LABELS:
        s = r81.abr_sep_weekly(weekly(lab)).reset_index(drop=True)
        for a, b in HYP.values():
            r = ci_k(s, a, b, "mae_mm", blocks_of(s, lab, True))
            rows.append({"periodo": lab, "subconjunto": "abr-sep", **r, "mae_A_mm": float((s[a] - s.pm).abs().mean()),
                         "mae_B_mm": float((s[b] - s.pm).abs().mean()), "pm_semanal_media_mm": float(s.pm.mean()),
                         "valor_pct_de_pm": 100 * r["valor"] / float(s.pm.mean())})
    return pd.DataFrame(rows)


# ===================================================================================== E31
def ci_mean(v, station, unit_blocks=None):
    """Media con IC 95 %: bootstrap de unidades (o de bloques), bootstrap de estaciones y jackknife (t, k-1 g.l.)."""
    from scipy.stats import t as tdist
    v = np.asarray(v, float)
    _, st = np.unique(np.asarray(station), return_inverse=True)
    bl = np.arange(len(v)) if unit_blocks is None else np.unique(unit_blocks, return_inverse=True)[1]
    out = {"media": float(v.mean())}
    for name, g in (("bloques", bl), ("estacion_boot", st)):
        k = g.max() + 1
        n, t = np.bincount(g, minlength=k).astype(float), np.bincount(g, v, k)
        dr = lc.boot_draws(k)
        m = t[dr].sum(1) / n[dr].sum(1)
        out[f"ic95_{name}_lo"], out[f"ic95_{name}_hi"] = (float(x) for x in np.percentile(m, [2.5, 97.5]))
    k = st.max() + 1
    th = np.array([v[st != i].mean() for i in range(k)])
    se = math.sqrt((k - 1) / k * float(np.sum((th - th.mean()) ** 2)))
    q = float(tdist.ppf(0.975, k - 1))
    out["ic95_jackknife_lo"], out["ic95_jackknife_hi"] = out["media"] - q * se, out["media"] + q * se
    return out


def _filled_days():
    x = B.build_inputs()
    x = x[x.scheme == "F1_loso"][["station_code", "date", "et_rellena", "lluvia_siar_rellena"]].copy()
    x["year"], x["month"] = x.date.str[:4].astype(int), x.date.str[5:7].astype(int)
    crops = B.load_config()[1]
    days = B.dates_between()
    act = dict(zip((d.isoformat() for d in days), B.kc_series(crops["tomate_verano"], days)[1]))
    x["ciclo_tomate"] = x.date.map(act)
    return x


def e31_exclusions(x):
    rows = []
    for (st, y), g in x.groupby(["station_code", "year"]):
        f = g[g.et_rellena]
        rows.append({"station_code": st, "year": y, "dias_anio": len(g), "dias_et0_rellenos": len(f),
                     "abr_sep": int(f.month.between(4, 9).sum()), "jun_ago": int(f.month.between(6, 8).sum()),
                     "ciclo_tomate": int(f.ciclo_tomate.sum()), "dias_lluvia_rellenos": int(g.lluvia_siar_rellena.sum()),
                     "primer_dia": f.date.min() if len(f) else "", "ultimo_dia": f.date.max() if len(f) else "",
                     "meses": " ".join(f"{m}:{n}" for m, n in f.groupby("month").size().items()),
                     "valida": len(f) <= rep05.MAX_MISSING})
    return pd.DataFrame(rows)


def e31_imputed(x, ex):
    x = x.merge(ex[["station_code", "year", "valida"]], on=["station_code", "year"])
    rows = []
    for name, g in (("54 estacion-anios", x), ("48 validos", x[x.valida]), ("6 excluidos", x[~x.valida])):
        for sub, q in (("todo el anio", g), ("abr-sep", g[g.month.between(4, 9)]), ("ciclo del tomate", g[g.ciclo_tomate])):
            rows.append({"conjunto": name, "subconjunto": sub, "dias": len(q), "dias_et0_rellenos": int(q.et_rellena.sum()),
                         "pct_et0": 100 * q.et_rellena.mean(), "dias_lluvia_rellenos": int(q.lluvia_siar_rellena.sum()),
                         "pct_lluvia": 100 * q.lluvia_siar_rellena.mean()})
    return pd.DataFrame(rows)


def e31_weeks():
    """Semanas lunes-domingo enteras dentro del periodo frente a las completas en la cohorte, por estacion."""
    rows = []
    for lab, (a, b) in {"2020-2025": ("2020-01-01", "2025-12-31"), "2026": r35.PERIOD}.items():
        mon = pd.Series([d.strftime("%Y-%m-%d") for d in pd.date_range(a, b, freq="W-MON")
                         if d + pd.Timedelta(days=6) <= pd.Timestamp(b)])
        s = weekly(lab)
        assert set(s.periodo) <= set(mon)
        for sub, m, q in (("todo", mon, s), ("abr-sep", mon[r08.week_month(mon).between(4, 9).to_numpy()],
                                             r81.abr_sep_weekly(s))):
            n = q.groupby("station_code").size().reindex(STATIONS, fill_value=0)
            for st, v in list(n.items()) + [("todas", n.sum())]:
                pos = len(m) * (9 if st == "todas" else 1)
                rows.append({"periodo": lab, "subconjunto": sub, "station_code": st, "semanas_posibles": pos,
                             "semanas_usadas": int(v), "semanas_perdidas": pos - int(v), "pct_perdidas": 100 * (pos - v) / pos})
    return pd.DataFrame(rows)


def units05():
    u = pd.read_csv(r08.UNITS_05)
    return u[u.scheme == "F1_loso"]


def e31_tomato(u):
    """El tomate entre campanias: inicio, fin, dias activos, deficit final y lluvia fuera del ciclo (no entra)."""
    crop = B.load_config()[1]["tomate_verano"]
    days = B.dates_between()
    _, act, ini = B.kc_series(crop, days)
    a = [d for d, k in zip(days, act) if k and d.year == 2021]
    rain = pd.read_csv(B.RAIN_SIAR)
    t = u[(u.crop == "tomate_verano") & (u.rain == "siar") & (u.source == "PM") & (u.dias_fuera_cohorte <= 36)]
    on = {d.isoformat() for d, k in zip(days, act) if k}
    rain = rain[rain.station_code.isin(STATIONS)]
    py = rain.assign(y=rain.date.str[:4], dentro=rain.date.isin(on)).groupby(["station_code", "y", "dentro"]).precip_mm.sum()
    m = py.groupby("dentro").mean()
    out = {"inicio": a[0].isoformat()[5:], "fin": a[-1].isoformat()[5:], "dias_ciclo": len(a),
           "trasplantes_2020_2025": int(sum(ini)), "deficit_al_empezar_mm": 0.0,
           "lluvia_media_en_ciclo_mm": float(m[True]), "lluvia_media_fuera_de_ciclo_mm": float(m[False])}
    for soil, g in t.groupby("soil"):
        out[soil] = {"R_PM_mm": float(g.R.mean()), "Dr_final_medio_mm": float(g.Dr_end.mean()),
                     "Dr_final_max_mm": float(g.Dr_end.max()), "R_menos_I_menos_Dr_final_max": float((g.R - g.I - g.Dr_end).abs().max())}
    return out


def e31_vine(u):
    g = u[(u.crop == "vina") & (u.station_code == "IB05") & (u.rain == "siar") & u.source.isin(["PM", HGB, MEDIA, IDW, AHC])]
    ref = g[g.source == "PM"].set_index(["soil", "year"])
    rows = []
    for x in g.itertuples():
        p = ref.loc[(x.soil, x.year)]
        rows.append({"soil": x.soil, "year": x.year, "source": x.source, "R_mm": x.R, "R_PM_mm": p.R, "dif_mm": x.R - p.R,
                     "e_pct": 100 * (x.R / p.R - 1), "I_mm": x.I, "n_riegos": x.n_riegos, "n_riegos_PM": p.n_riegos,
                     "ETc_mm": x.ETc, "ETc_PM_mm": p.ETc, "percolacion_mm": x.DP, "percolacion_PM_mm": p.DP,
                     "RAW_mm": x.RAW, "dias_fuera_cohorte": x.dias_fuera_cohorte})
    return pd.DataFrame(rows)


def e31_rows_2026():
    p = r35.panel26("archive")
    bad = p[~p.core]
    cols = ["TempMax", "TempMin", "HumedadMax", "HumedadMin", "HumedadMedia", "VelViento", "Radiacion"]
    t = bad[["station_code", "date"]].copy()
    t["entradas_que_faltan"] = [" ".join(c for c in cols if not np.isfinite(r[c])) for _, r in bad[cols].iterrows()]
    t["pm_valida"], t["core"] = bad.target_ok, False
    return t.sort_values(KEY).reset_index(drop=True), len(p)


def e31_counts():
    """70.861 (PM frente a EtPMon, Capitulo-1) y 67.721 (PM valida de las 9 activas, 2004-2025)."""
    x = pd.concat([pd.read_csv(ROOT / f"data/reference/reference_{p}.csv") for p in ("2004_2019", "2020_2025")])
    x["pm"] = x.ET0_PM_FAO56_V1.notna()
    x["par"] = x.pm & x.EtPMon.notna() & x.evaluated_PM.astype(str).str.lower().eq("true")
    x["activa"] = x.station_code.isin(STATIONS)
    per = x.groupby(["station_code", "activa"]).agg(filas=("date", "size"), pm_valida=("pm", "sum"),
                                                   pares_pm_EtPMon=("par", "sum")).reset_index()
    e = (x.ET0_PM_FAO56_V1 - x.EtPMon)
    out = {"pares_todas": int(x.par.sum()), "pm_valida_9_activas": int((x.pm & x.activa).sum()),
           "pares_9_activas": int((x.par & x.activa).sum()),
           "pm_valida_sin_par_9_activas": int((x.pm & ~x.par & x.activa).sum()),
           "pares_estaciones_no_activas": {k: int(v) for k, v in x[x.par & ~x.activa].groupby("station_code").size().items()}}
    for n, m in (("todas", x.par), ("9_activas", x.par & x.activa)):
        out[f"rmse_{n}"], out[f"sesgo_{n}"] = float(np.sqrt((e[m] ** 2).mean())), float(e[m].mean())
    return per, out


def e31():
    x = _filled_days()
    ex = e31_exclusions(x)
    u = units05()
    rows26, n26 = e31_rows_2026()
    per, cnt = e31_counts()
    miss = rows26.entradas_que_faltan.value_counts().to_dict()
    out = {"excluidos": ex[~ex.valida][["station_code", "year", "dias_et0_rellenos", "abr_sep", "jun_ago", "primer_dia",
                                        "ultimo_dia"]].to_dict("records"),
           "tomate": e31_tomato(u), "filas_2026": {"total": n26, "descartadas": len(rows26), "por_entrada_que_falta": miss,
                                                  "por_estacion": rows26.station_code.value_counts().sort_index().to_dict()},
           "recuentos": cnt}
    return {"exclusiones": ex, "imputacion": e31_imputed(x, ex), "semanas": e31_weeks(), "vina_IB05": e31_vine(u),
            "filas_2026": rows26, "recuento_filas": per}, out


# ===================================================================================== E28
def e28():
    d = pd.concat([daily(lab)[["station_code", "date", "pm", HGB]] for lab in LABELS], ignore_index=True)
    d = d[d.date.str[5:7].astype(int) <= 10]
    d["year"], d["e"] = d.date.str[:4].astype(int), d[HGB] - d.pm
    rows = []
    for st in ["todas"] + STATIONS:
        g = d if st == "todas" else d[d.station_code == st]
        for y, q in g.groupby("year"):
            rows.append({"station_code": st, "year": y, "n": len(q), "sesgo": float(q.e.mean()),
                         "sesgo_peso_igual": float(q.groupby("station_code").e.mean().mean())})
    t = pd.DataFrame(rows)
    res = []
    for st, g in t.groupby("station_code", sort=False):
        for c in (["sesgo", "sesgo_peso_igual"] if st == "todas" else ["sesgo"]):
            v = g.set_index("year")[c]
            old = v.loc[2020:2025]
            res.append({"station_code": st, "medida": c, "min_2020_2025": old.min(), "anio_min": int(old.idxmin()),
                        "max_2020_2025": old.max(), "anio_max": int(old.idxmax()), "media_2020_2025": old.mean(),
                        "sesgo_2026": v[2026], "fuera_del_rango": bool(v[2026] < old.min() or v[2026] > old.max())})
    res = pd.DataFrame(res)
    out_ = bool(res[(res.station_code == "todas") & (res.medida == "sesgo")].fuera_del_rango.iloc[0])
    k = res[res.station_code != "todas"]
    return t, res, {"fuera_del_rango_conjunto": out_, "estaciones_fuera_del_rango": int(k.fuera_del_rango.sum()),
                    "cuales": k[k.fuera_del_rango].station_code.tolist(),
                    "lectura": ("se mantiene 'el sesgo cambio en 2026'" if out_ else
                                "el cambio no se distingue de la variacion entre anios")}


# ===================================================================================== E29
def e29():
    u = units05()
    u = u[(u.dias_fuera_cohorte <= rep05.MAX_MISSING) & u.source.isin(["PM", HGB, MEDIA])]
    rows, comp = [], []
    for (crop, soil), g in u.groupby(["crop", "soil"]):
        w = g.pivot_table(index=["station_code", "year"], columns=["rain", "source"], values="R").sort_index()
        st = w.index.get_level_values(0).to_numpy()
        ref = w[("siar", "PM")]
        for et0 in (HGB, MEDIA):
            E = {"solo ET0 (ET0 corregida, lluvia SiAR)": w[("siar", et0)] - ref,
                 "solo lluvia (ET0 SiAR, lluvia Open-Meteo)": w[("om", "PM")] - ref,
                 "las dos (ET0 corregida, lluvia Open-Meteo)": w[("om", et0)] - ref}
            a, b, c = E.values()
            E["interaccion"] = c - a - b
            for name, v in E.items():
                for unit, x in (("mm/anio", v), ("%", 100 * v / ref)):
                    for m, y in (("sesgo", x), ("error absoluto medio", x.abs())):
                        rows.append({"crop": crop, "soil": soil, "et0_corregida": et0, "caso": name, "unidad": unit,
                                     "medida": m, "n": len(y), "R_ref_mm": float(ref.mean()), **ci_mean(y, st)})
            for unit, k in (("mm/anio", 1.0), ("%", 100 / ref)):
                comp.append({"crop": crop, "soil": soil, "et0_corregida": et0, "unidad": unit,
                             "comparacion": "|solo lluvia| - |solo ET0|", "n": len(a), **ci_mean((b.abs() - a.abs()) * k, st),
                             "unidades_con_mas_error_de_lluvia": int((b.abs() > a.abs()).sum()),
                             "unidades_signos_opuestos": int((np.sign(a) * np.sign(b) < 0).sum())})
    return pd.DataFrame(rows), pd.DataFrame(comp)


# ===================================================================================== controles y salida
def controls(t25, t26, t27, t28, t29, o31):
    out = {}
    d = daily("2026")
    bl, nb = r81._blocks_daily(d, "2026")
    x, y = r81.ci_all(d, MEDIA, IDW, "rmse", bl, nb), ci_k(d, MEDIA, IDW, "rmse", bl)
    pairs = (("valor", "valor"), ("ic_bloques_lo", "ic95_bloques_lo"), ("ic_estacion_boot_hi", "ic95_estacion_boot_hi"),
             ("ic_jackknife_hi", "ic95_jackknife_hi"))
    out["motor_igual_que_08_1"] = all(abs(x[a] - y[b]) < 1e-12 for a, b in pairs)
    pc = pd.read_csv(STUDIES / "03_5_confirmacion_2026/results/paired_ci.csv")
    base = t26[(t26.tipo == "base") & (t26.periodo == "2026")].set_index("hipotesis")
    for h in HYP:
        a, b = pc[(pc.scope == "F1") & (pc.hypothesis == h)].iloc[0], base.loc[h]
        out[f"{h}_reproduce_03_5"] = bool(abs(a.delta_rmse - b.valor) < 1e-5 and abs(a.ci95_lo - b.ic95_bloques_lo) < 1e-5
                                          and abs(a.ci95_hi - b.ic95_bloques_hi) < 1e-5)
    e24 = pd.read_csv(STUDIES / "08_2_revision_externa_3/results/e24_mae_semanal_mm.csv")
    e24 = e24[e24.subconjunto == "abr-sep"].set_index(["periodo", "fuente"]).mae_mm_semana
    out["E27_niveles_reproduce_08_2"] = all(abs(r.mae_A_mm - e24[(r.periodo, r.A)]) < 1e-5 and
                                            abs(r.mae_B_mm - e24[(r.periodo, r.B)]) < 1e-5 for r in t27.itertuples())
    e12 = pd.read_csv(STUDIES / "08_1_robustez_2/results/e12_sesgo_anio_estacion.csv")
    e12 = e12[(e12.fuente == HGB) & (e12.anio == 2026)].set_index("station_code").sesgo_mm_dia
    v = t28[t28.year == 2026].set_index("station_code").sesgo
    out["E28_2026_reproduce_08_1"] = all(abs(v[k] - e12[k]) < 1e-5 for k in e12.index)
    ms = pd.read_csv(STUDIES / "05_balance_hidrico/results/metrics_summary.csv")
    ms = ms[(ms.scheme == "F1_loso") & (ms.rain == "siar") & (ms.subset == "validas") & (ms.metric == "R")]
    ms = ms.set_index(["crop", "soil", "source"]).error_abs_medio_pct
    q = t29[t29.caso.str.startswith("solo ET0") & (t29.unidad == "%") & (t29.medida == "error absoluto medio")]
    out["E29_solo_ET0_reproduce_05"] = all(abs(r.media - ms[(r.crop, r.soil, r.et0_corregida)]) < 2e-3 for r in q.itertuples())
    c = o31["recuentos"]
    out["E31_recuentos"] = (c["pares_todas"] == 70861 and c["pm_valida_9_activas"] == 67721 and
                            o31["filas_2026"]["descartadas"] == 72 and len(o31["excluidos"]) == 6)
    return {k: bool(v) for k, v in out.items()}


def main():
    RES.mkdir(parents=True, exist_ok=True)
    w = lambda df, n: df.to_csv(RES / n, index=False, float_format="%.6f", lineterminator="\n")  # noqa: E731
    chk, ok = cohort_check()                                        # antes de E25: si falla, se para
    t25, l25, p25, r25 = e25()
    t26, r26 = e26()
    t27 = e27()
    t31, o31 = e31()
    t28, s28, r28 = e28()
    t29, c29 = e29()
    ctrl = controls(t25, t26, t27, t28, t29, o31)
    if not all(ctrl.values()):
        raise SystemExit(f"control fallido: {ctrl}")
    w(chk, "e25_comprobacion_cohortes.csv")
    w(t25, "e25_mezclas_ic.csv")
    w(l25, "e25_mezclas_metricas.csv")
    w(p25, "e25_mezclas_por_estacion.csv")
    w(e25_without(), "e25_mezclas_sin_ib08_ib10.csv")
    w(t26, "e26_sensibilidad_c1_c2.csv")
    w(t27, "e27_mm_pareados.csv")
    w(t28, "e28_sesgo_ene_oct.csv")
    w(s28, "e28_rango.csv")
    w(t29, "e29_matriz_et0_lluvia.csv")
    w(c29, "e29_lluvia_frente_a_et0.csv")
    for k, v in t31.items():
        w(v, f"e31_{k}.csv")
    interp = {"estudio": "08.3", "tipo": "post hoc, declarado (2026-12-16)",
              "motivo": "revision externa 4, seccion 5 (articulo/REVISION_EXTERNA_4.md)",
              "criterios": "config/thresholds_v8_3.json",
              "no_cambia": "ninguna hipotesis ni ningun veredicto prerregistrado",
              "E25": {"cohortes": ok, "regla": r25}, "E26": r26, "E28": r28, "E31": o31}
    (RES / "interpretation.json").write_text(json.dumps(interp, indent=2, ensure_ascii=False, default=float) + "\n",
                                             encoding="utf-8")
    inputs = ["config/thresholds_v8_3.json", "config/thresholds_v5.json", "data/processed/openmeteo_archive.csv",
              *(str(p.relative_to(ROOT)) for p in (r08.PRED_032, r08.PRED_033, r08.PRED_035, r08.UNITS_05, B.RAIN_SIAR)),
              *(f"data/reference/{a}_{b}.csv" for a in ("reference", "siar_inputs") for b in ("2004_2019", "2020_2025", "2026"))]
    man = {"study": "08.3", "post_hoc": True, "controles": ctrl, "seed": lc.BOOT_SEED, "reps": lc.BOOT_REPS,
           "inputs_sha256": {p: r81.sha256(ROOT / p) for p in inputs},
           "outputs_sha256": {p.name: r81.sha256(p) for p in sorted(RES.glob("*.csv"))},
           "fuentes": "SiAR (MAPA) y Open-Meteo",
           "env": {"python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__}}
    (RES / "run_manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("controles:", ctrl)
    print(json.dumps({"E25": r25, "E26": r26, "E28": r28}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
