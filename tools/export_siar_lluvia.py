"""Exporta la precipitacion diaria SIAR de las estaciones activas desde Capitulo-1 (estudio 05).

Lee datos_siar_baleares/IBxx_datos_completos.csv (columna Precipitacion) de las estaciones de
config/stations.csv y escribe un CSV pequeno (station_code, date, precip_mm) con un .manifest.json que guarda
el SHA256 de cada fichero de origen y del resultado. No modifica nada existente: si la salida ya existe, para.

Uso:
    python tools/export_siar_lluvia.py --input-dir <Capitulo-1>/datos_siar_baleares \
        --output data/reference/siar_lluvia_2020_2025.csv [--source-commit <sha de Capitulo-1>]

Origen de datos: SiAR (MAPA); citar siempre.
"""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0.stations import load_stations  # noqa: E402


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_station(path, code, start, end):
    """Devuelve [(fecha, precip)] del periodo. Fechas duplicadas o lluvia negativa: error (no se corrige en silencio)."""
    out, seen = [], set()
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        for col in ("Fecha", "Precipitacion"):
            if col not in (rd.fieldnames or []):
                raise SystemExit(f"{path.name}: falta la columna {col!r}")
        for r in rd:
            d = r["Fecha"][:10]
            if not (start <= d <= end):
                continue
            if d in seen:
                raise SystemExit(f"{path.name}: fecha duplicada {d}")
            seen.add(d)
            v = r["Precipitacion"].strip()
            if v == "":
                continue  # sin dato: no se escribe la fila
            x = float(v)
            if x < 0:
                raise SystemExit(f"{path.name}: precipitacion negativa el {d}")
            out.append((d, x))
    return sorted(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--end", default="2025-12-31")
    ap.add_argument("--source-commit", default="", help="commit de Capitulo-1 del que salen los ficheros")
    a = ap.parse_args(argv)

    if a.output.exists():
        raise SystemExit(f"{a.output} ya existe: no se sobrescribe")
    codes = [s.code for s in load_stations()]
    rows, sources = [], {}
    for c in codes:
        p = a.input_dir / f"{c}_datos_completos.csv"
        if not p.exists():
            raise SystemExit(f"Falta {p}")
        sources[p.name] = sha256(p)
        rows += [(c, d, x) for d, x in read_station(p, c, a.start, a.end)]

    a.output.parent.mkdir(parents=True, exist_ok=True)
    with open(a.output, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["station_code", "date", "precip_mm"])
        for c, d, x in rows:
            w.writerow([c, d, f"{x:g}"])

    meta = {
        "source_repo": "lependens/Capitulo-1",
        "source_commit": a.source_commit,
        "source_dir": "datos_siar_baleares",
        "source_column": "Precipitacion",
        "source_sha256": sources,
        "output_file": a.output.name,
        "output_sha256": sha256(a.output),
        "rows": len(rows),
        "stations": codes,
        "period": [a.start, a.end],
        "columns": ["station_code", "date", "precip_mm"],
        "note": "Precipitacion diaria SIAR (mm) de cada estacion; los dias sin dato no tienen fila. Origen de datos: SiAR (MAPA); citar siempre.",
    }
    man = a.output.with_suffix(".manifest.json")
    man.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{a.output}: {len(rows)} filas; {man}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
