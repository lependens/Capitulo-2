# Estudio 08: robustez para la comunicación (post hoc declarado)

Estado: **EJECUTADO (2026-12-08), POST HOC.** Criterios en [`config/thresholds_v8.json`](../../config/thresholds_v8.json), fijados antes de ejecutar estos análisis, aunque sobre datos de Baleares ya vistos. Responde a E2, E3 y E4 de [`articulo/REVISION_EXTERNA_1.md`](../../articulo/REVISION_EXTERNA_1.md). Prompt en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

> **Todo lo de este estudio es post hoc.** Se calculó sobre 2020–2025 y 2026, que ya se habían mirado en los estudios 03.2, 03.3, 03.5, 05 y 05.1. La lista de análisis se cerró antes de calcularlos y se publica entera. **Ningún veredicto prerregistrado cambia.**

**En una frase:** con el IC por estación, H1 y H2 se sostienen con el bootstrap de conglomerados (por muy poco) pero **no con el *jackknife*** (IC hasta +0,002 y +0,013), y HGB gana en 7 de 9 estaciones (prueba de signos p = 0,18); entrenar solo con 2017–2019 empeora un poco (+0,017 mm/día, equivalente por TOST), así que no hay indicio de que el cambio de `best_match` perjudique; en abril–septiembre el MAE semanal de HGB-S0 baja al 7,0 % y el p90 del error de riego por finca es del 15–26 %.

**Por qué es un estudio aparte** y no un añadido a 03.2, 03.3, 05 y 05.1: esos estudios están cerrados con sus veredictos. Mezclar en ellos análisis posteriores difuminaría qué estaba prerregistrado y qué no. Aquí todo queda marcado como post hoc, con la lista de análisis fijada antes de calcularlos, y se publica todo, salga como salga.

| Id | Qué | Cómo se usa |
|---|---|---|
| E2 | IC por estación (bootstrap por conglomerados, *jackknife* y signo en 9 estaciones) para H1, H2, HGB − IDW y HGB − Ridge | Sensibilidad en la comunicación |
| E3 | HGB-S0 entrenado solo con 2017–2019 (modelo homogéneo de `best_match`) | Limitación o hallazgo; para la revista, el I2 del 06 con 127 estaciones |
| E4 | Ridge semanal; abril–septiembre y estación del año; sin altitud por estación; peor finca (p90); descomposición del error; IC de la tabla 3; comparador PM con viento corregido | Informe técnico; en la comunicación, los que pide el revisor |

Pequeño: se ejecuta en local. El único cálculo de modelos nuevo es E3 (9 ajustes de HGB) y la PM con viento corregido.

---

# Resultados (post hoc)

## Cómo se ejecutó

```
python studies/08_robustez_comunicacion/run.py fit --workers 2   # E3: 9 HGB-S0 con 2017-2019 (~10 s)
python studies/08_robustez_comunicacion/run.py report           # E2, E3, E4.1-E4.7 -> results/ (~5 s)
```

`run.py` **importa** el código de los estudios previos y no copia nada: particiones, filas de entrenamiento, *features* S0, ajuste HGB, métricas, bloques y remuestreos del 03.2; `paired_delta_ci2` (TOST) del 03.3; panel y filas de 2026 y bloques estación-mes del 03.5; sumas semanales y su bootstrap del 05.1; tabla de errores de riego y su bootstrap del 05; PM FAO-56 de `src/openmeteo_et0/pm.py`. Para reutilizar los bootstraps del 05 y del 05.1 con otros pares se cambia temporalmente su lista de pares; la función es la misma.

**Controles** (si alguno falla, `report` se para; `results/run_manifest.json`):

| Control | Resultado |
|---|---|
| IC de bloques de H1 y H2 iguales a los del 03.2 (`paired_ci.csv`) | sí (diferencia < 10⁻⁶) |
| MAE semanal de las 6 fuentes de la tabla 1 iguales a los del 05.1, con las mismas 2.719 y 353 semanas | sí |
| IC de HGB-S0 − IDW (césped, franco-arenoso) igual al del 05 | sí (al redondeo de 3 decimales del 05) |
| RMSE global de HGB-S0 sin altitud igual al del 03.3 (0,4586) | sí |
| E3: mismas filas de 2004–2019 y de TEST que la celda HGB-S0 del 03.2 | sí (en las 9 celdas) |

Tests: `tests/test_estudio_08.py` (jackknife, signos y descomposición a mano; regla de la semana; reproducción de H1 y H2; filas de 2017–2019 sin la estación evaluada; hiperparámetros iguales a los del 03.2; el coeficiente de viento no usa la estación evaluada).

## Decisiones de implementación (no fijadas en el JSON)

1. **E2.** Bootstrap por conglomerados: se remuestrean las 9 estaciones con reemplazo y el RMSE se calcula sobre todas las filas de las estaciones elegidas (mismo `paired_delta_ci` del 03.2, con la estación como bloque). *Jackknife*: IC = Δ ± t(0,975; 8) × EE. Signos: binomial bilateral; no hubo empates.
2. **E3.** «Mismos hiperparámetros» = los guardados en cada celda HGB-S0 del 03.2 (no se vuelven a elegir). Filas: las de `train_test` del 03.2 recortadas a 2017-01-01..2019-12-31 (unas 8.450 por partición frente a ~43.000). En 2026 los bloques son estación-mes (90), como en el 03.5. El TOST ±0,05 se aplica al RMSE diario (el margen está en mm/día); el MAE semanal va con IC 95 %, sin TOST.
3. **Mes de una semana** (E4.2 y E4.5): el de su jueves (día central, regla ISO). Estación del año: DEF, MAM, JJA, SON. En 2026, DEF son solo enero y febrero y SON solo septiembre y octubre.
4. **E4.2, reponderación:** pesos = proporción de semanas de cada mes en 2020–2025, enero–octubre (2026 acaba en octubre); MAE % = Σ peso × MAE del mes / Σ peso × PM media del mes.
5. **E4.4 y E4.6:** lluvia SIAR (la variante principal del 05, la de la tabla 3), F1, las 48 unidades válidas, los dos suelos. E4.6 compara HGB-S0 con las otras cuatro fuentes y la media con HGB-S0, con el bootstrap del 05.
6. **E4.5:** solo 2020–2025 (el JSON no pide 2026). Componentes exactos: SS total = Σ n·(sesgo de la estación)² + Σ n·(media estación×temporada − sesgo de la estación)² + Σ (e − media estación×temporada)².
7. **E4.7:** cociente por estación y mes = Σ viento SIAR / Σ viento medio a 10 m de Open-Meteo, en 2004–2019 (días con los dos datos); a la estación evaluada se le aplica la media de los de las otras 8. Ese cociente lleva de 10 m al viento de SIAR, así que no se usa el 0,748. PM FAO-56 con Tmax, Tmin, HR máxima y mínima y radiación de Open-Meteo, y latitud y altitud de la estación. Solo 2020–2025 (el JSON no pide 2026).

## E2. IC por estación (RMSE diario, F1, 2020–2025, n = 19.251)

`results/e2_ic_por_estacion.csv`; deltas por estación y *jackknife* en `e2_deltas_por_estacion.csv`.

| A − B | Δ | IC bloques estación-año (54) | IC bootstrap por estación (9) | IC *jackknife* (9) | Estaciones en que gana HGB | p signos |
|---|---|---|---|---|---|---|
| **H1:** HGB − OM × coef. mensual | −0,050 | [−0,069; −0,029] | [−0,088; −0,005] | [−0,101; **+0,002**] | 7 de 9 | 0,18 |
| **H2:** HGB − estación más cercana | −0,051 | [−0,084; −0,018] | [−0,100; −0,002] | [−0,115; **+0,013**] | 7 de 9 | 0,18 |
| HGB − IDW | −0,002 | [−0,030; +0,026] | [−0,050; +0,047] | [−0,062; +0,059] | 4 de 9 | 1,00 |
| HGB − Ridge | −0,051 | [−0,070; −0,032] | [−0,091; −0,012] | [−0,101; −0,002] | 6 de 9 | 0,51 |

Lectura (regla 1 del JSON):
- **H1 y H2 dejan de tener el IC por debajo de 0 con el *jackknife*** (por +0,002 y +0,013). Con el bootstrap por estación siguen por debajo, pero por muy poco (−0,005 y −0,002). Con 9 estaciones ninguna de las tres pruebas por estación tiene mucha potencia: la de signos no puede dar p < 0,05 con 7 de 9.
- Dónde pierde HGB: en H1, IB05 (+0,062) e IB04 (+0,001); en H2, IB05 (+0,009) e IB11 (+0,058). Las ganancias grandes son IB08, IB10, IB11 (H1) e IB01, IB08 (H2).
- HGB − Ridge es la única comparación que mantiene el IC por debajo de 0 con los tres métodos.
- **Consecuencia para la comunicación:** las ventajas de H1 y H2 son ciertas para estos 9 sitios (IC de bloques), pero no se puede afirmar que se extiendan a otros emplazamientos de la red: el IC por estación las deja en el límite. Es lo que el 06 (127 estaciones) puede resolver.

## E3. HGB-S0 entrenado solo con 2017–2019

`results/e3_comparaciones.csv`, `e3_metricas.csv` (también por estación) y `results/cells/` (9 celdas).

| Periodo | Métrica | HGB-S0 2017–2019 | HGB-S0 2004–2019 | Δ [IC 95 %] | IC 90 % | TOST ±0,05 |
|---|---|---|---|---|---|---|
| 2020–2025 | RMSE diario (mm/día) | 0,450 | 0,433 | **+0,017** [+0,007; +0,027] | [+0,009; +0,025] | equivalente |
| 2020–2025 | MAE semanal (%) | 8,1 % | 7,9 % | +0,2 [−0,1; +0,6] | — | — |
| 2026 | RMSE diario (mm/día) | 0,472 | 0,439 | **+0,032** [+0,014; +0,052] | [+0,016; +0,048] | equivalente |
| 2026 | MAE semanal (%) | 7,4 % | 6,9 % | +0,5 [−0,0; +1,1] | — | — |

Sesgo diario: +0,014 frente a +0,042 en 2020–2025; −0,113 frente a −0,071 en 2026. Por estación (2020–2025), el modelo de 2017–2019 es mejor en IB03, IB04 e IB05 y peor en las otras seis (hasta +0,064 en IB06).

Lectura (regla 2 del JSON): **ni empeora más de 0,05 ni mejora**, así que no hay que declararlo como limitación ni como hallazgo. Empeora algo (IC > 0) y es equivalente por TOST. Si el cambio de modelo de `best_match` hacia 2017 perjudicara, entrenar solo con el periodo homogéneo debería mejorar; no lo hace. Salvedad: la prueba mezcla dos efectos, la homogeneidad y tener 5 veces menos datos de entrenamiento, y no los separa. La respuesta para la revista sigue siendo el I2 del 06.

## E4.1. MAE semanal de Ridge-S0 (F1, 2020–2025, 2.719 semanas)

`results/e4_1_ridge_semanal.csv` y `e4_1_ridge_semanal_ic.csv`.

| Fuente | MAE semanal | mm |
|---|---|---|
| Open-Meteo crudo | 20,3 % | 4,10 |
| Estación más cercana | 10,4 % | 2,10 |
| **Ridge-S0** | **10,1 %** | **2,03** |
| IDW | 9,1 % | 1,85 |
| OM × coeficiente mensual | 9,0 % | 1,83 |
| HGB-S0 | 7,9 % | 1,60 |

HGB − Ridge: **−2,1 puntos [−3,0; −1,3]** (RMSE de la suma: −2,4 [−3,2; −1,6]). En la semana, Ridge queda peor que el coeficiente mensual y casi igual que la estación más cercana. En 2026 no hay Ridge (el 03.5 no lo reajustó).

## E4.2. Error semanal por temporada (MAE semanal en %)

`results/e4_2_temporada.csv` (con mm y n) y `e4_2_pesos_meses.csv`.

| Fuente | 2020–25 todo | 2020–25 abr–sep | DEF | MAM | JJA | SON | 2026 todo | 2026 abr–sep | 2026 reponderado |
|---|---|---|---|---|---|---|---|---|---|
| Open-Meteo crudo | 20,3 | 12,4 | 54,2 | 15,5 | 11,1 | 29,8 | 12,0 | 7,7 | 11,9 |
| Estación más cercana | 10,4 | 8,3 | 17,3 | 9,0 | 7,8 | 14,5 | 8,6 | 7,4 | 8,6 |
| OM × coef. mensual | 9,0 | 7,8 | 14,0 | 8,2 | 7,7 | 10,8 | 8,5 | 7,8 | 8,4 |
| IDW | 9,1 | 7,2 | 15,9 | 8,1 | 6,6 | 12,7 | 7,5 | 6,3 | 7,4 |
| **HGB-S0** | **7,9** | **7,0** | 12,0 | 7,2 | 6,8 | 9,1 | **6,9** | **6,1** | **6,9** |
| Media HGB + IDW | 7,4 | 6,2 | 12,1 | 6,6 | 5,9 | 9,7 | 6,1 | 5,3 | 6,1 |
| *Semanas* | *2.719* | *1.348* | *684* | *672* | *683* | *680* | *353* | *212* | *353* |

DEF, MAM, JJA y SON son de 2020–2025; los de 2026 están en el CSV (en 2026, DEF = enero y febrero, SON = septiembre y octubre). «Reponderado» = 2026 con la mezcla de meses de 2020–2025 (enero–octubre).

Lectura:
- **En abril–septiembre**, cuando se riega, el MAE semanal de HGB-S0 es del **7,0 %** (2020–2025) y del **6,1 %** (2026). El orden de las fuentes se mantiene, pero las diferencias se estrechan: HGB-S0 saca 0,2 puntos a la IDW y 0,8 al coeficiente mensual.
- El % anual lo inflan las semanas de invierno, con poca ET0 (8 mm/semana): Open-Meteo crudo llega al 54 % en DEF.
- **La mezcla de meses no explica que 2026 salga mejor:** reponderado da lo mismo (HGB-S0 6,9 %). Con los mismos meses (enero–octubre), 2020–2025 da 7,5 %: 2026 es un poco más fácil por sí mismo, no por su calendario.
- En verano (JJA 2020–2025) la IDW iguala o gana a HGB-S0 (6,6 frente a 6,8 %).

## E4.3. Sin altitud, por estación (RMSE diario, F1, 2020–2025)

`results/e4_3_sin_altitud_por_estacion.csv` y `e4_3_signos.csv`.

| Estación | HGB-S0 sin altitud | HGB-S0 | IDW | Estación más cercana |
|---|---|---|---|---|
| IB01 | 0,379 | 0,382 | 0,457 | 0,571 |
| IB02 | 0,467 | 0,418 | 0,429 | 0,465 |
| IB03 | 0,342 | 0,367 | 0,334 | 0,401 |
| IB04 | 0,390 | 0,417 | 0,301 | 0,432 |
| IB05 | 0,404 | 0,412 | 0,366 | 0,403 |
| IB06 | 0,386 | 0,388 | 0,347 | 0,463 |
| IB08 | 0,594 | 0,458 | 0,568 | 0,561 |
| IB10 | 0,460 | 0,358 | 0,451 | 0,445 |
| IB11 | 0,624 | 0,630 | 0,571 | 0,571 |
| **Global** | **0,459** | **0,433** | **0,434** | **0,484** |

| Comparación | Estaciones en que gana A | p signos |
|---|---|---|
| sin altitud − HGB-S0 | 6 de 9 | 0,51 |
| sin altitud − IDW | **1 de 9** | 0,04 |
| sin altitud − estación más cercana | 4 de 9 | 1,00 |
| *HGB-S0 (con altitud) − IDW* | *4 de 9* | *1,00* |
| *HGB-S0 (con altitud) − estación más cercana* | *7 de 9* | *0,18* |

Lectura: quitar la altitud **mejora en 6 de 9 estaciones**, pero empeora mucho en IB08 (+0,136) e IB10 (+0,101) y algo en IB02 (+0,050), y eso decide el global (+0,026). Sin altitud, HGB-S0 solo gana a la IDW en IB01 y a la estación más cercana en 4 de 9. La altitud parece ayudar sobre todo a identificar IB08 e IB10 (40 y 30 m), lo que encaja con la lectura del revisor (la altitud actúa en parte como identificador).

## E4.4. Peor finca: error del riego anual por estación-año (F1, lluvia SIAR, 48 unidades)

`results/e4_4_peor_finca.csv` (también suelo franco-arcilloso, todas las fuentes del 05 y en qué estación-año cae el máximo). Suelo franco-arenoso, |e| en %:

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| **p90** | | | | | | |
| Open-Meteo crudo | 40,2 | 34,3 | 40,1 | 48,4 | 51,7 | 23,9 |
| Estación más cercana | 20,0 | 21,8 | 32,3 | 26,1 | 28,4 | 16,7 |
| OM × coef. mensual | 19,7 | 21,6 | 30,1 | 26,4 | 25,5 | 17,7 |
| IDW | 20,4 | 22,9 | 32,1 | 23,8 | 29,6 | 14,5 |
| **HGB-S0** | **16,5** | **14,9** | **26,3** | **24,1** | **24,6** | **15,4** |
| Media HGB + IDW | 16,0 | 19,7 | 29,8 | 22,8 | 26,3 | 12,1 |
| **Mediana** | | | | | | |
| HGB-S0 | 6,4 | 7,6 | 3,2 | 2,0 | 2,5 | 5,5 |
| **Máximo** | | | | | | |
| HGB-S0 | 30,4 (IB06 2024) | 27,4 (IB05 2024) | 35,7 (IB08 2023) | 39,2 (IB05 2024) | 33,8 (IB08 2020) | 22,6 (IB11 2020) |

Lectura: en 1 de cada 10 estación-años, HGB-S0 se desvía del riego de referencia más de un 15–26 % según el cultivo; Open-Meteo crudo, más de un 24–52 %. HGB-S0 tiene el p90 más bajo de las fuentes que no usan la red del día (Open-Meteo crudo, coeficiente mensual) en los 6 cultivos, y el más bajo de las seis fuentes de la tabla en almendro, olivo y cítricos. La mediana es pequeña (2–8 %): el error típico es bajo y la cola, ancha, concentrada en unas pocas estación-años (IB05 2024, IB08).

## E4.5. Descomposición del error semanal (F1, 2020–2025, 2.719 semanas)

`results/e4_5_descomposicion.csv`.

| Componente | HGB-S0: % de la SS | RMS (mm) | IDW: % de la SS | RMS (mm) |
|---|---|---|---|---|
| Sesgo por estación | 36,8 % | 1,31 | 51,9 % | 1,69 |
| Estación × temporada | 12,3 % | 0,75 | 7,9 % | 0,66 |
| Residuo | 50,9 % | 1,53 | 40,2 % | 1,49 |
| **Total** | 100 % | 2,15 | 100 % | 2,34 |

Lectura: la mitad del error semanal de HGB-S0 (49 %) es sistemático (sesgo fijo de la estación más su variación por temporada); en la IDW, el 60 %. Lo que HGB-S0 gana a la IDW en la semana viene del sesgo por estación (SS 4.631 frente a 7.757 mm²); en el residuo, la IDW es algo mejor.

## E4.6. IC de la tabla 3 (diferencias de error absoluto medio del riego, puntos de %)

`results/e4_6_ic_tabla3.csv` (también suelo franco-arcilloso). F1, lluvia SIAR, franco-arenoso, 48 estación-años, bootstrap de las unidades estación-año del 05 (2.000 réplicas, semilla 20261126):

| A − B | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| HGB − Open-Meteo crudo | −15,5 [−19,3; −11,7] | −9,7 [−13,2; −6,0] | −14,3 [−19,0; −9,4] | −12,3 [−17,4; −7,2] | −20,8 [−26,7; −14,9] | −6,2 [−8,4; −4,0] |
| HGB − estación más cercana | −4,5 [−6,6; −2,5] | −3,9 [−6,8; −1,0] | −4,2 [−7,5; −0,9] | −3,1 [−7,1; +0,9] | −5,3 [−8,2; −2,0] | −2,1 [−4,3; +0,1] |
| HGB − OM × coef. mensual | −1,7 [−3,8; +0,4] | −0,9 [−3,2; +1,4] | −2,1 [−5,7; +1,3] | −0,5 [−3,6; +2,7] | −1,8 [−5,0; +1,1] | −1,1 [−2,7; +0,4] |
| HGB − IDW | −3,0 [−5,0; −0,9] | −2,9 [−5,4; −0,4] | −2,8 [−5,8; +0,3] | −1,5 [−5,0; +2,3] | −3,2 [−5,8; −0,6] | −0,6 [−2,5; +1,4] |
| Media − HGB | +0,3 [−1,0; +1,6] | +0,6 [−1,2; +2,5] | +0,3 [−2,2; +2,9] | −0,5 [−3,0; +1,8] | −0,2 [−2,1; +1,8] | −0,7 [−1,9; +0,5] |

Lectura: HGB gana con IC < 0 a Open-Meteo crudo en los 6 cultivos, a la estación más cercana en 4 (no en viña ni tomate) y a la IDW en 3 (césped, almendro, cítricos). **Frente al coeficiente mensual no hay diferencia significativa en ningún cultivo**, y la media empata con HGB en todos.

## E4.7. PM FAO-56 con Open-Meteo y el viento corregido (F1, 2020–2025)

`results/e4_7_pm_viento.csv`, `e4_7_pm_viento_ic.csv` y `e4_7_coeficientes_viento.csv`.

| Fuente | RMSE diario | Sesgo diario | MAE semanal |
|---|---|---|---|
| Open-Meteo crudo | 0,752 | +0,542 | 20,3 % |
| **PM con Open-Meteo y viento corregido** | **0,463** | **+0,128** | **9,2 %** |
| OM × coeficiente mensual | 0,483 | −0,002 | 9,0 % |
| HGB-S0 | 0,433 | +0,042 | 7,9 % |

| A − B | RMSE diario | MAE semanal (puntos) |
|---|---|---|
| PM viento corregido − Open-Meteo crudo | −0,289 [−0,313; −0,264] | −11,1 [−12,0; −10,1] |
| PM viento corregido − OM × coef. mensual | −0,020 [−0,051; +0,007] | +0,2 [−0,7; +1,0] |
| PM viento corregido − HGB-S0 | +0,030 [−0,003; +0,064] | **+1,3 [+0,2; +2,5]** |

Lectura: corregir solo el viento con un cociente mensual quita el 76 % del sesgo de Open-Meteo y deja un comparador físico sencillo que empata con el coeficiente mensual y queda entre este y HGB-S0. Diario, no se distingue de HGB-S0 (IC incluye 0); en la semana, HGB-S0 gana por 1,3 puntos. Le queda un sesgo de +0,13 mm/día: la otra causa del estudio 01, el rango diurno de temperatura estrecho, no se corrige.

## Qué cambia en la comunicación

Ver la sección «Aviso al chat del artículo» del PR de cierre y la fila 7 de [`ESTADO.md`](../../ESTADO.md). En resumen: la tabla 2 gana una columna de IC por estación (H1 y H2 no se sostienen con el *jackknife*); se rellenan los «n. d.» de Ridge semanal; la tabla 3 puede llevar IC; abril–septiembre (7,0 %) y el p90 por finca (15–26 %) responden a los puntos 7.1 y 7.3 del revisor; E3 se declara en una frase sin cambiar nada.

## Salvedades

- **Post hoc** en su totalidad: los datos ya se habían visto y algunos análisis los pidió un revisor después de leer los resultados.
- 9 estaciones: los IC por estación tienen poca potencia y el bootstrap de conglomerados es poco fiable con tan pocos grupos (se informan los tres métodos, como fija el JSON).
- E3 confunde la homogeneidad de `best_match` con la cantidad de datos de entrenamiento.
- E4.7 usa la PM de `src/openmeteo_et0/pm.py` (G = 0, es y ea desde extremos), no la de Capitulo-1; el viento de SIAR se toma a 2 m por convención (E1 pendiente).
- Referencia calculada (PM_FAO56_V1), no ET0 medida.
