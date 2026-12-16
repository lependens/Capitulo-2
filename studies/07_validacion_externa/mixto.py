"""Estudio 07, adenda 7.2: modelo lineal mixto de sensibilidad (como mixed_weekly del run.py del 06).

Error semanal absoluto por estacion-semana ~ metodo (efecto fijo) + intercepto aleatorio por estacion (statsmodels
MixedLM, REML), por region y para H7.1, H7.2 y H7.4. Lee results/errores_semanales_abs.csv.gz (sin PM) y escribe
results/sensibilidad_mixto.json. Lectura (adenda 7.3): sus IC salen demasiado estrechos; manda el bootstrap jerarquico.

    python studies/07_validacion_externa/mixto.py      (en Actions: necesita pandas y statsmodels)
"""
import json
from pathlib import Path

import pandas as pd
import statsmodels.formula.api as smf

HERE = Path(__file__).resolve().parent
PAIRS = {"H7_1": ("HGB_S0_T", "HGB_S0_L"), "H7_2_IDW": ("media_T", "IDW"), "H7_2_T": ("media_T", "HGB_S0_T"),
         "H7_4": ("HGB_S0_T", "PM_VIENTO_T")}


def fit(w, a, b):
    long = pd.concat([pd.DataFrame({"st": w.station_code, "ae": w[a], "a": 1.0}),
                      pd.DataFrame({"st": w.station_code, "ae": w[b], "a": 0.0})], ignore_index=True)
    f = smf.mixedlm("ae ~ a", long, groups=long["st"]).fit(reml=True)
    c, se = float(f.params["a"]), float(f.bse["a"])
    return {"efecto_mm_semana": c, "ee": se, "ic95": [c - 1.959964 * se, c + 1.959964 * se],
            "ic90": [c - 1.644854 * se, c + 1.644854 * se], "p": float(f.pvalues["a"]),
            "convergio": bool(f.converged), "semanas_estacion": int(len(w))}


def main():
    e = pd.read_csv(HERE / "results/errores_semanales_abs.csv.gz")
    out = {reg: {k: fit(g, a, b) for k, (a, b) in PAIRS.items()} for reg, g in e.groupby("region")}
    (HERE / "results/sensibilidad_mixto.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
