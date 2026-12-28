"""Datos del estudio 05.3 (config/thresholds_v5_3.json): lluvia SIAR, limpieza e inventario de pluviometros.

Aqui NO se compara ninguna fuente con otra ni se calcula ningun error.

    python studies/05_3_lluvia_peninsula/datos.py siar --capitulo1 <Capitulo-1>   # data/siar_lluvia.csv.gz + manifiesto
    python studies/05_3_lluvia_peninsula/datos.py limpieza                        # results/meses_quitados.csv
    python studies/05_3_lluvia_peninsula/datos.py inventario                      # results/inventario_*.csv, fase0.json
    python studies/05_3_lluvia_peninsula/datos.py et0 --referencia reference_ae.csv.gz   # data/et0_pm.csv.gz (la PM del 06)

Detalles que el JSON no fija, decididos el 2026-12-28 antes de comparar nada:
- Red SIAR: todas las estaciones de las 16 provincias con lluvia en datos_siar_v3, menos las «bajo plastico» (adenda 4
  del 06): su pluviometro esta dentro de un invernadero.
- Mes sospechoso: la estacion tiene algun dia con dato y todos suman 0; las vecinas necesitan TODOS los dias del mes y
  hacen falta las 3 a <= 50 km. Si no las hay, el mes no se puede juzgar: se queda y se cuenta aparte.
- J01 no se evalua (no esta en las 126), pero su pluviometro cuenta como fuente: salio del 06.1 por su viento.
"""

import argparse
import calendar
import gzip
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA, RESULTS = HERE / "data", HERE / "results"
START, END = "2020-01-01", "2026-10-31"
RADIO_KM, EXCL_KM = 50.0, 2.0
MIN_VECINAS_MM, N_VECINAS, MAX_DIA = 20.0, 3, 400.0
PROV_SIAR = ("AL", "CA", "CO", "GR", "H", "J", "MA", "SE", "BA", "CC", "MU", "AB", "CR", "TO", "AV", "SA")
EVALUADAS = ROOT / "studies/06_4_prevision_peninsula/data/estaciones_064.csv"
CATALOGO = ROOT / "studies/06_andalucia_extremadura/data/catalogo_siar_estaciones.json.gz"
AEMET = ROOT / "data/raw_053/aemet"
SIAR_CSV = DATA / "siar_lluvia.csv.gz"
ET0_CSV = DATA / "et0_pm.csv.gz"
OM_RAW = DATA / "raw_om"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


L = _load("lluvia_051", ROOT / "studies/05_1_lluvia_kc_dual/lluvia.py")            # haversine e IDW
C06 = _load("catalogo_06", ROOT / "studies/06_andalucia_extremadura/catalogo.py")  # coordenadas y «bajo plastico»
X05 = _load("export_siar_lluvia", ROOT / "tools/export_siar_lluvia.py")            # lectura estricta y SHA256
D053 = _load("download_053", ROOT / "tools/download_053.py")                       # provincias y valores de AEMET


# ------------------------------------------------------------------------------------------ posiciones
def evaluadas(path=EVALUADAS):
    d = pd.read_csv(path)
    return {r.station_code: (r.latitude_deg, r.longitude_deg_derived) for r in d.itertuples()}


def catalogo_siar():
    """{codigo: (lat, lon)} de las 16 provincias sin las «bajo plastico», y la lista de estas."""
    recs = [r for r in C06.records(gzip.decompress(CATALOGO.read_bytes()))
            if "".join(c for c in r["Codigo"] if c.isalpha()) in PROV_SIAR]
    fuera = sorted(r["Codigo"] for r in recs if C06.bajo_plastico(r["Estacion"]))
    return {r["Codigo"]: (C06.dms(r["Latitud"]), C06.dms(r["Longitud"])) for r in recs if r["Codigo"] not in fuera}, fuera


def inventario_aemet(carpeta=AEMET):
    inv = json.loads((carpeta / "inventario.json").read_text(encoding="utf-8"))
    return inv, {e["indicativo"]: (D053.W._grados(e["latitud"]), D053.W._grados(e["longitud"])) for e in inv}


def calendario():
    return pd.Index(pd.date_range(START, END).strftime("%Y-%m-%d"), name="date")


# ------------------------------------------------------------------------------------------------ SIAR
def cmd_siar(capitulo1):
    src = Path(capitulo1) / "datos_siar_v3"
    if SIAR_CSV.exists():
        raise SystemExit(f"{SIAR_CSV.name} ya existe: no se sobrescribe")
    pos, plastico = catalogo_siar()
    git = lambda *a: subprocess.run(["git", "-C", str(capitulo1), *a], check=True, capture_output=True, text=True).stdout  # noqa: E731
    if git("status", "--porcelain", "--", "datos_siar_v3").strip():
        raise SystemExit("datos_siar_v3 tiene cambios sin publicar: el commit no describiria los datos")
    rows, fuentes, sin_fichero, sin_lluvia = [], {}, [], []
    for c in sorted(pos):
        p = src / f"{c}_datos_completos.csv"
        if not p.exists():
            sin_fichero.append(c)
            continue
        r = X05.read_station(p, c, START, END)  # duplicados o negativos: error, no se corrigen en silencio
        if not r:
            sin_lluvia.append(c)
            continue
        fuentes[p.name] = X05.sha256(p)
        rows += [f"{c},{d},{x:g}" for d, x in r]
    DATA.mkdir(exist_ok=True)
    SIAR_CSV.write_bytes(gzip.compress(("station_code,date,precip_mm\n" + "\n".join(rows) + "\n").encode(), mtime=0))
    man = {"fuente": "SiAR (MAPA), columna Precipitacion; citar siempre", "source_repo": "lependens/Capitulo-1",
           "source_commit": git("rev-parse", "HEAD").strip(), "source_dir": "datos_siar_v3", "period": [START, END],
           "rows": len(rows), "stations": len(fuentes), "output_file": SIAR_CSV.name, "output_sha256": X05.sha256(SIAR_CSV),
           "note": "Los dias sin dato no tienen fila. Sin limpiar: la limpieza se aplica al leer (datos.limpiar).",
           "sin_fichero_en_capitulo_1": sin_fichero, "sin_lluvia_en_el_periodo": sin_lluvia, "bajo_plastico": plastico,
           "source_sha256": fuentes}
    (DATA / "siar_lluvia.manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(fuentes)} estaciones, {len(rows)} dias con dato; sin fichero {sin_fichero}")


def leer_siar(path=SIAR_CSV):
    d = pd.read_csv(path)
    return d.pivot(index="date", columns="station_code", values="precip_mm").reindex(calendario())


# -------------------------------------------------------------------------------------------- limpieza
def meses_sospechosos(siar, pos):
    """(sospechosos, no_juzgables). Regla del JSON: suma 0 y mediana de las 3 vecinas mas cercanas con el mes completo >= 20 mm."""
    mes = siar.index.str[:7]
    suma, n = siar.groupby(mes).sum(min_count=1), siar.groupby(mes).count()
    dias = pd.Series({m: calendar.monthrange(int(m[:4]), int(m[5:]))[1] for m in suma.index})
    completa = suma.where(n.eq(dias, axis=0))
    sosp, nojuz = [], []
    for c in siar.columns:
        cerca = sorted((L.haversine(pos[c], pos[o]), o) for o in siar.columns if o != c)
        cerca = [(k, o) for k, o in cerca if k <= RADIO_KM]
        for m in suma.index[suma[c] == 0]:
            v = [(o, k, completa.at[m, o]) for k, o in cerca if not np.isnan(completa.at[m, o])][:N_VECINAS]
            med = float(np.median([x[2] for x in v])) if v else np.nan
            if v and med >= MIN_VECINAS_MM:
                (sosp if len(v) == N_VECINAS else nojuz).append(
                    {"station_code": c, "mes": m, "dias_con_dato": int(n.at[m, c]), "mediana_vecinas_mm": round(med, 1),
                     "vecinas": " ".join(f"{o}({k:.0f}km)={x:.1f}" for o, k, x in v)})
    cols = ["station_code", "mes", "dias_con_dato", "mediana_vecinas_mm", "vecinas"]
    return pd.DataFrame(sosp, columns=cols), pd.DataFrame(nojuz, columns=cols)


def limpiar(siar, sosp):
    """SIAR sin los meses sospechosos ni los dias negativos o de mas de 400 mm."""
    out = siar.where((siar >= 0) & (siar <= MAX_DIA))
    mes = out.index.str[:7]
    for r in sosp.itertuples():
        out.loc[mes == r.mes, r.station_code] = np.nan
    return out


def cmd_limpieza():
    siar, (pos, _) = leer_siar(), catalogo_siar()
    sosp, nojuz = meses_sospechosos(siar, pos)
    ev = evaluadas()
    for d in (sosp, nojuz):
        d.insert(1, "evaluada", d.station_code.isin(ev).astype(int))
    RESULTS.mkdir(exist_ok=True)
    sosp.to_csv(RESULTS / "meses_quitados.csv", index=False)
    nojuz.to_csv(RESULTS / "meses_no_juzgables.csv", index=False)
    raros = int(((siar < 0) | (siar > MAX_DIA)).sum().sum())
    lim = limpiar(siar, sosp)
    print(f"{len(sosp)} meses quitados en {sosp.station_code.nunique()} estaciones ({int(sosp.evaluada.sum())} meses en "
          f"{sosp[sosp.evaluada == 1].station_code.nunique()} de las {len(ev)} evaluadas); {len(nojuz)} no juzgables; "
          f"{raros} dias negativos o > {MAX_DIA:g} mm; dias quitados {int(siar.notna().sum().sum() - lim.notna().sum().sum())}")
    print(sosp.groupby("station_code").mes.agg(["count", "min", "max"]).to_string())
    print(nojuz.to_string())


# ------------------------------------------------------------------------------------------ inventario
def leer_aemet(carpeta=AEMET):
    fr = pd.concat(pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted(carpeta.glob("prec_*.csv.gz")))
    v = {x: D053.W.valor_aemet(x) for x in fr.prec.unique()}
    fr["mm"] = fr.prec.map(v).astype(float)
    return fr.pivot(index="fecha", columns="indicativo", values="mm").reindex(calendario())


def cmd_inventario():
    ev, (spos, _) = evaluadas(), catalogo_siar()
    inv, apos = inventario_aemet()
    aem, siar = leer_aemet(), leer_siar()
    ndias = len(aem)
    d = pd.DataFrame([{"indicativo": e["indicativo"], "nombre": e["nombre"].strip(), "provincia": D053.provincia(e),
                       "latitud": round(apos[e["indicativo"]][0], 4), "longitud": round(apos[e["indicativo"]][1], 4),
                       "altitud_m": e["altitud"]} for e in inv])
    dist = {a: min((L.haversine(p, q), s) for s, q in ev.items()) for a, p in apos.items()}
    d["evaluada_mas_cercana"] = d.indicativo.map(lambda a: dist[a][1])
    d["km"] = d.indicativo.map(lambda a: round(dist[a][0], 2))
    d["dias_con_dato"] = d.indicativo.map(lambda a: int(aem[a].notna().sum()) if a in aem else 0)
    d["pct_dias"] = (100 * d.dias_con_dato / ndias).round(1)
    d["en_red"] = ((d.km <= RADIO_KM) & (d.dias_con_dato > 0)).astype(int)
    d.to_csv(RESULTS / "inventario_aemet.csv", index=False)

    filas = []
    for s, p in ev.items():
        r = {"station_code": s}
        for red, pp, dat in (("siar", spos, siar), ("aemet", apos, aem)):
            k = {c: L.haversine(p, pp[c]) for c in dat.columns if c != s and dat[c].notna().any()}
            ok = {c: x for c, x in k.items() if EXCL_KM <= x <= RADIO_KM}
            r[f"excluidos_{red}_2km"] = " ".join(sorted(c for c, x in k.items() if x < EXCL_KM))
            r[f"n_{red}_50km"] = len(ok)
            r[f"km_{red}"] = round(min(ok.values()), 1) if ok else np.nan
            r[f"dias_sin_{red}"] = int(dat[list(ok)].isna().all(axis=1).sum()) if ok else ndias
        r["km_cualquiera"] = np.nanmin([r["km_siar"], r["km_aemet"]])
        filas.append(r)
    e = pd.DataFrame(filas)
    e.to_csv(RESULTS / "inventario_estaciones.csv", index=False)

    red = d[d.en_red == 1]
    banda = lambda x: {"<10": int((x < 10).sum()), "10-20": int(((x >= 10) & (x <= 20)).sum()), ">20": int((x > 20).sum())}  # noqa: E731
    res = {"pluviometros_inventario": len(d), "con_algun_dato": int((d.dias_con_dato > 0).sum()), "en_red_50km": len(red),
           "en_red_con_90pct": int((red.pct_dias >= 90).sum()), "en_red_con_menos_del_50pct": int((red.pct_dias < 50).sum()),
           "por_provincia": {p: {"inventario": len(g), "en_red": int(g.en_red.sum())} for p, g in d.groupby("provincia")},
           "km_al_mas_cercano": {k: {"mediana": float(e[k].median()), "maximo": float(e[k].max()), **banda(e[k])}
                                 for k in ("km_siar", "km_aemet", "km_cualquiera")},
           "pluviometros_aemet_por_estacion": {"minimo": int(e.n_aemet_50km.min()), "mediana": float(e.n_aemet_50km.median()),
                                               "maximo": int(e.n_aemet_50km.max())},
           "estaciones_con_dias_sin_aemet": int((e.dias_sin_aemet > 0).sum()),
           "estaciones_con_dias_sin_siar": int((e.dias_sin_siar > 0).sum()),
           "pares_excluidos_a_menos_de_2km": {"aemet": int((e.excluidos_aemet_2km != "").sum()),
                                              "siar": int((e.excluidos_siar_2km != "").sum())}}
    (RESULTS / "fase0.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


# ------------------------------------------------------------------------------- ET0 y Open-Meteo
def cmd_et0(referencia):
    """PM_FAO56_V1 de las 126, de reference_ae.csv.gz (release datos-06): se comprueba que es la publicada en el 06."""
    with gzip.open(referencia, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    pub = json.loads((ROOT / "studies/06_andalucia_extremadura/data/lista.manifest.json").read_text(encoding="utf-8"))
    if h != pub["pm_fuera_del_repo"]["reference_ae.csv"]:
        raise SystemExit("la referencia no es la publicada en el 06")
    d = pd.read_csv(referencia, usecols=["station_code", "date", "ET0_PM_FAO56_V1", "quality_status"])
    d = d[d.station_code.isin(evaluadas()) & d.date.between(START, END) & (d.ET0_PM_FAO56_V1 >= 0)
          & d.quality_status.isin(["PASS", "WARN"])].sort_values(["station_code", "date"])
    d = d.rename(columns={"ET0_PM_FAO56_V1": "et0_pm"})[["station_code", "date", "et0_pm"]]
    ET0_CSV.write_bytes(gzip.compress(d.to_csv(index=False, float_format="%.4f", lineterminator="\n").encode(), mtime=0))
    man = {"fuente": "PM_FAO56_V1 calculada con SiAR (MAPA) en el 06; dias validos (PASS/WARN y >= 0)",
           "origen": "release datos-06, reference_ae.csv.gz", "sha256_reference_ae.csv": h, "period": [START, END],
           "stations": int(d.station_code.nunique()), "rows": len(d), "output_sha256": X05.sha256(ET0_CSV)}
    (DATA / "et0_pm.manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(man)


def leer_et0(path=ET0_CSV):
    return pd.read_csv(path).pivot(index="date", columns="station_code", values="et0_pm").reindex(calendario())


def leer_om(raw=OM_RAW):
    """Lluvia diaria de Open-Meteo desde los crudos, con el lector del repo (gana la consulta mas reciente)."""
    sys.path.insert(0, str(ROOT / "src"))
    from openmeteo_et0 import normalize
    d = pd.DataFrame(normalize.build_archive_like("archive_lluvia", raw))[["station_code", "date", "precip_mm"]]
    d["precip_mm"] = pd.to_numeric(d.precip_mm)
    return d.pivot(index="date", columns="station_code", values="precip_mm").reindex(calendario())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="que", required=True)
    sub.add_parser("siar").add_argument("--capitulo1", required=True)
    sub.add_parser("et0").add_argument("--referencia", required=True)
    sub.add_parser("limpieza")
    sub.add_parser("inventario")
    a = ap.parse_args(argv)
    if a.que == "siar":
        cmd_siar(a.capitulo1)
    elif a.que == "et0":
        cmd_et0(a.referencia)
    else:
        {"limpieza": cmd_limpieza, "inventario": cmd_inventario}[a.que]()


if __name__ == "__main__":
    sys.exit(main())
