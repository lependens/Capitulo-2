"""Datos del panel de capturas: que se captura, cuanto se lleva, huecos por dia, proyectos que esperan e incidencias.

Cuenta en los manifiestos y estados del repositorio (no en el estado de los workflows). Los textos (para que sirve,
proyectos, incidencias) estan escritos a mano aqui abajo: hay que revisarlos con ESTADO.md al actualizar.

    python tools/panel_capturas.py --out _panel   # escribe capturas.json, dias.json, proyectos.json, incidencias.json
"""
import argparse
import csv
import json
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TZ = ZoneInfo("Europe/Madrid")
P064 = "studies/06_4_prevision_peninsula/data/raw_ecmwf/manifest.csv"
P10 = "studies/10_mas_regiones/data/raw_ecmwf/manifest.csv"
VARS_EC = "Temperatura, punto de rocío, viento, radiación y lluvia, a 10 días"

# id, nombre, fuente, zona, estaciones, que, para que, donde se guarda, unidad, horas sin datos para avisar
CAPTURAS = [
    ("openmeteo", "Open-Meteo", "Open-Meteo", "Baleares", 9, "Previsión del tiempo y de ET0 a 16 días",
     "Medir cuánto falla la previsión de ET0 en Baleares", "GitHub, data/raw", "días", 40),
    ("ecmwf025", "ECMWF 0,25°", "ECMWF", "Baleares", 9, VARS_EC,
     "La misma prueba con una fuente abierta, que permite uso comercial", "GitHub, data/raw", "emisiones", 40),
    ("ecmwf01", "ECMWF 0,1°", "ECMWF", "Baleares", 9, VARS_EC + ", con más detalle",
     "Ver si puede sustituir a Open-Meteo si algún día se cobra o hay anuncios", "GitHub, data/raw", "emisiones", 40),
    ("ecmwf064", "ECMWF península (06.4)", "ECMWF", "Andalucía y Extremadura", 126, VARS_EC,
     "Dar la previsión de ET0 en la península con su error medido", "GitHub, release datos-06-4", "emisiones", 40),
    ("ecmwf10", "ECMWF resto de España (estudio 10)", "ECMWF", "Resto de España", 383, VARS_EC,
     "Llevar la previsión a Murcia, Castilla-La Mancha y C. Valenciana", "GitHub, release datos-10", "emisiones", 40),
    ("aemet", "AEMET Baleares", "AEMET", "Baleares", 9, "Previsión municipal a 7 días: temperatura y humedad",
     "Comparar nuestra previsión con la oficial", "GitHub, data/raw; copia en el servidor", "días", 40),
    ("siar", "SIAR Baleares", "SiAR (MAPA)", "Baleares", 8, "Previsión oficial de ET0 a unos 7 días (sin IB08)",
     "Saber si mejoramos la previsión oficial de ET0", "GitHub, data/raw; copia en el servidor", "días", 40),
    ("pen_aemet", "AEMET península", "AEMET", "Andalucía y Extremadura", 20,
     "Previsión municipal a 7 días: temperatura y humedad", "Informativa: cómo va la previsión oficial fuera de Baleares",
     "GitHub, data/raw_oficial_peninsula", "días", 40),
    ("pen_siar", "SIAR península", "SiAR (MAPA)", "Andalucía y Extremadura", 20, "Previsión oficial de ET0, 5 a 7 días",
     "Informativa: cómo va la previsión oficial fuera de Baleares", "GitHub, data/raw_oficial_peninsula", "días", 40),
    ("sonda", "Sonda O1", "SiAR (MAPA)", "Baleares", 9, "Pregunta a SIAR cada hora si ya ha publicado los datos",
     "Decidir si el lunes se puede dar la semana pasada con datos de SIAR, y a qué hora",
     "Servidor de Josep; se sube a GitHub", "consultas correctas", 4),
    ("siar_obs", "SIAR observado península", "SiAR (MAPA)", "Andalucía y Extremadura", 126,
     "Datos medidos por las estaciones, cada noche", "Datos recientes de las estaciones para la web de la península",
     "Servidor de Josep; se sube a GitHub", "noches completas", 40),
]

# nombre, que quiere saber, capturas que usa, inicio, fin, texto de la fecha, en que punto esta
PROYECTOS = [
    ("O1: a qué hora publica SIAR", "Si los datos de ayer están listos a primera hora", "Sonda O1", "2026-12-01",
     "2026-12-31", "Cierra hacia el 31 de diciembre", "24 de los 28 días válidos que necesita (hasta el 26-12)"),
    ("03.6 Semana operativa", "Si la semana pasada se da con la media o con el modelo", "Sonda O1", "", "2027-01-02",
     "Se ejecuta el 2 de enero", "Código listo; espera a que cierre O1"),
    ("Estudio 10, más regiones", "Ofrecer la previsión en Murcia, Castilla-La Mancha y C. Valenciana",
     "ECMWF resto de España", "", "2027-01-15", "Descarga en la primera quincena de enero",
     "Va detrás de las descargas del 06.4 y del 05.3"),
    ("04 fase B, previsión en Baleares", "Cuánto regar la semana que viene, con su error medido",
     "Open-Meteo, ECMWF 0,25°, AEMET y SIAR", "2026-12-09", "2027-11-30", "Veredicto el 30 de noviembre de 2027",
     "Criterios congelados; en marcha"),
    ("06.4 fase B, previsión en la península", "Lo mismo en Andalucía y Extremadura", "ECMWF península",
     "2026-12-12", "2027-11-30", "Veredicto el 30 de noviembre de 2027", "Criterios congelados; en marcha"),
    ("Fuente con licencia abierta", "Si se puede dejar Open-Meteo para cobrar o poner anuncios", "ECMWF 0,1°", "", "",
     "Sin fecha", "Acumulando datos"),
]

# abierto (si/no), fecha, titulo, que paso o que hay que hacer
INCIDENCIAS = [
    ("sí", "2027-01-12", "Renovar la clave de AEMET de GitHub",
     "Si es la del 12 de octubre, caduca hacia el 12 de enero. Si se pasa, se paran las dos capturas de AEMET."),
    ("sí", "2026-12-28", "SIAR va inestable",
     "Estuvo caído del 27-12 a las 20:41 al 28-12 a las 14:41 y después rechazó conexiones a ratos. O1 tiene poco margen."),
    ("no", "2026-12-17", "La sonda O1 se quedó colgada",
     "Parada del 14-12 a las 16:41 al 17-12 a las 10:41: SIAR dejó de poner a cero su contador por minuto. Esas horas no se recuperan."),
    ("no", "2026-12-17", "AEMET fallaba en el servidor",
     "Desde el 9-12 AEMET usa direcciones de descarga firmadas y el programa las rechazaba. En GitHub no se perdió ningún día."),
    ("no", "2026-12-17", "GitHub retrasaba o se saltaba capturas",
     "Se perdieron Open-Meteo del 2 y del 15-12 y varias emisiones de ECMWF. Desde el 17-12 hay seis intentos al día."),
    ("no", "2026-12-17", "Emisiones de ECMWF recuperadas",
     "Cinco de Baleares y dos del 06.4, desde la réplica de Google, comprobada valor a valor. Van marcadas como recuperadas."),
    ("no", "2026-12-14", "SIAR no publicó previsión",
     "Del 24-11 al 14-12 su previsión salía vacía, también en el servidor. No es un fallo nuestro y no se recupera."),
]


def rd(path):
    with open(ROOT / path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def utc(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def emisiones(rows, n_est):
    """{dia: {hora: (completa, recuperada)}} y ultima descarga."""
    est, rec = defaultdict(set), set()
    for r in rows:
        est[r["tag"]].add(r["station_code"])
        if "source=ecmwf" not in r["url"]:
            rec.add(r["tag"])
    out = defaultdict(dict)
    for tag, s in est.items():
        out[tag[:10]][tag[11:13]] = (n_est is None or len(s) >= n_est, tag in rec)
    return out, max(utc(r["fetched_at_utc"]) for r in rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    now = datetime.now(timezone.utc)
    hoy = now.astimezone(TZ).date()
    man = rd("data/raw/manifest.csv")
    dias, resumen = {}, {}   # dias[id][dia] = (estado, detalle)

    def cierra(cid, d, total, ultima):
        dias[cid] = d
        resumen[cid] = (total, ultima)

    rows = [r for r in man if r["product"] == "forecast"]
    est = defaultdict(set)
    for r in rows:
        est[r["tag"][:10]].add(r["station_code"])
    cierra("openmeteo", {k: ("completo" if len(v) >= 9 else "parcial", f"{len(v)} de 9 estaciones") for k, v in est.items()},
           len(est), max(utc(r["fetched_at_utc"]) for r in rows))

    for cid, rs, n in (("ecmwf025", [r for r in man if r["product"] == "ecmwf_ifs"], 9),
                       ("ecmwf01", [r for r in man if r["product"] == "ecmwf_ifs_0p1"], 9),
                       ("ecmwf064", rd(P064), 126), ("ecmwf10", rd(P10) if (ROOT / P10).exists() else [], None)):
        if not rs:
            continue
        if "station_code" not in rs[0]:  # estudio 10: una linea por emision
            rs = [dict(r, station_code="*") for r in rs]
        em, ult = emisiones(rs, n)
        d = {}
        for k, h in em.items():
            ok = sum(c for c, _r in h.values())
            rec = any(r for _c, r in h.values())
            d[k] = ("recuperado" if ok == 2 and rec else "completo" if ok == 2 else "parcial",
                    f"{ok} de 2 emisiones" + (", alguna recuperada" if rec else ""))
        primera = min(em)
        if "00" not in em[primera]:
            d[primera] = ("completo", "empezó con la emisión de las 12")
        cierra(cid, d, sum(len(h) for h in em.values()), ult)

    for path, ids in (("data/forecast_oficial/estado.csv", {"aemet": ("aemet", 9), "siar": ("siar", 8)}),
                      ("data/forecast_oficial_peninsula/estado.csv", {"aemet": ("pen_aemet", 20), "siar": ("pen_siar", 20)})):
        rs = rd(path)
        for src, (cid, n) in ids.items():
            ok, vacio, ult = defaultdict(set), set(), None
            for r in rs:
                if r["source"] != src:
                    continue
                t = utc(r["captured_at_utc"])
                k = t.astimezone(TZ).date().isoformat()
                if r["status"] == "ok":
                    ok[k].add(r["station_code"])
                    ult = max(ult or t, t)
                elif r["status"] == "sin_prevision":
                    vacio.add(k)
            d = {k: ("completo" if len(v) >= n else "parcial", f"{len(v)} de {n} estaciones") for k, v in ok.items()}
            for k in vacio - set(ok):
                d[k] = ("sin publicar", "SIAR no publicó previsión")
            if ult:
                cierra(cid, d, len(ok), ult)

    rs = rd("data/raw/siar_latencia/estado.csv")
    h = defaultdict(int)
    for r in rs:
        if r["estado"] == "ok":
            h[r["hora_local"][:10]] += 1
    cierra("sonda", {k: ("completo" if v >= 23 else "parcial", f"{v} de 24 horas") for k, v in h.items()}, sum(h.values()),
           max(utc(r["inicio_utc"]) for r in rs if r["estado"] == "ok"))
    primero = min(h)
    dias["sonda"][primero] = ("completo", f"{h[primero]} horas; primer día")

    rs = rd("data/raw/siar_peninsula/estado.csv")
    d = {}
    for r in rs:
        k = r["hora_local"][:10]
        if r["estado"] == "ok":
            d[k] = ("completo", "noche completa")
        elif d.get(k, ("",))[0] != "completo":
            d[k] = ("parcial", "noche parcial; se puede volver a pedir")
    cierra("siar_obs", d, sum(v[0] == "completo" for v in d.values()), max(utc(r["fin_utc"]) for r in rs))

    cap, filas = [], []
    for i, (cid, nombre, fuente, zona, n, que, para, donde, unidad, margen) in enumerate(CAPTURAS):
        if cid not in dias:
            continue
        d, (total, ult) = dias[cid], resumen[cid]
        ini = date.fromisoformat(min(d))
        k, faltan = ini, []
        while k <= hoy:
            s = k.isoformat()
            est_, det = d.get(s, ("falta", "sin datos"))
            if k == hoy and est_ in ("falta", "parcial"):
                est_, det = "en curso", "hoy, todavía en marcha" + ("" if s not in d else f": {det}")
            if est_ == "falta":
                faltan.append(k)
            filas.append({"captura": cid, "dia": s, "estado": est_, "detalle": det})
            k += timedelta(1)
        parciales = sum(1 for f in filas if f["captura"] == cid and f["estado"] == "parcial")
        nopub = sum(1 for f in filas if f["captura"] == cid and f["estado"] == "sin publicar")
        dd = lambda n: f"{n} día" if n == 1 else f"{n} días"  # noqa: E731
        huecos = [t for t in (f"{dd(len(faltan))} sin datos" if faltan else "", f"{dd(parciales)} a medias" if parciales else "",
                              f"{dd(nopub)} en que SIAR no publicó" if nopub else "") if t]
        ok = (now - ult).total_seconds() / 3600 <= margen
        cap.append({"id": cid, "orden": i, "nombre": nombre, "fuente": fuente, "zona": zona, "estaciones": n, "que": que,
                    "para": para, "donde": donde, "desde": ini.isoformat(), "total": total, "unidad": unidad,
                    "dias_sin_datos": len(faltan), "dias_parciales": parciales, "huecos": "; ".join(huecos) or "ninguno",
                    "ultima": ult.astimezone(TZ).strftime("%Y-%m-%d %H:%M"), "al_dia": "sí" if ok else "no",
                    "revisado": now.astimezone(TZ).strftime("%Y-%m-%d %H:%M")})
    code = Path(__file__).read_text(encoding="utf-8")
    meta = [{"label": "tools/panel_capturas.py", "value": code, "type": "code", "lang": "python"},
            {"label": "Entrada", "value": "manifiestos y estados de lependens/Capitulo-2, rama main"}]
    pro = [dict(zip(("nombre", "pregunta", "usa", "inicio", "fin", "cuando", "punto"), p), orden=i) for i, p in enumerate(PROYECTOS)]
    inc = [dict(zip(("abierto", "fecha", "titulo", "texto"), p), orden=i) for i, p in enumerate(INCIDENCIAS)]
    a.out.mkdir(parents=True, exist_ok=True)
    for name, r in (("capturas", cap), ("dias", filas), ("proyectos", pro), ("incidencias", inc)):
        (a.out / f"{name}.json").write_text(json.dumps({"rows": r, "meta": meta if name in ("capturas", "dias") else meta[1:]},
                                                       ensure_ascii=False), encoding="utf-8")
    for c in cap:
        print(c["al_dia"], c["id"], c["desde"], c["total"], c["unidad"], "sin datos", c["dias_sin_datos"], "parciales",
              c["dias_parciales"], c["ultima"])


if __name__ == "__main__":
    main()
