# 3. Métodos comunes

Este capítulo recoge lo que comparten los estudios. Lo propio de cada uno (escenarios de red, brazos, fuentes, lluvias) se explica en su apartado del capítulo 4.

## 3.1 Prerregistro: criterios antes que datos

Cada estudio con veredicto tiene un fichero `config/thresholds*.json` que fija, **antes de ejecutar**, los datos, las particiones, los modelos y sus rejillas de hiperparámetros, los comparadores, la estadística, las hipótesis y la regla que dice qué se concluye en cada caso. El fichero se congela al fusionar el PR que lo crea y no se cambia después: si hace falta corregir algo, se añade una adenda versionada (por ejemplo, `thresholds_v4_1.json`) antes de mirar los resultados afectados.

Cada README de estudio separa tres cosas:

- **Planificado:** las hipótesis y la regla aplicadas tal cual, aunque el resultado quede a milésimas del umbral (por ejemplo, H1 del 03.2 se queda 0,0002 mm/día por debajo del umbral práctico, |Δ| = 0,0498, y es «significativa pero pequeña»; H2 lo supera por 0,001 mm/día y B5.1 del 05 falla por 0,004 puntos). Los veredictos de este informe son esos.
- **Decisiones de implementación:** lo que los criterios no fijaban y hubo que decidir al programar, declarado antes de ver resultados.
- ***Post hoc*:** lo que se calculó después de ver los datos. Sirve para generar ideas, no confirma nada. Las ideas *post hoc* más prometedoras se confirmaron después con datos nuevos (2026) y criterios propios (estudio 03.5).

Excepciones: el estudio 04, fase A, es exploratorio por diseño (sin veredicto). El 02 se diseñó como réplica del protocolo de V2. Hubo una prueba exploratoria previa al 03.2 (otro corte temporal, sin IC), declarada en su README como el origen del cambio de rumbo, no como su demostración.

## 3.2 Validación: estación no vista, isla no vista y año nuevo

| Esquema | Entrena con | Evalúa en | Para qué |
|---|---|---|---|
| **F1** (*leave-one-station-out*, principal) | DESARROLLO 2004–2019 de las 8 estaciones restantes | TEST 2020–2025 de la estación dejada fuera (9 particiones) | Una parcela sin estación dentro de la red |
| **F2** (*leave-one-island-out*) | Las estaciones de las otras islas | Fuera Ibiza (IB01 e IB11), fuera Menorca (IB08); fuera Mallorca solo informativo (deja 3 estaciones de entrenamiento) | Una parcela lejos de la red |
| **2026** | Los mismos modelos de DESARROLLO, sin reentrenar | Enero-octubre de 2026 (cohorte de 2.664 filas) | Un periodo que ningún estudio anterior había mirado |

La separación es **espacial y temporal a la vez**: la estación evaluada no entra en ningún año del entrenamiento y no se usa ningún dato de 2020 en adelante para entrenar. Los *tests* del repositorio comprueban en cada partición que la estación de prueba no está en el entrenamiento y que las 9 particiones F1 cubren exactamente la cohorte de 19.251 filas.

Los hiperparámetros se eligen con **validación cruzada interna agrupada por estación dentro del entrenamiento** (dejar una estación de entrenamiento fuera cada vez); los hiperparámetros nunca se eligen mirando el TEST. La elección de candidatos posteriores (por ejemplo, la media de HGB e IDW) sí se hizo a la vista de los resultados de 2020–2025, y por eso se confirmó en 2026 con criterios prerregistrados (estudio 03.5).

## 3.3 Métodos comparados

**Comparadores sencillos** (lo que ya tiene el usuario):

| Método | Definición |
|---|---|
| Open-Meteo crudo | `et0_fao_evapotranspiration` del producto `archive` en el punto de la estación |
| OM + AHC | ET0 de Open-Meteo × coeficiente por mes, ajustado por mínimos cuadrados por el origen con DESARROLLO (a = Σ x·PM / Σ x²). **Local** (estudio 02): el de la propia estación, solo como techo. **Transferido** (03.x): la media de los coeficientes de las estaciones de entrenamiento |
| Estación más cercana | PM del mismo día de la estación de entrenamiento más próxima (distancia *haversine*); si le falta el dato, la siguiente (384 sustituciones en 2020–2025) |
| IDW | Media de la PM del mismo día de las estaciones de entrenamiento con dato, ponderada por el inverso de la distancia al cuadrado |

Los dos últimos usan observaciones del mismo día: es legítimo para un servicio que calcula «la ET0 de ayer» si SIAR ya ha publicado ese día (se mide en el 03.5, O1).

**Modelos de ML** (scikit-learn): Ridge (lineal, *inputs* estandarizados), **HistGradientBoosting (HGB, el primario declarado de antemano)**, Random Forest y dos perceptrones multicapa, ANN-S (32) y ANN-M (64, 32), con 5 semillas cuya media es la predicción. Las predicciones negativas se recortan a 0 y se cuentan (HGB: ninguna en el 03.2).

**Escenarios de *inputs*** (lo que tendría el usuario; estudio 03.2):

| Código | *Inputs* | Usuario |
|---|---|---|
| **S0** | 9 variables diarias de Open-Meteo + seno y coseno del día del año + radiación extraterrestre (Ra) + altitud (13 *inputs*) | sin sensor |
| S1 | S0 + Tmax y Tmin del sensor | con termómetro |
| S2 | S0 + Tmax, Tmin y humedad media del sensor | con termohigrómetro |
| L1, L2 | Solo sensor (temperaturas, o temperaturas y humedad) + calendario, Ra y altitud | modelo conjunto de pocos *inputs* |

Latitud y longitud no entran: con 9 estaciones actúan como identificador de estación y el modelo memoriza (se comprobó como sensibilidad: empeoran +0,046 mm/día, 03.2).

**Combinaciones con la red** (03.3 y 03.5): la **media** 0,5 × HGB-S0 + 0,5 × IDW del mismo día, y `residuo_IDW`, que suma a HGB-S0 la IDW de los residuos del modelo en las estaciones de la red ese día (una regresión-kriging sencilla).

## 3.4 Métricas

**Diarias** (mismas definiciones que V2): error = predicción − PM; n, MAE, RMSE, sesgo y R² = 1 − SSE/SST, en mm/día. Desgloses por estación, mes, temporada (DJF asigna diciembre al año siguiente) y año. **Umbral práctico:** una diferencia significativa menor de 0,05 mm/día se informa como «significativa pero pequeña».

**Semanales y mensuales** (05.1): suma de la ET0 en semanas de lunes a domingo y meses naturales **completos** dentro de la cohorte, por estación. Se informa el RMSE y el MAE de la suma en mm y relativos a la suma media de la PM de la cohorte (%). El MAE relativo y sus IC se añadieron *post hoc* el 2026-12-08 (`studies/05_1_lluvia_kc_dual/semanal_mae.py`) con las mismas semanas. 2020–2025: 2.719 semanas y 609 meses (ET0 media 20,2 mm/semana); 2026: 353 semanas y 78 meses.

**De riego** (05 y 05.1): balance diario de la zona radicular FAO-56 (cap. 8, ec. 85–88), continuo desde el 1 de enero de 2020 con el suelo a capacidad de campo; se riega cuando el agotamiento alcanza RAW = p × TAW y se devuelve a 0; sin escorrentía; sin estrés (Ks = 1); riego neto (eficiencia 1). Seis cultivos de Baleares (césped, almendro, olivo, viña, cítricos y tomate de verano) con Kc por fases de las tablas 11 y 12 de FAO-56, y dos suelos (franco-arenoso y franco-arcilloso). La misma lluvia para todas las fuentes (la de la estación SIAR), salvo en las variantes de lluvia. Métrica: riego neto anual corregido por el almacenamiento, R, y error relativo e = R_fuente / R_PM − 1 por estación-año; unidad válida si le faltan como mucho 36 días (48 de 54). Umbral práctico: 5 puntos de e (05) y 3 puntos (05.1). En el 05.1 se añade el Kc dual (Kcb + Ke).

## 3.5 Estadística

- **Diferencias pareadas** A − B sobre las mismas filas, con **IC 95 % por *bootstrap* de bloques** (2.000 réplicas, semilla 20261126, los mismos remuestreos para todas las comparaciones de un estudio, IC por percentiles). Bloques: **estación-año** en 2020–2025 (54 bloques) y **estación-mes** en 2026 (90 bloques), para respetar la autocorrelación del error (estudio 04, fase A: 0,30–0,34 a 1 día y 0,10 a 30 días). En el balance hídrico, las unidades estación-año.
- **Superioridad:** A mejor que B si el extremo superior del IC 95 % de A − B es menor que 0.
- **Equivalencia (TOST):** A equivalente a B si el IC 90 % de A − B queda dentro de ±0,05 mm/día (03.1.2, 03.3, 03.4, 03.4.1, 03.4.2, 03.5).
- **Multiplicidad:** no se corrige. Cada estudio tiene pocas hipótesis con veredicto (de 2 a 6) fijadas de antemano, cada una se juzga contra su criterio por separado y el resto de comparaciones se informa sin veredicto. El 03.4.2 lo declara de forma explícita (cada fuente se juzga contra el margen fijo, no entre ellas). Con 39 hipótesis en 10 estudios, alguna podría cumplirse por azar; por eso las ideas más importantes se confirmaron en 2026 (03.5).
- **Limitaciones del IC:** no recoge la incertidumbre del entrenamiento (un solo ajuste por celda, salvo las 5 semillas de las redes neuronales) ni la de la propia referencia. Los bloques estación-año remuestrean años dentro de 9 estaciones fijas: dicen cuánto cambiaría el resultado en otros años en estos sitios, no en otros emplazamientos.
- **IC por estación** (estudio 08, *post hoc*): *bootstrap* de las 9 estaciones, *jackknife* dejando fuera una estación (Δ ± t(0,975; 8) × EE, solo sus filas de evaluación, sin reentrenar) y prueba de signos. Con 9 estaciones tienen poca potencia.
- **Qué IC usar para generalizar (desde el borrador 1.0 de la comunicación).** La auditoría estadística del proyecto (ChatGPT, encargo 8, simulación de cobertura; `Capitulo-1/cierre_chatgpt/resultados/08_estadistica.md`) mide cuántas veces cubren el valor verdadero al generalizar a estaciones nuevas. El IC de bloques estación-año cubre el 60–65 %, el *jackknife* de estación con t el 94–96 % y el *bootstrap* jerárquico el 90–95 %. Con un solo año común a todas las estaciones, ninguno cubre bien. Por eso el *jackknife* de estación es la referencia para todo lo que se generaliza a puntos sin estación; el IC por bloques describe la variación entre años dentro de estas 9 estaciones. Los veredictos prerregistrados se mantienen con el IC con el que se prerregistraron. Los bloques se sacan con reemplazo de una bolsa común, sin estratificar por estación, y el RMSE de cada réplica se calcula con todas las filas juntas antes de la raíz (`paired_delta_ci` en `studies/03_2_loso_openmeteo_ml/loso_common.py`). La prueba de signos responde a otra pregunta (en cuántos sitios gana A).

## 3.6 Cómputo y reproducibilidad

- **Versiones exactas:** Python 3.13.18, NumPy 2.5.3, pandas 3.0.5 y scikit-learn 1.9.1, iguales en todas las celdas HGB del 03.2, 03.3, 03.5 y 08 (`env` de cada celda y `run_manifest.json`). La versión de SciPy no se registró; la réplica independiente (encargo 13, `Capitulo-1/cierre_chatgpt/resultados/13_replica_baleares.md`) obtuvo las mismas predicciones con SciPy 1.18.1 y Python 3.12.16. **Las versiones importan:** con scikit-learn 1.8.0, NumPy 2.3.5, pandas 2.2.3 y SciPy 1.17.0, H1 pasa de −0,049809 a −0,052254 mm/día y cruza el umbral puntual de 0,05; C1 (−0,050700) y C2 (−0,068514) se mantienen. No se ha aislado qué biblioteca lo causa. H1 se informa con el entorno original; la librería de descarga (`src/openmeteo_et0/`) usa solo la librería estándar.
- Descargas y algunos ajustes en GitHub Actions (por ejemplo, `estudio_0342_fit`); RF y redes neuronales en Kaggle (CPU, 4 núcleos, hasta 4 sesiones en paralelo, `kaggle_session.sh` de cada estudio).
- Cada celda guarda sus predicciones, la rejilla de validación interna y el entorno; cada estudio guarda `run_manifest.json` con el SHA256 de sus entradas y criterios. El 03.5 reajusta 126 celdas y reproduce sus predicciones de 2020–2025 con diferencia máxima 0,0 en 794.286 predicciones.
- Cada estudio se vuelve a ejecutar con los comandos de su README; los *tests* (`python -m unittest discover -s tests`) comprueban particiones, cohortes y separación de datos.

## 3.7 Ruta mínima de reproducción de la comunicación

Responde a la revisión externa 4 (punto 3.7). Recoge tres cosas: los pasos de la instantánea de Zenodo a las tablas 1a, 1, 2 y 4 y la figura 1 de la comunicación, la definición completa del cociente de viento y la configuración de Ridge.

### 3.7.1 De la instantánea a las tablas y la figura

La instantánea (doi:10.5281/zenodo.25024994; la versión que incluya el 08.2 está pendiente) lleva los datos de entrada en `data/reference/` (PM, entradas y lluvia SiAR de 2004–2019, 2020–2025 y 2026, con su manifiesto SHA256) y `data/processed/` (Open-Meteo). También lleva las celdas ajustadas de cada estudio en `results/cells/`. Así, hay dos niveles de reproducción.

**Nivel 1, desde las celdas guardadas (sin reentrenar; unos minutos en 2 núcleos).** Todo desde la raíz del repositorio y en este orden, porque cada estudio importa el código y los resultados de los anteriores:

```
python studies/03_2_loso_openmeteo_ml/run.py report      # H1, H2, Ridge, IDW, estación más cercana, coeficiente (2020–2025)
python studies/03_3_om_red_residual/run.py report         # media HGB + IDW (2020–2025), F2, métricas por estación
python studies/03_5_confirmacion_2026/run.py report      # 2026: C1, C2, C3, O1–O3
python studies/05_balance_hidrico/report.py              # riego: tabla 4, B5.1–B5.3
python studies/05_1_lluvia_kc_dual/semanal.py            # error semanal
python studies/05_1_lluvia_kc_dual/semanal_mae.py
python studies/08_robustez_comunicacion/run.py report    # IC por estación, corrección física (E4.7), tabla 4 con IC
python studies/08_1_robustez_2/run.py report             # 2026 por estación, abril–septiembre, distancias
python studies/08_2_revision_externa_3/run.py            # tabla 1a pareada, C2 por estación, mm/semana
python studies/08_3_revision_externa_4/run.py            # mezclas (E25), sensibilidad C1/C2 (E26), mm pareados, sesgo, ET0 × lluvia, detalles (E31)
python studies/08_4_revision_externa_5/run.py            # mezcla sin corregir y mezclas en la semana (E33), peso igual y semanas por estación (E34)
python articulo/articulo/figuras/figura_1.py             # figura 1
```

| Elemento de la comunicación | Ficheros de los que sale |
|---|---|
| Tabla 1a | README del 01 (`studies/01_et0_vs_pm/compare.py`) y `studies/08_2_revision_externa_3/results/` |
| Tabla 1 | 03.2 y 03.3 (`metrics_global.csv`), 03.5 (2026), 05.1 (`error_semanal_mae.csv`), 08 (`e4_7_pm_viento.csv`) y 08.1 (`e9_abr_sep_mae_ic.csv`) |
| Tabla 2 | `paired_ci.csv` del 03.2, 03.3 y 03.5; 08 (`e2_ic_por_estacion.csv`); 08.1 (`e9_2026_ic_por_estacion.csv`, `e16_comparaciones.csv`, `e17_media_ic_por_estacion.csv`); 08.2 (`e22_c2_por_estacion.csv`) |
| Tabla 4 | 05 (`metrics_summary.csv`) y 08 (`e4_6_ic_tabla3.csv`, `e4_4_peor_finca.csv`) |
| Figura 1 | 03.3 (`metrics_by_station.csv`), 08.1 (`e16_por_estacion.csv`, `e20_distancias.csv`) |
| Mezcla sin corregir, mezclas en la semana, peso igual y tabla S3 (3.2 y 3.3) | 08.4: `e33_*.csv` y `e34_*.csv` |
| Mezclas, C1/C2 por estación y en sensibilidad, mm pareados, sesgo por ventana, ET0 × lluvia, filas y riego (3.2, 3.3 y 3.5) | 08.3: `e25_mezclas_ic.csv` (con los IC 90 % *jackknife* sin redondear), `e25_mezclas_metricas.csv`, `e25_mezclas_sin_ib08_ib10.csv`, `e26_sensibilidad_c1_c2.csv`, `e27_mm_pareados.csv`, `e28_rango.csv`, `e29_*.csv`, `e31_*.csv`; C1 y C2 por estación: 08.1 `e17_media_ic_por_estacion.csv` y 08.2 `e22_c2_por_estacion.csv` |

Comprobado el 2026-12-16 sobre `main`: los informes del 03.2, 03.3, 03.5, 05, 05.1 (semanal), 08, 08.1 y 08.2 y la figura 1 se ejecutaron (el 08.3 se añadió el mismo día, tras la revisión externa 5, y su `run.py` deja todos sus ficheros idénticos; lo mismo el del 08.4, comprobado el 2026-12-31) y dejaron los resultados guardados sin cambios. Solo difieren las marcas de tiempo (`generado_utc`, cabeceras gzip y los SHA256 de los manifiestos que las contienen) y el inventario `e21_inventario_horario.csv` del 08.2, que cuenta las descargas diarias del pronóstico y crece cada día. El contenido de los `.csv.gz` es idéntico byte a byte. La tabla completa de cifras y ficheros está en la sección «Origen de cada cifra» de la comunicación.

**Nivel 2, reentrenando.** Antes de cada `report` se ejecuta el `fit` del estudio con los comandos de su README: `03_2 ... fit --models Ridge,HGB`, `03_3 ... fit`, `03_5 ... fit`, `05_balance_hidrico/balance.py run`, `05_1 .../run.py` y `08 ... fit`; el 08.1 reajusta Ridge para 2026 con su `fit`. RF y redes neuronales (fuera de la comunicación) se ajustaron en Kaggle. La comprobación documentada de este nivel es la del 03.5: 126 celdas reajustadas reproducen las 794.286 predicciones de 2020–2025 con diferencia máxima 0,0 (3.6). No se ha repetido el nivel 2 completo de punta a punta sobre una instantánea limpia.

### 3.7.2 Cociente de viento (corrección física, estudio 08, E4.7)

- **Datos:** periodo de desarrollo (2004–2019), por estación y mes del año, días en que el viento medio SiAR (`VelViento`) y el viento medio diario de Open-Meteo a 10 m son finitos, con el de Open-Meteo **mayor que 0** y el de SiAR **mayor o igual que 0**. Las calmas registradas en SiAR (0 m/s) entran; los días con viento de Open-Meteo nulo se excluyen.
- **Cociente:** k(estación, mes) = Σ viento SiAR / Σ viento de Open-Meteo a 10 m, sumados sobre esos días. Es un cociente de sumas, no una media de cocientes diarios; en la práctica pondera cada día por su viento de Open-Meteo.
- **Transferencia (LOSO):** a la estación evaluada se le aplica, para cada mes, la **media simple** de los k de las otras 8 estaciones (cada estación pesa igual, tenga los días que tenga). El código comprueba que la estación evaluada no entra en esa media.
- **Uso:** u2 = viento de Open-Meteo a 10 m × k del mes, y la PM FAO-56 se calcula con Tmax, Tmin, HR máxima y mínima y radiación de Open-Meteo, y la latitud y altitud de la estación (`src/openmeteo_et0/pm.py`). No se usa el factor 0,748: el cociente ya lleva de 10 m al viento medido por SiAR, que se toma como viento a 2 m.
- **Código:** `wind_ratios()`, `pm_viento()` y `e4_7_predictions()` en `studies/08_robustez_comunicacion/run.py`; el 08.1 lo reutiliza para 2026.

### 3.7.3 Ridge

- **Modelo:** `make_pipeline(StandardScaler(), Ridge(alpha))` de scikit-learn, con término independiente. La estandarización (media 0, desviación 1) se ajusta solo con las filas de entrenamiento de cada ajuste: en la validación interna, con las estaciones de entrenamiento menos la que se deja fuera; en el ajuste final, con las 8 estaciones de entrenamiento. Nunca ve la estación evaluada.
- **Hiperparámetro:** α en {0,1; 1; 10; 100}, elegido por validación cruzada interna dejando fuera una estación de entrenamiento cada vez. Criterio: la media de los RMSE de esos pliegues; en caso de empate (diferencia ≤ 10⁻¹²), el primero de la rejilla (`select_and_fit` en `studies/03_2_loso_openmeteo_ml/loso_models.py`).
- **Entradas:** las 13 de S0, las mismas que HGB. Las predicciones negativas se recortan a 0: Ridge tuvo 489 en total en el 03.2 (F1 + F2).
- **Elegido en S0, F1** (`results/model_selection.csv` del 03.2): α = 100 en 7 de las 9 particiones, 10 al dejar fuera IB08 y 0,1 al dejar fuera IB11.
- **2026:** el 08.1 (E18) reajusta Ridge con el α guardado de cada partición, sin volver a elegirlo, y reproduce las predicciones de 2020–2025 del 03.2 con diferencia máxima 3·10⁻¹³.

### 3.7.4 Cronología de los datos de 2026 (E30)

Reconstruida con el historial de git de los dos repositorios (`gh api .../commits`), en UTC:

| Fecha y hora (UTC) | Repositorio | Qué entra |
|---|---|---|
| hasta el 2026-11-16 | Capitulo-1 | Los datos brutos de SiAR (`datos_siar_baleares/`) terminan el 31-12-2025. Los experimentos de Capitulo-1 (AHC, ML clásico, ET0 V2) se evalúan hasta 2025 (`scientific_pipeline/experiments/*.json`). |
| 2026-11-16, 11:20–16:35 | Capitulo-1 | La sincronización automática («Automático SIAR») añade los datos brutos diarios de SiAR de enero-octubre de 2026 (`datos_siar_v3/IB*_datos_completos.csv`), con la EtPMon que publica SiAR. |
| 2026-11-30, 21:58:12 | Capitulo-2 | Commit `57c83b2`: criterios del 03.5 (`config/thresholds_v3_5.json`). Hasta ese commit, Capitulo-2 no tiene ningún dato de 2026 de enero a octubre: Open-Meteo termina el 31-12-2025, y la referencia y las entradas SiAR, en 2025. |
| 2026-11-30, 22:20:41 | Capitulo-2 | Commit `1c6456a`: PM de 2026 (`data/reference/reference_2026.csv`) con el código de Capitulo-1. |
| 2026-11-30, 22:26:10 | Capitulo-2 | Commit `9a66f54`: Open-Meteo de enero-octubre de 2026 (producto `archive`, el de los estudios). |
| 2026-11-30, 22:35:13 | Capitulo-2 | Commit `843c5a9`: reajuste y predicciones de 2026, C1–C4. |

**Qué acredita:** ninguna PM de enero-octubre de 2026, ningún dato del producto `archive` de Open-Meteo de ese periodo y ninguna predicción de 2026 se incorporaron al historial antes de los criterios. **Por qué la primera respuesta (revisión externa 4) solo veía un commit de diciembre:** la copia local del repositorio era superficial (historial cortado el 2026-12-08); la secuencia completa sale de la API de GitHub. Ese diagnóstico inicial queda sustituido por esta tabla. **Qué no acredita:** lo que se pudiera consultar sin guardarlo. Los datos brutos de SiAR de 2026, con su EtPMon, estaban en Capitulo-1 desde el 16 de noviembre, y el historial no excluye que se miraran. La cronología se reconstruyó de forma retrospectiva, como pidió la revisión externa 4.

