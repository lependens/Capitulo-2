# Estudio 05.1: lluvia corregida, Kc dual y error semanal

Estado: **EJECUTADO (2026-12-01)**. Hipótesis, métodos y regla congelados en `config/thresholds_v5_1.json` antes de calcular; la tabla de Kc dual se aprobó en el PR #46, datos y código en el PR #59 y resultados en este README (sección «Resultados»). Prompt en `PROMPT_CHAT.md`. Sin Kaggle: unos 3 minutos en local.

**En una frase:** corregir la lluvia de Open-Meteo con lo aprendido en 2004–2019 no mejora el riego (L1, 0 de 6), porque la lluvia de Open-Meteo cambió de régimen hacia 2017–2018; el Kc dual reduce a la mitad el efecto de la lluvia de Open-Meteo solo donde hay suelo desnudo (L2, 1 de 6), y el error de la ET0 semanal de HGB-S0 es de unos 2,2 mm (10,6 %) en 2020–2025 y 8,7 % en 2026.

## Por qué

El estudio 05 dejó dos cosas:
1. Corregida la ET0, **lo que más mueve el riego es la lluvia**: con la de Open-Meteo, todas las fuentes corregidas riegan un 2–12 % de menos, porque Open-Meteo reparte la lluvia en más días con poca cantidad.
2. Pero el 05 usa un **Kc único**, que cuenta casi toda la lluvia pequeña como útil. En la realidad gran parte se evapora del suelo. Con **Kc dual** (FAO-56 cap. 7) ese efecto podría ser menor.

Y falta la cifra de precisión que importa para regar: **el error de la ET0 semanal**, no la diaria.

## Qué se hace

| Bloque | Qué | Hipótesis |
|---|---|---|
| **Lluvia** | Corregir la lluvia de Open-Meteo con la de SIAR en estación no vista: umbral de días de lluvia y **mapeo de cuantiles mensual** (principal), más la IDW de la lluvia SIAR | L1: el mapeo reduce el error de riego en ≥ 3 puntos en 4 de 6 cultivos |
| **Kc dual** | Repetir el 05 con Kcb + Ke (evaporación del suelo) | L2: la diferencia entre lluvia de Open-Meteo y de SIAR se reduce a la mitad |
| **Error semanal** | Sumas de 7 días y mensuales de todas las fuentes de ET0, 2020–2025 y 2026 | descriptivo: es la cifra de precisión del servicio |

La regla (JSON) dice qué adopta el servicio en cada caso.

---

# Resultados (ejecución del 2026-12-01)

## Cómo se ejecutó

```
python tools/export_siar_lluvia.py --input-dir <Capitulo-1>/datos_siar_baleares --output data/reference/siar_lluvia_2004_2019.csv \
    --start 2004-01-01 --end 2019-12-31 --source-commit 552daf8   # PR #59
# lluvia de Open-Meteo 2004-2019: Actions → backfill → producto archive_lluvia (144 descargas)
python studies/05_1_lluvia_kc_dual/run.py       # results/units.csv.gz, rain_params.json, rain_daily.csv.gz (~1,5 min)
python studies/05_1_lluvia_kc_dual/semanal.py   # results/error_semanal_mensual.csv (~2 s)
python studies/05_1_lluvia_kc_dual/report.py    # tablas, IC, interpretation.json, figuras (~1 min)
```

- **Lluvia SIAR 2004–2019:** exportada de Capitulo-1 (público). El mismo procedimiento reproduce byte a byte la lluvia 2020–2025 del 05.
- **Balance:** el del 05 (`balance.py`), con un modo de Kc dual nuevo (`water_balance_dual`, FAO-56 ec. 69–79, tabla del PR #46). Control: el modo simple reproduce exactamente el `units.csv.gz` del 05 (28.512 filas, diferencia 0,0 mm).
- **Correcciones de lluvia** (`lluvia.py`): ajustadas en cada partición solo con las estaciones de entrenamiento y 2004–2019 (unos 43.000 pares por partición en F1); los tests comprueban que la estación evaluada y 2020–2025 no entran. El umbral elegido es 2 mm en 9 de 12 particiones y 0,5 mm en 3 (con 0,5 y 1 mm la frecuencia de días > 1 mm no cambia; es la regla literal).
- **AgERA5 (informativo):** la lluvia de `data/processed/agera5.csv`, que el 03.4 subió durante esta ejecución, cruda y con el mismo mapeo de cuantiles.
- **Unidades:** las 48 estación-años válidas del 05 (F1). Bootstrap pareado de las unidades, 2.000 réplicas, semilla 20261126, umbral práctico de 3 puntos.
- **Error del riego:** e = R(fuente, lluvia, Kc) / R(PM, lluvia SIAR, mismo Kc) − 1: lo que le pasa al usuario frente a la referencia.
- **Salidas:** `results/units.csv.gz`, `metrics_summary.csv` (todas las combinaciones), `paired_ci.csv`, `lluvia_descripcion.csv`, `lluvia_anual_2004_2025.csv`, `rain_params.json`, `error_semanal_mensual.csv`, `interpretation.json` y `run_manifest.json` (SHA256 de entradas y salidas). Figuras en `figures/`.

## Las lluvias (F1, 2020–2025, estación evaluada)

| Lluvia | mm/año | Días > 1 mm | Correlación diaria con SIAR | Error absoluto medio diario (mm) |
|---|---|---|---|---|
| SIAR (referencia) | 489 | 14,3 % | 1 | 0 |
| Open-Meteo cruda | 503 | 20,8 % | 0,64 | 1,22 |
| OM umbral | 456 | 16,4 % | 0,64 | 1,18 |
| **OM cuantiles** | **638** | 17,7 % | 0,63 | 1,44 |
| SIAR IDW | 483 | 17,1 % | 0,74 | 0,92 |
| AgERA5 cruda | 438 | 19,6 % | 0,66 | 1,11 |
| AgERA5 cuantiles | 522 | 15,4 % | 0,63 | 1,24 |

El mapeo de cuantiles **sube la lluvia un 30 %** en 2020–2025. No es un fallo del método: dentro de 2004–2019 deja la lluvia en 530 mm/año frente a 535 de SIAR. Es que **la lluvia de Open-Meteo `archive` cambió hacia 2017–2018**. Hasta 2016 daba un 74 % de la lluvia de SIAR; desde 2018, entre el 88 y el 112 % (104 % de media), con más días de lluvia (26–27 % de días > 1 mm en 2018 y 2025, frente al 17 % de SIAR). El mapeo, aprendido sobre todo con el régimen antiguo, sube una lluvia que ya no se queda corta. AgERA5 no tiene ese salto en el total (82 % antes, 92 % después) y su mapeo se desvía menos (+7 %). Esto se vio al mirar los resultados (post hoc, descriptivo).

![Lluvia de Open-Meteo y AgERA5 por año](figures/lluvia_open_meteo_por_anio.png)

## Hipótesis

**L1, el mapeo de cuantiles reduce el error de riego: NO se cumple (0 de 6).** Kc simple, F1, suelo franco-arenoso, HGB-S0. Diferencia de error absoluto medio de e, OM cuantiles − OM cruda (puntos), con IC95:

| Cultivo | OM cruda | OM cuantiles | Diferencia | ¿Cumple? |
|---|---|---|---|---|
| Césped | 9,5 | 9,3 | −0,2 [−1,3; +0,8] | no |
| Almendro | 10,8 | 10,7 | −0,1 [−1,5; +1,4] | no |
| Olivo | 15,4 | 17,7 | +2,3 [−0,2; +4,9] | no |
| Viña | 13,3 | 15,4 | +2,1 [−0,5; +4,6] | no |
| Cítricos | 15,1 | 17,2 | **+2,2 [+0,3; +4,3]** | no (empeora) |
| Tomate | 7,0 | 7,0 | −0,0 [−1,0; +0,9] | no |

Con la lluvia SIAR de la propia estación el error es de 6,3–9,1 %: la lluvia sigue costando 1–6 puntos y ninguna corrección los recupera.

![Error de riego por lluvia, Kc simple](figures/error_riego_por_lluvia_kc_simple.png)

**L2, con Kc dual la diferencia entre lluvia de Open-Meteo y lluvia SIAR se reduce a la mitad: NO se cumple (1 de 6).** D = sesgo medio de e (HGB-S0) con lluvia OM cruda − con lluvia SIAR, F1, franco-arenoso (el JSON no fija suelo; decisión de ejecución: el de L1):

| Cultivo | D, Kc simple | D, Kc dual | Cociente (IC95) | ¿Cumple? |
|---|---|---|---|---|
| Césped | −8,4 | −9,0 | 1,08 [0,92; 1,27] | no |
| Almendro | −9,7 | −5,1 | 0,53 [0,36; 0,75] | no (por 0,03) |
| Olivo | −10,7 | −5,1 | 0,48 [0,15; 0,93] | **sí** |
| Viña | −8,2 | −6,7 | 0,83 [0,42; 1,59] | no |
| Cítricos | −10,2 | −10,1 | 0,99 [0,65; 1,41] | no |
| Tomate | −5,1 | −3,0 | 0,60 [0,42; 0,85] | no |

Franco-arcilloso (informativo): 1 de 6 (tomate, 0,39). El efecto sigue a la superficie de suelo que evapora: casi nulo en el césped (cubierta completa: FAO-56 no le da evaporación de suelo, como se avisó en el PR #46) y en los cítricos (70 % de copa), y de la mitad donde hay suelo desnudo (almendro e invierno del olivo).

![L2](figures/L2_diferencia_lluvia_om_siar.png)

## Regla de interpretación (literal)

`interpretation.json` → L1 = no, L2 = no.

1. **«Si no [se cumple L1], la lluvia de Open-Meteo se usa con un aviso.»**
2. **«Si no [se cumple L2], la conclusión del 05 se mantiene»**: con la lluvia de Open-Meteo las fuentes corregidas riegan de menos, y con Kc dual lo siguen haciendo (−1 a −6 % de sesgo con HGB-S0).
3. **«El error semanal se publica como la cifra de precisión del servicio»** (abajo).

## Error de la ET0 semanal y mensual (descriptivo)

RMSE de la suma frente a la PM de la estación, en % de la suma media de la PM (entre paréntesis, mm). F1, semanas lunes-domingo y meses completos en la cohorte. 2020–2025: 2.719 semanas y 609 meses (ET0 media 20,2 mm/semana); 2026 (enero-octubre): 353 semanas y 78 meses (24,9 mm/semana, más peso del verano).

| Fuente | Semana 2020–2025 | Mes 2020–2025 | Semana 2026 | Mes 2026 |
|---|---|---|---|---|
| Open-Meteo crudo | 23,0 % (4,7) | 21,9 % (19,4) | 14,8 % (3,7) | 14,7 % (15,4) |
| PM estación más cercana | 13,0 % (2,6) | 11,8 % (10,4) | 10,7 % (2,7) | 9,5 % (10,0) |
| OM + AHC mensual | 12,5 % (2,5) | 11,0 % (9,7) | 10,8 % (2,7) | 9,9 % (10,3) |
| IDW mismo día | 11,6 % (2,3) | 10,5 % (9,3) | 9,3 % (2,3) | 8,3 % (8,6) |
| **HGB-S0** | **10,6 % (2,2)** | **9,3 % (8,2)** | **8,7 % (2,2)** | **7,8 % (8,1)** |
| HGB-S0 con Open-Meteo del día (O2) | — | — | 9,5 % (2,4) | 8,7 % (9,0) |
| HGB-S2 | 10,3 % (2,1) | 9,3 % (8,2) | 7,8 % (1,9) | 6,8 % (7,1) |
| media S0 (HGB-S0 + IDW) | 9,7 % (2,0) | 8,8 % (7,7) | 7,8 % (1,9) | 7,0 % (7,3) |
| media S2 | 9,6 % (1,9) | 8,7 % (7,7) | 7,4 % (1,8) | 6,5 % (6,8) |
| residuo_IDW | 9,8 % (2,0) | 8,6 % (7,6) | 7,3 % (1,8) | 6,4 % (6,7) |
| media S0 con la red de ayer | — | — | 8,1 % (2,0) | 7,0 % (7,3) |

Todas las fuentes de los dos periodos están en `results/error_semanal_mensual.csv` (también F2).

- **Cifra para el servicio (regla 3):** con HGB-S0, la ET0 de una semana se equivoca en unos **2,2 mm (≈ 10 %)**, y la de un mes en unos 8 mm (≈ 9 %).
- **Acumular apenas reduce el error relativo** (del 10,6 % semanal al 9,3 % mensual). Si los errores diarios fueran independientes, el RMSE semanal de HGB-S0 sería de unos 1,1 mm, no 2,2: el error es sobre todo sesgo local que persiste días y semanas, lo mismo que se vio en el balance del 05.
- Con la red del día anterior la media sigue mejorando a HGB-S0 en la semana (8,1 frente a 8,7 % en 2026), a diferencia del RMSE diario (O3 del 03.5): en la suma semanal, el día de retraso de la red casi se compensa.

![Error de la ET0 semanal](figures/error_et0_semanal.png)

### Añadido post hoc (2026-12-08): MAE relativo e intervalos de confianza

**No es un criterio congelado.** Lo pidió Josep para el informe técnico y la comunicación, que usan como métrica principal el MAE de la suma semanal en %. [`semanal_mae.py`](semanal_mae.py) reutiliza las mismas sumas que `semanal.py` (mismas 2.719 y 353 semanas; comprobado que el RMSE y el MAE en mm coinciden con `error_semanal_mensual.csv`) y no cambia ninguna salida anterior. MAE relativo = MAE de la suma / suma media de la PM de la cohorte. IC 95 % de las diferencias pareadas por bootstrap de bloques estación-año en 2020–2025 (54 bloques, como el 07) y estación-mes en 2026 (como el 03.5), 2.000 réplicas, semilla 20261126.

MAE de la ET0 semanal (F1), en % de la suma media de la PM (entre paréntesis, mm):

| Fuente | 2020–2025 | 2026 |
|---|---|---|
| Open-Meteo crudo | 20,3 % (4,10) | 12,0 % (3,00) |
| PM estación más cercana | 10,4 % (2,10) | 8,6 % (2,14) |
| IDW mismo día | 9,1 % (1,85) | 7,5 % (1,86) |
| OM + AHC mensual | 9,0 % (1,83) | 8,5 % (2,12) |
| **HGB-S0** | **7,9 % (1,60)** | **6,9 % (1,73)** |
| media S0 (HGB-S0 + IDW) | 7,4 % (1,51) | 6,1 % (1,53) |

Diferencias pareadas en MAE semanal (puntos de %, IC 95 %):

| A − B | 2020–2025 | 2026 |
|---|---|---|
| HGB-S0 − Open-Meteo crudo | −12,4 [−14,1; −10,8] | −5,1 [−6,9; −3,3] |
| HGB-S0 − estación más cercana | −2,4 [−3,4; −1,5] | −1,7 [−2,7; −0,5] |
| HGB-S0 − IDW mismo día | −1,2 [−2,1; −0,4] | −0,5 [−1,5; +0,4] |
| HGB-S0 − OM + AHC mensual | −1,1 [−1,9; −0,4] | −1,6 [−2,4; −0,7] |
| media S0 − HGB-S0 | −0,5 [−0,9; −0,01] | −0,8 [−1,4; −0,3] |

Todas las fuentes, el periodo mensual y la misma tabla con el RMSE de la suma están en `results/error_semanal_mae.csv` y `results/error_semanal_ic.csv`. Lectura: con el MAE, el error semanal de HGB-S0 es de ~8 % (7 % en 2026); gana a la estación más cercana en los dos periodos con IC por debajo de 0, y a la IDW solo en 2020–2025.

## Informativos

**Otras lluvias** (HGB-S0, F1, franco-arenoso, error absoluto medio de e en %):

| Lluvia | Kc | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|---|
| SIAR (propia) | simple | 7,8 | 6,9 | 9,1 | 8,4 | 9,1 | 6,3 |
| OM cruda | simple | 9,5 | 10,8 | 15,4 | 13,3 | 15,1 | 7,0 |
| OM umbral | simple | 9,1 | 9,4 | 14,9 | 14,3 | 15,5 | 6,5 |
| OM cuantiles | simple | 9,3 | 10,7 | 17,7 | 15,4 | 17,2 | 7,0 |
| SIAR IDW | simple | 9,7 | 10,2 | 13,6 | 11,3 | 13,1 | 7,0 |
| AgERA5 cruda | simple | 10,1 | 11,0 | 16,5 | 13,5 | 16,9 | 8,0 |
| AgERA5 cuantiles | simple | 11,3 | 12,4 | 16,7 | 16,0 | 17,9 | 8,7 |
| SIAR (propia) | dual | 8,4 | 7,1 | 10,5 | 8,0 | 10,2 | 6,4 |
| OM cruda | dual | 11,4 | 7,3 | 11,3 | 10,1 | 13,7 | 6,5 |
| OM cuantiles | dual | 11,0 | 9,6 | 15,0 | 12,4 | 16,1 | 6,3 |
| SIAR IDW | dual | 9,8 | 8,0 | 11,5 | 11,6 | 13,2 | 6,6 |

- **El umbral de Open-Meteo** casi quita el sesgo (−2,5 a +0,3 % con Kc simple, frente a −3,5 a −9,5 % de la cruda), pero no el error por finca: ninguna diferencia con la cruda es significativa.
- **La IDW de la lluvia SIAR** es la mejor lluvia corregida con Kc simple en olivo, viña y cítricos (unos 2 puntos menos que la OM cruda, sin significación) y gana al mapeo de cuantiles en 4 de 6 cultivos (con IC95 < 0 en olivo y viña). Pero la regla solo la considera si L1 se cumple.
- **AgERA5** no mejora a Open-Meteo como lluvia (0,2–1,8 puntos peor con Kc simple).
- **F2** (17 unidades): con OM cuantiles el error sube más que en F1 (cítricos 29,4 % frente a 22,5 % de la cruda); la IDW de SIAR gana a todas las versiones de Open-Meteo en los seis cultivos, y AgERA5 cruda queda aún mejor en cuatro (césped, olivo, viña, cítricos).

**Kc dual con lluvia SIAR.** El riego de referencia cambia: almendro +55 mm/año y viña +60 (el suelo desnudo de invierno evapora 226–257 mm/año), olivo +36, cítricos +18; césped −43 y tomate −25 (Kcb + Ke en verano por debajo del Kc único). La clasificación de las fuentes de ET0 apenas cambia: Open-Meteo crudo sigue regando de más (+10 a +30 %), la estación más cercana sigue siendo la peor corrección, y HGB-S0 queda a menos de 0,6 puntos de la mejor corregida en 10 de 12 casos (cítricos arcilloso 1,4 y olivo arcilloso 2,1, donde gana OM + AHC). Las medias y `residuo_IDW` siguen a menos de 1,5 puntos de HGB-S0.

## Lectura

1. **La lluvia de Open-Meteo no se puede corregir con su propio histórico** porque no es estacionaria: el reanálisis que sirve `archive` cambió hacia 2017–2018 (de quedarse corto a acertar en total y repartirlo en más días). Cualquier corrección aprendida en 2004–2019 hereda el régimen antiguo. Para entrenar una corrección habría que usar solo 2018 en adelante (post hoc, sin probar aquí) o una lluvia observada.
2. **La lluvia sigue costando 1–6 puntos de error por finca** con Kc simple (lo de SIAR frente a lo de Open-Meteo), y ninguna corrección barata lo recupera de forma significativa. La mejor señal es la IDW de la lluvia SIAR cerca de la red, que reparte mejor los días (correlación 0,74 frente a 0,64).
3. **El Kc dual explica una parte, no todo.** Donde hay suelo desnudo (almendro, olivo, tomate) la penalización de la lluvia de Open-Meteo se reduce a la mitad, porque la llovizna se evapora del suelo en lugar de contar como útil. Pero en el césped y los cítricos no cambia, y el sesgo de riego de menos se mantiene (05).
4. **Cifra del servicio:** ET0 semanal con un error de ~2,2 mm (10 %) con HGB-S0, ~2 mm (8–10 %) con la media; mensual, ~8 mm (9 %). Es error de sesgo local más que de ruido.

## Salvedades

- **La regla manda**: L1 no y L2 no. La no estacionariedad de Open-Meteo se vio al mirar los resultados; es una explicación, no un criterio.
- **Kc dual con parámetros tabulados.** fc del almendro y de la viña sin cita directa de FAO-56 (decisiones del PR #46); el césped no tiene evaporación de suelo por construcción, y la evaporación del agua interceptada no se modela.
- **Lluvia SIAR como verdad**, con sus errores de pluviómetro; 9 estaciones, 6 años, F1 optimista.
- **AgERA5** entró como informativo porque el 03.4 la descargó durante la ejecución; su lluvia es la de AgERA5 v2 de la celda de la estación (0,1°).
- Necesidades netas a plena dotación (Ks = 1), como en el 05.
- Licencias: Open-Meteo (CC BY 4.0, API no comercial), AgERA5 (Copernicus, CC BY 4.0), SiAR (MAPA).
