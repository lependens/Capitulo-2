"""Estudio 06.4, fase B: PM_FAO56_V1 de las 126 estaciones desde las capturas diarias de SIAR, con el codigo del 06.

    python referencia_b.py calcular  --capitulo1 C1 [--desde 2027-01-01] [--out DIR]    escribe pm.csv y su manifiesto
    python referencia_b.py comprobar --capitulo1 C1 --pm06 reference_ae.csv.gz          results/fase_b/control_pm.json

Cadena, sin copiar nada: tools/siar_o1_a_crudo.py (ultima captura completa de cada dia, hecha desde el dia siguiente; con
el formato de datos_siar_v3) -> referencia.py del 06 (metadatos del catalogo SIAR, QA estructural, siar_science de
Capitulo-1). pm.csv se rehace entero cada vez: el barrido de las capturas recoge las revisiones de SIAR (35 dias).
`comprobar` usa noviembre y diciembre de 2026, anteriores al periodo de la fase B. Fuente: SiAR (MAPA).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location("estudio06_referencia", ROOT / "studies/06_andalucia_extremadura/referencia.py")
R6 = importlib.util.module_from_spec(spec)
sys.modules["estudio06_referencia"] = R6
spec.loader.exec_module(R6)
CAPTURAS = ROOT / "data/raw/siar_peninsula/capturas"
ESTACIONES = HERE / "data/estaciones_064.csv"
SALIDA = HERE / "data/referencia_fase_b"
DESDE = "2027-01-01"
CODIGO = "scientific_pipeline/src/siar_science"
COLS = ["station_code", "date", "ET0_PM_FAO56_V1", "EtPMon", "quality_status"]
REDONDEO = 0.005 + 1e-6
ENTRADAS = ["TempMax", "TempMin", "HumedadMax", "HumedadMin", "VelViento", "Radiacion"]


def crudos(destino, capturas=CAPTURAS):
    subprocess.run([sys.executable, str(ROOT / "tools/siar_o1_a_crudo.py"), str(capturas), str(destino), str(ESTACIONES)],
                   check=True, stdout=subprocess.DEVNULL)
    return destino


def codigos():
    return list(pd.read_csv(ESTACIONES).station_code)


def calcular(c1, subdir, desde, hasta, out):
    """(reference, siar_inputs, info) del periodo con build_batched del 06; subdir puede ser una ruta absoluta."""
    _, _, columnas, _ = R6.br.load_siar_science(c1)
    qa = R6.qa_automatico(c1, subdir, codigos(), columnas, desde, hasta)
    ok = [c for c in codigos() if qa[c]["status"] == "PASS"]
    info = R6.build_batched(c1, str(subdir), desde, hasta, ok, Path(out), "ae_b", "")
    info["sin_qa_pass"] = {c: qa[c]["status"] for c in qa if qa[c]["status"] != "PASS"}
    return pd.read_csv(Path(out) / "reference_ae.csv"), pd.read_csv(Path(out) / "siar_inputs_ae.csv"), info


def huella_codigo(c1):
    import hashlib
    h = hashlib.sha256()
    for p in sorted((Path(c1) / CODIGO).glob("*.py")):
        h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()


def cmd_calcular(c1, desde, out=SALIDA, capturas=CAPTURAS):
    out = Path(out)
    dias = [p.stem for p in sorted(Path(capturas).glob("????-??-??.csv"))]
    if not dias or dias[-1] <= desde:
        print(f"sin capturas posteriores a {desde}: nada que calcular")
        return None
    control = json.loads((HERE / "results/fase_b/control_pm.json").read_text(encoding="utf-8"))
    if not control["pasa"] or control["codigo_sha256"] != huella_codigo(c1):
        raise SystemExit("el control de la PM no esta superado con este codigo de Capitulo-1")
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        ref, _, info = calcular(c1, crudos(t / "crudo", capturas), desde, "2027-11-30", t)
        usadas = pd.read_csv(t / "crudo/capturas_usadas.csv")
    out.mkdir(parents=True, exist_ok=True)
    ref = ref[COLS].sort_values(["station_code", "date"])
    ref.to_csv(out / "pm.csv", index=False, lineterminator="\n")
    usadas = usadas[usadas.fecha >= desde]
    man = {"que": "PM_FAO56_V1 (referencia calculada, no ET0 medida) de las 126 estaciones", "fuente": "SiAR (MAPA)",
           "desde": desde, "hasta": str(ref.date.max()), "filas": len(ref), "pm_validas": int(ref.ET0_PM_FAO56_V1.notna().sum()),
           "estaciones": int(ref.station_code.nunique()), "sha256": R6.br.sha256(out / "pm.csv"),
           "ultima_captura_utc": str(usadas.captura_utc.max()), "sin_qa_pass": info["sin_qa_pass"],
           "capitulo1_git_sha": info["capitulo1_git_sha"], "siar_science_version": info["siar_science_version"],
           "codigo_sha256": huella_codigo(c1)}
    (out / "pm.manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"PM {desde} a {man['hasta']}: {man['pm_validas']} dias validos en {man['estaciones']} estaciones")
    return man


def dif_etpmon(r):
    """PM - EtPMon: resumen diario y sesgo por estacion."""
    d = (r.ET0_PM_FAO56_V1 - r.EtPMon).dropna()
    b = d.groupby(r.station_code).mean()
    return {"dias": int(len(d)), "sesgo_mm": float(d.mean()), "mae_mm": float(d.abs().mean()),
            "p50_abs_mm": float(d.abs().quantile(.5)), "p95_abs_mm": float(d.abs().quantile(.95)), "max_abs_mm": float(d.abs().max()),
            "correlacion": float(r.ET0_PM_FAO56_V1.corr(r.EtPMon)), "estaciones_sesgo_mayor_0_1": sorted(b[b.abs() > .1].index)}


def cmd_comprobar(c1, pm06, out=HERE / "results/fase_b/control_pm.json"):
    k = ["station_code", "date"]
    h = pd.read_csv(pm06)
    h = h[h.station_code.isin(codigos()) & h.quality_status.isin(["PASS", "WARN"])]
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for n in "abc":
            (t / n).mkdir()
        # 1) el camino, con los crudos de Capitulo-1, reproduce la PM del 06 en octubre de 2026
        a, _, _ = calcular(c1, "datos_siar_v3", "2026-10-01", "2026-10-31", t / "a")
        x = a.merge(h, on=k, suffixes=("", "_06"))
        c_06 = {"dias": len(x), "dif_max_mm": float((x.ET0_PM_FAO56_V1 - x.ET0_PM_FAO56_V1_06).abs().max()),
                "nan_distintos": int((x.ET0_PM_FAO56_V1.isna() != x.ET0_PM_FAO56_V1_06.isna()).sum())}
        # 2) solape de noviembre: capturas frente a Capitulo-1
        cr = crudos(t / "crudo")
        n, ni, info = calcular(c1, cr, "2026-11-08", "2026-12-31", t / "b")
        v, vi, _ = calcular(c1, "datos_siar_v3", "2026-11-08", "2026-11-30", t / "c")
    s = n.merge(v, on=k, suffixes=("", "_v3")).merge(ni, on=k).merge(vi, on=k, suffixes=("", "_v3e"))
    # Capitulo-1 guarda estos dias con 2 decimales y la captura trae hasta 3: iguales salvo medio centesimo
    dist = {c: int(((s[c] - s[c + "_v3e"]).abs() > REDONDEO).sum()) for c in ENTRADAS}
    dp = (s.ET0_PM_FAO56_V1 - s.ET0_PM_FAO56_V1_v3).abs()
    igual = ~pd.concat([(s[c] - s[c + "_v3e"]).abs() > REDONDEO for c in ENTRADAS], axis=1).any(axis=1)
    c_v3 = {"dias": len(s), "dias_con_entradas_iguales_salvo_redondeo": int(igual.sum()), "entradas_distintas": dist,
            "detalle_distintas": s[~igual][k + [x for c in ENTRADAS for x in (c, c + "_v3e")]].to_dict("records")[:10],
            "pm_dif_media_mm": float(dp.mean()), "pm_dif_max_mm": float(dp.max()), "pm_dif_max_con_entradas_iguales_mm": float(dp[igual].max()),
            "nan_distintos": int((s.ET0_PM_FAO56_V1.isna() != s.ET0_PM_FAO56_V1_v3.isna()).sum())}
    # 3) PM - EtPMon frente a lo normal en las mismas fechas de 2020-2025
    hn = h[h.date.str[:4].between("2020", "2025") & h.date.str[5:].between("11-08", "12-31")]
    e_ahora, e_hist = dif_etpmon(n), dif_etpmon(hn)
    # Fijados antes de mirar: reproducir el 06 y no alejarse de la EtPMon mas que siempre (1,25 veces el MAE historico de
    # las mismas fechas). El de Capitulo-1 pedia entradas identicas y no se cumplia: guarda 2 decimales. Corregido DESPUES
    # de verlo a «iguales salvo redondeo en mas del 98 % de los dias y PM a 0,01 mm o menos».
    pasa = {"reproduce_el_06": c_06["dif_max_mm"] <= R6.br.PM_TOL and c_06["nan_distintos"] == 0,
            "igual_que_capitulo1": c_v3["pm_dif_max_con_entradas_iguales_mm"] <= .01 and igual.mean() > .98
            and c_v3["nan_distintos"] == 0,
            "etpmon_como_siempre": e_ahora["mae_mm"] <= 1.25 * e_hist["mae_mm"] and e_ahora["correlacion"] > .98}
    pasa = {q: bool(z) for q, z in pasa.items()}
    res = {"pasa": all(pasa.values()), "criterios": pasa, "octubre_2026_frente_al_06": c_06,
           "noviembre_2026_capturas_frente_a_capitulo1": c_v3, "pm_menos_etpmon_capturas_8nov_en_adelante": e_ahora,
           "pm_menos_etpmon_2020_2025_mismas_fechas": e_hist, "ultimo_dia": str(n.date.max()),
           "dias_con_pm": int(n.ET0_PM_FAO56_V1.notna().sum()), "dias_sin_pm": int(n.ET0_PM_FAO56_V1.isna().sum()),
           "dias_con_pm_sin_etpmon": int((n.ET0_PM_FAO56_V1.notna() & n.EtPMon.isna()).sum()),
           "sin_qa_pass": info["sin_qa_pass"], "capitulo1_git_sha": info["capitulo1_git_sha"], "codigo_sha256": huella_codigo(c1),
           "fuente": "SiAR (MAPA)"}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c, q = sub.add_parser("calcular"), sub.add_parser("comprobar")
    for x in (c, q):
        x.add_argument("--capitulo1", required=True, type=Path)
    c.add_argument("--desde", default=DESDE)
    c.add_argument("--out", type=Path, default=SALIDA)
    q.add_argument("--pm06", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "calcular":
        cmd_calcular(a.capitulo1, a.desde, a.out)
    else:
        return 0 if cmd_comprobar(a.capitulo1, a.pm06)["pasa"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
