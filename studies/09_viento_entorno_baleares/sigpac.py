"""Estudio 09, A3 y A4: agregados de los recintos SIGPAC de Baleares (se ejecuta en Actions; necesita geopandas).

Entrada: carpeta con las paginas ESRI JSON (gzip) de recintos SIGPAC descargadas por tools/download_09.py. Salida (en results/, pequena, en git):
- sigpac_fracciones.csv: por punto (9 SiAR y estaciones AEMET de Baleares) y radio (500 m, 1 km, 5 km):
  superficie de recintos dentro del circulo (tierra), superficie de recintos con coeficiente de regadio > 0, la
  misma ponderada por el coeficiente, y las fracciones.
- sigpac_regadio_recintos.csv.gz: recintos con coeficiente de regadio > 0: centroide (lat, lon), superficie (ha,
  de la geometria en ETRS89 UTM 31N), coeficiente, uso y municipio. A4 se calcula en local con run.py.

Reglas fijadas en la fase 0 (README) antes de calcular:
- fraccion regada (principal) = superficie de recintos con coef. de regadio > 0 dentro del circulo / superficie de
  todos los recintos dentro del circulo (SIGPAC cubre todo el territorio, asi que es la tierra del circulo: el mar
  no cuenta). Sensibilidades: ponderada por el coeficiente, y sobre el area del circulo.
- Proyeccion: EPSG:25831.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
CRS = 25831
RADII = (500, 1000, 5000)


def _signed_area(r):
    x = np.asarray([p[0] for p in r]); y = np.asarray([p[1] for p in r])
    return 0.5 * float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))


def esri_polygon(rings):
    """Anillos ESRI (exteriores en sentido horario, huecos antihorario) -> (Multi)Polygon de shapely."""
    from shapely.geometry import MultiPolygon, Point, Polygon
    rings = [[(p[0], p[1]) for p in r] for r in rings if len(r) >= 4]
    ext = [r for r in rings if _signed_area(r) < 0]
    holes = [r for r in rings if _signed_area(r) >= 0]
    if not ext:                      # orientacion invertida: se toman todos como exteriores
        ext, holes = rings, []
    polys = [[Polygon(e), []] for e in ext]
    for h in holes:
        for pp in polys:
            if pp[0].contains(Point(h[0])):
                pp[1].append(h)
                break
    out = [Polygon(p.exterior.coords, hs) for p, hs in polys]
    return out[0] if len(out) == 1 else MultiPolygon(out)


def read_pages(src: Path):
    """Paginas ESRI JSON (gzip) de tools/download_09.py -> GeoDataFrame en EPSG:25831."""
    import gzip
    import geopandas as gpd
    F = "SIGPAC_FOGAIBA."
    rows, geoms = [], []
    files = sorted(src.glob("pagina_*.json.gz"))
    for k, f in enumerate(files):
        j = json.loads(gzip.decompress(f.read_bytes()))
        for ft in j.get("features", []):
            g = ft.get("geometry") or {}
            if not g.get("rings"):
                continue
            a = ft["attributes"]
            geoms.append(esri_polygon(g["rings"]))
            rows.append({"objectid": a.get(F + "OBJECTID"), "coef_regadio": a.get(F + "COEF_REGAD") or 0,
                         "uso": a.get(F + "USO_SIGPAC") or "", "municipio": a.get(F + "MUNICIPIO")})
        if k % 100 == 0:
            print(f"  {f.name}: {len(rows)} recintos leidos", flush=True)
    return gpd.GeoDataFrame(pd.DataFrame(rows), geometry=geoms, crs=f"EPSG:{CRS}")


def points():
    from download_052 import points as pts052
    return pts052()          # 9 SiAR (config/stations.csv) y 44 AEMET (inventario del 05.2)


def fractions(rec, pts):
    import geopandas as gpd
    from shapely.geometry import Point
    P = gpd.GeoSeries([Point(lon, lat) for lat, lon in pts.values()], crs=4326).to_crs(CRS)
    sidx = rec.sindex
    rows = []
    for code, p in zip(pts, P):
        for r in RADII:
            circ = p.buffer(r, resolution=64)
            idx = sidx.query(circ, predicate="intersects")
            sub = rec.iloc[idx]
            inter = sub.geometry.intersection(circ).area.to_numpy()
            coef = sub.coef_regadio.to_numpy()
            land, irr, irrw = inter.sum(), inter[coef > 0].sum(), (inter * coef / 100).sum()
            rows.append({"punto": code, "radio_m": r, "area_circulo_ha": circ.area / 1e4, "tierra_ha": land / 1e4,
                         "regadio_ha": irr / 1e4, "regadio_ponderado_ha": irrw / 1e4,
                         "frac_regada": irr / land if land else np.nan,
                         "frac_regada_ponderada": irrw / land if land else np.nan,
                         "frac_regada_circulo": irr / circ.area})
    return pd.DataFrame(rows)


def main():
    src, res = Path(sys.argv[1]), Path(sys.argv[2])
    res.mkdir(parents=True, exist_ok=True)
    rec = read_pages(src)
    rec = rec[rec.geometry.notna() & ~rec.geometry.is_empty]
    rec["geometry"] = rec.geometry.make_valid()
    print(f"Total: {len(rec)} recintos; {int((rec.coef_regadio > 0).sum())} con coef. de regadio > 0", flush=True)
    fr = fractions(rec, points())
    fr.to_csv(res / "sigpac_fracciones.csv", index=False, float_format="%.6f")
    irr = rec[rec.coef_regadio > 0].copy()
    cen = irr.geometry.representative_point().to_crs(4326)
    out = pd.DataFrame({"lat": cen.y.round(6), "lon": cen.x.round(6), "superficie_ha": (irr.geometry.area / 1e4).round(5),
                        "coef_regadio": irr.coef_regadio, "uso": irr.uso, "municipio": irr.municipio})
    out.to_csv(res / "sigpac_regadio_recintos.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    resumen = {"recintos": int(len(rec)), "recintos_regadio": int(len(irr)),
               "ha_total": float(rec.geometry.area.sum() / 1e4), "ha_recintos_regadio": float(out.superficie_ha.sum()),
               "ha_regadas_ponderadas": float((out.superficie_ha * out.coef_regadio / 100).sum()),
               "usos_regadio_ha": out.groupby("uso").superficie_ha.sum().sort_values(ascending=False).head(15).round(1).to_dict()}
    (res / "sigpac_resumen.json").write_text(json.dumps(resumen, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(resumen, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
