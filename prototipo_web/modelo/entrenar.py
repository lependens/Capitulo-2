"""Prototipo web, fase 1: modelo de servicio HGB-S0 (producto, no estudio).

Entrena HistGradientBoosting con las entradas S0 del estudio 03.2 y las 9 estaciones de Baleares, con todas las
filas validas de 2004-2025 (DESARROLLO + TEST). No se recalcula ni se reinterpreta ningun resultado: los errores que se
publican son los de los estudios (ver la ficha). El codigo de datos y de entradas se importa del 03.2 sin tocarlo.

Hiperparametros: los que mas eligio la seleccion LOSO interna del 03.2 en S0|HGB (results/model_selection.csv):
learning_rate 0,1 y max_leaf_nodes 31 en 10 de 12 particiones (F1_IB03 eligio 15 hojas; F2_Mallorca_informativo,
0,03 y 15). El resto, fijo en loso_models._fit_predict_simple: max_iter 500, sin parada temprana, random_state 0.

Uso (desde la raiz del repo, con scikit-learn==1.9.1, numpy==2.5.3, pandas==3.0.5, las del 03.2):
    python prototipo_web/modelo/entrenar.py
Escribe prototipo_web/modelo/hgb_s0.joblib y ficha.json.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import platform
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "studies/03_2_loso_openmeteo_ml"
MODEL = HERE / "hgb_s0.joblib"
FICHA = HERE / "ficha.json"
SCENARIO = "S0"


def load_study():
    """run.py del 03.2 (trae loso_common y loso_models con sus nombres de modulo propios)."""
    key = "estudio03_2_run"
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, STUDY / "run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def chosen_params(path=STUDY / "results/model_selection.csv"):
    """Configuracion de HGB mas elegida en S0 por las particiones del 03.2 (todas, F1 y F2)."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["scenario"] == SCENARIO and r["model"] == "HGB"]
    cnt = Counter(r["params"] for r in rows)
    best, n = cnt.most_common(1)[0]
    return json.loads(best), {"elegida_en": n, "particiones": len(rows),
                              "recuento": {k: v for k, v in cnt.items()},
                              "por_particion": {r["fold"]: json.loads(r["params"]) for r in rows}}


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# Errores publicados (de los README de cada estudio; aqui solo se copian).
ERRORES_PUBLICADOS = [
    {"que": "ET0 diaria, estacion no vista (LOSO, F1)", "metrica": "RMSE", "valor": 0.433, "unidad": "mm/dia",
     "estudio": "03.2", "fuente": "studies/03_2_loso_openmeteo_ml/results/metrics_global.csv (F1, S0|HGB)"},
    {"que": "ET0 diaria, isla no vista (Ibiza, F2)", "metrica": "RMSE", "valor": 0.509, "unidad": "mm/dia",
     "estudio": "03.2", "fuente": "studies/03_2_loso_openmeteo_ml/results/metrics_global.csv (F2_Ibiza, S0|HGB)"},
    {"que": "ET0 diaria con la Open-Meteo del mismo dia (historical_forecast) en vez de archive, 2026", "metrica": "RMSE",
     "valor": 0.462, "unidad": "mm/dia", "estudio": "03.5 (O2)", "fuente": "studies/03_5_confirmacion_2026/README.md"},
    {"que": "ET0 de la semana (lunes-domingo), 2020-2025, archive", "metrica": "RMSE relativo a la suma media de la PM",
     "valor": 10.6, "unidad": "% (2,2 mm)", "estudio": "05.1", "fuente": "studies/05_1_lluvia_kc_dual/README.md"},
    {"que": "ET0 de la semana con la Open-Meteo del dia (O2), 2026", "metrica": "RMSE relativo a la suma media de la PM",
     "valor": 9.5, "unidad": "% (2,4 mm)", "estudio": "05.1 / 03.5", "fuente": "studies/05_1_lluvia_kc_dual/README.md"},
    {"que": "ET0 prevista de la semana D+1..D+7, HGB-S0 del 03.2 aplicado a la prevision (best_match), exploratorio",
     "metrica": "MAE relativo a la PM media", "valor": 8.9, "unidad": "% (1,78 mm)", "estudio": "04 fase A (exploratoria)",
     "fuente": "studies/04_prevision_et0/README.md"},
    {"que": "Referencia de la semana proxima: promedio de la semana pasada y la climatologia", "metrica": "error semanal",
     "valor": 14, "unidad": "% (aprox.)", "estudio": "prueba exploratoria del 2026-12-03",
     "fuente": "prototipo_web/README.md"},
    {"que": "Open-Meteo sin corregir en Baleares", "metrica": "sobreestimacion de la ET0", "valor": 19, "unidad": "%",
     "estudio": "01", "fuente": "docs/IDEAS_Y_MEJORAS.md (punto 1)"},
]


def main():
    import joblib
    import numpy as np
    import pandas as pd
    import sklearn
    from sklearn.ensemble import HistGradientBoostingRegressor

    r = load_study()
    lc = r.lc
    params, seleccion = chosen_params()
    df = lc.load_panel()
    X = r.features(SCENARIO, df)
    ok = np.isfinite(X).all(1) & df["target_ok"].to_numpy()
    tr, Xtr = df[ok], X[ok]
    y = tr["ET0_PM_FAO56_V1"].to_numpy()
    # mismos ajustes fijos que loso_models._fit_predict_simple("HGB", ...)
    m = HistGradientBoostingRegressor(max_iter=500, early_stopping=False, random_state=0, **params).fit(Xtr, y)
    joblib.dump(m, MODEL, compress=3)

    # comprobacion: la cohorte TEST del 03.2 (common_core), dentro de la muestra de entrenamiento
    coh = lc.test_cohort(df)
    pred, nneg = r.lm.clip_negative(m.predict(r.features(SCENARIO, coh)))
    en_muestra = lc.metrics(pred, coh["ET0_PM_FAO56_V1"].to_numpy())
    feats = r.feature_names(SCENARIO)
    rangos = {f: {"min": float(np.min(Xtr[:, i])), "max": float(np.max(Xtr[:, i])),
                  "p01": float(np.percentile(Xtr[:, i], 1)), "p99": float(np.percentile(Xtr[:, i], 99))}
              for i, f in enumerate(feats)}
    st = lc.load_stations()
    ficha = {
        "modelo": "HGB-S0 de servicio (HistGradientBoostingRegressor)",
        "creado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fichero": MODEL.relative_to(ROOT).as_posix(), "sha256": sha256_file(MODEL),
        "entorno": {"python": platform.python_version(), "scikit-learn": sklearn.__version__, "numpy": np.__version__,
                    "pandas": pd.__version__, "joblib": joblib.__version__,
                    "aviso": "cargar solo con la misma version de scikit-learn (joblib/pickle no es portable entre versiones)"},
        "entradas": feats,
        "entradas_origen": {
            "et0_om_mm": "Open-Meteo daily et0_fao_evapotranspiration", "tmax_c": "daily temperature_2m_max",
            "tmin_c": "daily temperature_2m_min", "shortwave_sum_mj_m2": "daily shortwave_radiation_sum",
            "wind10_max_ms": "daily wind_speed_10m_max", "wind10_mean_ms": "media de hourly wind_speed_10m (dia local)",
            "rh_mean_pct": "media de hourly relative_humidity_2m", "rh_max_pct": "max de hourly relative_humidity_2m",
            "rh_min_pct": "min de hourly relative_humidity_2m",
            "doy_sin": "sin(2 pi doy / 365,25)", "doy_cos": "cos(2 pi doy / 365,25)",
            "Ra": "radiacion extraterrestre FAO-56 (lat, doy)", "altitude_m": "altitud del punto (m)",
            "_peticion": "timezone=Europe/Madrid, wind_speed_unit=ms, elevation=altitud del punto (como el 03.2)"},
        "objetivo": "ET0_PM_FAO56_V1 de la estacion SIAR (mm/dia); predicciones negativas se recortan a 0",
        "hiperparametros": {**params, "max_iter": 500, "early_stopping": False, "random_state": 0},
        "seleccion_hiperparametros": {"regla": "configuracion mas elegida por la seleccion LOSO interna del 03.2 en S0|HGB",
                                      **seleccion},
        "entrenamiento": {"estaciones": list(lc.STATIONS), "periodo": ["2004-01-01", "2025-12-31"],
                          "filas": int(len(tr)), "fecha_min": tr.date.min(), "fecha_max": tr.date.max(),
                          "filas_por_periodo": {k: int(v) for k, v in tr.groupby("period").size().items()},
                          "filtro": "objetivo valido (PM finita y >= 0, regla del 03.2) e inputs S0 finitos"},
        "dominio": {"altitud_m": {"min": float(st.altitude_m.min()), "max": float(st.altitude_m.max()),
                                  "estaciones": {k: float(v) for k, v in st.altitude_m.items()}},
                    "rango_entradas": rangos,
                    "regla": "fuera de dominio si la altitud del punto queda fuera de [min, max] de las estaciones"},
        "comprobacion_cohorte": {
            "que": "modelo de servicio aplicado a la cohorte TEST del 03.2 (common_core, 19.251 filas)",
            "aviso": "EN MUESTRA: la cohorte esta dentro del entrenamiento, asi que el error sale mejor que el publicado. "
                     "No es una medida de error; el error que se publica es el de los estudios.",
            **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in en_muestra.items()},
            "negativos_recortados": nneg, "rmse_publicado_03_2_loso": 0.433},
        "errores_publicados": ERRORES_PUBLICADOS,
    }
    FICHA.write_text(json.dumps(ficha, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"sha256": ficha["sha256"], "params": params, "filas": len(tr), "cohorte_en_muestra": en_muestra},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
