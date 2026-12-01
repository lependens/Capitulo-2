"""Referencia PM_FAO56_V1 (y entradas SIAR) para un periodo nuevo, calculada con el codigo de Capitulo-1 V1.

Estudio 03.5. `classical-baselines.csv` de Capitulo-1 termina en 2025-12-31 porque la auditoria de calidad vigente
(SIAR-QA-POST-20261020T193140Z) fijo ese dia como fin del periodo oficial. Su `build_dataset` marcaria cualquier fila
de 2026 como OUTSIDE_OFFICIAL_PERIOD y no calcularia la PM. Este script reproduce el resto de la cadena SIN copiar
codigo de Capitulo-1: importa su paquete `siar_science` desde un checkout y llama a sus funciones.

Cadena (identica a la que genero classical-baselines.csv salvo el paso 2):
1. Filas crudas `<estacion>_datos_completos.csv` (23 columnas, mismas conversiones que datasets.build_dataset:
   vacio -> None, no finito -> None) de las 9 estaciones del estudio, solo las fechas del periodo pedido.
2. quality_status de cada fila = audit_status de su estacion en el QA POST vigente (siar_station_audit.csv), el
   mismo valor que build_dataset asigna a todas las filas de la estacion; observation_status = OBSERVED. Para 2026
   esto es una ARRASTRE del estado de 2025 (no hay auditoria de 2026); se documenta en el manifiesto.
3. siar_science.pipeline.calculate(dataset, metodos PM, HS, VAL, HG-Rs) y siar_science.export.write_combined_csv:
   mismo CSV que classical-baselines.csv (mismas columnas, mismo formato).
4. tools/export_reference.py (de este repo, sin cambios) extrae reference_<periodo>.csv y siar_inputs_<periodo>.csv.

Comprobaciones estructurales que la auditoria hace por estacion y que aqui se repiten sobre las filas usadas: esquema
de 23 columnas, fecha valida, Estacion == codigo del fichero, sin fechas duplicadas. Si alguna falla, se para.

Control obligatorio (thresholds_v3_5.json): con --control, el mismo procedimiento se aplica a un periodo ya exportado
y se compara con data/reference/reference_2020_2025.csv: diferencia maxima de PM <= 0,005 mm/dia y mismo
quality_status (y las mismas filas); si no, se para sin escribir nada.

Uso (desde la raiz de Capitulo-2):
    python tools/build_reference_from_raw.py --capitulo1 ../Capitulo-1 --raw-subdir datos_siar_v3 \
        --start 2025-01-01 --end 2025-12-31 --control
    python tools/build_reference_from_raw.py --capitulo1 ../Capitulo-1 --raw-subdir datos_siar_v3 \
        --start 2026-01-01 --end 2026-10-31 --tag 2026
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIONS = ["IB01", "IB02", "IB03", "IB04", "IB05", "IB06", "IB08", "IB10", "IB11"]
QA_POST = "data_quality/siar/post/SIAR-QA-POST-20261020T193140Z"
DATASET_MANIFEST = "scientific_pipeline/results/pm-vpd-20261023T194553Z/dataset-build-manifest.json"
REF_KEEP = "ET0_PM_FAO56_V1,ET0_HS_RA_V1,ET0_VALIANTZAS_V1,ET0_HG_RS_V1,EtPMon,evaluated_PM,quality_status," \
           "observation_status"
INP_KEEP = "TempMax,TempMin,TempMedia,HumedadMax,HumedadMin,HumedadMedia,VelViento,Radiacion,quality_status"
PM_TOL = 0.005


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_sha(repo):
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return None


def load_siar_science(c1):
    sys.path.insert(0, str(Path(c1) / "scientific_pipeline/src"))
    from siar_science import __version__
    from siar_science.datasets import COLUMNS
    from siar_science.export import write_combined_csv
    from siar_science.pipeline import calculate
    return calculate, write_combined_csv, COLUMNS, __version__


def station_status(c1):
    """audit_status por estacion del QA POST vigente (el que build_dataset copia a todas las filas)."""
    p = Path(c1) / QA_POST / "siar_station_audit.csv"
    with open(p, newline="", encoding="utf-8-sig") as f:
        audits = {r["station_code"]: r for r in csv.DictReader(f)}
    return {s: audits[s]["audit_status"] for s in STATIONS}, {s: audits[s]["active_cutoff_date"] for s in STATIONS}, \
        sha256(p)


def raw_rows(c1, raw_subdir, start, end, columns, status, stations=None):
    """Filas crudas del periodo con las conversiones de datasets.build_dataset y sus comprobaciones estructurales.
    stations: lista de codigos (por defecto las 9 de Baleares; el estudio 06 pasa las suyas)."""
    rows, hashes, problems = [], {}, []
    for s in (stations or STATIONS):
        p = Path(c1) / raw_subdir / f"{s}_datos_completos.csv"
        h = sha256(p)
        hashes[p.name] = h
        seen = set()
        with open(p, newline="", encoding="utf-8-sig") as f:
            rd = csv.DictReader(f)
            if list(rd.fieldnames or []) != list(columns):
                problems.append((s, "esquema distinto de las 23 columnas", rd.fieldnames))
                continue
            for i, r in enumerate(rd, start=2):
                day = (r["Fecha"] or "")[:10]
                if not (start <= day <= end):
                    continue
                if len(day) != 10 or day[4] != "-" or day[7] != "-":
                    problems.append((s, i, "fecha no valida", r["Fecha"]))
                    continue
                if r["Estacion"] != s:
                    problems.append((s, i, "Estacion distinta", r["Estacion"]))
                if day in seen:
                    problems.append((s, i, "fecha duplicada", day))
                seen.add(day)
                values = {k: r[k] if k in {"Fecha", "Estacion"} else (None if r[k].strip() == "" else float(r[k]))
                          for k in columns}
                for k, v in list(values.items()):
                    if isinstance(v, float) and not math.isfinite(v):
                        values[k] = None
                rows.append({"station_code": s, "date": day, "values": values, "observation_status": "OBSERVED",
                             "quality_status": status[s], "quality_flags": [], "source_data_sha": h,
                             "provenance": {"source_file": p.name, "source_row": i}})
    rows.sort(key=lambda r: (r["station_code"], r["date"]))
    return rows, hashes, problems


def build(c1, raw_subdir, start, end, workdir):
    calculate, write_combined_csv, columns, version = load_siar_science(c1)
    man = json.loads((Path(c1) / DATASET_MANIFEST).read_text(encoding="utf-8"))
    status, cutoff, audit_sha = station_status(c1)
    rows, hashes, problems = raw_rows(c1, raw_subdir, start, end, columns, status)
    if problems:
        raise SystemExit(f"Comprobaciones estructurales fallidas ({len(problems)}): {problems[:5]}. Se para.")
    ds = {"schema_version": "observational-v1", "dataset_id": f"capitulo2-03_5-{raw_subdir}-{start}-{end}",
          "source_repo_sha": man["source_repo_sha"], "audit_source_repo_sha": man["audit_source_repo_sha"],
          "source_data_hashes": hashes, "quality_post": {"id": man["quality_post"]["id"],
                                                         "sha256": man["quality_post"]["sha256"]},
          "units": man["units"], "stations": {s: man["stations"][s] for s in STATIONS}, "rows": rows,
          "missing_days": []}
    out = calculate(ds, methods=("pm", "hargreaves", "valiantzas", "hargreaves_rs"))
    combined = Path(workdir) / f"classical-baselines_{start}_{end}.csv"
    write_combined_csv(combined, out["rows"], {}, methods=("pm", "hargreaves", "valiantzas", "hargreaves_rs"))
    info = {"capitulo1_git_sha": git_sha(c1), "siar_science_version": version, "raw_subdir": raw_subdir,
            "raw_files_sha256": hashes, "quality_status_source": {"file": f"{QA_POST}/siar_station_audit.csv",
                                                                  "sha256": audit_sha, "by_station": status,
                                                                  "active_cutoff_date": cutoff},
            "station_metadata_source": DATASET_MANIFEST, "rows": len(rows),
            "combined_csv": combined.name, "combined_csv_sha256": sha256(combined)}
    return combined, info


def export(combined, output, keep, start, end):
    subprocess.run([sys.executable, str(ROOT / "tools/export_reference.py"), "--input", str(combined), "--output",
                    str(output), "--keep", keep, "--start", start, "--end", end], check=True,
                   stdout=subprocess.DEVNULL)


def compare(new_ref, old_ref, start, end):
    import pandas as pd
    a = pd.read_csv(new_ref)
    b = pd.read_csv(old_ref)
    b = b[(b.date >= start) & (b.date <= end)]
    j = b.merge(a, on=["station_code", "date"], how="outer", suffixes=("_old", "_new"), indicator=True)
    both = j[j._merge == "both"]
    d = (both.ET0_PM_FAO56_V1_old - both.ET0_PM_FAO56_V1_new).abs()
    res = {"rows_old": int(len(b)), "rows_new": int(len(a)), "only_old": int((j._merge == "left_only").sum()),
           "only_new": int((j._merge == "right_only").sum()),
           "pm_max_abs_diff": float(d.max()) if d.notna().any() else None,
           "pm_nan_mismatch": int((both.ET0_PM_FAO56_V1_old.isna() != both.ET0_PM_FAO56_V1_new.isna()).sum()),
           "quality_status_mismatch": int((both.quality_status_old != both.quality_status_new).sum()),
           "bytes_identical_to_slice": None}
    for c in ("ET0_HS_RA_V1", "ET0_VALIANTZAS_V1", "ET0_HG_RS_V1", "EtPMon"):
        dc = (both[c + "_old"] - both[c + "_new"]).abs()
        res[f"{c}_max_abs_diff"] = float(dc.max()) if dc.notna().any() else None
    res["evaluated_PM_mismatch"] = int((both.evaluated_PM_old != both.evaluated_PM_new).sum())
    res["observation_status_mismatch"] = int((both.observation_status_old != both.observation_status_new).sum())
    res["pass"] = bool(res["only_old"] == 0 and res["only_new"] == 0 and res["pm_nan_mismatch"] == 0
                       and res["quality_status_mismatch"] == 0 and (res["pm_max_abs_diff"] or 0) <= PM_TOL)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--capitulo1", required=True, type=Path)
    ap.add_argument("--raw-subdir", default="datos_siar_v3")
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--tag", help="sufijo de los ficheros de salida en data/reference/ (p. ej. 2026)")
    ap.add_argument("--control", action="store_true",
                    help="no escribe en data/reference: compara con reference_2020_2025.csv y siar_inputs_2020_2025.csv")
    ap.add_argument("--control-out", type=Path, help="con --control, JSON donde guardar el resultado")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        combined, info = build(a.capitulo1, a.raw_subdir, a.start, a.end, tmp)
        if a.control:
            ref, inp = Path(tmp) / "reference_ctl.csv", Path(tmp) / "siar_inputs_ctl.csv"
            export(combined, ref, REF_KEEP, a.start, a.end)
            export(combined, inp, INP_KEEP, a.start, a.end)
            res = compare(ref, ROOT / "data/reference/reference_2020_2025.csv", a.start, a.end)
            import pandas as pd
            x, y = pd.read_csv(inp), pd.read_csv(ROOT / "data/reference/siar_inputs_2020_2025.csv")
            y = y[(y.date >= a.start) & (y.date <= a.end)].reset_index(drop=True)
            res["siar_inputs_identical"] = bool(x.equals(y))
            old_lines = [ln for ln in open(ROOT / "data/reference/reference_2020_2025.csv", encoding="utf-8")
                         if ln[5:15] >= a.start and ln[5:15] <= a.end]
            new_lines = open(ref, encoding="utf-8").read().splitlines(keepends=True)[1:]
            res["bytes_identical_to_slice"] = old_lines == new_lines
            res["pass"] = bool(res["pass"] and res["siar_inputs_identical"])
            out = {"control": f"{a.start}..{a.end} frente a data/reference/reference_2020_2025.csv", **res,
                   "build": info}
            print(json.dumps(out, indent=2, ensure_ascii=False))
            if a.control_out:
                a.control_out.parent.mkdir(parents=True, exist_ok=True)
                a.control_out.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            if not res["pass"]:
                raise SystemExit("CONTROL FALLIDO: el procedimiento no reproduce la referencia existente. Se para.")
            return
        if not a.tag:
            raise SystemExit("falta --tag")
        ref = ROOT / f"data/reference/reference_{a.tag}.csv"
        inp = ROOT / f"data/reference/siar_inputs_{a.tag}.csv"
        for p in (ref, inp):
            if p.exists():
                raise SystemExit(f"{p} ya existe: no se sobrescribe.")
        export(combined, ref, REF_KEEP, a.start, a.end)
        export(combined, inp, INP_KEEP, a.start, a.end)
        for p in (ref, inp):
            m = json.loads(p.with_suffix(".manifest.json").read_text(encoding="utf-8"))
            m["source_file"] = f"{info['combined_csv']} (generado al vuelo, no se guarda)"
            m["source_sha256"] = info["combined_csv_sha256"]
            m["build"] = info
            m["procedure"] = ("tools/build_reference_from_raw.py: siar_science.pipeline.calculate + "
                              "export.write_combined_csv de Capitulo-1 sobre los CSV crudos; luego "
                              "tools/export_reference.py. quality_status arrastrado del QA POST vigente "
                              "(sin auditoria del periodo nuevo).")
            p.with_suffix(".manifest.json").write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n",
                                                       encoding="utf-8")
        print(json.dumps({"reference": str(ref), "inputs": str(inp), **info}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
