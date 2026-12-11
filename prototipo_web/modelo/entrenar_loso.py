"""Prototipo web: 9 modelos HGB-S0 «sin la propia estacion» para el marcador de Baleares (encargo del director,
2026-12-11). Cada uno se entrena como el modelo de servicio (entrenar.py: mismas entradas, filas 2004-2025 e
hiperparametros), pero sin una de las 9 estaciones. Solo los usa el marcador en esa estacion; la rejilla sigue con
el modelo de servicio completo.

    python prototipo_web/modelo/entrenar_loso.py     -> modelo/loso/sin_IBxx.joblib + modelo/loso/ficha.json
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import entrenar as E  # noqa: E402

OUT = HERE / "loso"


def main():
    import joblib
    import numpy as np
    import sklearn
    from sklearn.ensemble import HistGradientBoostingRegressor

    r = E.load_study()
    lc = r.lc
    params, _ = E.chosen_params()
    df = lc.load_panel()
    X = r.features(E.SCENARIO, df)
    ok = np.isfinite(X).all(1) & df["target_ok"].to_numpy()
    OUT.mkdir(exist_ok=True)
    modelos = {}
    for est in lc.STATIONS:
        sel = ok & (df["station_code"].to_numpy() != est)
        m = HistGradientBoostingRegressor(max_iter=500, early_stopping=False, random_state=0, **params)
        m.fit(X[sel], df.loc[sel, "ET0_PM_FAO56_V1"].to_numpy())
        p = OUT / f"sin_{est}.joblib"
        joblib.dump(m, p, compress=3)
        modelos[est] = {"fichero": p.relative_to(E.ROOT).as_posix(), "sha256": E.sha256_file(p), "filas": int(sel.sum())}
        print(est, modelos[est]["filas"])
    ficha = {"que": "HGB-S0 de servicio sin la propia estacion (uno por estacion), solo para el marcador",
             "creado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "como": "igual que prototipo_web/modelo/entrenar.py, quitando las filas de la estacion",
             "hiperparametros": {**params, "max_iter": 500, "early_stopping": False, "random_state": 0},
             "entorno": {"scikit-learn": sklearn.__version__, "numpy": np.__version__},
             "modelos": modelos}
    (OUT / "ficha.json").write_text(json.dumps(ficha, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
