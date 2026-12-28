"""Estudio 05.3: fuentes de lluvia, error semanal, bootstrap, riego y regla (config/thresholds_v5_3.json).

No lee ficheros: recibe tablas dia x estacion (las prepara run.py). Importa sin copiar la IDW del 05.1, la suma semanal
del 05.2 y el balance del 05. Los detalles C1-C9 que el JSON no fija estan en el README («Calculo»), escritos antes de
comparar ninguna fuente con la lluvia real de la peninsula.
"""

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        sys.modules[name] = mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    return sys.modules[name]


R52 = _load("run_052_para_053", ROOT / "studies/05_2_lluvia_sin_estacion/run.py")
L, B, R05 = R52.L, R52.B, R52.R05        # IDW del 05.1; balance y bootstrap (semilla y replicas) del 05
CFG = json.loads((ROOT / "config/thresholds_v5_3.json").read_text(encoding="utf-8"))

COMUNES = ["R0", "R2", "R4"]             # las tres fuentes que deben tener los 7 dias
FUENTES = COMUNES + ["R4_lunes"]
RADIO_KM, EXCL_KM = 50.0, 2.0
MEJORA_MIN_MM, MEJORA_MIN_PTS, MIN_CULTIVOS = 1.0, 2.0, 4
SUELO, MAX_SIN_VERDAD, MAX_RELLENOS = R52.SOIL, R05.MAX_MISSING, R52.MAX_FILLED   # 36 y 18 dias, los del 05 y el 05.2
TEST, Y2026 = (2020, 2025), (2026, 2026)
RELEVO = {"R0": ["R2", "R4"], "R2": ["R0"], "R4": ["R2", "R0"], "R4_lunes": ["R2", "R0"]}   # solo en el balance


# ------------------------------------------------------------------------------------------- fuentes
def permitidos(p, pos, propia=None, radio=RADIO_KM):
    """{pluviometro: km} sin el propio ni los que estan a menos de 2 km, hasta `radio` (None = sin limite)."""
    km = {c: L.haversine(p, q) for c, q in pos.items() if c != propia}
    return {c: x for c, x in km.items() if x >= EXCL_KM and (radio is None or x <= radio)}


def _idw(p, tabla, pos, codigos):
    if not codigos:
        return np.full(len(tabla), np.nan)
    return L.idw_series(p, {c: tabla[c].to_numpy() for c in codigos}, pos)


def fuentes(ev, siar, spos, aem, apos, om, radio=RADIO_KM):
    """Tabla larga (station_code, date, verdad, R0, R2, R4, R4_lunes) y, por estacion, km al pluviometro mas cercano.

    La estacion evaluada no entra en R2 ni en R4. R4_lunes: R4 de lunes a jueves y R2 de viernes a domingo."""
    assert not set(siar) & set(aem), "codigos repetidos entre SIAR y AEMET"
    todo, tpos = pd.concat([siar, aem], axis=1), {**spos, **apos}
    entre_semana = pd.to_datetime(siar.index).weekday < 4
    fr, km = [], {}
    for s, p in ev.items():
        k2 = permitidos(p, {c: spos[c] for c in siar}, s, radio)
        k4 = {**k2, **permitidos(p, {c: apos[c] for c in aem}, None, radio)}
        r2, r4 = _idw(p, siar, spos, k2), _idw(p, todo, tpos, k4)
        fr.append(pd.DataFrame({"station_code": s, "date": siar.index, "verdad": siar[s].to_numpy(),
                                "R0": om[s].to_numpy(), "R2": r2, "R4": r4, "R4_lunes": np.where(entre_semana, r4, r2)}))
        km[s] = min((x for c, x in k4.items() if todo[c].notna().any()), default=np.nan)
    return pd.concat(fr, ignore_index=True), km


# ------------------------------------------------------------------------------------------- semanas
def semanas(d):
    """Semanas lunes-domingo con los 7 dias de verdad y de las tres fuentes. El anio es el del lunes, como en el 05.2."""
    w = R52.weekly(d.assign(en_cohorte=True), FUENTES)
    return w.dropna(subset=COMUNES).reset_index(drop=True)


def periodo(w, anios):
    return w[w.year.between(*anios)]


def tabla(w, fuentes=FUENTES):
    """Error semanal con el mismo peso por estacion (media de las medias de cada estacion)."""
    rows = []
    for f in fuentes:
        e = w[f] - w.verdad
        g = pd.DataFrame({"s": w.station_code, "a": e.abs(), "c": e ** 2, "e": e, "v": w.verdad}).groupby("s").mean().mean()
        rows.append({"fuente": f, "n_semanas": len(w), "n_estaciones": w.station_code.nunique(), "mae": g.a,
                     "rmse": float(np.sqrt(g.c)), "sesgo": g.e, "sesgo_pct": 100 * g.e / g.v if g.v else np.nan,
                     "lluvia_media": g.v, "mae_sin_ponderar": float(e.abs().mean())})
    return pd.DataFrame(rows)


def desgloses(w, comunidad, km):
    """Tabla por periodo y, en 2020-2025, por comunidad, anio, distancia y semanas de mas de 30 mm."""
    t = periodo(w, TEST)
    banda = pd.cut(t.station_code.map(km), [0, 10, 20, np.inf], right=False, labels=["<10 km", "10-20 km", ">20 km"])
    banda = banda.astype(str).where(t.station_code.map(km) != 20, "10-20 km")   # 20 km justos: banda 10-20
    partes = [("periodo", "2020-2025", t), ("periodo", "2026", periodo(w, Y2026)),
              ("semanas", "> 30 mm", t[t.verdad > 30]), ("semanas", "<= 30 mm", t[t.verdad <= 30])]
    for por, clave in (("comunidad", t.station_code.map(comunidad)), ("anio", t.year), ("distancia", banda)):
        partes += [(por, str(k), g) for k, g in t.groupby(clave)]
    return pd.concat([tabla(g).assign(por=por, grupo=k) for por, k, g in partes if len(g)], ignore_index=True)


def dias_de_lluvia(d, anios=TEST, umbral=1.0):
    """Acierto de los dias de >= 1 mm. R4 mezcla dias de 00 a 24 h y de 07 a 07 h: orientativo."""
    x = d[d.date.str[:4].astype(int).between(*anios)].dropna(subset=["verdad"] + COMUNES)
    obs, rows = x.verdad >= umbral, []
    for f in COMUNES:
        est = x[f] >= umbral
        rows.append({"fuente": f, "n_dias": len(x), "dias_con_lluvia": int(obs.sum()),
                     "aciertos_pct": 100 * float((obs & est).sum() / max(1, obs.sum())),
                     "falsas_alarmas_pct": 100 * float((~obs & est).sum() / max(1, est.sum()))})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------- bootstrap
def _ic(x):
    lo, hi = np.percentile(x, [2.5, 97.5])
    return [float(lo), float(hi)]


def boot_estaciones(delta):
    """IC 95 % remuestreando estaciones enteras. delta: diferencia de MAE de cada estacion."""
    return _ic(np.asarray(delta)[R05.boot_idx(len(delta))].mean(1))


def boot_jerarquico(suma, n):
    """IC 95 % remuestreando estaciones y, dentro de cada una, sus anios. suma, n: matrices estacion x anio (n = 0: sin datos)."""
    suma, n = np.asarray(suma, float), np.asarray(n, float)
    orden = np.argsort(n == 0, axis=1, kind="stable")          # los anios con datos, primero
    suma, n = np.take_along_axis(suma, orden, 1), np.take_along_axis(n, orden, 1)
    k = (n > 0).sum(1)
    rng, S, Y = np.random.default_rng(R05.SEED), *n.shape
    out = np.empty(R05.NBOOT)
    for r in range(R05.NBOOT):
        s = rng.integers(0, S, S)
        y = np.floor(rng.random((S, Y)) * k[s][:, None]).astype(int)
        usa = np.arange(Y) < k[s][:, None]
        out[r] = ((suma[s[:, None], y] * usa).sum(1) / (n[s[:, None], y] * usa).sum(1)).mean()
    return _ic(out)


def comparar(w, a, b):
    """a - b en MAE semanal (negativo = a falla menos), con los dos IC y el signo de cada anio."""
    x = pd.DataFrame({"s": w.station_code, "y": w.year, "d": (w[a] - w.verdad).abs() - (w[b] - w.verdad).abs()})
    por_est = x.groupby("s").d.mean()
    g = x.groupby(["s", "y"]).d.agg(["sum", "size"]).unstack(fill_value=0)
    anual = x.groupby(["y", "s"]).d.mean().groupby("y").mean()
    out = {"a": a, "b": b, "n_semanas": len(w), "n_estaciones": len(por_est), "delta": float(por_est.mean()),
           "ic95_estaciones": boot_estaciones(por_est.to_numpy()), "ic95_jerarquico": boot_jerarquico(g["sum"], g["size"]),
           "estaciones_donde_mejora": int((por_est < 0).sum()), "delta_por_anio": {int(k): float(v) for k, v in anual.items()},
           "anios_con_el_mismo_signo": int((np.sign(anual) == np.sign(por_est.mean())).sum())}
    lo1, hi1, lo2, hi2 = *out["ic95_estaciones"], *out["ic95_jerarquico"]
    out["solido"] = bool(max(hi1, hi2) < 0 or min(lo1, lo2) > 0)
    return out


# --------------------------------------------------------------------------------- hipotesis y regla
def hipotesis(w):
    """H53_1, H53_2 y H53_2b en 2020-2025."""
    t, out = periodo(w, TEST), {}
    for h, a, b, minimo in (("H53_1", "R4", "R0", MEJORA_MIN_MM), ("H53_2", "R4", "R2", 0.0), ("H53_2b", "R2", "R0", MEJORA_MIN_MM)):
        c = comparar(t, a, b)
        ok = max(c["ic95_estaciones"][1], c["ic95_jerarquico"][1]) < 0 and -c["delta"] >= minimo
        out[h] = {**c, "mejora_minima": minimo, "cumple": bool(ok)}
    return out


def regla(h, por_comunidad):
    """interpretation_rule literal. por_comunidad: {comunidad: {fuente: MAE}}, estimaciones de 2020-2025."""
    h1, h2, h2b = (h[k]["cumple"] for k in ("H53_1", "H53_2", "H53_2b"))
    avisos = []
    if h1 and h2:
        punto, elegida = 1, "R4"
    elif not h2 and h2b:
        punto, elegida = 2, "R2"
    else:
        punto, elegida = 3, "R0"
        if h1:
            avisos.append("H53_1 se cumple sin H53_2 ni H53_2b: el JSON no lo contempla; se aplica «en otro caso» del README")
    por = {c: elegida if elegida == "R0" or m[elegida] < m["R0"] else "R0" for c, m in por_comunidad.items()}
    return {"punto": punto, "fuente_elegida": elegida, "texto": CFG["interpretation_rule"][punto - 1],
            "por_comunidad": por, "avisos": avisos}


# --------------------------------------------------------------------------------------------- riego
def rellenar(serie, relevos):
    for r in relevos:
        serie = serie.fillna(r)
    return serie


def riego(d, et0, siar, spos):
    """Riego neto anual (R) por estacion, anio, cultivo y lluvia, con la misma ET0 en todas. e = R / R_ref - 1.

    Los dias sin verdad, todas las lluvias llevan la del pluviometro SIAR mas cercano con dato; los huecos de ET0, la PM
    de la estacion mas cercana. 2020-2025 es un balance seguido; 2026 empieza a capacidad de campo."""
    _, cultivos, suelos = B.load_config()
    agua, rows = suelos[SUELO]["agua_disponible_mm_por_m"], []
    for s, g in d.groupby("station_code"):
        g = g.set_index("date")
        cerca = sorted((c for c in siar if c != s), key=lambda c: L.haversine(spos[s], spos[c]))
        ref = B._fill_nearest(siar.assign(**{s: g.verdad}), s, cerca).fillna(0.0)
        pm = B._fill_nearest(et0, s, [c for c in cerca if c in et0])
        assert pm.notna().all(), f"{s}: dias sin ET0 en ninguna estacion"
        sin = g.verdad.isna()
        lluvias, huecos = {"ref": ref}, {}
        for f in FUENTES:
            huecos[f] = g[f].isna() & ~sin
            x = rellenar(g[f], [g[r] for r in RELEVO[f]]).where(~sin, ref)
            assert x.notna().all(), f"{s} {f}: dias sin lluvia de ninguna fuente"
            lluvias[f] = x
        for a, b in (("2020-01-01", "2025-12-31"), ("2026-01-01", R52.END)):
            dias = B.dates_between(date.fromisoformat(a), date.fromisoformat(b))
            ix, anio = slice(a, b), pd.Series([x.year for x in dias])
            cuenta = lambda m: m.loc[ix].reset_index(drop=True).groupby(anio).sum()  # noqa: E731
            n_sin, n_pm, n_h = cuenta(sin), cuenta(et0[s].isna()), {f: cuenta(m) for f, m in huecos.items()}
            for cn, c in cultivos.items():
                kc, act, ini = B.kc_series(c, dias)
                taw = agua * c["Zr_m"]
                R = {f: B.annual(dias, B.water_balance(pm.loc[ix].tolist(), p.loc[ix].tolist(), kc, act, ini, taw, c["p"] * taw), act)
                     for f, p in lluvias.items()}
                for f in FUENTES:
                    for y, r in R[f].items():
                        rows.append({"station_code": s, "year": y, "crop": cn, "fuente": f, "R": r["R"], "R_ref": R["ref"][y]["R"],
                                     "dias_sin_verdad": int(n_sin[y]), "dias_sin_et0": int(n_pm[y]), "dias_rellenos": int(n_h[f][y])})
    u = pd.DataFrame(rows)
    u["valida"] = (u[["dias_sin_verdad", "dias_sin_et0"]].max(axis=1) <= MAX_SIN_VERDAD) & (u.dias_rellenos <= MAX_RELLENOS) & (u.R_ref > 0)
    u["e"] = (u.R / u.R_ref - 1).where(u.R_ref > 0)
    return u


def comparar_riego(u, a, b, anios=TEST):
    """Puntos de error de riego que gana a frente a b (positivo = a mejor), en las unidades estacion-anio validas para las dos."""
    x, rows = u[u.year.between(*anios) & u.valida], []
    for cn, g in x.groupby("crop"):
        k = (100 * g.pivot(index=["station_code", "year"], columns="fuente", values="e").reindex(columns=[a, b]).abs()).dropna()
        if k.empty:
            continue
        q = (k[b] - k[a]).groupby("station_code").agg(["sum", "size"]).to_numpy(float)
        i = R05.boot_idx(len(q))
        ic = _ic(q[:, 0][i].sum(1) / q[:, 1][i].sum(1))
        rows.append({"crop": cn, "a": a, "b": b, "n_unidades": len(k), "n_estaciones": len(q), "error_pct_a": k[a].mean(),
                     "error_pct_b": k[b].mean(), "mejora_puntos": (k[b] - k[a]).mean(), "ic_lo": ic[0], "ic_hi": ic[1]})
    return pd.DataFrame(rows)


def h53_3(cr):
    n = int((cr.mejora_puntos >= MEJORA_MIN_PTS).sum())
    return {"mejora_puntos_por_cultivo": {r.crop: float(r.mejora_puntos) for r in cr.itertuples()},
            "ic95": {r.crop: [float(r.ic_lo), float(r.ic_hi)] for r in cr.itertuples()},
            "cultivos_con_mejora_de_2_puntos": n, "cumple": bool(n >= MIN_CULTIVOS)}
