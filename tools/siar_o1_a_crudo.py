"""Sonda O1 (data/raw/siar_latencia/capturas) -> <estacion>_datos_completos.csv con el esquema de 23 columnas de
Capitulo-1 (datos_siar_v3), para pasarlo a tools/build_reference_from_raw.py con --raw-subdir <carpeta absoluta>.

Regla: por estacion y dia, la ULTIMA captura hecha desde el dia siguiente con todos los campos de COMPLETE (las
capturas posteriores recogen las revisiones de SIAR; el barrido diario cubre hoy-35..hoy-3). Los dias sin ninguna
captura completa (p. ej. IB08 desde el 10-12-2026, que SIAR devuelve vacio) no se escriben. Ademas escribe
capturas_usadas.csv (estacion, fecha, run_id, captura_utc, consulta) para el manifiesto.

Comprobado el 2026-12-21 en el solape con datos_siar_v3 (28-10 a 01-12-2026, 314 estacion-dia): las 21 variables
numericas coinciden exactamente, y la PM de noviembre construida desde las dos fuentes es identica.

Uso: python tools/siar_o1_a_crudo.py data/raw/siar_latencia/capturas CARPETA_SALIDA [CSV_ESTACIONES]
Con CSV_ESTACIONES (columna station_code; 06.4, fase B: capturas de la peninsula) se usan esas estaciones y no se exige
la EtPMon, que no entra en la PM (el 06 tampoco la exige). Sin el, las 9 de Baleares, como siempre.
"""
import csv, glob, sys
from pathlib import Path
SRC = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
COLS = ["Fecha","TempMedia","TempMax","HorMinTempMax","TempMin","HorMinTempMin","HumedadMedia","HumedadMax","HorMinHumMax",
        "HumedadMin","HorMinHumMin","VelViento","DirViento","VelVientoMax","HorMinVelMax","DirVientoVelMax","Radiacion",
        "Precipitacion","TempSuelo1","TempSuelo2","EtPMon","PePMon","Estacion"]
COMPLETE = ["TempMax","TempMin","TempMedia","HumedadMedia","HumedadMax","HumedadMin","VelViento","Radiacion","EtPMon"]
ST = "IB01 IB02 IB03 IB04 IB05 IB06 IB08 IB10 IB11".split()
if len(sys.argv) > 3:
    ST = [r["station_code"] for r in csv.DictReader(open(sys.argv[3], newline="", encoding="utf-8"))]
    COMPLETE.remove("EtPMon")
best = {}
for f in sorted(glob.glob(str(SRC / "????-??-??.csv"))):
    for r in csv.DictReader(open(f, newline="", encoding="utf-8")):
        if r["estacion"] not in ST or any(not (r.get(c) or "").strip() for c in COMPLETE):
            continue
        # el dia d solo se da por completo en capturas hechas desde el dia d+1 (hora local ~ fecha UTC)
        if r["captura_utc"][:10] <= r["fecha_civil"]:
            continue
        k = (r["estacion"], r["fecha_civil"])
        if k not in best or r["captura_utc"] >= best[k]["captura_utc"]:
            best[k] = r
for s in ST:
    with open(OUT / f"{s}_datos_completos.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo); w.writerow(COLS)
        for (st, d), r in sorted(best.items()):
            if st == s:
                w.writerow([d] + [r[c] for c in COLS[1:-1]] + [s])
with open(OUT / "capturas_usadas.csv", "w", newline="", encoding="utf-8") as fo:
    w = csv.writer(fo); w.writerow(["estacion", "fecha", "run_id", "captura_utc", "consulta"])
    for (st, d), r in sorted(best.items()):
        w.writerow([st, d, r["run_id"], r["captura_utc"], r["consulta"]])
print(len(best), "estacion-dia")
