"""Prototipo web, zonas nuevas (Murcia y Castilla-La Mancha): descarga y calculo diario. NO ACTIVAS todavia.

Usa el codigo de semanal_peninsula.py sin copiarlo; aqui solo esta lo que cambia (zonas/zonas.py explica por que):
estaciones y rejilla de la zona, IDW con las estaciones de las tres redes, M* tambien en el marcador (no ha visto estas
estaciones), error publicado del 07 y textos.

    python prototipo_web/semanal_zonas.py descargar|calcular|pagina|marcador [--zona Z] [--fecha F]
    python prototipo_web/semanal_zonas.py activas      # site/data/zonas.json: que zonas ensena la pagina
    python prototipo_web/semanal_zonas.py gasto        # llamadas diarias a Open-Meteo, sin pedir nada

C. Valenciana y Aragon (zonas.NUEVAS, 2027-01-02) estan APAGADAS: sin CV_ACTIVA o ARAGON_ACTIVA = si no se descargan
ni se calculan, y MURCIA_CLM_ACTIVA no las enciende. La C. Valenciana va DESPUES de Murcia y CLM: CV_ACTIVA solo cuenta
si MURCIA_CLM_ACTIVA tambien es «si» (usa sus estaciones en la IDW). El workflow ya la conoce; a Aragon, todavia no.

Se activa con la variable del repo MURCIA_CLM_ACTIVA = si (workflow prototipo-web), cuando acaben las descargas del
06.4, el 05.3 y el 10 (Josep, 2026-12-28). Mejor un lunes: la descarga trae los 7 dias anteriores y la semana pasada
sale completa desde el primer dia.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE / "zonas"))
import zonas as Z  # noqa: E402

CAPTURAS_AE = ROOT / "data" / "raw" / "siar_peninsula" / "capturas"
CAPTURAS = ROOT / "data" / "raw" / "siar_murcia_clm" / "capturas"
CAPTURAS_CVA = ROOT / "data" / "raw" / "siar_cv_aragon" / "capturas"     # sin instalar en el servidor
SITE_DATA = HERE / "site" / "data"
ORIGEN = {z: f"{z}/ultimo.json" for z in Z.TODAS}
EXCLUIR_IDW = {"J01"}


class SinClima(dict):
    """Zonas sin media historica: la pagina recibe null en cada dia y el marcador la da por ausente."""

    def __missing__(self, estacion):
        return defaultdict(lambda: None)


def capturas_de(zona):
    return CAPTURAS_CVA if zona in Z.NUEVAS else CAPTURAS


def encendidas():
    """Las que calcula la ejecucion sin --zona: Murcia y CLM como siempre; las nuevas, solo con su variable a «si»
    (y, si tiene «despues_de», tambien con esa)."""
    return list(Z.ZONAS) + [z for z, v in Z.NUEVAS.items()
                            if all(os.environ.get(x) == "si" for x in (v["variable"], v.get("despues_de")) if x)]


def cod(zona):
    """El codigo de la peninsula configurado para una zona."""
    clave = f"prototipo_semanal_{zona}"
    if clave in sys.modules:
        return sys.modules[clave]
    P = Z.modulo(clave, HERE / "semanal_peninsula.py")
    fz = Z.ficha(zona)
    nueva = Z.NUEVAS.get(zona)
    P.REGION = zona
    P.FICHA, P.REJILLA, P.CLIMA = Z.ruta_ficha(zona), Z.ruta_rejilla(zona), Z.ruta_clima(zona)
    P.PRODUCT = f"forecast_rejilla_{zona}"
    P.MAX_PESO = {"murcia": 250, "castilla_la_mancha": 1000, "comunitat_valenciana": 500, "aragon": 800}[zona]
    P.AHC_SIN = None
    P.FUENTE_CAP = "SIAR (MAPA), API; captura diaria del servidor (data/raw/siar_murcia_clm/capturas)"
    P.CAMPO_E = "ET0 estimada: 0,5 x M* + 0,5 x IDW de la EtPMon SIAR del dia (red de las cuatro regiones, sin J01); sin IDW, M*"
    if nueva:
        P.CAMPO_E = "ET0 estimada: 0,5 x M* + 0,5 x IDW de la EtPMon SIAR del dia (redes de zonas.NUEVAS, sin J01); sin IDW, M*"
    P.CAMPO_EL = "estaciones: M* (no las ha visto) + IDW sin la estacion (marcador)"
    n = len(fz["estaciones"])
    if fz["error_et0"] is None:
        P.ERRORES = {"estimacion": "sin medir", "prevision": "experimental, sin medir", "lluvia": "Open-Meteo, sin medir"}
        aviso = "Descriptivo y experimental; el error de la estimacion todavia no se ha medido."
        P.clima = SinClima
    else:
        pct = f"{fz['error_et0']['valor_pct']:.1f}".replace(".", ",")
        estudio = fz["error_et0"]["estudio"]
        P.ERRORES = {"estimacion": f"{estudio}: error absoluto medio de la ET0 semanal {pct} % (2020-2025, {fz['error_et0']['estaciones']} estaciones)",
                     "prevision": "experimental, sin error conocido (estudio 10)", "lluvia": "Open-Meteo, sin error conocido"}
        aviso = f"Descriptivo y experimental; el error publicado de la estimacion es el del {estudio}."
    P.MARCADOR_TXT = {"aviso": aviso,
                      "que": f"ET0 que publica SIAR (EtPMon) en las {n} estaciones de {fz['nombre']}",
                      "estimacion_sin": "M*, que no ha visto la estacion, + IDW sin la estacion",
                      "prevision_ahc": "prevision cruda x AHC mensual de Andalucia y Extremadura (no ha visto la estacion)"}

    def modelos(fi):
        m = fi["m_estrella"]
        star = P._cargar(ROOT / m["fichero"], m["sha256"], fi)
        return star, {0: star}

    def red_idw(fi, f, capturas):
        AE = json.loads(Z.FICHA_AE.read_text(encoding="utf-8"))["estaciones"]
        red = nueva["red"] if nueva else tuple(Z.ZONAS)          # Murcia y CLM: la red del 07, sin las nuevas
        todas = {**AE, **{c: v for z in red for c, v in Z.ficha(z)["estaciones"].items()}}
        est = [{"punto_id": c, "lat": v["lat"], "lon": v["lon"]} for c, v in sorted(todas.items()) if c not in EXCLUIR_IDW]
        codes, ver = [p["punto_id"] for p in est], {}
        for c in (CAPTURAS_AE, CAPTURAS, capturas) if nueva else (CAPTURAS_AE, capturas):
            ver.update(P.verdad(codes, f - timedelta(days=7), c))
        return est, ver

    P.modelos, P.red_idw = modelos, red_idw
    P.pluviometros = lambda *a: None          # lluvia de Open-Meteo: SIAR + AEMET no se ha probado aqui (05.3, regla 6)
    P.tabla_ahc_sin = lambda Mk: {c: {int(k): v for k, v in fz["ahc_mensual"]["valores"].items()} for c in fz["estaciones"]}
    return P


def rutas(zona, base=None):
    """Todas las rutas de una zona: se pasan siempre a mano (los valores por defecto son los de la peninsula)."""
    datos, site = (Path(base) / "datos", Path(base) / "site") if base else (HERE / "datos", SITE_DATA)
    return {"raw": datos / "semanas_zonas" / zona, "site": site / zona, "reg": site / zona / "registro"}


def descargar(zona, f, base=None, **kw):
    P, r = cod(zona), rutas(zona, base)
    P.cmd_descargar(f, raw_dir=r["raw"], rejilla=kw.pop("rejilla", P.REJILLA), reg_dir=r["reg"], **kw)


def calcular(zona, f, base=None, rejilla=None, capturas=None):
    P, r = cod(zona), rutas(zona, base)
    return P.cmd_calcular(f, raw_dir=r["raw"], rejilla=rejilla or P.REJILLA, reg_dir=r["reg"],
                          capturas=capturas or capturas_de(zona))


def pagina(zona, f, base=None, rejilla=None, capturas=None):
    P, r = cod(zona), rutas(zona, base)
    return P.cmd_pagina(f, reg_dir=r["reg"], out_dir=r["site"], rejilla=rejilla or P.REJILLA,
                        capturas=capturas or capturas_de(zona))


def marcador(zona, f, base=None, capturas=None):
    P, r = cod(zona), rutas(zona, base)
    if not list(r["reg"].glob("????-??-??.json")):
        print(f"{zona}: registro vacio, sin marcador")
        return None
    return P.cmd_marcador(f, reg_dir=r["reg"], out=r["site"] / "marcador.json", capturas=capturas or capturas_de(zona))


def activas(site=SITE_DATA):
    """La pagina solo ensena las zonas que tienen datos."""
    hay = [z for z in Z.TODAS if (Path(site) / ORIGEN[z]).exists()]
    (Path(site) / "zonas.json").write_text(json.dumps({"activas": hay}) + "\n", encoding="utf-8")
    print(json.dumps({"zonas_activas": hay}))
    return hay


def gasto(zonas=None):
    out = {}
    for z in zonas or Z.ZONAS:
        P = cod(z)
        g = P.grupos(P.S.leer_rejilla(P.REJILLA))
        out[z] = {"rejilla": sum(len(l) for c, l in g if not c.startswith(P.LOTE_EST)),
                  "estaciones": sum(len(l) for c, l in g if c.startswith(P.LOTE_EST)), "peticiones": len(g),
                  "llamadas": round(sum(P.S.peso_lote(P.S.params_lote(l)) for _c, l in g))}
    print(json.dumps(out, ensure_ascii=False))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("etapa", choices=["descargar", "calcular", "pagina", "marcador", "activas", "gasto"])
    ap.add_argument("--zona", choices=sorted(Z.TODAS), default="")
    ap.add_argument("--fecha", default="")
    a = ap.parse_args()
    if a.etapa in ("activas", "gasto"):
        activas() if a.etapa == "activas" else gasto(Z.TODAS)
        raise SystemExit(0)
    P0 = cod("murcia")
    if a.etapa in ("descargar", "calcular") and not a.fecha and P0.fuera_de_hora():
        print("zonas: en UTC todavia es el dia anterior; lo hace la siguiente ejecucion")
        raise SystemExit(0)
    fecha = date.fromisoformat(a.fecha) if a.fecha else P0.S.hoy_local()
    mal = []
    for zona in ([a.zona] if a.zona else encendidas()):           # si falla una zona, las demas siguen
        try:
            {"descargar": descargar, "calcular": calcular, "pagina": pagina, "marcador": marcador}[a.etapa](zona, fecha)
        except (Exception, SystemExit) as e:  # noqa: BLE001
            print(f"::error::{zona}, {a.etapa}: {e}")
            mal.append(zona)
    raise SystemExit(1 if mal else 0)
