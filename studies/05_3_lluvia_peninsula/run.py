"""Estudio 05.3: ejecuta el calculo (calculo.py) y escribe results/.

    python studies/05_3_lluvia_peninsula/run.py listo                    # solo comprueba si se puede calcular ya
    python studies/05_3_lluvia_peninsula/run.py real                     # SOLO con todas las descargas en main
    python studies/05_3_lluvia_peninsula/run.py baleares                 # control: reproduce R4 del 05.2 (3,62 mm)
    python studies/05_3_lluvia_peninsula/run.py inventado --escenario gana_R4 --dir /tmp/x   # datos inventados

`real` se niega a empezar si falta lluvia de Open-Meteo, si algun SHA256 no cuadra, si las entradas no son las de
origin/main o si la lista de meses quitados no es la publicada.
"""

import argparse
import importlib.util
import json
import platform
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent

def _load(nombre):
    """Modulo de esta carpeta con nombre propio: otros estudios tambien tienen un datos.py."""
    clave = f"{nombre}_del_053"
    if clave not in sys.modules:
        spec = importlib.util.spec_from_file_location(clave, HERE / f"{nombre}.py")
        sys.modules[clave] = mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    return sys.modules[clave]


C, D = _load("calculo"), _load("datos")
ROOT = D.ROOT
BALEARES = {"semanas": 2727, "mae_R4": 3.621007777417539}     # studies/05_2_.../results/hipotesis.json, H52_1


@dataclass
class Rutas:
    """De donde salen los datos. Las de verdad por defecto; con datos inventados, las mismas formas en otra carpeta."""
    estaciones: Path = D.EVALUADAS
    siar: Path = D.SIAR_CSV
    aemet: Path = D.AEMET
    om: Path = D.OM_RAW
    et0: Path = D.ET0_CSV
    salida: Path = D.RESULTS

    @classmethod
    def en(cls, d):
        d = Path(d)
        return cls(d / "estaciones.csv", d / "siar_lluvia.csv.gz", d / "aemet", d / "raw_om", d / "et0_pm.csv.gz", d / "results")


# ----------------------------------------------------------------------------------------- permiso
def motivos_para_no_calcular():
    """Lista vacia = se puede comparar con la lluvia real."""
    O, m = _load("openmeteo"), []
    faltan = len(O.pendientes())
    if faltan:
        m.append(f"faltan {faltan} trozos de la lluvia de Open-Meteo")
    if D.OM_RAW.exists():
        m += O.D4.verificar_nuevos([], D.OM_RAW)
    for csv, man, clave in ((D.SIAR_CSV, "siar_lluvia.manifest.json", "output_sha256"), (D.ET0_CSV, "et0_pm.manifest.json", "output_sha256")):
        if D.X05.sha256(csv) != json.loads((D.DATA / man).read_text(encoding="utf-8"))[clave]:
            m.append(f"{csv.name}: SHA256 distinto del manifiesto")
    for f, h in json.loads((D.AEMET / "manifest.json").read_text(encoding="utf-8"))["sha256"].items():
        if D.X05.sha256(D.AEMET / f) != h:
            m.append(f"AEMET {f}: SHA256 distinto del manifiesto")
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)  # noqa: E731
    rutas = [str(p.relative_to(ROOT)) for p in (D.DATA, D.AEMET, D.EVALUADAS, D.RESULTS / "meses_quitados.csv", ROOT / "config/thresholds_v5_3.json")]
    if git("fetch", "-q", "origin", "main").returncode or git("diff", "--quiet", "origin/main", "--", *rutas).returncode:
        m.append("las entradas o los criterios no son los de origin/main")
    if git("ls-files", "--others", "--exclude-standard", "--", *rutas).stdout.strip():
        m.append("hay entradas sin publicar")
    return m


# ----------------------------------------------------------------------------------------- calculo
def leer(r):
    ev = D.evaluadas(r.estaciones)
    com = pd.read_csv(r.estaciones).set_index("station_code").region.to_dict()
    spos, _ = D.catalogo_siar()
    _, apos = D.inventario_aemet(r.aemet)
    return {"ev": ev, "comunidad": com, "siar": D.leer_siar(r.siar), "spos": spos, "aem": D.leer_aemet(r.aemet),
            "apos": apos, "om": D.leer_om(r.om), "et0": D.leer_et0(r.et0)}


def calcular(x, siar):
    """Todo el estudio con una lluvia SIAR dada (limpia, o sin limpiar en la sensibilidad)."""
    d, km = C.fuentes(x["ev"], siar, x["spos"], x["aem"], x["apos"], x["om"])
    w = C.semanas(d)
    t = C.periodo(w, C.TEST)
    h = C.hipotesis(w)
    por_com = {c: C.tabla(g).set_index("fuente").mae.to_dict() for c, g in t.groupby(t.station_code.map(x["comunidad"]))}
    u = C.riego(d, x["et0"], siar, x["spos"])
    cr = C.comparar_riego(u, "R4", "R0")
    h["H53_3"] = C.h53_3(cr)
    sin = d[d.verdad.notna()].groupby("station_code")[C.FUENTES].agg(lambda s: int(s.isna().sum()))
    return {"d": d, "w": w, "km": km, "h": h, "regla": C.regla(h, por_com), "por_com": por_com, "u": u, "riego": cr, "sin": sin}


def informativas(r, x):
    """Comparaciones que no deciden nada."""
    t = C.periodo(r["w"], C.TEST)
    out = {"R4_lunes_menos_R0": C.comparar(t, "R4_lunes", "R0"), "R4_lunes_menos_R4": C.comparar(t, "R4_lunes", "R4")}
    for c, g in t.groupby(t.station_code.map(x["comunidad"])):
        for a, b in (("R4", "R0"), ("R4", "R2"), ("R2", "R0")):
            out[f"{a}_menos_{b}_{c}"] = C.comparar(g, a, b)
    y = C.periodo(r["w"], C.Y2026)
    if len(y):
        out.update({f"{a}_menos_{b}_2026": C.comparar(y, a, b) for a, b in (("R4", "R0"), ("R4", "R2"), ("R2", "R0"))})
    return out


def ejecutar(rutas, etiqueta):
    x = leer(rutas)
    sosp, _ = D.meses_sospechosos(x["siar"], x["spos"])
    res = rutas.salida
    res.mkdir(parents=True, exist_ok=True)
    if etiqueta == "real":
        pub = pd.read_csv(res / "meses_quitados.csv")
        if list(zip(sosp.station_code, sosp.mes)) != list(zip(pub.station_code, pub.mes)):
            raise SystemExit("la limpieza no da la lista publicada: se para")
    else:
        sosp.to_csv(res / "meses_quitados.csv", index=False)
    r = calcular(x, D.limpiar(x["siar"], sosp))
    s = calcular(x, x["siar"])
    csv = lambda t, n, dec=3: t.to_csv(res / n, index=False, float_format=f"%.{dec}f", lineterminator="\n",  # noqa: E731
                                       compression={"method": "gzip", "mtime": 0} if n.endswith(".gz") else None)
    csv(r["w"], "lluvia_semanal.csv.gz")
    tab = C.desgloses(r["w"], x["comunidad"], r["km"])
    csv(tab, "error_lluvia.csv")
    csv(pd.concat([C.tabla(g).assign(station_code=k, km=r["km"][k]) for k, g in C.periodo(r["w"], C.TEST).groupby("station_code")]), "error_por_estacion.csv")
    csv(C.dias_de_lluvia(r["d"]), "dias_de_lluvia.csv")
    csv(r["u"], "riego_unidades.csv.gz", 4)
    csv(pd.concat([C.comparar_riego(r["u"], f, "R0", p).assign(periodo=f"{p[0]}-{p[1]}") for f in C.FUENTES[1:] for p in (C.TEST, C.Y2026)]), "riego.csv")
    csv(r["sin"].reset_index(), "dias_sin_fuente.csv")
    quita = lambda h: {k: {a: b for a, b in v.items() if a in ("delta", "ic95_estaciones", "ic95_jerarquico", "cumple",  # noqa: E731
                                                              "mejora_puntos_por_cultivo")} for k, v in h.items()}
    out = {"estudio": "05.3", "datos": etiqueta, "criterios": "config/thresholds_v5_3.json", "hipotesis": r["h"], "regla": r["regla"],
           "mae_por_comunidad": r["por_com"], "informativas": informativas(r, x), "meses_quitados": len(sosp),
           "sin_limpiar": {"hipotesis": quita(s["h"]), "regla": s["regla"], "cambia_la_regla": s["regla"] != r["regla"]},
           "dias_sin_fuente_total": {f: int(r["sin"][f].sum()) for f in C.FUENTES}}
    (res / "interpretation.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (res / "resumen.md").write_text(resumen(out, tab, r["riego"]), encoding="utf-8")
    return out


def manifiesto(rutas):
    """SHA256 de entradas, codigo y resultados."""
    sha = lambda p: D.X05.sha256(p)  # noqa: E731
    git = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    man = {"generado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "commit": git,
           "python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
           "entradas": {str(p.relative_to(ROOT)): sha(p) for p in (rutas.estaciones, rutas.siar, rutas.et0, rutas.aemet / "manifest.json",
                                                                  rutas.om / "manifest.csv", ROOT / "config/thresholds_v5_3.json")},
           "codigo": {p.name: sha(p) for p in sorted(HERE.glob("*.py"))},
           "resultados": {p.name: sha(p) for p in sorted(rutas.salida.iterdir()) if p.is_file() and p.name != "manifest.json"},
           "fuentes": "SiAR (MAPA); (c) AEMET; Open-Meteo (CC BY 4.0)"}
    (rutas.salida / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------------------- resumen
NOMBRES = {"R0": "Open-Meteo (R0)", "R2": "SIAR (R2)", "R4": "SIAR + AEMET (R4)", "R4_lunes": "Lo que se vería el lunes"}
ORDEN = ["<10 km", "10-20 km", ">20 km", "<= 30 mm", "> 30 mm"]


def num(v, dec=2, signo=False):
    return f"{v:{'+' if signo else ''}.{dec}f}".replace(".", ",").replace("-", "−")


def resumen(out, tab, cr):
    """Tablas en Markdown para el README, sin interpretacion."""
    h, r = out["hipotesis"], out["regla"]
    ic = lambda v: f"[{num(v[0])}; {num(v[1])}]"  # noqa: E731
    si = lambda v: "sí" if v else "no"  # noqa: E731
    li = [] if out["datos"] == "real" else [f"> **DATOS INVENTADOS ({out['datos']}): no dicen nada de la lluvia real.**", ""]
    li += ["| Fuente | Error medio (mm/semana) | RMSE | Sesgo |", "|---|---|---|---|"]
    for t in tab[(tab.por == "periodo") & (tab.grupo == "2020-2025")].itertuples():
        li.append(f"| {NOMBRES[t.fuente]} | {num(t.mae)} | {num(t.rmse)} | {num(t.sesgo, 2, True)} ({num(t.sesgo_pct, 0, True)} %) |")
    li += ["", "| Hipótesis | Diferencia (mm/semana) | IC estaciones | IC jerárquico | Años con el mismo signo | ¿Se cumple? |", "|---|---|---|---|---|---|"]
    for k in ("H53_1", "H53_2", "H53_2b"):
        c = h[k]
        li.append(f"| {k.replace('_', '.', 1)}: {c['a']} − {c['b']} | {num(c['delta'], 2, True)} | {ic(c['ic95_estaciones'])} | "
                  f"{ic(c['ic95_jerarquico'])} | {c['anios_con_el_mismo_signo']} de {len(c['delta_por_anio'])} | {si(c['cumple'])} |")
    li += ["", "| Cultivo | Error de riego con Open-Meteo | Con SIAR + AEMET | Mejora (puntos) | IC 95 % |", "|---|---|---|---|---|"]
    for t in cr.itertuples():
        li.append(f"| {t.crop} | {num(t.error_pct_b, 1)} % | {num(t.error_pct_a, 1)} % | {num(t.mejora_puntos, 2, True)} | {ic([t.ic_lo, t.ic_hi])} |")
    li += ["", f"H53.3: {h['H53_3']['cultivos_con_mejora_de_2_puntos']} de {len(cr)} cultivos con 2 puntos o más; se cumple: {si(h['H53_3']['cumple'])}.",
           "", f"**Regla, punto {r['texto']}**", ""]
    li += [f"- {c}: {NOMBRES[f]}" for c, f in sorted(r["por_comunidad"].items())] + [f"- Aviso: {a}" for a in r["avisos"]]
    li += ["", f"Sin limpiar la lluvia SIAR, la regla {'cambia' if out['sin_limpiar']['cambia_la_regla'] else 'no cambia'}."]
    for por, titulo in (("comunidad", "Comunidad"), ("anio", "Año"), ("distancia", "Pluviómetro más cercano"), ("semanas", "Lluvia de la semana")):
        g = tab[tab.por == por]
        li += ["", f"| {titulo} | Estaciones | Semanas | " + " | ".join(NOMBRES[f] for f in C.COMUNES) + " |", "|---" * 6 + "|"]
        for k, q in sorted(g.groupby("grupo"), key=lambda kq: ORDEN.index(kq[0]) if kq[0] in ORDEN else 0):
            m = q.set_index("fuente")
            li.append(f"| {k} | {m.n_estaciones.iloc[0]} | {m.n_semanas.iloc[0]} | " + " | ".join(num(m.mae[f]) for f in C.COMUNES) + " |")
    return "\n".join(li) + "\n"


# ---------------------------------------------------------------------------------------- Baleares
def riego_baleares(d, siar, pos, cal):
    """El riego de `calculo.riego` frente al publicado en el 05 (PM de la estacion con lluvia SIAR y con la de Open-Meteo),
    en las estaciones sin dias sin verdad: en las demas, aqui esos dias llevan la misma lluvia en los dos lados (C7)."""
    M = C.R52
    ref = pd.concat(pd.read_csv(p, usecols=["station_code", "date", "ET0_PM_FAO56_V1"]) for p in (M.B.REFERENCE, M.REF_2026))
    et0 = ref.pivot(index="date", columns="station_code", values="ET0_PM_FAO56_V1").reindex(cal)
    u = C.riego(d, et0, siar, pos)
    p = pd.read_csv(ROOT / "studies/05_balance_hidrico/results/units.csv.gz")
    p = p[(p.scheme == "F1_loso") & (p.source == "PM") & (p.soil == C.SUELO)]
    p = p.pivot(index=["station_code", "year", "crop"], columns="rain", values="R").reset_index()
    j = u[(u.fuente == "R0") & u.groupby("station_code").dias_sin_verdad.transform("max").eq(0)]
    j = j.merge(p, on=["station_code", "year", "crop"])
    return {"estaciones": sorted(j.station_code.unique()), "unidades": len(j),
            "max_dif_mm": {"lluvia_SIAR": float((j.R_ref - j.siar).abs().max()), "lluvia_Open_Meteo": float((j.R - j.om).abs().max())}}


def baleares():
    """R4 del 05.2 con `calculo.fuentes` (sin limite de 50 km, que alli no lo habia): serie diaria y 3,62 mm semanales.
    Y el riego del 05 con `calculo.riego`."""
    M = C.R52
    cal = M.calendar()
    pos, siar, (aem, apos), om = M.siar_positions(), M.load_siar(cal), M.load_aemet(cal), M.load_om(cal)
    ev = dict(sorted(pos.items()))
    d, _ = C.fuentes(ev, siar, pos, aem, apos, om, radio=None)
    pub = pd.read_csv(M.RESULTS / "rain_daily_052.csv.gz", usecols=["station_code", "date", "verdad", "R0", "R2", "R4"])
    j = d.merge(pub, on=["station_code", "date"], suffixes=("", "_pub"), validate="one_to_one")
    assert len(j) == len(pub) == len(d)
    dif = {f: float((j[f] - j[f"{f}_pub"]).abs().max()) for f in ("R0", "R2", "R4")}
    huecos = {f: int((j[f].isna() != j[f"{f}_pub"].isna()).sum()) for f in ("verdad", "R0", "R2", "R4")}
    coh = M.cohort(cal, list(ev)).stack().rename("en_cohorte").rename_axis(["date", "station_code"]).reset_index()
    w = M.weekly(d.merge(coh, on=["station_code", "date"]), ["R4"]).dropna(subset=["R4"])
    w = C.periodo(w, C.TEST)
    t = C.tabla(w, ["R4"]).iloc[0]
    out = {"semanas": len(w), "mae_R4": float(t.mae_sin_ponderar), "mae_R4_mismo_peso_por_estacion": float(t.mae),
           "publicado": BALEARES, "riego": riego_baleares(d, siar, pos, cal), "max_dif_diaria_mm": dif, "dias_con_hueco_distinto": huecos}
    out["reproduce"] = bool(len(w) == BALEARES["semanas"] and abs(out["mae_R4"] - BALEARES["mae_R4"]) < 1e-9
                            and out["riego"]["unidades"] and max(out["riego"]["max_dif_mm"].values()) < 1e-3
                            and max(dif.values()) <= 5.01e-4 and not any(huecos.values()))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("que", choices=["listo", "real", "baleares", "inventado"])
    ap.add_argument("--escenario", default="gana_R4")
    ap.add_argument("--dir", type=Path)
    a = ap.parse_args(argv)
    if a.que == "baleares":
        out = baleares()
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0 if out["reproduce"] else 1
    if a.que == "inventado":
        if a.dir is None or ROOT in [a.dir.resolve(), *a.dir.resolve().parents]:
            raise SystemExit("--dir debe estar fuera del repo")
        _load("inventado").escribir(a.dir, a.escenario)
        ejecutar(Rutas.en(a.dir), f"inventado: {a.escenario}")
        print((a.dir / "results/resumen.md").read_text(encoding="utf-8"))
        return 0
    m = motivos_para_no_calcular()
    print("\n".join(["NO se puede calcular todavia:"] + [f"- {x}" for x in m]) if m else "todo listo para calcular")
    if a.que == "listo" or m:
        return 1 if m else 0
    if not baleares()["reproduce"]:
        raise SystemExit("el control de Baleares no reproduce el 05.2: se para")
    ejecutar(Rutas(), "real")
    manifiesto(Rutas())
    print((D.RESULTS / "resumen.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
