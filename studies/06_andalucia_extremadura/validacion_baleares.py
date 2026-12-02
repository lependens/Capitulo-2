"""Estudio 06, fase 5: validacion del pipeline (run.py) con Baleares, donde los resultados ya se conocen.

Monta en una carpeta temporal los datos de Baleares con el formato que espera run.py (referencia 2004-2026 de
data/reference, Open-Meteo y AgERA5 de data/processed, config/stations.csv; sin terreno) y ejecuta
select -> fit R0 -> report con E06_DATA y E06_RES apuntando ahi. No mira ninguna PM de Andalucia o Extremadura.

Esperado (03.2/03.3, F1 = LOSO, cohorte common_core n = 19.251): HGB-S0 0,433, IDW 0,434, media 0,377. Aqui los
hiperparametros son fijos (D1-D2) en vez de elegirse en cada particion, y la cohorte exige ademas AgERA5 y red: se
esperan valores muy cercanos, no identicos.

    python studies/06_andalucia_extremadura/validacion_baleares.py [--work DIR] [--workers N]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPECTED = {"HGB_S0": 0.433, "IDW": 0.434, "media": 0.377, "HGB_S0_E5": 0.459}


def build_data(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    ref = pd.concat([pd.read_csv(ROOT / f"data/reference/reference_{p}.csv") for p in ("2004_2019", "2020_2025", "2026")])
    inp = pd.concat([pd.read_csv(ROOT / f"data/reference/siar_inputs_{p}.csv") for p in ("2004_2019", "2020_2025", "2026")])
    ref.to_csv(d / "reference_ae.csv", index=False)
    inp.to_csv(d / "siar_inputs_ae.csv", index=False)
    pd.read_csv(ROOT / "data/processed/openmeteo_archive.csv").to_csv(d / "openmeteo_archive.csv", index=False)
    pd.read_csv(ROOT / "data/processed/agera5.csv").to_csv(d / "agera5.csv", index=False)
    # ERA5 del CDS del 03.4.2 (adenda 3, I1); IB11 sin completar con ERA5-Land, que aqui no se usa
    pd.read_csv(ROOT / "data/processed/era5_h_d.csv.gz").to_csv(d / "era5_h_d.csv", index=False)
    st = pd.read_csv(ROOT / "config/stations.csv")
    st.assign(region="Baleares")[["station_code", "latitude_deg", "longitude_deg_derived", "altitude_m", "region"]] \
        .to_csv(d / "estaciones.csv", index=False)
    st[["station_code"]].to_csv(d / "estaciones_incluidas.csv", index=False)
    st[["station_code"]].to_csv(d / "subconjunto_radio.csv", index=False)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path)
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args(argv)
    work = a.work or Path(tempfile.mkdtemp(prefix="e06_baleares_"))
    data, res = work / "data", work / "results"
    build_data(data)
    env = {**os.environ, "E06_DATA": str(data), "E06_RES": str(res)}
    run = [sys.executable, str(HERE / "run.py")]
    for args in (["select"], ["fit", "--folds", "R0", "--workers", str(a.workers)], ["report"]):
        subprocess.run(run + args, env=env, check=True)
    m = pd.read_csv(res / "metrics.csv")
    t = m[m.scope == "r0_TEST"].set_index("method")
    interp = json.loads((res / "interpretation.json").read_text(encoding="utf-8"))
    sel = json.loads((res / "seleccion.json").read_text(encoding="utf-8"))
    out = {"descripcion": "run.py del estudio 06 aplicado a Baleares (9 estaciones, LOSO r = 0, TEST 2020-2025)",
           "n_cohorte": int(t.loc["HGB_S0", "n"]), "esperado_03_2_03_3": EXPECTED,
           "rmse": {k: round(float(v), 4) for k, v in t.rmse.items()},
           "diferencia_con_esperado": {k: round(float(t.loc[k, "rmse"]) - v, 4) for k, v in EXPECTED.items()},
           "H6_1_en_Baleares": interp["hipotesis"]["H6_1"]["cumple"],
           "media_vs_HGB_S0": interp["hipotesis"]["H6_1"]["media_vs_HGB_S0"],
           "H6_5_en_Baleares": interp["hipotesis"]["H6_5"],
           "I1_E5_vs_S0_en_Baleares (03.4.2: +0,026)": interp["informativo"]["I1_HGB_S0_E5_vs_HGB_S0"],
           "I2_2017_vs_S0_en_Baleares": interp["informativo"]["I2_HGB_S0_2017_vs_HGB_S0"],
           "seleccion": {"hgb_params": sel["hgb_params"], "media_wd": {k: sel["media_wd"][k] for k in ("d0_km", "dmax_km")},
                         "grupos": sel["grupos"]}}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/validacion_baleares.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n",
                                                           encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
