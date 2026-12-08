"""Informe técnico, capítulo 2: inventario de datos, fuentes, criterios y comparaciones.

Solo CUENTA filas, fechas y ficheros del repo; no calcula ninguna métrica de error.
Escribe tablas en articulo/informe_tecnico/tablas/ y dos figuras en figuras/.

    python articulo/informe_tecnico/scripts/inventario.py
    python articulo/informe_tecnico/scripts/inventario.py --refresh-git   # vuelve a pedir a GitHub las fechas de los criterios

Las fechas de los criterios (primera versión en main) se piden con `gh api` y se guardan en
tablas/criterios_fechas_git.csv; sin --refresh-git se reutiliza ese fichero.
"""

import argparse
import json
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "articulo/informe_tecnico"
TAB, FIG = OUT / "tablas", OUT / "figuras"
REPO = "lependens/Capitulo-2"

INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"  # paleta de referencia, slots 1-3 (validados todos los pares)

ISLA = {"IB01": "Ibiza", "IB11": "Formentera", "IB08": "Menorca"}  # el resto, Mallorca
ACTIVAS = ["IB01", "IB02", "IB03", "IB04", "IB05", "IB06", "IB08", "IB10", "IB11"]

# Estudio -> fichero de criterios y carpeta (solo Baleares)
ESTUDIOS = [
    ("01", "thresholds.json", "01_et0_vs_pm"),
    ("02", "thresholds_v2.json", "02_openmeteo_ahc"),
    ("03.1", "thresholds_v3_1.json", "03_1_loso_inputs_siar"),
    ("03.1.2", "thresholds_v3_1_2.json", "03_1_2_loso_sensor_red"),
    ("03.2", "thresholds_v3.json", "03_2_loso_openmeteo_ml"),
    ("03.3", "thresholds_v3_3.json", "03_3_om_red_residual"),
    ("03.4", "thresholds_v3_4.json", "03_4_agera5"),
    ("03.4.1", "thresholds_v3_4_1.json", "03_4_1_agera5_paridad"),
    ("03.4.2", "thresholds_v3_4_2.json", "03_4_2_fuentes_abiertas"),
    ("03.5", "thresholds_v3_5.json", "03_5_confirmacion_2026"),
    ("04 (fase A)", None, "04_prevision_et0"),
    ("05", "thresholds_v5.json", "05_balance_hidrico"),
    ("05.1", "thresholds_v5_1.json", "05_1_lluvia_kc_dual"),
]
NO_HIPOTESIS = {"secundario", "informativo", "informative", "prediccion_registrada"}


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
        ax.spines[s].set_linewidth(0.6)
    ax.tick_params(colors=INK2, labelsize=8, width=0.6)


def estaciones():
    st = pd.read_csv(ROOT / "config/stations.csv")
    rows = []
    for _, s in st.iterrows():
        r = {"codigo": s.station_code, "nombre": s["name"], "isla": ISLA.get(s.station_code, "Mallorca"),
             "lat": s.latitude_deg, "lon": s.longitude_deg_derived, "altitud_m": s.altitude_m}
        for per in ("2004_2019", "2020_2025", "2026"):
            ref = pd.read_csv(ROOT / f"data/reference/reference_{per}.csv")
            g = ref[ref.station_code == s.station_code]
            r[f"filas_{per}"] = len(g)
            r[f"pm_valida_{per}"] = int(g["ET0_PM_FAO56_V1"].notna().sum())
            if per == "2004_2019":
                r["primer_dia"] = g["date"].min()
        rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(TAB / "estaciones.csv", index=False)
    return df


def referencia():
    rows = []
    for per in ("2004_2019", "2020_2025", "2026"):
        ref = pd.read_csv(ROOT / f"data/reference/reference_{per}.csv")
        act = ref[ref.station_code.isin(ACTIVAS)]
        rows.append({"fichero": f"reference_{per}.csv", "filas": len(ref), "codigos": ref.station_code.nunique(),
                     "desde": ref.date.min(), "hasta": ref.date.max(),
                     "filas_9_activas": len(act), "pm_valida_9_activas": int(act["ET0_PM_FAO56_V1"].notna().sum()),
                     "codigos_inactivos": ",".join(sorted(set(ref.station_code) - set(ACTIVAS)))})
    df = pd.DataFrame(rows)
    df.to_csv(TAB / "referencia.csv", index=False)
    return df


def fuentes():
    rows = []
    for f in sorted((ROOT / "data/processed").glob("*.csv*")):
        d = pd.read_csv(f, low_memory=False)
        dc = "date" if "date" in d.columns else None
        rows.append({"tabla": f.name, "filas": len(d), "estaciones": d.station_code.nunique(),
                     "desde": d[dc].min() if dc else "", "hasta": d[dc].max() if dc else "",
                     "columnas": len(d.columns)})
    df = pd.DataFrame(rows)
    df.to_csv(TAB / "fuentes_procesadas.csv", index=False)
    m = pd.read_csv(ROOT / "data/raw/manifest.csv")
    crudos = m.groupby("product").agg(ficheros=("file", "size"), mb=("bytes", lambda x: round(x.sum() / 1e6, 1)),
                                      primera_descarga=("fetched_at_utc", "min"),
                                      ultima_descarga=("fetched_at_utc", "max")).reset_index()
    crudos.to_csv(TAB / "crudos_por_producto.csv", index=False)
    return df, crudos


def fechas_git(refresh):
    path = TAB / "criterios_fechas_git.csv"
    if refresh or not path.exists():
        rows = []
        for f in sorted((ROOT / "config").glob("thresholds*.json")):
            out = subprocess.run(["gh", "api", f"repos/{REPO}/commits?path=config/{f.name}&per_page=100",
                                  "--jq", "[.[]|.commit.committer.date]|last"], capture_output=True, text=True)
            rows.append({"fichero": f.name, "primera_version_en_main": out.stdout.strip()[:10]})
        pd.DataFrame(rows).to_csv(path, index=False)
    return pd.read_csv(path)


def criterios(refresh):
    fechas = fechas_git(refresh).set_index("fichero")["primera_version_en_main"]
    rows = []
    for f in sorted((ROOT / "config").glob("thresholds*.json")):
        d = json.load(open(f))
        h = d.get("hypotheses", {})
        hip = [k for k in h if k not in NO_HIPOTESIS] if isinstance(h, dict) else []
        estudio = next((e for e, c, _ in ESTUDIOS if c == f.name), "")
        if not estudio:
            estudio = {"thresholds_v3_6.json": "03.6", "thresholds_v4.json": "04 (fase B)",
                       "thresholds_v4_1.json": "04 (fase B, adenda)", "thresholds_v5_2.json": "05.2",
                       "thresholds_v5_2_1.json": "05.2 (adenda)", "thresholds_v7.json": "07"}.get(
                f.name, "06" + (" (adenda)" if "_v6_" in f.name else ""))
        region = "península" if estudio.startswith(("06", "07")) else "Baleares"
        rows.append({"fichero": f.name, "estudio": estudio, "region": region,
                     "primera_version_en_main": fechas.get(f.name, ""),
                     "hipotesis_con_veredicto": len(hip), "nombres": " ".join(hip)})
    df = pd.DataFrame(rows)
    df.to_csv(TAB / "criterios.csv", index=False)
    print("ficheros de criterios:", len(df), "| de Baleares:", int((df.region == "Baleares").sum()),
          "| hipótesis con veredicto en estudios de Baleares ejecutados:",
          int(df[df.estudio.isin([e for e, c, _ in ESTUDIOS if c])].hipotesis_con_veredicto.sum()))
    return df


def comparaciones():
    rows = []
    for est, crit, carpeta in ESTUDIOS:
        res = ROOT / "studies" / carpeta / "results"
        n_ic = sum(len(pd.read_csv(p)) for p in res.rglob("paired_ci*.csv")) if res.exists() else 0
        post = res / "error_semanal_ic.csv"  # añadido post hoc del 05.1 (2026-12-08)
        rows.append({"estudio": est, "criterios": crit or "(exploratorio)", "filas_ic_pareados": n_ic,
                     "filas_ic_post_hoc_articulo": len(pd.read_csv(post)) if post.exists() else 0})
    df = pd.DataFrame(rows)
    tot = {"estudio": "TOTAL", "criterios": "", "filas_ic_pareados": int(df.filas_ic_pareados.sum()),
           "filas_ic_post_hoc_articulo": int(df.filas_ic_post_hoc_articulo.sum())}
    df = pd.concat([df, pd.DataFrame([tot])], ignore_index=True)
    df.to_csv(TAB / "comparaciones_por_estudio.csv", index=False)
    return df


def fig_estaciones(st):
    fig, ax = plt.subplots(figsize=(7.2, 5.2), dpi=200)
    colores = {"Mallorca": BLUE, "Menorca": ORANGE, "Ibiza": AQUA, "Formentera": AQUA}
    for isla, g in st.groupby("isla"):
        ax.scatter(g.lon, g.lat, s=46, color=colores[isla], edgecolor="white", linewidth=1.2, zorder=3,
                   label="Ibiza y Formentera" if isla in ("Ibiza", "Formentera") else isla)
    off = {"IB02": (-8, 6, "right"), "IB04": (0, -20, "center"), "IB10": (-8, 4, "right"),
           "IB03": (8, 2, "left"), "IB05": (8, -12, "left"), "IB06": (8, 4, "left")}
    for _, s in st.iterrows():
        dx, dy, ha = off.get(s.codigo, (8, 4, "left"))
        ax.annotate(f"{s.codigo} {s.nombre} ({s.altitud_m} m)", (s.lon, s.lat), xytext=(dx, dy),
                    textcoords="offset points", fontsize=7, color=INK, ha=ha)
    h, lab = ax.get_legend_handles_labels()
    seen = dict(zip(lab, h))
    ax.legend(seen.values(), seen.keys(), frameon=False, fontsize=8, loc="lower right")
    ax.set_xlim(1.1, 4.6)
    ax.set_ylim(38.6, 40.2)
    ax.set_aspect(1 / 0.77)  # cos(39,5°): grados de longitud a escala
    ax.grid(color=GRID, lw=0.5)
    ax.set_xlabel("longitud (°E)", fontsize=8, color=INK2)
    ax.set_ylabel("latitud (°N)", fontsize=8, color=INK2)
    style(ax)
    fig.suptitle("Las 9 estaciones SIAR activas de Baleares", x=0.02, ha="left", fontsize=11, color=INK)
    fig.text(0.02, 0.92, "Coordenadas de config/stations.csv (sin línea de costa). Altitud en metros.",
             fontsize=7.5, color=INK2)
    fig.savefig(FIG / "fig_2_1_estaciones.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_cobertura(fuentes_df):
    nombres = {
        "openmeteo_archive.csv": "Open-Meteo archive (best_match)",
        "openmeteo_archive_era5s.csv": "Open-Meteo archive (ERA5-Seamless)",
        "openmeteo_archive_lluvia.csv": "Open-Meteo archive, lluvia",
        "openmeteo_historical_forecast.csv": "Open-Meteo historical_forecast",
        "openmeteo_previous_runs.csv": "Open-Meteo previous runs (best_match)",
        "openmeteo_previous_runs_ifs025.csv": "Open-Meteo previous runs (IFS 0,25°)",
        "openmeteo_forecast.csv": "Open-Meteo forecast (captura propia; fechas objetivo)",
        "era5_h_d.csv.gz": "ERA5 horario del CDS",
        "era5land_h_d.csv.gz": "ERA5-Land horario del CDS (8 estaciones)",
        "agera5.csv": "AgERA5",
        "ecmwf_ifs_daily.csv": "ECMWF abierto (captura propia; fechas objetivo)",
    }
    bars = [("PM_FAO56_V1 (referencia SIAR)", "2004-03-30", "2026-10-31", INK)]
    fd = fuentes_df.set_index("tabla")
    for t, n in nombres.items():  # en el orden del diccionario
        if t in fd.index:
            bars.append((n, fd.loc[t, "desde"], fd.loc[t, "hasta"], BLUE))
    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=200)
    for i, (n, a, b, c) in enumerate(bars):
        a, b = pd.Timestamp(a), pd.Timestamp(b)
        ax.barh(i, max((b - a).days, 45), left=a, height=0.55, color=c, edgecolor="white", zorder=3)
        ax.text(b + pd.Timedelta(days=60), i, f"{a:%Y-%m} → {b:%Y-%m}", va="center", fontsize=6.5, color=INK2)
    ax.set_yticks(range(len(bars)), [b[0] for b in bars], fontsize=7.5, color=INK)
    ax.invert_yaxis()
    for x0, x1, lab in (("2004-01-01", "2019-12-31", "DESARROLLO"), ("2020-01-01", "2025-12-31", "TEST"),
                        ("2026-01-01", "2026-10-31", "2026")):
        ax.axvspan(pd.Timestamp(x0), pd.Timestamp(x1), color=GRID, alpha=0.35 if lab != "TEST" else 0.7, lw=0,
                   zorder=0)
        ax.text(pd.Timestamp(x0) + (pd.Timestamp(x1) - pd.Timestamp(x0)) / 2, -0.9, lab, ha="center", fontsize=7,
                color=INK2)
    ax.set_xlim(pd.Timestamp("2003-06-01"), pd.Timestamp("2029-06-01"))
    ax.set_ylim(len(bars) - 0.4, -1.3)
    style(ax)
    fig.suptitle("Cobertura temporal de la referencia y de las fuentes de rejilla", x=0.01, ha="left",
                 fontsize=11, color=INK)
    fig.text(0.01, 0.92, "Tablas de data/processed y data/reference. Franjas: DESARROLLO 2004–2019, TEST 2020–2025, "
             "confirmación 2026.", fontsize=7.5, color=INK2)
    fig.savefig(FIG / "fig_2_2_cobertura.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh-git", action="store_true")
    a = ap.parse_args()
    TAB.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    st = estaciones()
    ref = referencia()
    fu, cr = fuentes()
    cri = criterios(a.refresh_git)
    com = comparaciones()
    fig_estaciones(st)
    fig_cobertura(fu)
    for name, df in (("estaciones", st), ("referencia", ref), ("fuentes", fu), ("crudos", cr),
                     ("criterios", cri), ("comparaciones", com)):
        print(f"\n== {name}\n{df.to_string(index=False)}")


if __name__ == "__main__":
    main()
