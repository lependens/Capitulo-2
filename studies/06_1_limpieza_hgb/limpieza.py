"""Estudio 06.1, fase 1: detectores Q1-Q5 sobre DESARROLLO 2004-2019 y regla de exclusion (thresholds_estudio_06_1.json).

    E06_DATA=DIR python studies/06_1_limpieza_hgb/limpieza.py

DIR es una carpeta de datos con el formato del 06 (reference_ae.csv[.gz], siar_inputs_ae.csv[.gz],
openmeteo_archive.csv[.gz], estaciones_incluidas.csv, catalogo_descarga.csv, terreno.csv) RECORTADA a 2004-2019: el
script se niega a seguir si ve una fecha posterior al 2019-12-31. La PM es la del 06 (release datos-06, SHA256 de
studies/06_andalucia_extremadura/data/lista.manifest.json).

Codigo del 06 importado sin copiar (run.py: panel, red, distancias; network.py del 03.1.2 a traves de run.py).

Decisiones de implementacion (el JSON no las fija; se fijan aqui antes de mirar ningun detector):
  L1 Pool de la IDW de Q1 y Q5: las 127 incluidas, sin la propia estacion (network.py); potencia 2.
  L2 Filas: PM valida (target_ok del 06); Q1 y Q5 con IDW finita; Q2 con et0_om_mm finita; Q3 con EtPMon finita.
  L3 z robusto = (x - mediana) / (1,4826 x MAD) entre las 127 estaciones.
  L4 Q5: razon anual = suma de PM / suma de IDW_PM en los dias comunes del anio; solo anios con >= 300 dias comunes
     (el "anio bueno" del 06); pendiente por minimos cuadrados en puntos porcentuales por anio; NaN con < 10 anios.
  L5 Q4: fraccion de dias con PM > 12 mm/dia sobre los dias con PM valida; marca si > 0,002.
"""
from __future__ import annotations

import hashlib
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
THR = json.loads((ROOT / "config/thresholds_estudio_06_1.json").read_text(encoding="utf-8"))
DEV_END = "2019-12-31"
Z_MAX = 4.0
Q4_PM, Q4_FRAC = 12.0, 0.002
Q5_PCT, Q5_MIN_YEARS, Q5_MIN_DAYS = 2.0, 10, 300
MAX_EXCL = 15
ALWAYS = ["J01"]
OUT_DIR = Path(os.environ.get("E061_OUT", HERE / "data"))


def load_06():
    key = "estudio06_run"
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, STUDIES / "06_andalucia_extremadura/run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def robust_z(x):
    x = pd.Series(x, dtype=float)
    med = x.median()
    mad = (x - med).abs().median() * 1.4826
    return (x - med) / mad if mad > 0 else x * np.nan


def q5_slope(g):
    """g: filas de una estacion con year, pm, idw. Pendiente de la razon anual (pp/anio) o NaN."""
    a = g.groupby("year").agg(n=("pm", "size"), pm=("pm", "sum"), idw=("idw", "sum"))
    a = a[a.n >= Q5_MIN_DAYS]
    if len(a) < Q5_MIN_YEARS:
        return np.nan, len(a)
    ratio = 100 * a.pm / a.idw
    return float(np.polyfit(a.index.to_numpy(float), ratio.to_numpy(float), 1)[0]), len(a)


def detectors(df):
    """df: filas de DESARROLLO con station_code, date, year, pm, idw, om, etpmon (pm valida). Tabla por estacion."""
    rows = []
    for s, g in df.groupby("station_code"):
        w1 = g[np.isfinite(g.idw)]
        w2 = g[np.isfinite(g.om)]
        w3 = g[np.isfinite(g.etpmon)]
        slope, ny = q5_slope(w1)
        rows.append({"station_code": s, "dias_pm": int(len(g)),
                     "q1_media_pm_menos_idw": float((w1.pm - w1.idw).mean()), "q1_dias": int(len(w1)),
                     "q2_media_pm_menos_om": float((w2.pm - w2.om).mean()), "q2_dias": int(len(w2)),
                     "q3_mediana_abs_pm_menos_etpmon": float((w3.pm - w3.etpmon).abs().median()),
                     "q3_dias": int(len(w3)),
                     "q4_frac_pm_mas_12": float((g.pm > Q4_PM).mean()), "q4_dias_pm_mas_12": int((g.pm > Q4_PM).sum()),
                     "q5_pendiente_pp_anio": slope, "q5_anios": ny})
    t = pd.DataFrame(rows).set_index("station_code")
    t["q1_z"] = robust_z(t.q1_media_pm_menos_idw)
    t["q2_z"] = robust_z(t.q2_media_pm_menos_om)
    t["q3_z"] = robust_z(t.q3_mediana_abs_pm_menos_etpmon)
    t["Q1"] = t.q1_z.abs() > Z_MAX
    t["Q2"] = t.q2_z.abs() > Z_MAX
    t["Q3"] = t.q3_z > Z_MAX
    t["Q4"] = t.q4_frac_pm_mas_12 > Q4_FRAC
    t["Q5"] = t.q5_pendiente_pp_anio.abs() > Q5_PCT
    t["n_marcas_q1_q4"] = t[["Q1", "Q2", "Q3", "Q4"]].sum(axis=1).astype(int)
    t["marcada_por_regla"] = t.n_marcas_q1_q4 >= 2
    t["excluida"] = t.marcada_por_regla | t.index.isin(ALWAYS)
    t["motivo"] = np.select([t.marcada_por_regla & t.index.isin(ALWAYS), t.marcada_por_regla, t.index.isin(ALWAYS)],
                            ["regla (>= 2 de Q1-Q4) y J01 en todo caso", "regla (>= 2 de Q1-Q4)",
                             "J01 en todo caso (revision del 06; la regla no la marca)"], "")
    return t.reset_index()


def dev_rows():
    r06 = load_06()
    pan = r06.panel()
    if pan.date.max() > DEV_END:
        raise SystemExit(f"los datos llegan hasta {pan.date.max()}: la fase 1 solo usa 2004-2019. Se para.")
    d = pan[(pan.period == "DEV") & pan.target_ok].reset_index(drop=True)
    nt = r06.net(d, r06.included())
    return pd.DataFrame({"station_code": d.station_code, "date": d.date, "year": d.year,
                         "pm": d.ET0_PM_FAO56_V1.to_numpy(float), "idw": nt.IDW_PM.to_numpy(float),
                         "om": d.et0_om_mm.to_numpy(float), "etpmon": d.EtPMon.to_numpy(float)})


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    d = dev_rows()
    t = detectors(d)
    exc = t[t.excluida]
    if len(exc) > MAX_EXCL:
        print(t[t.excluida].to_string())
        raise SystemExit(f"{len(exc)} estaciones excluidas (> {MAX_EXCL}): el chat para y consulta.")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cols = ["station_code", "dias_pm", "q1_dias", "q1_media_pm_menos_idw", "q1_z", "Q1", "q2_dias",
            "q2_media_pm_menos_om", "q2_z", "Q2", "q3_dias", "q3_mediana_abs_pm_menos_etpmon", "q3_z", "Q3",
            "q4_dias_pm_mas_12", "q4_frac_pm_mas_12", "Q4", "q5_anios", "q5_pendiente_pp_anio", "Q5",
            "n_marcas_q1_q4", "marcada_por_regla", "excluida", "motivo"]
    t[cols].to_csv(OUT_DIR / "limpieza.csv", index=False, float_format="%.6f", lineterminator="\n")
    exc[["station_code", "motivo"]].to_csv(OUT_DIR / "excluidas.csv", index=False, lineterminator="\n")
    man = {"estudio": "06.1, fase 1", "criterios": "config/thresholds_estudio_06_1.json (fase_1_limpieza)",
           "datos": f"DESARROLLO {d.date.min()}..{d.date.max()}, {len(d)} filas con PM valida, "
                    f"{d.station_code.nunique()} estaciones",
           "pm": "la del 06 (release datos-06), SHA256 en studies/06_andalucia_extremadura/data/lista.manifest.json",
           "n_excluidas": int(len(exc)), "excluidas": exc.station_code.tolist(),
           "marcadas_por_regla": t[t.marcada_por_regla].station_code.tolist(),
           "J01_marcada_por_regla": bool(t.set_index("station_code").loc["J01", "marcada_por_regla"]),
           "marcadas_Q5_informativo": t[t.Q5].station_code.tolist(),
           "sha256": {f: sha256(OUT_DIR / f) for f in ("limpieza.csv", "excluidas.csv")}}
    (OUT_DIR / "limpieza.manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8")
    print(json.dumps(man, indent=2, ensure_ascii=False))


def excluded(path=None):
    """Lista publicada de excluidas (la usan la fase 2 y el 06.2)."""
    p = Path(path or HERE / "data/excluidas.csv")
    return sorted(pd.read_csv(p).station_code)


if __name__ == "__main__":
    main()
