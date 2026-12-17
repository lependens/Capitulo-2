"""AHC mensual de la peninsula sin la estacion evaluada (solo para el marcador; director 17-12, auditoria 10).

Mismo calculo que entrenar.py (lc.ahc_by_station + mean_coefs, pool limpio de M*, 2017-2019), pero la media de cada
estacion se hace con las otras 125. Comprueba antes que la media con todas reproduce el AHC de la ficha.

    PYTHONPATH=src python prototipo_web/modelo_peninsula/ahc_sin_estacion.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from entrenar import MSTAR, _load  # noqa: E402

OUT = HERE.parent / "datos" / "ahc_sin_estacion_peninsula.json"


def main(out=OUT):
    import numpy as np
    R = _load("estudio06_1_run", ROOT / "studies/06_1_limpieza_hgb/run061.py")
    fstar = json.loads((MSTAR / "ficha.json").read_text(encoding="utf-8"))
    pool = sorted(R.clean_pool())
    tr, _ = R.train_rows(fstar["modelo"], pool)
    lc = R.lc
    dev = tr.copy()
    dev["month"] = dev.date.str[5:7].astype(int)
    dev = dev[np.isfinite(dev.et0_om_mm.to_numpy(float))]
    por = lc.ahc_by_station(dev, "et0_om_mm", "monthly")
    todas = {int(k): round(v, 5) for k, v in lc.mean_coefs(por, pool).items()}
    ficha = {int(k): v for k, v in json.loads((HERE / "ficha.json").read_text())["ahc_mensual"]["valores"].items()}
    assert todas == ficha, f"no se reproduce el AHC de la ficha: {todas} vs {ficha}"
    tabla = {s: {int(k): round(float(v), 6) for k, v in lc.mean_coefs(por, [x for x in pool if x != s]).items()}
             for s in pool}
    Path(out).write_text(json.dumps({"descripcion": "AHC mensual (Open-Meteo -> PM, pool limpio 2017-2019) medio de las "
                                     "estaciones de la peninsula sin la evaluada; marcador de la prevision",
                                     "ahc": tabla}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"AHC sin estacion (peninsula): {len(tabla)} estaciones -> {out}")


if __name__ == "__main__":
    main()
