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
- **IC por estación** (estudio 08, *post hoc*): *bootstrap* de las 9 estaciones, *jackknife* dejando fuera una estación (Δ ± t(0,975; 8) × EE) y prueba de signos. Con 9 estaciones tienen poca potencia; se informan los tres.

## 3.6 Cómputo y reproducibilidad

- Python 3.13, numpy 2.5, pandas 3.0 y scikit-learn 1.9 (versiones de `run_manifest.json` del 03.2); la librería de descarga (`src/openmeteo_et0/`) usa solo la librería estándar.
- Descargas y algunos ajustes en GitHub Actions (por ejemplo, `estudio_0342_fit`); RF y redes neuronales en Kaggle (CPU, 4 núcleos, hasta 4 sesiones en paralelo, `kaggle_session.sh` de cada estudio).
- Cada celda guarda sus predicciones, la rejilla de validación interna y el entorno; cada estudio guarda `run_manifest.json` con el SHA256 de sus entradas y criterios. El 03.5 reajusta 126 celdas y reproduce sus predicciones de 2020–2025 con diferencia máxima 0,0 en 794.286 predicciones.
- Cada estudio se vuelve a ejecutar con los comandos de su README; los *tests* (`python -m unittest discover -s tests`) comprueban particiones, cohortes y separación de datos.
