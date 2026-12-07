"""Estudio 06, fase 2: referencia PM_FAO56_V1 de Andalucia y Extremadura con el mismo codigo que Baleares.

Reutiliza tools/build_reference_from_raw.py (filas crudas, comprobaciones estructurales, siar_science de Capitulo-1,
export_reference.py) sin copiarlo. Diferencias declaradas en config/thresholds_v6_1.json:
  - metadatos de estacion (latitud, altitud) del catalogo SIAR Info/ESTACIONES guardado en data/; viento a 2 m
    (convencion SIAR, la misma que Baleares en Capitulo-1);
  - quality_status por QA automatico estructural: FAIL si el crudo falla alguna comprobacion estructural, si no PASS.

    control-baleares --capitulo1 C1   mismo camino (catalogo + build) con las 9 de Baleares y su QA POST:
                                      debe reproducir data/reference/reference_2020_2025.csv (<= 0,005 mm/dia)
    calcular --capitulo1 C1 --out DIR  QA automatico + PM de las estaciones de catalogo_descarga.csv presentes en
                                      datos_siar_v3. Escribe en DIR (FUERA del repo): reference_ae.csv,
                                      siar_inputs_ae.csv, qa_automatico.csv y conteos_pm_validos.csv; y el
                                      tramo informativo 2000-2003 de la adenda 2 (reference_ae_2000_2003.csv,
                                      siar_inputs_ae_2000_2003.csv, qa_automatico_2000_2003.csv). Solo los dos
                                      ultimos se publican antes de la lista de estaciones; la PM no se mira.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data"
RESULTS = HERE / "results"
START, END = "2004-01-01", "2026-10-31"
START_EXT, END_EXT = "2000-01-01", "2003-12-31"  # adenda 2: tramo informativo, QA y calculo por separado

_spec = importlib.util.spec_from_file_location("build_reference_from_raw", ROOT / "tools/build_reference_from_raw.py")
br = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(br)
sys.path.insert(0, str(HERE))
import catalogo  # noqa: E402


def catalog_metadata(codes):
    """latitude_deg / altitude_m del catalogo SIAR guardado (todas las regiones, tambien IB)."""
    body, _ = catalogo.load_raw()
    by = {str(r["Codigo"]).strip().upper(): r for r in catalogo.records(body)}
    out = {}
    for c in codes:
        r = by[c]
        out[c] = {"latitude_deg": round(catalogo.dms(r["Latitud"]), 6), "altitude_m": float(r["Altitud"]),
                  "wind_height_m": 2.0, "wind_height_basis": "SIAR convention accepted for v1",
                  "station_period_provenance": "catalogo SIAR Info/ESTACIONES 2026-12-01"}
    return out


def qa_automatico(c1, raw_subdir, codes, columns, start=START, end=END):
    """Estado por estacion: FAIL si hay problemas estructurales (o falta el fichero), si no PASS."""
    out = {}
    for c in codes:
        p = Path(c1) / raw_subdir / f"{c}_datos_completos.csv"
        if not p.exists():
            out[c] = {"status": "AUSENTE", "problemas": 0, "detalle": "sin fichero en " + raw_subdir, "sha256": ""}
            continue
        _, hashes, problems = br.raw_rows(c1, raw_subdir, start, end, columns, {c: "PASS"}, stations=[c])
        out[c] = {"status": "FAIL" if problems else "PASS", "problemas": len(problems),
                  "detalle": "; ".join(str(x[1:]) for x in problems[:3]), "sha256": hashes.get(p.name, "")}
    return out


def build(c1, raw_subdir, start, end, codes, status, metadata, workdir, tag):
    calculate, write_combined_csv, columns, version = br.load_siar_science(c1)
    man = json.loads((Path(c1) / br.DATASET_MANIFEST).read_text(encoding="utf-8"))
    rows, hashes, problems = br.raw_rows(c1, raw_subdir, start, end, columns, status, stations=codes)
    if problems:
        raise SystemExit(f"Comprobaciones estructurales fallidas ({len(problems)}): {problems[:5]}. Se para.")
    ds = {"schema_version": "observational-v1", "dataset_id": f"capitulo2-06-{tag}-{raw_subdir}-{start}-{end}",
          "source_repo_sha": man["source_repo_sha"], "audit_source_repo_sha": man["audit_source_repo_sha"],
          "source_data_hashes": hashes, "quality_post": {"id": man["quality_post"]["id"],
                                                         "sha256": man["quality_post"]["sha256"]},
          "units": man["units"], "stations": {s: metadata[s] for s in codes}, "rows": rows, "missing_days": []}
    methods = ("pm", "hargreaves", "valiantzas", "hargreaves_rs")
    out = calculate(ds, methods=methods)
    combined = Path(workdir) / f"classical-baselines_{tag}_{start}_{end}.csv"
    write_combined_csv(combined, out["rows"], {}, methods=methods)
    info = {"capitulo1_git_sha": br.git_sha(c1), "siar_science_version": version, "raw_subdir": raw_subdir,
            "raw_files_sha256": hashes, "quality_status_by_station": status,
            "station_metadata": metadata, "rows": len(rows), "combined_csv": combined.name,
            "combined_csv_sha256": br.sha256(combined)}
    return combined, info


def metadata_vs_manifest(c1, codes):
    man = json.loads((Path(c1) / br.DATASET_MANIFEST).read_text(encoding="utf-8"))["stations"]
    cat = catalog_metadata(codes)
    return {c: {"lat_catalogo": cat[c]["latitude_deg"], "lat_capitulo1": man[c]["latitude_deg"],
                "alt_catalogo": cat[c]["altitude_m"], "alt_capitulo1": man[c]["altitude_m"],
                "igual": abs(cat[c]["latitude_deg"] - man[c]["latitude_deg"]) < 1e-4
                and cat[c]["altitude_m"] == float(man[c]["altitude_m"])} for c in codes}


def cmd_control(c1, raw_subdir, out_json):
    codes = list(br.STATIONS)
    status, _, audit_sha = br.station_status(c1)
    meta = catalog_metadata(codes)
    start, end = "2020-01-01", "2025-12-31"
    with tempfile.TemporaryDirectory() as tmp:
        combined, info = build(c1, raw_subdir, start, end, codes, status, meta, tmp, "control_baleares")
        ref = Path(tmp) / "reference_ctl.csv"
        br.export(combined, ref, br.REF_KEEP, start, end)
        res = br.compare(ref, ROOT / "data/reference/reference_2020_2025.csv", start, end)
    res["metadatos_catalogo_vs_capitulo1"] = metadata_vs_manifest(c1, codes)
    res["pass"] = bool(res["pass"] and all(v["igual"] for v in res["metadatos_catalogo_vs_capitulo1"].values()))
    out = {"control": "camino del estudio 06 (metadatos del catalogo SIAR + build_reference_from_raw) con las 9 "
                      "estaciones de Baleares y su QA POST, 2020-2025, frente a data/reference/reference_2020_2025.csv",
           "tolerancia_mm_dia": br.PM_TOL, **res, "build": {k: v for k, v in info.items() if k != "station_metadata"},
           "qa_post_sha256": audit_sha}
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("pass", "pm_max_abs_diff", "rows_old", "rows_new", "only_old", "only_new",
                                          "pm_nan_mismatch", "quality_status_mismatch")}, indent=2))
    if not out["pass"]:
        raise SystemExit("CONTROL FALLIDO: se para.")


BATCH = 16  # estaciones por tanda: la PM es por estacion y dia, asi que el resultado no depende de la tanda


def build_batched(c1, raw_subdir, start, end, codes, out_dir, tag, suffix):
    """build + export por tandas de BATCH estaciones (las 128 de golpe pasan de 6 GB de memoria) y concatena."""
    parts = {"reference": [], "siar_inputs": []}
    infos = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(0, len(codes), BATCH):
            chunk = codes[i:i + BATCH]
            combined, info = build(c1, raw_subdir, start, end, chunk, {c: "PASS" for c in chunk},
                                   catalog_metadata(chunk), tmp, f"{tag}_{i:03d}")
            for kind, keep in (("reference", br.REF_KEEP), ("siar_inputs", br.INP_KEEP)):
                p = Path(tmp) / f"{kind}_{i:03d}.csv"
                br.export(combined, p, keep, start, end)
                parts[kind].append(p)
            combined.unlink()
            infos.append(info)
            print(f"tanda {i // BATCH + 1}: {len(chunk)} estaciones", flush=True)
        for kind, files in parts.items():  # concatena el texto tal cual (mismo formato que export_reference)
            with open(out_dir / f"{kind}_ae{suffix}.csv", "w", encoding="utf-8", newline="") as out_f:
                for j, f in enumerate(files):
                    lines = Path(f).read_text(encoding="utf-8").splitlines(keepends=True)
                    out_f.writelines(lines if j == 0 else lines[1:])
    out = {k: v for k, v in infos[0].items() if k not in ("raw_files_sha256", "quality_status_by_station",
                                                          "station_metadata", "rows", "combined_csv",
                                                          "combined_csv_sha256")}
    out["raw_files_sha256"] = {k: v for i in infos for k, v in i["raw_files_sha256"].items()}
    out["rows"] = sum(i["rows"] for i in infos)
    out["tandas"] = len(infos)
    return out


def valid_counts(reference_csv):
    """Dias con PM valida (finita y >= 0, quality_status PASS) por estacion y anio. No devuelve valores de PM."""
    import pandas as pd
    df = pd.read_csv(reference_csv, usecols=["station_code", "date", "ET0_PM_FAO56_V1", "quality_status"])
    ok = df.ET0_PM_FAO56_V1.notna() & (df.ET0_PM_FAO56_V1 >= 0) & df.quality_status.isin(["PASS", "WARN"])
    df["year"] = df.date.str[:4].astype(int)
    return (df[ok].groupby(["station_code", "year"]).size().rename("dias_pm_validos").reset_index())


def cmd_calcular(c1, raw_subdir, out_dir):
    out_dir = Path(out_dir).resolve()
    if ROOT in out_dir.parents or out_dir == ROOT:
        raise SystemExit("--out debe estar fuera del repo: la PM no entra en git hasta publicar la lista")
    out_dir.mkdir(parents=True, exist_ok=True)
    _, _, columns, _ = br.load_siar_science(c1)
    with open(catalogo.OUT_DESCARGA, newline="", encoding="utf-8") as f:
        codes = [r["station_code"] for r in csv.DictReader(f)]
    qa = qa_automatico(c1, raw_subdir, codes, columns)
    with open(out_dir / "qa_automatico.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["station_code", "qa_status", "problemas", "detalle", "raw_sha256"])
        for c in codes:
            w.writerow([c, qa[c]["status"], qa[c]["problemas"], qa[c]["detalle"], qa[c]["sha256"]])
    ok = [c for c in codes if qa[c]["status"] == "PASS"]
    info = build_batched(c1, raw_subdir, START, END, ok, out_dir, "ae", "")
    valid_counts(out_dir / "reference_ae.csv").to_csv(out_dir / "conteos_pm_validos.csv", index=False,
                                                       lineterminator="\n")
    info["qa"] = {c: qa[c]["status"] for c in codes}
    # Adenda 2: 2000-2003 aparte; una estacion con problemas solo en este tramo queda fuera de la ampliacion.
    qa_ext = qa_automatico(c1, raw_subdir, ok, columns, START_EXT, END_EXT)
    ok_ext = [c for c in ok if qa_ext[c]["status"] == "PASS"]
    with open(out_dir / "qa_automatico_2000_2003.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["station_code", "qa_status", "problemas", "detalle"])
        for c in ok:
            w.writerow([c, qa_ext[c]["status"], qa_ext[c]["problemas"], qa_ext[c]["detalle"]])
    info_ext = build_batched(c1, raw_subdir, START_EXT, END_EXT, ok_ext, out_dir, "ae_2000_2003", "_2000_2003")
    info["ampliacion_2000_2003"] = {k: v for k, v in info_ext.items() if k != "station_metadata"}
    (out_dir / "build_info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"QA: {sum(v['status'] == 'PASS' for v in qa.values())} PASS, "
          f"{sum(v['status'] == 'FAIL' for v in qa.values())} FAIL, "
          f"{sum(v['status'] == 'AUSENTE' for v in qa.values())} sin fichero. Salida en {out_dir}")


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("control-baleares", "calcular"):
        s = sub.add_parser(name)
        s.add_argument("--capitulo1", required=True, type=Path)
        s.add_argument("--raw-subdir", default="datos_siar_v3")
        if name == "calcular":
            s.add_argument("--out", required=True, type=Path)
        else:
            s.add_argument("--out", type=Path, default=RESULTS / "control_baleares.json")
    a = p.parse_args(argv)
    if a.cmd == "control-baleares":
        cmd_control(a.capitulo1, a.raw_subdir, a.out)
    else:
        cmd_calcular(a.capitulo1, a.raw_subdir, a.out)


if __name__ == "__main__":
    main()
