"""Guarda en el repo la prevision cruda de Open-Meteo de las 126 estaciones de la peninsula (estudio 06.4, fase B).

La web (prototipo_web/semanal_peninsula.py) descarga cada dia 1.454 puntos y solo conserva lo crudo 7 dias como
artefacto. El registro guarda la ET0, pero no las variables que necesita el modelo por horizonte (HGB_PL): sin esto se
pierden. Aqui se copian solo los lotes de estaciones, byte a byte, comprobando su SHA-256. No pide nada a Open-Meteo.

    python tools/guardar_prevision_126.py CARPETA [CARPETA...]   # carpetas con el manifest.csv de la descarga
"""
import csv
import gzip
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openmeteo_et0 import store  # noqa: E402

DESTINO = ROOT / "studies" / "06_4_prevision_peninsula" / "data" / "raw_om_diario"
LOTE = "estaciones"


def guardar(origen, destino=DESTINO):
    """Copia los lotes de estaciones de una descarga. Devuelve cuantos ficheros nuevos ha guardado."""
    origen, destino = Path(origen), Path(destino)
    ya = {r["file"] for r in store.read_manifest(destino)}
    nuevos = []
    for r in store.read_manifest(origen):
        if not r["station_code"].startswith(LOTE) or r["file"] in ya:
            continue
        with gzip.open(origen / r["file"], "rb") as fh:
            if hashlib.sha256(fh.read()).hexdigest() != r["sha256_response"]:
                raise SystemExit(f"SHA-256 distinto: {r['file']}")
        (destino / r["file"]).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origen / r["file"], destino / r["file"])
        nuevos.append(r)
    if nuevos:
        mp = store.manifest_path(destino)
        nuevo = not mp.exists()
        with open(mp, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=store.MANIFEST_FIELDS)
            if nuevo:
                w.writeheader()
            w.writerows(nuevos)
    return len(nuevos)


def main(argv=None):
    total = 0
    for c in argv if argv is not None else sys.argv[1:]:
        n = guardar(c)
        print(f"{c}: {n} ficheros nuevos")
        total += n
    print(f"total: {total}; emisiones guardadas: {sorted({r['tag'] for r in store.read_manifest(DESTINO)})}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
