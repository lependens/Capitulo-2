"""Estudio 12, fase 0: boletines climatologicos mensuales de MeteoGalicia (PDF publicos). SIN VALORES.

Orientacion mientras no responde el servicio de datos diarios: NO sustituye a la muestra diaria ni decide nada.

    python studies/12_galicia/boletines.py leer    # tabla por estacion y mes: hay dato, sin datos o no se mide
    python studies/12_galicia/boletines.py bajar   # en Actions: baja los PDF, tapa los numeros y borra los PDF

`bajar` mira enero, abril, julio y octubre de 2017 a 2026 (los meses de la muestra diaria). Cada numero se cambia por
«N» en memoria, nada mas leer el PDF; solo se conserva la altura «2 m» o «10 m» si va seguida de la unidad. Los PDF no
se guardan. Una peticion cada vez, 5 s de pausa; se para a los 5 fallos seguidos o al primer 401, 403 o 429. Un 404
no es un fallo: quiere decir que ese boletin no esta en esa direccion.
"""
from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
_s = importlib.util.spec_from_file_location("recoger12", HERE / "recoger.py")
recoger = importlib.util.module_from_spec(_s)
_s.loader.exec_module(recoger)

BASE = "https://www.meteogalicia.gal/datosred/infoweb/clima/"
RUTAS = ("informes/estacions/mensuais/{a}/{a}{m:02d}_es.pdf", "informes/estacions/mensuais/{a}/{a}{m:02d}_gl.pdf",
         "web/pdfsMensuais/{a}/resumoGL{a}{m:02d}.pdf")
MESES = [(a, m) for a in range(2017, 2027) for m in (1, 4, 7, 10)]
INTERES = re.compile(r"Boletín")  # las paginas de la tabla (al recoger se miraron tambien las de texto)


def tapar(palabras):
    """Lista de textos sin ningun numero. `2 m`, `10 m`, `2m` y `10m` se conservan: son alturas de sensor."""
    out = []
    for i, p in enumerate(palabras):
        sig = palabras[i + 1] if i + 1 < len(palabras) else ""
        if re.fullmatch(r"\(?(2|10)m\)?", p) or (p in ("2", "10") and re.fullmatch(r"m\)?", sig)):
            out.append(p)
        elif "9999" in p:
            out.append("SIN_DATO")
        else:
            out.append(re.sub(r"[-+]?\d+(?:[.,:/]\d+)*", "N", p))
    return out


def bajar():
    import fitz  # PyMuPDF
    parada, registro, fallos = DATA / "parada_boletines.json", [], 0
    if parada.exists():
        print("parada anterior, no se pide nada", flush=True)
        return
    paginas, motivo = [], None
    for a, m in MESES:
        for ruta in RUTAS:
            if registro:
                time.sleep(recoger.PAUSA_S)
            url = BASE + ruta.format(a=a, m=m)
            fila = {"mes": f"{a}-{m:02d}", "url": url, "utc": recoger.ahora()}
            registro.append(fila)
            try:
                req = urllib.request.Request(url, headers={"User-Agent": recoger.AGENTE})
                with urllib.request.urlopen(req, timeout=120) as r:
                    crudo = r.read()
                fila["http"] = 200
                if not crudo.startswith(b"%PDF"):
                    fila["error"] = "no es un PDF"
                    fallos = 0
                    continue
                fila.update(bytes=len(crudo), sha256=hashlib.sha256(crudo).hexdigest())
                doc = fitz.open(stream=crudo, filetype="pdf")
                fila["paginas"] = len(doc)
                for n, pag in enumerate(doc, 1):
                    w = sorted(pag.get_text("words"), key=lambda x: (x[5], x[6], x[7]))
                    if not INTERES.search(" ".join(x[4] for x in w)):
                        continue
                    paginas.append({"mes": fila["mes"], "pagina": n, "ancho": round(pag.rect.width), "palabras": [
                        [round(x[0]), round(x[1]), round(x[2]), round(x[3]), t]
                        for x, t in zip(w, tapar([x[4] for x in w]))]})
                fallos = 0
                break
            except urllib.error.HTTPError as e:
                fila["http"] = e.code
                if e.code in recoger.BLOQUEOS:
                    motivo = f"HTTP {e.code} en {url}"
                fallos = 0 if e.code == 404 else fallos + 1
            except Exception as e:  # noqa: BLE001
                fila["error"] = type(e).__name__
                fallos += 1
            if fallos >= recoger.MAX_FALLOS:
                motivo = "5 fallos seguidos"
            if motivo:
                break
        print(registro[-1]["mes"], registro[-1].get("http"), registro[-1].get("error"), registro[-1]["url"][-45:], flush=True)
        if motivo:
            parada.write_text(json.dumps({"motivo": motivo, "utc": recoger.ahora()}) + "\n", encoding="utf-8")
            break
    (DATA / "boletines_peticiones.json").write_text(json.dumps(
        {"fuente": "MeteoGalicia (Xunta de Galicia)", "parada": motivo, "peticiones": registro},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(DATA / "boletines_tapados.json.gz", "wb") as fb, gzip.GzipFile(fileobj=fb, mode="wb", mtime=0, filename="") as g:
        g.write(json.dumps(paginas, ensure_ascii=False).encode("utf-8"))
    print("peticiones:", len(registro), "paginas:", len(paginas), "parada:", motivo, flush=True)


# ---------------------------------------------------------------- lectura de la tabla (ya sin numeros)

# Columnas de «Boletin Mensual Climatologico»: 23 por estacion. Solo interesan estas (desde 0).
COLUMNAS = {"tmax": 1, "tmin": 4, "hrmax": 12, "hrmin": 13, "radiacion": 16, "viento": 17}
N_COL = 23
MARCA = re.compile(r"SIN_DATO|\*\*|--|N|-")
FILA = re.compile(r"^(\**)\s*(\D*?[^\W\d_][^\d]*?)\s+((?:(?:SIN_DATO|\*\*|--|N|-)\s*){%d})$" % N_COL)
DICE = {"N": "si", "--": "sin datos", "SIN_DATO": "sin datos", "-": "no mide", "**": "no mide"}


def lineas(palabras, margen=4):
    """Palabras de una pagina agrupadas en lineas de texto, por la altura del centro."""
    out = []
    for w in sorted(palabras, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        c = (w[1] + w[3]) / 2
        if out and abs(out[-1][0] - c) <= margen:
            out[-1][1].append(w)
        else:
            out.append((c, [w]))
    return [" ".join(w[4] for w in sorted(l)) for _, l in out]


def leer_fila(linea):
    """(nombre, viento por debajo de la altura de la nota (se supone 10 m; el numero esta tapado), {variable: si/sin datos/no mide}) o None si no es una fila de estacion."""
    m = FILA.match(re.sub(r"(?<=[a-zñ])N(?= )", " N", linea.strip()))  # «HérculesN N N…»: nombre pegado
    if not m:
        return None
    marcas = MARCA.findall(m.group(3))
    if len(marcas) != N_COL:
        return None
    return m.group(2).strip(), bool(m.group(1)), {k: DICE[marcas[i]] for k, i in COLUMNAS.items()}


def clave(nombre):
    import unicodedata
    s = unicodedata.normalize("NFD", nombre).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def leer():
    import csv
    with gzip.open(DATA / "boletines_tapados.json.gz", "rt", encoding="utf-8") as fh:
        paginas = json.load(fh)
    lista = json.loads((DATA / "lista_estaciones.json").read_text(encoding="utf-8"))["estaciones"]
    por_nombre = {clave(e["estacion"]): e for e in lista}
    filas, raras = [], []
    for pg in paginas:
        if not any("Boletín" in w[4] for w in pg["palabras"]):
            continue
        for l in lineas(pg["palabras"]):
            r = leer_fila(l)
            if r is None:
                if len(re.findall(r"(?<!\S)(?:N|--|-|\*\*)(?!\S)", l)) >= 8:
                    raras.append((pg["mes"], l))
                continue
            nombre, bajo, v = r
            e = por_nombre.get(clave(nombre))
            filas.append({"mes": pg["mes"], "idEstacion": e["idEstacion"] if e else "", "nombre_boletin": nombre,
                          "viento_a_menos_de_10m": int(bajo), **v})
    filas.sort(key=lambda f: (f["mes"], str(f["idEstacion"]), f["nombre_boletin"]))
    with open(DATA / "boletines.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, list(filas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    with open(DATA / "boletines_estaciones.csv", "w", encoding="utf-8", newline="") as fh:
        res = resumir(filas, lista)
        w = csv.DictWriter(fh, list(res[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(res)
    return filas, raras


def resumir(filas, lista):
    """Una fila por estacion de la lista. «Ano con datos» = algun boletin (o todos) con las cuatro variables."""
    meses = sorted({f["mes"] for f in filas})
    out = []
    for e in lista:
        suyas = [f for f in filas if f["idEstacion"] == e["idEstacion"]]
        completos = {f["mes"] for f in suyas if all(f[k] == "si" for k in COLUMNAS)}
        alguno = {int(m[:4]) for m in completos}
        todos = {a for a in alguno if all(m in completos for m in meses if m.startswith(str(a)))}
        tres = {a for a in alguno if sum(m.startswith(str(a)) for m in completos) >= 3}
        con_viento = [f for f in suyas if f["viento"] == "si"]
        out.append({"idEstacion": e["idEstacion"], "estacion": e["estacion"], "provincia": e["provincia"],
                    "altitud_m": e["altitude"], "boletines": len({f["mes"] for f in suyas}),
                    "boletines_completos": len(completos),
                    "viento_a_menos_de_10m": con_viento[-1]["viento_a_menos_de_10m"] if con_viento else "",
                    "anos_completos": " ".join(map(str, sorted(alguno))),
                    "cumpliria": int(cumple(e["altitude"], alguno)),
                    "cumpliria_3_boletines": int(cumple(e["altitude"], tres)),
                    "cumpliria_todos_los_boletines": int(cumple(e["altitude"], todos))})
    return out


def cumple(altitud, anos):
    return bool(float(altitud) < 800 and len(anos & {2017, 2018, 2019}) >= 2 and len(anos & set(range(2020, 2026))) >= 3)


if __name__ == "__main__":
    {"bajar": bajar, "leer": leer}[sys.argv[1]]()
