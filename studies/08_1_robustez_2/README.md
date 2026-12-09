# Estudio 08.1: robustez 2 para la comunicación (post hoc declarado)

Estado: **EJECUTADO (2026-12-09), POST HOC.** Criterios en [`config/thresholds_v8_1.json`](../../config/thresholds_v8_1.json), con la lista cerrada antes de ejecutar. Responde a la revisión externa 2 (E9, E11, E12, E16–E20). Prompt en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

| Id | Qué |
|---|---|
| E9 | *Jackknife* de 2026 (H1, H2, HGB − IDW) e IC del MAE semanal de abril–septiembre por fuente |
| E11 | Comparadores sin red del día: IDW de los coeficientes mensuales y regresión mensual con término independiente |
| E12 | Sesgo por año y estación, con los cambios de ciclo del IFS marcados (solo descriptivo) |
| E16 | Comparador físico (PM con el viento corregido) completo: por estación, 2026, abril–septiembre y riego |
| E17 | IC por estación de Media − HGB |
| E18 | Ridge en 2026 y en abril–septiembre |
| E19 | *Skill* semanal frente a la climatología |
| E20 | Distancias a la estación de entrenamiento más cercana |

Todo en local y con resultados ya guardados (03.2, 03.3, 03.5, 05, 05.1, 08), salvo E11 (dos comparadores lineales) y E16 en el riego. Se publican todos.

---

# Resultados (post hoc)

> **Todo es post hoc**: datos de Baleares ya vistos en 03.2, 03.3, 03.5, 05, 05.1 y 08, y análisis pedidos por los revisores después de leer los resultados. La lista se cerró en el JSON antes de calcular y se publica entera. **Ningún veredicto prerregistrado cambia.**

**En una frase:** en 2026, H1 y H2 sí aguantan el IC por estación (*jackknife* < 0; HGB gana en 8 de 9); la PM con el viento corregido **empata con HGB-S0** con el IC por estación (HGB gana solo en 4 de 9), así que se activa la regla 2 («una corrección sencilla del sesgo, sobre todo del viento, consigue casi lo mismo que el modelo»); la IDW de coeficientes y la regresión con término independiente no mejoran el coeficiente mensual; el sesgo de HGB-S0 cambia de signo y se mueve 0,12 mm/día de 2025 a 2026 (regla 3: limitación, recalibrar), y la media HGB + IDW gana a HGB en 8 de 9 estaciones en los dos periodos.

## Cómo se ejecutó

```
python studies/08_1_robustez_2/run.py fit      # E18: 9 Ridge-S0 con el alpha del 03.2, predicen 2026 (segundos)
python studies/08_1_robustez_2/run.py report   # todo lo demás -> results/ y figures/ (~5 s)
```

`run.py` importa el 08 (que importa 03.2, 03.3, 03.5, 05 y 05.1) y no copia código. Lo nuevo es un motor de IC que da, para cualquier comparación, los tres IC que fija el JSON: bloques (estación-año en 2020–2025, estación-mes en 2026, como sus estudios de origen), *bootstrap* por estación (9 conglomerados) y *jackknife* por estación (t con 8 g. l.), más el signo en 9 estaciones. Vale para el RMSE diario, el MAE semanal (en % de la suma media de PM, con denominador fijo como el 05.1) y el error del riego (unidades estación-año del 05).

**Controles** (si alguno falla, `report` se para; `results/run_manifest.json`):

| Control | Resultado |
|---|---|
| Ridge-S0 reajustado reproduce las predicciones de 2020–2025 del 03.2 | sí (diferencia máxima 3·10⁻¹³) |
| IC de bloques de H1 en 2026 = 03.5 (−0,064 [−0,089; −0,039]) | sí |
| IC de bloques semanal = `semanal_mae.boot_pairs` del 05.1 | sí |
| *Bootstrap* por estación y *jackknife* de H1 2020–2025 = E2 del 08 | sí |
| PM con viento corregido 2020–2025 = E4.7 del 08 | sí |
| Coeficiente mensual recalculado = el publicado (03.2 y 03.5) | sí (a 10⁻⁵, redondeo del CSV) |
| Balance del 05 con PM reproduce `units.csv.gz` | sí |

Tests: `tests/test_estudio_08_1.py`.

## Decisiones de implementación (no fijadas en el JSON)

1. **E18:** el 03.5 no guardó Ridge para 2026. Se reajustan las 9 celdas Ridge-S0 del 03.2 con su alpha y sus filas de 2004–2019 (avisado antes de ejecutar). Es determinista y reproduce 2020–2025 exactamente.
2. **PM_VIENTO en 2026** (E9, E11, E16): mismo método que el E4.7 del 08, con las entradas de Open-Meteo de 2026.
3. **E11, IDW_AHC:** coeficiente mensual por estación del 03.2 (OLS por el origen, `ahc_by_station`) de las 8 de entrenamiento, ponderado por 1/d². **REG_MENSUAL:** una recta por mes con las filas de las 8 juntas (2004–2019).
4. **E12:** sesgo diario medio por año civil; 2026 es enero–octubre, así que su sesgo anual no es comparable del todo (faltan noviembre y diciembre). Ciclos del IFS con fecha de implantación: 47r1 30-06-2020, 47r2 11-05-2021, 47r3 12-10-2021, 48r1 27-06-2023, 49r1 12-11-2024, 50r1 12-05-2026. Fuente principal: la [página oficial de cambios del IFS de ECMWF](https://www.ecmwf.int/en/forecasts/documentation-and-support/changes-ecmwf-model) (47r3, 48r1, 49r1, 50r1); las anteriores, de sus páginas de implantación ([47r1](https://confluence.ecmwf.int/spaces/FCST/pages/179736603/Implementation+of+IFS+Cycle+47r1)) y del boletín de ECMWF ([47r2](https://www.ecmwf.int/sites/default/files/elibrary/2021/20115-ifs-upgrade-provides-more-skilful-ensemble-forecasts.pdf)), enlazadas desde esa página («older IFS cycles»). Regla 3: cambio de signo o salto > 0,1 mm/día entre años consecutivos.
5. **E16 riego:** balance del 05 (mismo código y mismo relleno: dentro de la cohorte falta la fuente → PM; fuera, la ET0 de la estación más cercana), F1, lluvia SIAR, 48 estación-años válidos.
6. **E19:** climatología de una semana = 7 × PM diaria media de esa semana ISO en 2004–2019; la semana evaluada toma la semana ISO de su lunes. «Climatología de la estación más cercana» = la de la estación de entrenamiento más cercana (la única que tendría una finca sin estación). *Skill* sin IC (el JSON no lo pide).
7. **E20:** «distancia a la red» = distancia media a las otras 8; también la segunda más cercana.
8. **Abril–septiembre:** semanas con el jueves en abril–septiembre (como el 08); para el RMSE diario, días de abril–septiembre.

## E9. 2026 con IC por estación; abril–septiembre con IC

`results/e9_2026_ic_por_estacion.csv` y `e9_abr_sep_mae_ic.csv`.

| 2026, RMSE diario | Δ | IC bloques (estación-mes) | IC *bootstrap* por estación | IC *jackknife* | Gana HGB | p signos |
|---|---|---|---|---|---|---|
| **H1:** HGB − coef. mensual | −0,064 | [−0,089; −0,039] | [−0,093; −0,029] | [−0,104; −0,024] | 8 de 9 | 0,04 |
| **H2:** HGB − estación más cercana | −0,083 | [−0,127; −0,036] | [−0,143; −0,031] | [−0,155; −0,011] | 8 de 9 | 0,04 |
| HGB − IDW | −0,017 | [−0,057; +0,024] | [−0,074; +0,023] | [−0,084; +0,049] | 3 de 9 | 0,51 |

En MAE semanal (2026): H1 −1,6 puntos (bloques [−2,4; −0,7]; *jackknife* [−3,3; +0,1]); H2 −1,7 ([−2,7; −0,5]; [−3,5; +0,1]); HGB − IDW −0,5 ([−1,5; +0,4]).

Lectura: **en 2026, H1 y H2 sí se sostienen con los tres IC por estación** (en 2020–2025, el *jackknife* las dejaba en el límite: E2 del 08). En la semana, el *jackknife* las deja otra vez en el límite.

**MAE semanal de abril a septiembre, con IC** (%; bloques / *bootstrap* por estación / *jackknife*):

| Fuente | 2020–2025 | 2026 |
|---|---|---|
| HGB-S0 | 7,0 [6,1; 8,0] / [5,5; 9,0] / [4,7; 9,3] | 6,1 [5,4; 6,9] / [5,0; 7,3] / [4,7; 7,6] |
| IDW | 7,2 [6,4; 8,1] / [5,7; 8,9] / [5,2; 9,2] | 6,3 [5,4; 7,2] / [4,8; 8,0] / [4,3; 8,3] |
| Media HGB + IDW | 6,2 [5,4; 7,2] / [4,7; 8,0] / [4,1; 8,4] | 5,3 [4,6; 6,0] / [4,1; 6,6] / [3,6; 7,0] |
| PM con viento corregido | 7,7 [6,6; 9,0] / [5,6; 10,6] / [4,6; 10,9] | 6,3 [5,4; 7,2] / [4,6; 8,2] / [4,1; 8,5] |
| OM × coef. mensual | 7,8 [6,6; 9,1] / [5,5; 10,8] / [4,4; 11,2] | 7,8 [6,8; 8,7] / [6,2; 9,4] / [5,9; 9,8] |
| Ridge-S0 | 8,1 [6,8; 9,6] / [5,5; 11,2] / [4,4; 11,8] | 7,2 [6,1; 8,2] / [5,2; 9,3] / [4,6; 9,8] |
| Estación más cercana | 8,3 [7,6; 9,1] / [7,5; 9,2] / [7,3; 9,4] | 7,4 [6,4; 8,4] / [6,2; 8,6] / [6,0; 8,9] |
| Open-Meteo crudo | 12,4 [11,0; 13,8] / [9,8; 15,7] / [8,6; 16,1] | 7,7 [6,2; 9,4] / [5,2; 11,1] / [3,8; 11,7] |

1.348 semanas en 2020–2025 y 212 en 2026. Con el IC por estación, la cifra «7 % en abril–septiembre» es en realidad «entre el 5 y el 9 %» según el sitio.

## E11. Comparadores sin red del día

`results/e11_comparaciones.csv`, `e11_metricas.csv` y `e11_coeficientes.csv`.

| Fuente | RMSE 2020–25 | Sesgo | MAE sem. | RMSE 2026 | Sesgo | MAE sem. |
|---|---|---|---|---|---|---|
| IDW de coeficientes mensuales | 0,497 | +0,037 | 9,7 % | 0,493 | −0,106 | 8,1 % |
| Regresión mensual con término independiente | 0,481 | +0,000 | 9,1 % | 0,503 | −0,151 | 8,5 % |
| OM × coef. mensual (media de 8) | 0,483 | −0,002 | 9,0 % | 0,503 | −0,146 | 8,5 % |
| PM con viento corregido | 0,463 | +0,128 | 9,2 % | 0,455 | −0,022 | 7,2 % |
| HGB-S0 | 0,433 | +0,042 | 7,9 % | 0,439 | −0,071 | 6,9 % |

| RMSE diario, A − HGB-S0 | Δ | IC bloques | IC *bootstrap* por estación | IC *jackknife* | HGB gana en |
|---|---|---|---|---|---|
| IDW coef. 2020–25 | +0,064 | [+0,043; +0,084] | [+0,020; +0,104] | [+0,010; +0,117] | 8 de 9 |
| Regresión 2020–25 | +0,048 | [+0,028; +0,067] | [+0,003; +0,086] | [**−0,003**; +0,099] | 7 de 9 |
| IDW coef. 2026 | +0,054 | [+0,027; +0,081] | [+0,008; +0,093] | [+0,001; +0,108] | 6 de 9 |
| Regresión 2026 | +0,064 | [+0,040; +0,086] | [+0,028; +0,095] | [+0,022; +0,106] | 8 de 9 |

Lectura: **ninguna de las dos mejora el coeficiente mensual medio.** La IDW de coeficientes es peor (+0,014 [+0,008; +0,020] en 2020–2025) y la regresión con término independiente es igual (−0,002). HGB-S0 les gana con el IC por estación, salvo la regresión en 2020–2025 con el *jackknife* (por −0,003). Comparaciones frente al coeficiente mensual y frente a PM con viento corregido, en el CSV (en 2026, PM con viento corregido gana a las dos).

## E12. Estabilidad del sesgo y ciclos del IFS (solo descriptivo)

`results/e12_sesgo_anio_estacion.csv`, `e12_ciclos_ifs.csv` y `figures/e12_sesgo_anio.png`.

![Sesgo por año](figures/e12_sesgo_anio.png)

Sesgo diario medio (mm/día), las 9 estaciones:

| Fuente | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026* |
|---|---|---|---|---|---|---|---|
| HGB-S0 | +0,01 | +0,05 | +0,02 | +0,01 | +0,10 | +0,05 | −0,07 |
| OM × coef. mensual | +0,00 | +0,00 | −0,01 | −0,03 | +0,05 | −0,03 | −0,15 |
| Open-Meteo crudo | +0,54 | +0,54 | +0,53 | +0,54 | +0,61 | +0,49 | +0,38 |

\* enero–octubre. Por estación, en el CSV (HGB-S0 va de −0,49 en IB11 2020 a +0,33 en IB08 2020).

Lectura (regla 3): **el sesgo de HGB-S0 cambia de signo y salta −0,12 mm/día de 2025 a 2026**; el de Open-Meteo crudo baja −0,12 de 2024 a 2025 y −0,11 de 2025 a 2026. En 7 de las 9 estaciones el sesgo de HGB-S0 salta más de 0,1 entre algún par de años. Se añade como **limitación para el servicio: recalibrar** (vigilar el sesgo y reajustar). Los saltos de 2024–2026 coinciden con los ciclos 49r1 (noviembre de 2024) y 50r1 (mayo de 2026), pero esto es solo una coincidencia de fechas: no se contrasta, 2026 no tiene noviembre ni diciembre, y el Open-Meteo histórico no tiene por qué usar el IFS operativo de cada momento.

## E16. Comparador físico completo (PM con Open-Meteo y viento corregido)

`results/e16_comparaciones.csv`, `e16_por_estacion.csv`, `e16_signos.csv` y `e16_riego_*.csv`.

| HGB-S0 − PM viento corregido | Δ | IC bloques | IC *bootstrap* por estación | IC *jackknife* | HGB gana en |
|---|---|---|---|---|---|
| RMSE diario 2020–25 | −0,030 | [−0,064; +0,003] | [−0,105; +0,043] | [−0,128; +0,068] | 4 de 9 |
| RMSE diario 2026 | −0,016 | [−0,050; +0,019] | [−0,076; +0,044] | [−0,092; +0,060] | 4 de 9 |
| RMSE diario abr–sep 2020–25 | −0,027 | [−0,071; +0,019] | [−0,126; +0,070] | [−0,158; +0,105] | 4 de 9 |
| MAE semanal 2020–25 (puntos) | −1,3 | [−2,5; −0,2] | [−4,1; +1,2] | [−4,5; +1,9] | 4 de 9 |
| MAE semanal 2026 | −0,3 | [−1,2; +0,6] | [−2,2; +1,5] | [−2,6; +2,1] | 5 de 9 |
| MAE semanal abr–sep 2020–25 | −0,7 | [−1,8; +0,3] | [−3,3; +1,6] | [−3,8; +2,3] | 4 de 9 |

Por estación (RMSE diario 2020–2025), la PM con viento corregido es mejor que HGB-S0 en IB03, IB04, IB05, IB06 e IB11, y mucho peor en IB08 (+0,21) e IB10 (+0,20), las dos en que la altitud ayudaba a HGB (E4.3 del 08).

**Riego (tabla 4), error absoluto medio del riego anual, franco-arenoso, 48 estación-años, % [IC de bloques]:**

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| **PM viento corregido** | 10,3 [7,8; 13,1] | 9,3 [6,8; 12,0] | 11,3 [7,8; 15,1] | 8,5 [5,9; 11,3] | 11,8 [8,1; 16,2] | 7,9 [6,1; 9,9] |
| HGB-S0 | 7,8 [6,2; 9,7] | 6,9 [5,1; 8,9] | 9,1 [6,2; 12,3] | 8,4 [5,4; 11,6] | 9,1 [6,4; 12,0] | 6,3 [4,8; 8,0] |
| OM × coef. mensual | 9,5 [7,2; 12,0] | 7,9 [5,6; 10,2] | 11,2 [7,8; 15,0] | 8,9 [6,0; 11,9] | 10,9 [7,7; 14,5] | 7,5 [5,6; 9,4] |
| HGB − PM viento (puntos) | −2,5 [−4,9; −0,0] | −2,4 [−5,1; +0,2] | −2,2 [−5,8; +1,3] | −0,2 [−2,8; +2,7] | −2,8 [−6,0; +0,6] | −1,6 [−3,4; +0,1] |

Con el IC por estación (en `e16_riego_ic_por_estacion.csv`), HGB − PM viento incluye el 0 en los 6 cultivos, y PM viento − coef. mensual también (de −0,3 a +1,5 puntos). Lectura: en el riego, la PM con viento corregido queda al nivel del coeficiente mensual y algo por detrás de HGB-S0, sin diferencia significativa por estación.

**Regla 2:** la PM con viento corregido **empata con HGB-S0** (los IC por estación incluyen 0 en 2020–2025 y en 2026, en la escala diaria y en la semanal). La comunicación debe decir en el mensaje central: «una corrección sencilla del sesgo (sobre todo del viento) consigue casi lo mismo que el modelo». La regresión mensual empata solo con el *jackknife* de 2020–2025 (por 0,003); la IDW de coeficientes, no.

## E17. Media − HGB-S0 con IC por estación

`results/e17_media_ic_por_estacion.csv`.

| Media − HGB-S0 | Δ | IC bloques | IC *bootstrap* por estación | IC *jackknife* | Media gana en |
|---|---|---|---|---|---|
| RMSE diario 2020–25 | −0,056 | [−0,070; −0,042] | [−0,081; −0,028] | [−0,090; −0,022] | 8 de 9 (p = 0,04) |
| RMSE diario 2026 | −0,052 | [−0,072; −0,032] | [−0,079; −0,019] | [−0,089; −0,014] | 8 de 9 (p = 0,04) |
| MAE semanal 2020–25 (puntos) | −0,5 | [−0,9; −0,0] | [−1,3; +0,4] | [−1,5; +0,6] | 6 de 9 |
| MAE semanal 2026 | −0,8 | [−1,4; −0,3] | [−1,7; +0,2] | [−2,0; +0,4] | 8 de 9 (p = 0,04) |

Lectura: **la ventaja de la media sobre HGB en el RMSE diario se sostiene con los tres IC por estación en los dos periodos**: es el resultado más robusto del trabajo. En la semana, el IC por estación incluye 0.

## E18. Ridge-S0 en 2026 y en abril–septiembre

`results/e18_ridge_comparaciones.csv` y `e18_ridge_metricas.csv`.

| | Ridge RMSE | HGB RMSE | HGB − Ridge [bloques] | [*bootstrap* por estación] | [*jackknife*] | Ridge MAE sem. | HGB MAE sem. |
|---|---|---|---|---|---|---|---|
| 2026 | 0,491 | 0,439 | −0,052 [−0,078; −0,023] | [−0,099; +0,003] | [−0,116; +0,013] | 8,3 % | 6,9 % |
| abr–sep 2020–25 | 0,576 | 0,537 | −0,039 [−0,064; −0,012] | [−0,088; +0,018] | [−0,106; +0,028] | 8,1 % | 7,0 % |
| abr–sep 2026 | 0,541 | 0,491 | −0,050 [−0,086; −0,012] | [−0,107; +0,016] | [−0,127; +0,028] | 7,2 % | 6,1 % |

HGB gana a Ridge en 6 de 9 estaciones en 2026. Lectura: en 2026, HGB − Ridge pierde el IC por estación (en 2020–2025 lo mantenía con los tres métodos, E2 del 08).

## E19. *Skill* semanal frente a la climatología

`results/e19_skill_climatologia.csv`. *Skill* = 1 − MAE semanal de la fuente / MAE semanal de la climatología.

| Fuente | 2020–25, clim. propia | clim. de la cercana | abr–sep, clim. propia | 2026, clim. propia | clim. de la cercana |
|---|---|---|---|---|---|
| *MAE de la climatología* | *11,6 %* | *14,0 %* | *9,8 %* | *11,9 %* | *12,9 %* |
| Media HGB + IDW | 0,36 | 0,47 | 0,36 | 0,49 | 0,52 |
| HGB-S0 | 0,32 | 0,44 | 0,28 | 0,42 | 0,46 |
| IDW | 0,22 | 0,35 | 0,26 | 0,37 | 0,42 |
| OM × coef. mensual | 0,22 | 0,36 | 0,20 | 0,29 | 0,34 |
| PM viento corregido | 0,21 | 0,34 | 0,21 | 0,39 | 0,44 |
| Ridge-S0 | 0,14 | 0,28 | 0,17 | 0,30 | 0,36 |
| Estación más cercana | 0,11 | 0,26 | 0,15 | 0,28 | 0,33 |
| Open-Meteo crudo | −0,75 | −0,45 | −0,26 | −0,01 | +0,06 |

Lectura práctica (regla 4): repetir cada semana la ET0 media de esa semana en años pasados ya da un error del 12 % (14 % con la de la estación más cercana, lo que tendría una finca sin estación). HGB-S0 lo reduce en un 32–44 %; la media, en un 36–47 %. Open-Meteo sin corregir es **peor que la climatología** en 2020–2025.

## E20. Distancias

`results/e20_distancias.csv` (ordenada por distancia a la estación de entrenamiento más cercana):

| Estación | Más cercana | km | Segunda | km | Media a la red (km) | RMSE HGB-S0 | RMSE IDW |
|---|---|---|---|---|---|---|---|
| IB03 | IB05 | 10,7 | IB02 | 25,2 | 74,8 | 0,37 | 0,33 |
| IB05 | IB03 | 10,7 | IB02 | 26,4 | 72,9 | 0,41 | 0,37 |
| IB06 | IB02 | 16,0 | IB03 | 30,6 | 77,5 | 0,39 | 0,35 |
| IB02 | IB06 | 16,0 | IB04 | 22,7 | 69,7 | 0,42 | 0,43 |
| IB10 | IB04 | 22,4 | IB02 | 43,2 | 77,8 | 0,36 | 0,45 |
| IB04 | IB10 | 22,4 | IB02 | 22,7 | 69,4 | 0,42 | 0,30 |
| IB01 | IB11 | 31,7 | IB10 | 106,8 | 142,8 | 0,38 | 0,46 |
| IB11 | IB01 | 31,7 | IB10 | 129,9 | 160,3 | 0,63 | 0,57 |
| IB08 | IB06 | 92,8 | IB03 | 94,1 | 149,7 | 0,46 | 0,57 |

## Qué cambia en la comunicación

El aviso completo está en el PR de cierre y en el documento del proyecto `claude/AVISO_08_1_PARA_ARTICULO.md`. Resumen: (1) la tabla 2 de 2026 lleva los IC por estación, y H1 y H2 se sostienen en 2026; (2) **regla 2**: el comparador físico empata con HGB con el IC por estación, y eso va al mensaje central; (3) la IDW de coeficientes y la regresión no mejoran el coeficiente mensual; (4) **regla 3**: el sesgo cambia de signo en 2026 → limitación «recalibrar»; (5) la media − HGB se sostiene con todo; (6) Ridge en 2026, la tabla 4 con el físico, el *skill* y la figura 1 con km.

## Salvedades

- **Post hoc** de principio a fin.
- 9 estaciones: los IC por estación tienen poca potencia y el *bootstrap* de conglomerados es poco fiable con tan pocos grupos (por eso van los tres).
- 2026 es enero–octubre: el sesgo anual de 2026 y los cambios hacia 2026 mezclan año y calendario.
- Las fechas del IFS son las de la predicción operativa; que el archivo de Open-Meteo de cada fecha las siga es una suposición.
- La PM con viento corregido usa la PM de `src/openmeteo_et0/pm.py` (como el 08).
