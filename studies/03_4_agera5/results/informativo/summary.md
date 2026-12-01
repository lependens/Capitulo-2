# Estudio 03.4, informativo: AgERA5 crudo

Fuente: AgERA5 v2.0 (Copernicus C3S, CC-BY 4.0, DOI 10.24381/f9c1f09d).

## ET0 cruda frente a PM_FAO56_V1 (mismos dias para las dos fuentes)

| Periodo | Cohorte | Fuente | n | RMSE | Sesgo | R2 |
|---|---|---|---:|---:|---:|---:|
| 2004-2026 | dias con PM, AgERA5 y Open-Meteo | AgERA5 | 70385 | 0.644 | +0.346 | 0.863 |
| 2004-2026 | dias con PM, AgERA5 y Open-Meteo | Open-Meteo | 70385 | 0.760 | +0.546 | 0.809 |
| 2004-2019 | dias con PM, AgERA5 y Open-Meteo | AgERA5 | 48470 | 0.614 | +0.313 | 0.876 |
| 2004-2019 | dias con PM, AgERA5 y Open-Meteo | Open-Meteo | 48470 | 0.770 | +0.557 | 0.806 |
| 2020-2025 | dias con PM, AgERA5 y Open-Meteo | AgERA5 | 19251 | 0.711 | +0.432 | 0.827 |
| 2020-2025 | dias con PM, AgERA5 y Open-Meteo | Open-Meteo | 19251 | 0.752 | +0.542 | 0.806 |
| 2026 | dias con PM, AgERA5 y Open-Meteo | AgERA5 | 2664 | 0.677 | +0.330 | 0.856 |
| 2026 | dias con PM, AgERA5 y Open-Meteo | Open-Meteo | 2664 | 0.638 | +0.384 | 0.872 |
| 2020-2025 | common_core V2 (TEST del 03.2) | AgERA5 | 19251 | 0.711 | +0.432 | 0.827 |
| 2020-2025 | common_core V2 (TEST del 03.2) | Open-Meteo | 19251 | 0.752 | +0.542 | 0.806 |

Pareada (common_core 2020-2025, 54 bloques estacion-anio): RMSE AgERA5 - Open-Meteo = -0.040 [-0.070; -0.010] mm/dia.

## Por estacion (2020-2025)

| Estacion | RMSE AgERA5 | Sesgo AgERA5 | RMSE OM | Sesgo OM |
|---|---:|---:|---:|---:|
| IB01 | 0.688 | +0.517 | 0.749 | +0.581 |
| IB02 | 0.471 | +0.092 | 0.520 | +0.333 |
| IB03 | 0.516 | +0.240 | 0.518 | +0.381 |
| IB04 | 0.558 | +0.372 | 0.727 | +0.553 |
| IB05 | 0.686 | +0.534 | 0.713 | +0.603 |
| IB06 | 0.580 | +0.360 | 0.644 | +0.500 |
| IB08 | 1.139 | +0.985 | 1.039 | +0.941 |
| IB10 | 0.819 | +0.650 | 0.915 | +0.764 |
| IB11 | 0.718 | +0.146 | 0.792 | +0.228 |

## Inputs frente al sensor SIAR (2020-2025, n = 19251)

| Variable | Fuente | Media SIAR | Media fuente | Sesgo | RMSE | Correlacion |
|---|---|---:|---:|---:|---:|---:|
| Tmax (C) | AgERA5 | 23.95 | 21.52 | -2.43 | 2.98 | 0.968 |
| Tmax (C) | Open-Meteo | 23.95 | 22.13 | -1.83 | 2.38 | 0.975 |
| Tmin (C) | AgERA5 | 11.74 | 14.53 | +2.79 | 3.70 | 0.919 |
| Tmin (C) | Open-Meteo | 11.74 | 14.98 | +3.23 | 3.96 | 0.929 |
| ea (kPa) | AgERA5 | 1.45 | 1.52 | +0.07 | 0.21 | 0.922 |
| ea (kPa) | Open-Meteo | 1.45 | 1.53 | +0.08 | 0.19 | 0.944 |
| Viento a 2 m (m/s) | AgERA5 | 1.25 | 2.58 | +1.33 | 1.65 | 0.670 |
| Viento a 2 m (m/s) | Open-Meteo | 1.25 | 2.60 | +1.35 | 1.68 | 0.680 |
| Radiacion (MJ/m2/dia) | AgERA5 | 15.35 | 17.03 | +1.67 | 3.11 | 0.939 |
| Radiacion (MJ/m2/dia) | Open-Meteo | 15.35 | 16.89 | +1.53 | 2.75 | 0.952 |
| Rango diurno (C) | AgERA5 | 12.21 | 6.99 | -5.22 | 6.11 |  |
| Rango diurno (C) | Open-Meteo | 12.21 | 7.15 | -5.06 | 5.89 |  |

## PM recalculada sustituyendo inputs del sensor por los de AgERA5

Control (todos del sensor): |PM recalculada - PM_FAO56_V1| medio = 4.38e-07 mm/dia. PM propia con todos los inputs de AgERA5 frente a la ET0 que publica AgERA5: |dif| media = 0.049.

| Escenario | RMSE | Sesgo | R2 |
|---|---:|---:|---:|
| control: todos del sensor | 0.000 | +0.000 | 1.000 |
| solo T de AgERA5 | 0.236 | -0.083 | 0.981 |
| solo HR (ea) de AgERA5 | 0.178 | -0.037 | 0.989 |
| solo viento de AgERA5 | 0.633 | +0.494 | 0.863 |
| solo Rs de AgERA5 | 0.344 | +0.169 | 0.960 |
| T + Rs de AgERA5 | 0.378 | +0.086 | 0.951 |
| T + HR de AgERA5 | 0.285 | -0.116 | 0.972 |
| todos de AgERA5 (PM propia) | 0.703 | +0.420 | 0.831 |
| ET0 nativa de AgERA5 | 0.711 | +0.432 | 0.827 |
| ET0 nativa de Open-Meteo | 0.752 | +0.542 | 0.806 |

## Celdas de rejilla (0,1 grados)

| Estacion | Celda | Distancia (km) |
|---|---|---:|
| IB01 Santa Eulalia | 39.0, 1.4 | 3.6 |
| IB02 Inca | 39.7, 2.9 | 3.8 |
| IB03 Manacor | 39.5, 3.2 | 5.7 |
| IB04 Son Ferriol | 39.6, 2.7 | 4.7 |
| IB05 Felanitx | 39.5, 3.1 | 3.0 |
| IB06 Sa Pobla | 39.8, 3.0 | 3.6 |
| IB08 Es Mercadal | 40.0, 4.1 | 0.4 |
| IB10 Calviá | 39.6, 2.5 | 6.2 |
| IB11 S' Estany des Peix | 38.7, 1.4 | 3.0 |
