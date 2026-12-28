"""Datos INVENTADOS con la misma forma que los del estudio 05.3, para probar el calculo sin mirar la lluvia real.

Lo unico real son los codigos y las posiciones de estaciones y pluviometros. La lluvia es una suma de tormentas al azar:
cada pluviometro ve la lluvia verdadera de su sitio con su propio error, y Open-Meteo, con el suyo.
"""

import importlib.util
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent

def _load(nombre):
    """Modulo de esta carpeta con nombre propio: otros estudios tambien tienen un datos.py."""
    clave = f"{nombre}_del_053"
    if clave not in sys.modules:
        spec = importlib.util.spec_from_file_location(clave, HERE / f"{nombre}.py")
        sys.modules[clave] = mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    return sys.modules[clave]


D = _load("datos")
sys.path.insert(0, str(D.ROOT / "src"))
from openmeteo_et0 import store  # noqa: E402

# (error SIAR, error AEMET, error Open-Meteo, factor Open-Meteo): desviacion tipica del error multiplicativo (log)
ESCENARIOS = {
    "gana_R4": dict(siar=0.15, aemet=0.15, om=0.9, factor=1.3),
    "gana_R2": dict(siar=0.10, aemet=2.0, om=0.9, factor=1.3),
    "gana_OM": dict(siar=0.9, aemet=0.9, om=0.02, factor=1.0, propia=0.02),
    "OM_solo_en_Extremadura": dict(siar=0.15, aemet=0.15, om=0.9, factor=1.3, om_extremadura=0.0),
}


def lluvia_verdadera(rng, pos, dias, n_tormentas=60, alcance_km=35.0):
    """mm por dia y sitio: tormentas gaussianas en los dias de lluvia (1 de cada 4), mas un fondo comun."""
    xy = np.array([((lo + 5.0) * 88.0, (la - 38.0) * 111.0) for la, lo in pos.values()])
    c = np.column_stack([rng.uniform(xy[:, 0].min(), xy[:, 0].max(), n_tormentas), rng.uniform(xy[:, 1].min(), xy[:, 1].max(), n_tormentas)])
    peso = np.exp(-((xy[:, None] - c[None]) ** 2).sum(2) / (2 * alcance_km ** 2))
    fuerza = rng.gamma(0.4, 12.0, (dias, n_tormentas)) * (rng.random((dias, 1)) < 0.25)
    return fuerza @ peso.T


def escribir(carpeta, escenario, n_est=126, semilla=7):
    """Escribe en `carpeta` estaciones, SIAR, AEMET, crudos de Open-Meteo y ET0. La primera estacion marca 0
    en su mes mas lluvioso (pluviometro atascado): devuelve (estacion, mes), que la limpieza debe quitar."""
    e, rng, out = ESCENARIOS[escenario], np.random.default_rng(semilla), Path(carpeta)
    if out.exists():
        shutil.rmtree(out)
    (out / "aemet").mkdir(parents=True)
    cal = D.calendario()
    ev = pd.read_csv(D.EVALUADAS)
    ev = ev.iloc[np.linspace(0, len(ev) - 1, n_est).round().astype(int)]
    ev.to_csv(out / "estaciones.csv", index=False)
    ev = ev.set_index("station_code")
    spos, _ = D.catalogo_siar()
    con_fichero = json.loads((D.DATA / "siar_lluvia.manifest.json").read_text(encoding="utf-8"))["source_sha256"]
    spos = {c: spos[c] for c in sorted(f.split("_")[0] for f in con_fichero)}
    inv, apos = D.inventario_aemet()
    pos = {**spos, **apos}
    real = pd.DataFrame(lluvia_verdadera(rng, pos, len(cal)), index=cal, columns=list(pos))

    def medir(cols, sigma, huecos=0.03):
        m = real[cols] * np.exp(rng.normal(0, sigma, (len(cal), len(cols))) - np.square(sigma) / 2)
        m = m.where(m >= 0.05, 0.0).round(1)
        return m.mask(rng.random(m.shape) < huecos)

    # «propia»: error de la estacion evaluada; si es menor que el de la red, los vecinos la representan mal
    siar = medir(list(spos), np.array([e.get("propia", e["siar"]) if c in ev.index else e["siar"] for c in spos]))
    mes = siar.index.str[:7]
    atascado = ev.index[0], real[ev.index[0]].groupby(mes).sum().idxmax()
    ese = mes == atascado[1]
    siar.loc[ese] = medir(list(spos), 0.1, huecos=0.0)[ese]     # las vecinas, con el mes completo
    siar.loc[ese, atascado[0]] = 0.0
    t = siar.stack().rename("precip_mm").rename_axis(["date", "station_code"]).reset_index()
    t.dropna()[["station_code", "date", "precip_mm"]].sort_values(["station_code", "date"]).to_csv(out / "siar_lluvia.csv.gz", index=False)

    shutil.copy(D.AEMET / "inventario.json", out / "aemet/inventario.json")
    a = medir(list(apos), e["aemet"]).stack(future_stack=True).rename("mm").rename_axis(["fecha", "indicativo"]).reset_index()
    a["prec"] = a.mm.map(lambda v: "" if v != v else f"{v:.1f}".replace(".", ","))
    z = rng.random(len(a))
    a.loc[z < 0.004, "prec"] = "Acum"
    a.loc[(a.mm == 0) & (z > 0.99), "prec"] = "Ip"
    for y, g in a.sort_values(["indicativo", "fecha"]).groupby(a.fecha.str[:4]):
        g[["indicativo", "fecha", "prec"]].to_csv(out / f"aemet/prec_{y}.csv.gz", index=False)

    dias = pd.to_datetime(cal).dayofyear.to_numpy()
    et0, ahora = [], datetime(2027, 1, 1, tzinfo=timezone.utc)
    for c, r in ev.iterrows():
        s = e.get("om_extremadura", e["om"]) if r.region == "Extremadura" else e["om"]
        f = 1.0 if s == 0 else e["factor"]
        om = (siar[c].fillna(real[c]) if s == 0 else real[c]) * f * np.exp(rng.normal(0, s, len(cal)) - s ** 2 / 2)
        for y, g in om.round(1).groupby(cal.str[:4]):
            body = json.dumps({"elevation": 0.0, "daily": {"time": list(g.index), "precipitation_sum": g.tolist()}}).encode()
            store.save_raw("archive_lluvia", c, f"{g.index[0]}_{g.index[-1]}", "inventado", body, out / "raw_om", now=ahora)
        v = 3.3 - 2.4 * np.cos(2 * np.pi * (dias - 10) / 365.25) + rng.normal(0, 0.4, len(cal))
        et0.append(pd.DataFrame({"station_code": c, "date": cal, "et0_pm": np.clip(v, 0.2, None).round(4)}))
    pd.concat(et0).to_csv(out / "et0_pm.csv.gz", index=False)
    return atascado
