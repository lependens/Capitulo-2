"""Estudio 08.4: lo deseable de la revision externa 5, E33 y E34 (POST HOC declarado, 2026-12-20).

Uso (desde la raiz del repo):
    python studies/08_4_revision_externa_5/run.py            # controles, E33 y E34 -> results/

Criterios: config/thresholds_v8_4.json (congelado antes de calcular) y decisiones de implementacion del README.
Nada de aqui cambia una hipotesis ni un veredicto prerregistrado. Solo Baleares (SiAR, MAPA; Open-Meteo), con datos y
predicciones ya guardados: ni descargas ni reajustes.

Codigo importado sin copiar: el 08.3 (que importa el 08.1): series diarias y semanales con las dos mezclas corregidas,
motor de IC `ci_k`, bloques, comprobacion de cohortes, E25, E27 y recuento de semanas. Lo nuevo es MIX_CRUDO
(0,5 Open-Meteo crudo + 0,5 IDW), el peso igual por estacion de abril-septiembre y la lectura de las reglas.
"""
from __future__ import annotations

import importlib.util
import json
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


r83 = _load("estudio08_3_run", STUDIES / "08_3_revision_externa_4/run.py")
r81, r08, lc = r83.r81, r83.r08, r83.lc

THR = json.loads((ROOT / "config/thresholds_v8_4.json").read_text(encoding="utf-8"))
RES = Path(os.environ.get("E084_RES_DIR", HERE / "results"))
HGB, IDW, MEDIA, AHC, PMV, OM = r83.HGB, r83.IDW, r83.MEDIA, r83.AHC, r83.PMV, r81.OM
MIX_FIS, MIX_AHC, MIX_CRUDO = r83.MIX_FIS, r83.MIX_AHC, "MIX_CRUDO"
STATIONS, LABELS = r83.STATIONS, r83.LABELS
MARGIN_PCT = float(THR["comun"]["margen_tost_semanal_pct"])
DIARIO, SEM_MM, SEM_PCT = "RMSE diario (mm/dia)", "MAE semanal (mm/semana)", "MAE semanal (% de la ET0 semanal)"
TODO, ABRSEP = "todo el anio", "abr-sep"
RES083 = STUDIES / "08_3_revision_externa_4/results"


# ===================================================================================== series
def _add(d):
    d = d.copy()
    d[MIX_CRUDO] = 0.5 * d[OM] + 0.5 * d[IDW]
    return d


def daily(lab):
    return _add(r83.daily(lab))


def weekly(lab, sub=TODO):
    s = _add(r83.weekly(lab))
    return s if sub == TODO else r81.abr_sep_weekly(s).reset_index(drop=True)


def in_pct(s, by_station):
    """La misma serie semanal en % de la suma semanal media de PM: con el denominador del conjunto o, para el peso
    igual, con el de cada estacion. El denominador queda fijo en los remuestreos (2.4 de la comunicacion)."""
    s = s.copy()
    cols = ["pm", *SOURCES]
    den = s.groupby("station_code").pm.transform("mean") if by_station else s.pm.mean()
    s[cols] = s[cols].mul(100.0 / den, axis=0)
    return s


SOURCES = [MEDIA, HGB, IDW, MIX_FIS, MIX_AHC, MIX_CRUDO, OM]


# ===================================================================================== E33
E33_PAIRS = ((MIX_CRUDO, IDW), (MIX_CRUDO, MIX_AHC), (MIX_CRUDO, MIX_FIS), (MIX_CRUDO, MEDIA))


def e33():
    """MIX_CRUDO frente a IDW, MIX_AHC, MIX_FIS y MEDIA; MIX_FIS - MIX_AHC en la semana; niveles y sesgo."""
    rows, lev, per = [], [], []
    for lab in LABELS:
        d = daily(lab)
        rows += [{"periodo": lab, "metrica": DIARIO, "subconjunto": TODO,
                  **r83.ci_k(d, a, b, "rmse", r83.blocks_of(d, lab))} for a, b in E33_PAIRS]
        for sub in (TODO, ABRSEP):
            s = weekly(lab, sub)
            bl = r83.blocks_of(s, lab, True)
            for met, x in ((SEM_MM, s), (SEM_PCT, in_pct(s, False))):
                rows += [{"periodo": lab, "metrica": met, "subconjunto": sub, **r83.ci_k(x, a, b, "mae_mm", bl)}
                         for a, b in (*E33_PAIRS, (MIX_FIS, MIX_AHC))]
        for c in SOURCES:
            r = {"periodo": lab, "fuente": c, "n_dias": len(d),
                 **{k: v for k, v in lc.metrics(d[c], d.pm).items() if k in ("rmse", "bias")}}
            for sub, tag in ((TODO, ""), (ABRSEP, "_abr_sep")):
                s = weekly(lab, sub)
                m = float((s[c] - s.pm).abs().mean())
                r.update({f"mae_semanal{tag}_mm": m, f"mae_semanal{tag}_pct": 100 * m / s.pm.mean(), f"n_semanas{tag}": len(s)})
            lev.append(r)
        for st, g in d.groupby("station_code"):
            for c in SOURCES:
                e = g[c] - g.pm
                per.append({"periodo": lab, "station_code": st, "fuente": c, "n": len(g),
                            "rmse": float(np.sqrt((e ** 2).mean())), "sesgo": float(e.mean())})
    return pd.DataFrame(rows), pd.DataFrame(lev), pd.DataFrame(per)


def e33_rule(t):
    """La regla del JSON con los extremos sin redondear. (a) y (b): RMSE diario; mezclas: MAE semanal en %."""
    x = t.set_index(["metrica", "subconjunto", "periodo", "A", "B"]).sort_index()
    g = lambda met, sub, lab, a, b, c: float(x.loc[(met, sub, lab, a, b), c])  # noqa: E731

    def ab(met, sub):
        up = {f"{b}|{lab}": g(met, sub, lab, MIX_CRUDO, b, "ic95_jackknife_lo") > 0 for b in (MIX_AHC, MIX_FIS) for lab in LABELS}
        lo = {lab: g(met, sub, lab, MIX_CRUDO, IDW, "ic95_jackknife_hi") < 0 for lab in LABELS}
        return up, lo
    up, lo = ab(DIARIO, TODO)
    eq = {f"{sub}|{lab}": bool(g(SEM_PCT, sub, lab, MIX_FIS, MIX_AHC, "ic90_jackknife_lo") > -MARGIN_PCT and
                               g(SEM_PCT, sub, lab, MIX_FIS, MIX_AHC, "ic90_jackknife_hi") < MARGIN_PCT)
          for sub in (TODO, ABRSEP) for lab in LABELS}
    nc = "sin diferencia concluyente con la estacion como unidad"
    out = {"a": {"ic95_jackknife_por_encima_de_0": up, "se_cumple": all(up.values()),
                 "lectura": ("corregir la rejilla antes de promediar con la red es necesario: promediar la red con "
                             "Open-Meteo sin corregir pierde la mejora") if all(up.values()) else nc},
           "b": {"ic95_jackknife_por_debajo_de_0": lo, "se_cumple": all(lo.values()),
                 "lectura": ("incluso sin corregir, promediar con la rejilla mejora a la red sola")
                 if all(lo.values()) else nc},
           "mezclas_en_la_semana": {"ic90_jackknife_dentro_de_5_puntos": eq, "se_cumple": all(eq.values()),
                                    "lectura": ("las dos mezclas son equivalentes en la semana" if all(eq.values()) else
                                                "no se puede elegir entre ellas con estos datos")}}
    out["comprobacion_semanal_fuera_de_la_regla"] = {
        sub: dict(zip(("a", "b"), (dict(v) for v in ab(SEM_MM, sub)))) for sub in (TODO, ABRSEP)}
    return out


# ===================================================================================== E34
E34_SOURCES = (MEDIA, HGB, IDW, MIX_FIS, MIX_AHC)
E34_PAIRS = ((MEDIA, HGB), (MEDIA, IDW))


def e34():
    """Abril-septiembre: niveles y contrastes agrupados y con peso igual (media de los 9 valores por estacion)."""
    lev, ci, per = [], [], []
    for lab in LABELS:
        s = weekly(lab, ABRSEP)
        bl = r83.blocks_of(s, lab, True)
        for c in E34_SOURCES:
            q = (s[c] - s.pm).abs().groupby(s.station_code).mean().reindex(STATIONS)
            pm = s.groupby("station_code").pm.mean().reindex(STATIONS)
            m = float((s[c] - s.pm).abs().mean())
            lev.append({"periodo": lab, "fuente": c, "agrupado_mm": m, "agrupado_pct": 100 * m / s.pm.mean(),
                        "peso_igual_mm": float(q.mean()), "peso_igual_pct": float((100 * q / pm).mean())})
            per += [{"periodo": lab, "station_code": st, "fuente": c, "n_semanas": int((s.station_code == st).sum()),
                     "pm_semanal_media_mm": float(pm[st]), "mae_mm": float(q[st]), "mae_pct": float(100 * q[st] / pm[st])}
                    for st in STATIONS]
        for a, b in E34_PAIRS:
            for peso, eq in (("agrupado", False), ("igual por estacion", True)):
                for met, x in ((SEM_MM, s), (SEM_PCT, in_pct(s, eq))):
                    ci.append({"periodo": lab, "metrica": met, "subconjunto": ABRSEP, "peso": peso,
                               **r83.ci_k(x, a, b, "mae_mm", bl, eq)})
    return pd.DataFrame(lev), pd.DataFrame(ci), pd.DataFrame(per)


def e34_rule(ci):
    """Contraste a contraste y periodo a periodo, en mm/semana (los % se dan al lado)."""
    def read(met):
        x = ci[ci.metrica == met].set_index(["periodo", "A", "B", "peso"])
        out = {}
        for lab in LABELS:
            for a, b in E34_PAIRS:
                u, v = x.loc[(lab, a, b, "agrupado")], x.loc[(lab, a, b, "igual por estacion")]
                bu, bv = bool(u.ic95_jackknife_hi < 0), bool(v.ic95_jackknife_hi < 0)
                sg = bool(np.sign(u.valor) != np.sign(v.valor))
                out[f"{a} - {b}|{lab}"] = {"agrupado_bajo_0": bu, "peso_igual_bajo_0": bv, "cambia_signo": sg,
                                           "cambia": sg or bu != bv}
        return out
    r = read(SEM_MM)
    ch = [k for k, v in r.items() if v["cambia"]]
    return {"contrastes": r, "cambian": ch,
            "lectura": ("el articulo lo dice en 3.3 con las dos cifras" if ch else
                        "con el mismo peso por estacion el resultado no cambia"),
            "comprobacion_en_pct_fuera_de_la_regla": [k for k, v in read(SEM_PCT).items() if v["cambia"]]}


def e34_weeks():
    return r83.e31_weeks().replace({"subconjunto": {"todo": TODO}})


# ===================================================================================== controles y salida
def reproduce_e25():
    """Primero de todo: el codigo del 08.3 da las cifras publicadas de E25 (e25_mezclas_ic.csv)."""
    old, new = pd.read_csv(RES083 / "e25_mezclas_ic.csv"), r83.e25()[0]
    k = ["periodo", "metrica", "A", "B"]
    num = [c for c in old.select_dtypes("number").columns]
    assert old[k].equals(new[k].astype(old[k].dtypes.to_dict())), "E25: filas distintas"
    return float((old[num] - new[num].astype(float)).abs().max().max())


def controls(dif25, t33, l33, l34, c34, wk):
    out = {"E25_reproducido_antes_de_calcular": dif25 < 1e-6}
    L = l33.set_index(["periodo", "fuente"])
    o = pd.read_csv(RES083 / "e25_mezclas_metricas.csv")
    out["niveles_reproducen_08_3"] = all(
        abs(L.loc[(r.periodo, r.fuente), a] - getattr(r, b)) < 1e-5 for r in o.itertuples() if r.fuente in SOURCES
        for a, b in (("rmse", "rmse"), ("bias", "bias"), ("mae_semanal_mm", "mae_semanal_mm"),
                     ("mae_semanal_abr_sep_pct", "mae_semanal_abr_sep_pct")))
    e9 = pd.read_csv(STUDIES / "08_1_robustez_2/results/e9_abr_sep_mae_ic.csv")
    e9 = e9[e9.A == OM].set_index("periodo").valor
    out["OM_crudo_es_el_de_la_tabla_1"] = (round(L.loc[("2020-2025", OM), "rmse"], 3) == 0.752 and
                                           round(L.loc[("2026", OM), "rmse"], 3) == 0.638 and
                                           all(abs(L.loc[(p, OM), "mae_semanal_abr_sep_pct"] - e9[p]) < 1e-5 for p in LABELS))
    out["sesgo_MIX_CRUDO_es_la_media_de_los_dos"] = all(
        abs(L.loc[(p, MIX_CRUDO), "bias"] - (L.loc[(p, OM), "bias"] + L.loc[(p, IDW), "bias"]) / 2) < 1e-9 for p in LABELS)
    e27 = pd.read_csv(RES083 / "e27_mm_pareados.csv").set_index(["periodo", "A", "B"])
    q = c34[(c34.peso == "agrupado") & (c34.metrica == SEM_MM)]
    out["E34_agrupado_reproduce_E27"] = len(q) == 4 and all(
        abs(getattr(r, c) - e27.loc[(r.periodo, r.A, r.B), c]) < 1e-5 for r in q.itertuples()
        for c in ("valor", "ic95_bloques_lo", "ic95_bloques_hi", "ic95_jackknife_lo", "ic95_jackknife_hi"))
    v = l34.set_index(["periodo", "fuente"])
    out["peso_igual_es_la_media_de_las_9"] = all(
        abs(r.valor - (v.loc[(r.periodo, r.A), c] - v.loc[(r.periodo, r.B), c])) < 1e-9 for m, c in
        ((SEM_MM, "peso_igual_mm"), (SEM_PCT, "peso_igual_pct"))
        for r in c34[(c34.peso != "agrupado") & (c34.metrica == m)].itertuples())
    w = pd.read_csv(RES083 / "e31_semanas.csv")
    out["semanas_reproducen_E31"] = bool(np.array_equal(w[["semanas_posibles", "semanas_usadas"]], wk[["semanas_posibles", "semanas_usadas"]]))
    return {k: bool(x) for k, x in out.items()}


def fmt(df):
    """Los extremos de los IC, con 4 decimales; la regla ya se ha aplicado sin redondear."""
    df = df.copy()
    for c in df.columns:
        if c.startswith("ic9"):
            df[c] = df[c].map("{:.4f}".format)
    return df


def main():
    RES.mkdir(parents=True, exist_ok=True)
    dif25 = reproduce_e25()
    if not dif25 < 1e-6:
        raise SystemExit(f"E25 del 08.3 no se reproduce (diferencia maxima {dif25})")
    _, coh = r83.cohort_check()
    t33, l33, p33 = e33()
    l34, c34, p34 = e34()
    wk = e34_weeks()
    ctrl = controls(dif25, t33, l33, l34, c34, wk)
    if not all(ctrl.values()):
        raise SystemExit(f"control fallido: {ctrl}")
    rule33, rule34 = e33_rule(t33), e34_rule(c34)
    for df, n in ((t33, "e33_mezcla_cruda_ic"), (l33, "e33_metricas"), (p33, "e33_por_estacion"), (c34, "e34_contrastes_ic"),
                  (l34, "e34_peso_igual"), (p34, "e34_por_estacion"), (wk, "e34_semanas")):
        fmt(df).to_csv(RES / f"{n}.csv", index=False, float_format="%.6f", lineterminator="\n")
    interp = {"estudio": "08.4", "tipo": "post hoc, declarado (2026-12-20)",
              "motivo": "revision externa 5, seccion 5 (articulo/REVISION_EXTERNA_5.md)",
              "criterios": "config/thresholds_v8_4.json",
              "no_cambia": "ninguna hipotesis ni ningun veredicto prerregistrado",
              "ic_de_la_regla": "jackknife de estacion, t con 8 g.l., extremos sin redondear", "cohortes": coh,
              "E33": {"regla": THR["E33_mezcla_con_rejilla_cruda"]["regla"], **rule33},
              "E34": {"regla": THR["E34_peso_igual_y_semanas"]["regla"], **rule34}}
    (RES / "interpretation.json").write_text(json.dumps(interp, indent=2, ensure_ascii=False, default=float) + "\n",
                                             encoding="utf-8")
    inputs = [*json.loads((RES083 / "run_manifest.json").read_text(encoding="utf-8"))["inputs_sha256"],
              "config/thresholds_v8_4.json", *(str(p.relative_to(ROOT)) for p in sorted((r81.CELLS).glob("*.json.gz"))),
              *(str((RES083 / n).relative_to(ROOT)) for n in ("e25_mezclas_ic.csv", "e25_mezclas_metricas.csv",
                                                              "e27_mm_pareados.csv", "e31_semanas.csv")),
              "studies/08_1_robustez_2/results/e9_abr_sep_mae_ic.csv"]
    man = {"study": "08.4", "post_hoc": True, "controles": ctrl, "E25_diferencia_maxima": dif25,
           "seed": lc.BOOT_SEED, "reps": lc.BOOT_REPS,
           "inputs_sha256": {p: r81.sha256(ROOT / p) for p in inputs},
           "outputs_sha256": {p.name: r81.sha256(p) for p in sorted(RES.glob("*.csv"))},
           "fuentes": "SiAR (MAPA) y Open-Meteo",
           "env": {"python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__}}
    (RES / "run_manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("controles:", ctrl)
    print(json.dumps({"E33": rule33, "E34": rule34}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
