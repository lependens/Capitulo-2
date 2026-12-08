"""Comunicación, figura 1: RMSE diario por estación, en la estación no vista (F1, 2020-2025).

Solo lee studies/03_2_loso_openmeteo_ml/results/metrics_by_station.csv (estudio 03.2); no calcula métricas.
Sustituye a la figura de MAE semanal de la versión 0.1 (la revisión externa pidió algo que la tabla no muestra).

    python articulo/articulo/figuras/figura_1.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "studies/03_2_loso_openmeteo_ml/results/metrics_by_station.csv"
OUT = Path(__file__).resolve().parent / "figura_1_rmse_por_estacion.png"

INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
SERIES = [  # (método en el CSV, etiqueta, color, marcador)
    ("PM_estacion_mas_cercana_mismo_dia", "Estación más cercana", "#f47230", "^"),
    ("PM_IDW_estaciones_entrenamiento_mismo_dia", "IDW de la red del día", "#00b894", "s"),
    ("S0|Ridge", "Open-Meteo + Ridge", "#8a8a8a", "D"),
    ("S0|HGB", "Open-Meteo + HGB", "#257de0", "o"),
]
NOMBRES = {"IB01": "IB01 Santa Eulalia (Ibiza)", "IB02": "IB02 Inca", "IB03": "IB03 Manacor",
           "IB04": "IB04 Son Ferriol", "IB05": "IB05 Felanitx", "IB06": "IB06 Sa Pobla",
           "IB08": "IB08 Es Mercadal (Menorca)", "IB10": "IB10 Calviá", "IB11": "IB11 S'Estany (Formentera)"}


def main():
    d = pd.read_csv(SRC)
    d = d[d.scope == "F1"].pivot_table(index="station_code", columns="method", values="rmse")
    order = list(NOMBRES)
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=220)
    for i, st in enumerate(order):
        y = len(order) - 1 - i
        vals = [d.loc[st, m] for m, *_ in SERIES]
        ax.plot([min(vals), max(vals)], [y, y], color=GRID, lw=1.2, zorder=1)
        for k, (m, lab, col, mk) in enumerate(SERIES):
            dy = (k - 1.5) * 0.13  # desplazamiento vertical para que no se tapen valores iguales
            ax.scatter(d.loc[st, m], y + dy, s=46 if m == "S0|HGB" else 34, color=col, marker=mk,
                       edgecolor="white", linewidth=1.0, zorder=3 if m == "S0|HGB" else 2,
                       label=lab if i == 0 else None)
    ax.set_ylim(-0.6, len(order) - 0.4)
    ax.set_yticks(range(len(order)), [NOMBRES[s] for s in reversed(order)], fontsize=7.5, color=INK)
    ax.set_xlabel("RMSE diario frente a la PM FAO-56 (mm/día), 2020–2025, estación no usada para entrenar",
                  fontsize=7.5, color=INK2)
    ax.grid(axis="x", color=GRID, lw=0.5, zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=7.5, length=0)
    ax.legend(frameon=False, fontsize=7.5, loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=4,
              handletextpad=0.2, columnspacing=1.2)
    fig.savefig(OUT, bbox_inches="tight", facecolor="white")
    print(OUT)


if __name__ == "__main__":
    main()
