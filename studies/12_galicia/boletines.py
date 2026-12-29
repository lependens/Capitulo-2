"""Estudio 12, fase 0: boletines climatologicos mensuales de MeteoGalicia (PDF publicos). SIN VALORES.

Orientacion mientras no responde el servicio de datos diarios: NO sustituye a la muestra diaria ni decide nada.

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
INTERES = re.compile(r"irradiaci|humidade|humedad|vento|viento", re.I)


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


if __name__ == "__main__":
    {"bajar": bajar}[sys.argv[1]]()
