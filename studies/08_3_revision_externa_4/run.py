"""Estudio 08.3: analisis pedidos por la revision externa 4 (POST HOC declarado, 2026-12-16).

Uso (desde la raiz del repo):
    python studies/08_3_revision_externa_4/run.py            # todo -> results/
    python studies/08_3_revision_externa_4/run.py E25        # solo un analisis (imprime, no escribe el manifiesto)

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
    """(tipo, nombre, filas, peso igual). Las dos primeras de 'base' no cuentan como variante."""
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


def show(df, cols=None):
    with pd.option_context("display.width", 250, "display.max_columns", 50, "display.max_rows", 200,
                           "display.float_format", lambda v: f"{v:.4f}"):
        print((df[cols] if cols else df).to_string(index=False))


if __name__ == "__main__":
    if "E26" in sys.argv:
        t, r = e26()
        show(t, ["periodo", "hipotesis", "tipo", "variante", "n", "n_estaciones", "n_bloques", "valor", "ic95_bloques_lo",
                 "ic95_bloques_hi", "ic95_estacion_boot_lo", "ic95_estacion_boot_hi", "ic95_jackknife_lo",
                 "ic95_jackknife_hi", "estaciones_gana_A"])
        print(json.dumps(r, indent=1))
    if "E27" in sys.argv:
        show(e27().T.reset_index())
