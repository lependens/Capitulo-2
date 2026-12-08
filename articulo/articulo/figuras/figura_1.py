"""Comunicación, figura 1: MAE de la ET0 semanal por fuente, estación no vista (F1), 2020-2025 y 2026.

Solo lee studies/05_1_lluvia_kc_dual/results/error_semanal_mae.csv (añadido post hoc del 05.1); no calcula métricas.

    python articulo/articulo/figuras/figura_1.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "studies/05_1_lluvia_kc_dual/results/error_semanal_mae.csv"
OUT = Path(__file__).resolve().parent / "figura_1_mae_semanal.png"

INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
BLUE, ORANGE = "#257de0", "#f47230"

FUENTES = [  # (etiqueta, nombre en 2020-2025, nombre en 2026)
    ("Open-Meteo sin corregir", "OM_crudo", "OM_crudo"),
    ("Estación SIAR más cercana", "PM_estacion_mas_cercana_mismo_dia", "PM_estacion_mas_cercana_mismo_dia"),
    ("Open-Meteo × coeficiente mensual", "OM_AHC_mensual_medio_entrenamiento", "OM_AHC_mensual_medio_entrenamiento"),
    ("Interpolación de la red (IDW)", "PM_IDW_estaciones_entrenamiento_mismo_dia", "PM_IDW_mismo_dia"),
    ("Open-Meteo corregido con HGB", "S0|HGB", "HGB-S0"),
    ("Media HGB + IDW", "media_S0", "media_S0"),
]


def main():
    d = pd.read_csv(SRC)
    d = d[(d.scheme == "F1_loso") & (d.periodo == "semana")].set_index(["datos", "fuente"])["mae_rel_pct"]
    fig, ax = plt.subplots(figsize=(7.2, 3.9), dpi=220)
    h = 0.36
    for i, (lab, a, b) in enumerate(FUENTES):
        y = len(FUENTES) - 1 - i
        for off, per, name, col in ((h / 2, "2020-2025", a, BLUE), (-h / 2, "2026", b, ORANGE)):
            v = d[(per, name)]
            ax.barh(y + off, v, height=h - 0.04, color=col, edgecolor="white", linewidth=0.8, zorder=3)
            ax.text(v + 0.3, y + off, f"{v:.1f}".replace(".", ","), va="center", fontsize=7, color=INK)
    ax.set_yticks(range(len(FUENTES)), [f[0] for f in reversed(FUENTES)], fontsize=8, color=INK)
    ax.set_xlim(0, 23)
    ax.set_xlabel("MAE de la ET0 semanal (% de la ET0 semanal media)", fontsize=8, color=INK2)
    ax.grid(axis="x", color=GRID, lw=0.5, zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=7.5, length=0)
    from matplotlib.patches import Patch
    ax.legend([Patch(color=BLUE), Patch(color=ORANGE)],
              ["2020–2025 (2.719 semanas)", "2026, ene–oct (353 semanas)"],
              frameon=False, fontsize=7.5, loc="lower right")
    fig.savefig(OUT, bbox_inches="tight", facecolor="white")
    print(OUT)


if __name__ == "__main__":
    main()
