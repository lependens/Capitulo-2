"""Estudio 12: segunda consulta por turno, con idEst de unas pocas estaciones. SIN VALORES.

Pedida por Josep el 1-1-2027: la consulta de toda la red (publicacion.py) fallo 7 de 8 veces el primer dia, y las que
pedian estaciones concretas respondieron. Aqui se mide eso aparte. publicacion.py y publicacion.csv no cambian.

    python studies/12_galicia/publicacion_id.py vigilar | resumen

- Mismas reglas que publicacion.py (anteayer como control, un reintento al minuto solo si falla, mismas paradas).
- 8 minutos despues de cada turno de la otra, para no coincidir con ella ni con su reintento. Del 2 al 7 de enero.
- Seis estaciones: la util de codigo mas bajo de cada provincia, mas Monforte (10171) y Monforte-CFEA (19064). De las
  utiles solo se anota cuantas tienen dato; como en la fase 0, los valores se descartan en memoria.
- Resultado en data/publicacion_id.csv. Si cualquiera de las dos medidas esta parada, esta no pide nada.
"""
import csv
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("publicacion12", HERE / "publicacion.py")
P = importlib.util.module_from_spec(_s)
_s.loader.exec_module(P)  # copia propia del modulo: lo que se cambia aqui no toca a publicacion.py

PARADA_RED = P.PARADA
_pedir = P.pedir


def estaciones(ruta=HERE / "data" / "estaciones_meteogalicia.csv"):
    primera = {}
    with open(ruta, encoding="utf-8") as fh:
        for f in csv.DictReader(fh):
            if f["util_3de4"] == "1":
                p = f["provincia"]
                primera[p] = min(primera.get(p, 10 ** 9), int(f["idEstacion"]))
    return sorted([str(i) for i in primera.values()] + ["10171", "19064"])


IDS = estaciones()
P.DIAS = P.DIAS[1:]
P.HORAS = tuple(f"{h[:2]}:{int(h[3:]) + 8:02d}" for h in P.HORAS)
P.RUTA = P.DATA / "publicacion_id.csv"
P.PARADA = P.DATA / "parada_publicacion_id.json"
P.pedir = lambda cliente, desde, hasta, **mas: _pedir(cliente, desde, hasta, idEst=",".join(IDS), **mas)

if __name__ == "__main__":
    if sys.argv[1] == "resumen":
        for x in P.resumen()[0]:
            print(x)
        print(P.resumen()[1])
    elif PARADA_RED.exists():
        print("la medida de la red esta parada: no se pide nada")
        Path("/tmp/queda").write_text("no", encoding="utf-8")
    else:
        P.vigilar()
