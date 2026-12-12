"""Prototipo web, peninsula (experimental): lo que necesita servir M* del 06.1 en Andalucia y Extremadura.

Encargo del director (2026-12-11):
- Rejilla: M* completo (studies/06_1_limpieza_hgb/modelo/m_estrella.joblib), sin copiarlo; aqui solo se comprueba.
- Marcador: en cada estacion, el modelo entrenado SIN SU GRUPO. 10 grupos fijos (KMeans sobre las coordenadas,
  semilla 20261201) de las 126 estaciones del pool limpio del 06.1 (sin J01); mismas entradas, filas e
  hiperparametros que M* (run061.train_rows). 10 modelos, cada uno con su SHA256.
- Prevision: Open-Meteo x AHC mensual de la peninsula (03.2 lc.ahc_by_station / mean_coefs) con el pool limpio,
  2017-2019 (el periodo de M*).
- Dominio: rango de altitud de las 126 estaciones de entrenamiento y las que quedan por encima de 800 m.
Se comprueba antes que el codigo del 06.1 reproduce M* (predicciones identicas).

    python prototipo_web/modelo_peninsula/entrenar.py   -> grupos/*.joblib + ficha.json
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MSTAR = ROOT / "studies/06_1_limpieza_hgb/modelo"
SEMILLA = 20261201
N_GRUPOS = 10


def _load(key, path):
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    import joblib
    import numpy as np
    import sklearn
    from sklearn.cluster import KMeans
    from sklearn.ensemble import HistGradientBoostingRegressor

    R = _load("estudio06_1_run", ROOT / "studies/06_1_limpieza_hgb/run061.py")
    fstar = json.loads((MSTAR / "ficha.json").read_text(encoding="utf-8"))
    star, pool = fstar["modelo"], sorted(R.clean_pool())
    assert sha(MSTAR / "m_estrella.joblib") == fstar["sha256"], "SHA256 de M* distinto de su ficha"
    assert pool == sorted(fstar["entrenamiento"]["estaciones"]), "pool distinto del de M*"

    def fit(train):
        tr, X = R.train_rows(star, train)
        m = HistGradientBoostingRegressor(max_iter=500, early_stopping=False, random_state=0, **R.PARAMS)
        return m.fit(X, tr.ET0_PM_FAO56_V1.to_numpy()), tr, X

    # 1) reproducir M*
    full, tr, X = fit(pool)
    mstar = joblib.load(MSTAR / "m_estrella.joblib")
    dif = float(np.abs(full.predict(X) - mstar.predict(X)).max())
    assert dif == 0.0, f"no se reproduce M* (dif {dif})"

    # 2) grupos y modelos sin su grupo
    st = R.r06.stations().loc[pool]
    coords = st[["latitude_deg", "longitude_deg_derived"]].to_numpy(float)
    km = KMeans(n_clusters=N_GRUPOS, random_state=SEMILLA, n_init=10).fit(coords)
    grupo = {s: int(g) for s, g in zip(pool, km.labels_)}
    out = HERE / "grupos"
    out.mkdir(exist_ok=True)
    modelos = {}
    for g in range(N_GRUPOS):
        train = [s for s in pool if grupo[s] != g]
        m, trg, _ = fit(train)
        p = out / f"sin_grupo_{g}.joblib"
        joblib.dump(m, p, compress=3)
        modelos[str(g)] = {"fichero": p.relative_to(ROOT).as_posix(), "sha256": sha(p), "filas": int(len(trg)),
                           "estaciones_fuera": sorted(s for s in pool if grupo[s] == g)}
        print(g, len(train), len(trg))

    # 3) AHC mensual de la peninsula (pool limpio, 2017-2019)
    lc = R.lc
    dev = tr.copy()
    dev["month"] = dev.date.str[5:7].astype(int)
    dev = dev[np.isfinite(dev.et0_om_mm.to_numpy(float))]
    ahc = {int(k): round(v, 5) for k, v in lc.mean_coefs(lc.ahc_by_station(dev, "et0_om_mm", "monthly"), pool).items()}

    # 4) dominio
    alt = st.altitude_m.astype(float)
    ficha = {
        "que": "Peninsula (experimental): M* del 06.1 para la rejilla; 10 modelos sin su grupo para el marcador; AHC",
        "creado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "m_estrella": {"fichero": (MSTAR / "m_estrella.joblib").relative_to(ROOT).as_posix(), "sha256": fstar["sha256"],
                       "modelo": star, "entradas": fstar["entradas"], "reproducido": "predicciones identicas (dif 0,0)"},
        "hiperparametros": fstar["hiperparametros"], "entrenamiento": fstar["entrenamiento"]["periodo"],
        "grupos": {"metodo": f"KMeans(n_clusters={N_GRUPOS}, random_state={SEMILLA}, n_init=10) sobre (latitud, longitud)",
                   "por_estacion": grupo},
        "modelos_sin_grupo": modelos,
        "ahc_mensual": {"valores": ahc, "como": "media entre estaciones del coeficiente mensual sum(x*y)/sum(x^2) "
                                                "(lc.ahc_by_station + mean_coefs) con el pool limpio, 2017-2019"},
        "dominio": {"altitud_min_m": float(alt.min()), "altitud_max_m": float(alt.max()),
                    "estaciones_sobre_800_m": sorted(alt[alt > 800].index.tolist()),
                    "radio_comprobado_km": 100,
                    "regla": "verde dentro del rango; >800 m con nota de pocas estaciones; amarillo por encima del "
                             "maximo y a mas de 100 km de cualquier estacion; naranja < 4 m"},
        "estaciones": {s: {"lat": float(st.loc[s, "latitude_deg"]), "lon": float(st.loc[s, "longitude_deg_derived"]),
                           "alt": float(st.loc[s, "altitude_m"]), "nombre": str(st.loc[s, "name"]), "grupo": grupo[s]}
                       for s in pool},
        "entorno": {"scikit-learn": sklearn.__version__, "numpy": np.__version__},
        "fuentes": "SiAR (MAPA) para la PM de referencia; Open-Meteo para las entradas",
    }
    (HERE / "ficha.json").write_text(json.dumps(ficha, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"ahc": ahc, "dominio": ficha["dominio"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
