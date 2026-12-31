"""Estudio 12, fase 1: descarga de las SIETE estaciones permitidas de MeteoGalicia (config/thresholds_v12_1.json).

    python studies/12_galicia/fase1_bajar.py prueba    # 1 estacion y 1 mes: ¿admite un mes entero por peticion?
    python studies/12_galicia/fase1_bajar.py control   # 19061 a 19064, 2020-2025 (72 peticiones si admite el mes)
    python studies/12_galicia/fase1_bajar.py resto     # 10171, 10146 y 10505; solo si C1 se cumple y hay referencia

Protecciones, todas con test:
- Antes de pedir se comprueba que las siete son las del JSON y que ninguna es util (util_3de4 = 1).
- Ninguna peticion lleva otra estacion; si la respuesta trae otras, se descartan en memoria. La respuesta no se guarda.
- Solo pasan los 7 parametros del JSON: ni la ET0 ni el balance hidrico de MeteoGalicia se leen.
- Ninguna fila vale si su fecha no esta en el mes pedido.
- No se pide nada antes del 8 de enero de 2027 (NO_ANTES): mientras dura la medida de 7 dias.
- Una peticion cada vez, 5 s de pausa; parada al primer 401, 403 o 429 o a los 5 fallos seguidos (recoger.Cliente).

El servicio a veces responde vacio o con otro dia. Un mes al que le falten dias se vuelve a pedir, hasta 6 veces en total.
Si una fecha llega dos veces, se queda la ultima y se cuenta si el valor era distinto.
"""
from __future__ import annotations

import calendar
import csv
import datetime as dt
import gzip
import importlib.util
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data" / "fase1"
RESULTS = HERE / "results" / "fase1"
CONFIG = ROOT / "config" / "thresholds_v12_1.json"
ESTACIONES = HERE / "data" / "estaciones_meteogalicia.csv"
_s = importlib.util.spec_from_file_location("recoger12f1", HERE / "recoger.py")
recoger = importlib.util.module_from_spec(_s)
_s.loader.exec_module(recoger)

NO_ANTES = dt.datetime(2027, 1, 8, tzinfo=dt.timezone.utc)
VUELTAS = 6  # el 31-12-2026 fallaron 17 de 40 fechas a la primera
SIETE = ("10146", "10171", "10505", "19061", "19062", "19063", "19064")
CAMPOS = ["fecha", "idEstacion", "parametro", "codigo", "valor", "unidad"]


class Prohibido(Exception):
    """Se ha intentado algo que los criterios no permiten."""


def config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def permitidas(cfg=None, estaciones=ESTACIONES):
    """Las siete del JSON, tras comprobar que ninguna es util. Si algo no cuadra, no se sigue."""
    ids = set((cfg or config())["stations_allowed"])
    if ids != set(SIETE):
        raise Prohibido("la lista del JSON no es la de las siete estaciones")
    with open(estaciones, encoding="utf-8") as fh:
        utiles = {f["idEstacion"] for f in csv.DictReader(fh) if f["util_3de4"] == "1"}
    if not utiles or ids & utiles:
        raise Prohibido("alguna de las siete es de las utiles, o no hay lista de utiles")
    return ids


def meses(ini, fin):
    a, m = int(ini[:4]), int(ini[5:7])
    while (a, m) <= (int(fin[:4]), int(fin[5:7])):
        yield a, m
        a, m = (a, m + 1) if m < 12 else (a + 1, 1)


def dias(a, m):
    return {f"{a}-{m:02d}-{d:02d}" for d in range(1, calendar.monthrange(a, m)[1] + 1)}


def filtrar(respuesta, ids, fechas, parametros):
    """Filas permitidas de una respuesta y cuantas estaciones ajenas se han descartado."""
    filas, ajenas = [], set()
    for dia in (respuesta or {}).get("listDatosDiarios") or []:
        f = str(dia.get("data"))[:10]
        for e in dia.get("listaEstacions") or []:
            i = str(e.get("idEstacion"))
            if i not in ids:
                ajenas.add(i)
                continue
            if f not in fechas:
                continue
            for x in e.get("listaMedidas") or []:
                p = str(x.get("codigoParametro")).strip()
                if p in parametros:
                    v = x.get("valor")
                    filas.append({"fecha": f, "idEstacion": i, "parametro": p, "codigo": x.get("lnCodigoValidacion"),
                                  "valor": "" if v is None or v == recoger.SIN_VALOR else v,
                                  "unidad": str(x.get("unidade") or "").strip()})
    return filas, len(ajenas)


def pedir_mes(cliente, a, m, ids, parametros, ahora=None):
    if (ahora or dt.datetime.now(dt.timezone.utc)) < NO_ANTES:
        raise Prohibido("no se pide nada hasta el 8 de enero de 2027: esta en marcha la medida de 7 dias")
    if not set(ids) or not set(ids) <= permitidas():
        raise Prohibido("estacion no permitida: " + ",".join(sorted(ids)))
    u = calendar.monthrange(a, m)[1]
    r = cliente.pedir("datosDiariosEstacionsMeteo.action", "listDatosDiarios", idEst=",".join(sorted(ids)),
                      idParam=",".join(parametros), dataIni=f"01/{m:02d}/{a}", dataFin=f"{u}/{m:02d}/{a}",
                      request_locale="gl")
    return filtrar(r, set(ids), dias(a, m), set(parametros))


def tareas(grupo, cfg):
    """[(anio, mes, estaciones)] de cada grupo."""
    s = cfg["stations_allowed"]
    control = [i for i in s if s[i]["papel"] == "CONTROL"]
    if grupo == "prueba":
        return [(2020, 1, control[:1])]
    if grupo == "control":
        return [(a, m, control) for a, m in meses(*cfg["period"]["main"])]
    t = {}
    for i in s:
        if i not in control:
            for am in meses(*cfg["period"]["rozas" if s[i]["papel"].startswith("INFORMATIVA") else "main"]):
                t.setdefault(am, []).append(i)
    return [(a, m, ids) for (a, m), ids in sorted(t.items())]


def permiso(grupo, results=RESULTS):
    """`resto` exige C1 cumplido y la referencia de parejas ya calculada."""
    if grupo != "resto":
        return
    c1 = results / "control_C1.json"
    if not c1.exists() or json.loads(c1.read_text(encoding="utf-8")).get("cumple") is not True:
        raise Prohibido("C1 no esta cumplido: no se abren 10171, 10146 y 10505")
    if not (results / "referencia_parejas.csv").exists():
        raise Prohibido("falta la referencia de parejas SIAR")


def bajar(grupo, cliente=None, data=DATA, results=RESULTS, ahora=None):
    cfg = config()
    permitidas(cfg)
    permiso(grupo, results)
    data.mkdir(parents=True, exist_ok=True)
    cliente = cliente or recoger.Cliente(parada=data / "parada.json")
    params, filas, info, parada = cfg["data"]["variables"], {}, [], None
    pendientes = tareas(grupo, cfg)
    distintas = 0
    try:
        for vuelta in range(1, (1 if grupo == "prueba" else VUELTAS) + 1):
            faltan = []
            for a, m, ids in pendientes:
                nuevas, ajenas = pedir_mes(cliente, a, m, ids, params, ahora)
                for f in nuevas:
                    k = (f["fecha"], f["idEstacion"], f["parametro"])
                    distintas += k in filas and filas[k] != f
                    filas[k] = f
                hay = {k[0] for k in filas} & dias(a, m)
                info.append({"vuelta": vuelta, "mes": f"{a}-{m:02d}", "estaciones": sorted(ids), "dias": len(hay),
                             "dias_del_mes": len(dias(a, m)), "estaciones_ajenas_descartadas": ajenas})
                print(info[-1], flush=True)
                if len(hay) < len(dias(a, m)):
                    faltan.append((a, m, ids))
            pendientes = faltan
            if not faltan:
                break
    except recoger.Parada as e:
        parada = str(e)
    escribir(data / f"valores_{grupo}.csv.gz", filas.values())
    (data / f"peticiones_{grupo}.json").write_text(json.dumps(
        {"fuente": "MeteoGalicia, Consellería de Medio Ambiente e Cambio Climático, Xunta de Galicia",
         "licencia": "CC BY-SA 4.0", "parada": parada, "meses_incompletos": [f"{a}-{m:02d}" for a, m, _ in pendientes],
         "filas_que_cambiaron_al_repetir": distintas, "meses": info, "peticiones": cliente.registro},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("peticiones:", cliente.peticiones, "filas:", len(filas), "parada:", parada, flush=True)
    return filas


def escribir(ruta, filas):
    s = io.StringIO()
    w = csv.DictWriter(s, CAMPOS, lineterminator="\n")
    w.writeheader()
    w.writerows(sorted(filas, key=lambda f: (f["idEstacion"], f["fecha"], f["parametro"])))
    with open(ruta, "wb") as fb, gzip.GzipFile(fileobj=fb, mode="wb", mtime=0, filename="") as g:
        g.write(s.getvalue().encode("utf-8"))


if __name__ == "__main__":
    bajar(sys.argv[1])
