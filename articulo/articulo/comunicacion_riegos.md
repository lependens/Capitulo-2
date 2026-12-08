# Corrección de Open-Meteo con aprendizaje automático para estimar la ET0 en puntos sin estación: validación en la red SiAR de Baleares

*Borrador 0.3 (2026-12-08). Incorpora el estudio 08 (robustez, post hoc), las decisiones E6 y E7 ([`../DECISIONES_E6_E7.md`](../DECISIONES_E6_E7.md)) y la comprobación E1 de la altura del anemómetro. La versión 0.2 respondía a la revisión externa 1 ([`../REVISION_EXTERNA_1.md`](../REVISION_EXTERNA_1.md)). Comunicación al 41 Congreso Nacional de Riegos (AERYD, Pamplona, 23–25 de junio de 2027): resumen hasta el 12 de marzo de 2027, texto completo hasta el 21 de mayo. Extensión y plantilla: pendientes del tercer anuncio. En la versión que se envíe hay que quitar esta nota, los pendientes de autoría, los comentarios `>>` y la tabla final «Origen de cada cifra».*

**Josep Maria Iglesias Franco**¹ (ORCID 0009-0001-9265-7629), **[PENDIENTE: tutor y otros coautores]**²

¹ [PENDIENTE: afiliación]. ² [PENDIENTE]. Correo de contacto: [PENDIENTE].

---

## Resumen

La programación del riego necesita la evapotranspiración de referencia (ET0), pero la mayoría de parcelas no tienen una estación agroclimática cerca. En las 9 estaciones SiAR de Baleares comparamos varias fuentes de ET0 para un punto sin estación: Open-Meteo sin corregir, la estación más cercana, Open-Meteo por un coeficiente mensual, la interpolación de la red del mismo día (IDW), Open-Meteo corregido con un modelo lineal (Ridge) y con *HistGradientBoosting* (HGB), y la media de HGB e IDW. La referencia es la ET0 Penman-Monteith FAO-56 calculada con los datos de cada estación. Cada estación se evaluó con modelos entrenados con las otras ocho (2004–2019 para entrenar, 2020–2025 para evaluar), y los resultados se comprobaron en enero-octubre de 2026, el único periodo que no se había usado antes. Open-Meteo sin corregir sobreestima la ET0 (RMSE diario 0,752 mm/día; sesgo +0,542). Corregido con HGB, sin ningún sensor, el RMSE diario baja a 0,433 mm/día. Es mejor que el coeficiente mensual (−0,050 mm/día; IC 95 %: −0,069 a −0,029), que la estación más cercana (−0,051; −0,084 a −0,018) y que Ridge (−0,051; −0,070 a −0,032), y empata con la IDW. Las dos primeras diferencias se fijaron como hipótesis antes del análisis y superan por muy poco el umbral de relevancia de 0,05 mm/día. Con un IC que trata cada estación como unidad, quedan en el límite, así que no se puede asegurar que se repitan en otros emplazamientos. En la ET0 semanal, la escala a la que se programa el riego (descriptiva), el error medio absoluto en abril-septiembre es del 7,0 % con HGB y del 8,3 % con la estación más cercana. En un balance FAO-56, Open-Meteo sin corregir lleva a regar un 10–29 % de más; entre las fuentes corregidas, las diferencias son menores. Los resultados valen para emplazamientos como los de SiAR: bajos, costeros y en regadío.

**Palabras clave:** evapotranspiración de referencia; programación del riego; reanálisis; aprendizaje automático; SiAR.

## Abstract

Irrigation scheduling relies on reference evapotranspiration (ET0), yet most farms have no agricultural weather station nearby. At the 9 SiAR stations of the Balearic Islands (Spain) we compared ET0 sources for a location without a station: uncorrected Open-Meteo, the nearest station, Open-Meteo times a monthly coefficient, same-day inverse-distance interpolation of the network (IDW), Open-Meteo corrected with a linear model (Ridge) and with HistGradientBoosting (HGB), and the average of HGB and IDW. The reference was FAO-56 Penman-Monteith ET0 computed from each station's data. Each station was evaluated with models trained on the other eight (training 2004–2019, testing 2020–2025), and results were checked on January–October 2026, the only period not used before. Uncorrected Open-Meteo overestimated ET0 (daily RMSE 0.752 mm/day; bias +0.542). Corrected with HGB, with no on-farm sensor, daily RMSE fell to 0.433 mm/day. It was better than the monthly coefficient (−0.050 mm/day; 95 % CI −0.069 to −0.029), the nearest station (−0.051; −0.084 to −0.018) and Ridge (−0.051; −0.070 to −0.032), and tied with IDW. The first two differences were hypotheses fixed before the analysis and exceed the 0.05 mm/day relevance threshold by a very small margin. With a confidence interval that treats each station as the unit, they become borderline, so they cannot be assumed to hold at other sites. For weekly ET0, the scale at which irrigation is scheduled (descriptive), the April–September mean absolute error was 7.0 % with HGB and 8.3 % with the nearest station. In an FAO-56 water balance, uncorrected Open-Meteo led to 10–29 % over-irrigation; differences among corrected sources were smaller. Results apply to sites like those of SiAR: low-lying, coastal and irrigated.

**Keywords:** reference evapotranspiration; irrigation scheduling; reanalysis; machine learning; SiAR.

---

## 1. Introducción

La ET0 es la base del cálculo de las necesidades de riego con el método FAO-56: multiplicada por un coeficiente de cultivo y descontada la lluvia, da el agua que hay que aplicar (Allen et al., 1998). Se calcula con la ecuación de Penman-Monteith a partir de la temperatura, la humedad, el viento y la radiación de una estación agroclimática. En España, la red SiAR del Ministerio de Agricultura publica cada día la ET0 de sus estaciones, situadas en zonas de regadío.

Pero la parcela de un regante rara vez tiene una estación al lado. Sin instalar sensores, sus opciones son tres: copiar la ET0 de la estación más cercana, interpolar la red, o usar la ET0 de un servicio meteorológico en rejilla, gratuito y con previsión, como Open-Meteo (Zippenfenig, 2023). Una cuarta es **corregir la rejilla con un modelo entrenado con la red SiAR**.

Ninguna de estas piezas es nueva. En la cuenca del Júcar, usar la ET0 de la estación más cercana en lugar de un valor interpolado de la red da en torno a un 10 % de error en las necesidades diarias de agua (Garcia-Prats et al., 2023). Los reanálisis se han evaluado como sustitutos de las estaciones agrometeorológicas para calcular la ET0, sobre todo en Italia (Pelosi y Chirico, 2021; Vanella et al., 2022; Pelosi, 2023; Ippolito et al., 2024), y el viento es la variable que peor reproducen (Vanella et al., 2022). Al interpolarlos, los mapas conservan el sesgo del producto de partida (Garcia-Prats et al., 2025). Corregir reanálisis con aprendizaje automático y evaluar los modelos fuera de las estaciones de entrenamiento también está publicado (Fan et al., 2019; Wang et al., 2019; Tunca et al., 2026), igual que combinar varios productos con correcciones adaptativas (Muhammad et al., 2025, preprint). Para España existe además una base histórica de ET0 en rejilla interpolada de estaciones (Tomas-Burguera et al., 2019), aunque no es operativa. Lo que aporta este trabajo es **la comparación operativa**: en la red SiAR, con las opciones que tiene de verdad el regante, evaluadas en una estación que el modelo no ha visto y en un año nuevo, con los criterios fijados antes de cada análisis, y traducidas a agua de riego. [PENDIENTE tutor: situar frente a los trabajos del grupo.]

La pregunta es: **en un punto sin estación, ¿qué fuente de ET0 tiene menos error frente a la PM FAO-56?**

## 2. Material y métodos

### 2.1 Estaciones y referencia

Se usan las 9 estaciones SiAR activas de Baleares: seis en Mallorca, una en Menorca, una en Ibiza y una en Formentera, todas en regadío, entre 4 y 120 m de altitud y a menos de 21 km de la costa. Periodos: entrenamiento 2004–2019; evaluación 2020–2025 (19.251 estación-días comunes a todos los métodos); y comprobación en enero-octubre de 2026 (2.664 estación-días).

La referencia (PM_FAO56) es la ET0 Penman-Monteith FAO-56 diaria calculada con los datos de cada estación: temperatura media como media de máxima y mínima, presión real de vapor a partir de los pares Tmin–HRmax y Tmax–HRmin, radiación solar medida, Rso = (0,75 + 2·10⁻⁵ z)·Ra con Rs/Rso limitado a 1, albedo 0,23 y G = 0. No se interpolan ni se imputan datos: un día sin alguna entrada no tiene PM y queda fuera. El viento se usa como medido a 2 m. Las fichas de las estaciones (IB01, IB05, IB08 e IB11 consultadas) indican la anemoveleta (R. M. Young 05103), pero no su altura. La altura de 2 m la da el manual de la web SiAR para la medida real de la red (MAPA, 2025), no está verificada estación por estación. Se usa una PM recalculada, en lugar de la EtPMon que publica SiAR, para tener una fórmula documentada y reproducible. Las dos difieren muy poco: RMSE 0,028 mm/día y sesgo −0,002 mm/día en 70.861 estación-días de 2004–2025. Es una ET0 calculada, no medida con lisímetro, y representa una superficie regada, como el entorno de las estaciones (Allen, 1996).

### 2.2 Fuentes de ET0 comparadas

| Fuente | Qué necesita el usuario | Cómo se obtiene |
|---|---|---|
| Open-Meteo sin corregir | nada | ET0 FAO de Open-Meteo (producto `archive`) en el punto |
| Estación más cercana | nada | PM del mismo día de la estación de entrenamiento más próxima; si no tiene el dato, la siguiente (384 sustituciones) |
| Open-Meteo × coeficiente mensual | nada | ET0 de Open-Meteo × 12 coeficientes (mínimos cuadrados por el origen), media de los de las estaciones de entrenamiento |
| IDW de la red | la red del día | PM del mismo día de las estaciones de entrenamiento con dato, ponderada por el inverso del cuadrado de la distancia |
| Open-Meteo + Ridge | nada | Regresión lineal con las mismas 13 entradas que HGB |
| **Open-Meteo + HGB** | nada | *HistGradientBoosting* con 13 entradas: 9 variables diarias de Open-Meteo (ET0, temperaturas máxima y mínima, radiación, viento medio y máximo, humedad media, máxima y mínima), seno y coseno del día del año, radiación extraterrestre y altitud |
| Media HGB + IDW | la red del día | 0,5 × HGB + 0,5 × IDW |

Los modelos se ajustaron con scikit-learn (Pedregosa et al., 2011), con unas 42.800–43.600 filas de entrenamiento por partición. Los hiperparámetros de HGB (tasa de aprendizaje 0,03 o 0,1; 15 o 31 hojas; 500 iteraciones) se eligieron por validación cruzada dejando fuera cada estación de entrenamiento, sin mirar el periodo de evaluación. Las coordenadas se excluyeron porque, con 8 estaciones de entrenamiento, actúan como identificador de la estación. La altitud tiene el mismo riesgo, y se muestra el resultado sin ella (3.2). Como análisis de sensibilidad se incluyen HGB con un termohigrómetro en la parcela y, a petición del revisor, un comparador físico (post hoc): la PM recalculada con las variables de Open-Meteo y su viento corregido con un cociente mensual entre el viento de SiAR y el de la rejilla, calculado con las otras 8 estaciones.

### 2.3 Validación

**Estación no vista** (principal): para cada estación, el modelo, los coeficientes y la interpolación se calculan solo con las otras 8; la estación evaluada no interviene en ningún año del entrenamiento (validación por bloques espaciales; Roberts et al., 2017). **Isla no vista:** se deja fuera Ibiza con Formentera, o Menorca, de modo que la estación evaluada queda a 93–130 km de la red. **Año nuevo:** los modelos de 2004–2019 se aplican sin reentrenar a 2026.

### 2.4 Métricas

La métrica prerregistrada es el **RMSE diario** (mm/día). Como el riego se programa por semanas, se informa además el **error de la suma semanal** de lunes a domingo: MAE, RMSE y sesgo relativos a la ET0 semanal media de la referencia. Es descriptivo y no estaba prerregistrado en Baleares. La escala acumulada o de varias semanas también se usa al evaluar previsiones de ET0 para el riego (Peddinti, 2026; Gao et al., 2026). Hay 2.719 semanas-estación en 2020–2025, con 20,2 mm/semana de media, y 353 en 2026, con 24,9 mm/semana porque pesa más el verano. El MAE relativo anual lo inflan las semanas de invierno, con poca ET0, así que se da también el de **abril a septiembre**, cuando se riega.

**Riego:** balance diario de la zona radicular FAO-56 (cap. 8) desde el 1 de enero de 2020 con el suelo a capacidad de campo, sin estrés, riego neto al alcanzar el agotamiento permisible, sin escorrentía (la lluvia que excede la capacidad percola) y la misma lluvia de la estación para todas las fuentes. Seis cultivos (césped, almendro, olivo, viña, cítricos y tomate) con Kc, fases, profundidad radicular y p de las tablas 11, 12 y 22 de FAO-56 (tabla S1), y dos suelos (agua disponible de 130 y 155 mm/m; tabla 19). Error: e = R_fuente / R_referencia − 1, donde R es el riego neto anual corregido por el cambio de almacenamiento del suelo en el año (equivale a ETc menos lluvia efectiva), en 48 estación-años válidos de 54. Así, el error no depende de que un riego caiga a un lado u otro del 31 de diciembre. Los umbrales de las hipótesis de riego se fijaron antes del análisis como criterios de práctica, no estadísticos. Que Open-Meteo sin corregir riegue de más se exigía en **todas** las combinaciones de cultivo y suelo, porque el mensaje que se quería sostener es general. Y 5 puntos se eligieron como la menor diferencia de riego con relevancia práctica. Son criterios exigentes; su justificación no se documentó en el momento.

### 2.5 Estadística y criterios previos

Las diferencias entre fuentes se calculan sobre los mismos días o semanas, con IC del 95 % por *bootstrap* de bloques (estación-año en 2020–2025, estación-mes en 2026; 2.000 réplicas). Estos IC recogen la variabilidad entre años en estas 9 estaciones, no la variabilidad entre emplazamientos, y tampoco la del ajuste del modelo ni la de la referencia. Para la variabilidad entre emplazamientos se añade, como sensibilidad post hoc, un IC que trata la estación como unidad: *bootstrap* de las 9 estaciones, *jackknife* dejando fuera una estación y prueba de signos. Con 9 estaciones, estas pruebas tienen poca potencia.

Las hipótesis, las métricas y la regla de decisión de cada estudio se fijaron por escrito, y se versionaron en el repositorio, antes de cada análisis. Hay que tener en cuenta dos cosas. Una prueba exploratoria anterior al diseño (entrenamiento hasta 2022, prueba en 2023–2025) ya había usado datos del periodo de evaluación. Y el periodo 2020–2025 se había usado antes en el proyecto, así que **solo 2026 es un periodo realmente nuevo**. La métrica semanal, los IC por estación y las demás comprobaciones de robustez se añadieron después de ver los resultados. Se presentan como descriptivos, sin corrección por multiplicidad. Todos los resultados, también los negativos, y el código están en el informe técnico (Iglesias Franco, 2026).

## 3. Resultados

### 3.1 Open-Meteo sin corregir

La ET0 de Open-Meteo sobreestima en las 9 estaciones y en los 12 meses: RMSE diario 0,752 mm/día y sesgo +0,542 mm/día. Si en la ecuación de Penman-Monteith se sustituyen de uno en uno los datos de la estación por los de la rejilla, el viento explica casi todo el sesgo: a 2 m, 2,60 m/s en la rejilla frente a 1,25 medidos. La temperatura de la rejilla tiene además un rango diurno 5 °C más estrecho. Este diagnóstico supone que los anemómetros de SiAR están a 2 m, como dice su manual, y que el factor 0,748 de FAO-56 sirve para pasar el viento de la rejilla de 10 a 2 m en celdas que mezclan mar y tierra. El comparador físico lo confirma sin usar ese factor: si solo se corrige el viento con un cociente mensual, el sesgo baja a +0,128 mm/día (el 76 % menos) y el RMSE a 0,463 mm/día. El sesgo que queda encaja con el rango diurno estrecho, que no se corrige.

### 3.2 Error diario (contrastes prerregistrados)

**Tabla 1.** Error por fuente en la estación no usada para entrenar. Semanal: % de la ET0 semanal media.

| Fuente | RMSE diario 2020–25 (mm/día) | RMSE diario 2026 (mm/día) | MAE semanal 2020–25 | MAE semanal abr–sep 2020–25 | MAE semanal 2026 | Sesgo semanal 2020–25 | Sesgo semanal 2026 |
|---|---|---|---|---|---|---|---|
| Open-Meteo sin corregir | 0,752 | 0,638 | 20,3 % | 12,4 % | 12,0 % | +18,7 % | +10,6 % |
| Estación más cercana | 0,484 | 0,522 | 10,4 % | 8,3 % | 8,6 % | +1,3 % | +1,4 % |
| Open-Meteo × coeficiente mensual | 0,483 | 0,503 | 9,0 % | 7,8 % | 8,5 % | −0,1 % | −4,4 % |
| IDW de la red | 0,434 | 0,457 | 9,1 % | 7,2 % | 7,5 % | +1,6 % | +1,4 % |
| Open-Meteo + Ridge | 0,484 | n. d. | 10,1 % | n. d. | n. d. | n. d. | n. d. |
| Open-Meteo + HGB | 0,433 | 0,439 | 7,9 % | 7,0 % | 6,9 % | +1,4 % | −2,1 % |
| Open-Meteo + HGB, datos del mismo día | — | 0,462 | — | — | 7,3 % | — | −4,4 % |
| Media HGB + IDW | 0,377 | 0,388 | 7,4 % | 6,2 % | 6,1 % | +1,5 % | −0,3 % |
| *Sensibilidad: HGB con termohigrómetro* | *0,396* | *0,388* | *7,8 %* | *n. d.* | *6,1 %* | *+3,0 %* | *+0,5 %* |
| *Comparador físico: PM con viento corregido (post hoc)* | *0,463* | *n. d.* | *9,2 %* | *n. d.* | *n. d.* | *n. d.* | *n. d.* |

*n: 19.251 días y 2.719 semanas (2020–2025; 1.348 de abril a septiembre); 2.664 días y 353 semanas (2026). n. d.: no calculado. «Datos del mismo día»: HGB aplicado a la salida operativa de Open-Meteo (`historical_forecast`) en lugar del reanálisis, que llega con unos 5 días de retraso.*

**Tabla 2.** Diferencias de RMSE diario A − B (mm/día; negativo: A tiene menos error), 2020–2025, con tres IC del 95 %: por bloques estación-año (principal), por *bootstrap* de las 9 estaciones y por *jackknife* de estación.

| A − B | Δ | IC bloques | IC *bootstrap* por estación | IC *jackknife* | Estaciones en que gana A |
|---|---|---|---|---|---|
| **H1:** HGB − Open-Meteo × coeficiente mensual | **−0,050** | **[−0,069; −0,029]** | [−0,088; −0,005] | [−0,101; +0,002] | 7 de 9 |
| **H2:** HGB − estación más cercana | **−0,051** | **[−0,084; −0,018]** | [−0,100; −0,002] | [−0,115; +0,013] | 7 de 9 |
| HGB − IDW | −0,002 | [−0,030; +0,026] | [−0,050; +0,047] | [−0,062; +0,059] | 4 de 9 |
| HGB − Ridge | −0,051 | [−0,070; −0,032] | [−0,091; −0,012] | [−0,101; −0,002] | 6 de 9 |
| Media − HGB | −0,056 | [−0,070; −0,042] | n. d. | n. d. | n. d. |

*En negrita, las hipótesis prerregistradas (H1, H2) con su IC prerregistrado. Todo lo demás es descriptivo. En 2026, la media frente a HGB era una hipótesis prerregistrada: −0,052 [−0,072; −0,032] mm/día. Prueba de signos con 7 de 9: p = 0,18.*

Corregido con HGB, Open-Meteo gana a la corrección mensual y a la estación más cercana. Las dos hipótesis se cumplen con su IC prerregistrado, pero **superan el umbral de relevancia de 0,05 mm/día por 0,0002 y 0,001 mm/día**. Con la estación como unidad, el *bootstrap* las mantiene por debajo de 0 por muy poco y el *jackknife* no (hasta +0,002 y +0,013). Las ventajas valen para estos 9 sitios, pero **no se puede afirmar que se extiendan a otros emplazamientos de la red**. HGB empata con la IDW del mismo día. Ridge, con las mismas entradas, queda igual que la corrección mensual (0,484), y HGB − Ridge es la única diferencia que se sostiene con los tres IC: la ganancia viene del modelo no lineal, no solo de usar más variables.

**Robustez** (análisis hechos después de ver los resultados):

- **Sin IB01**, la estación más alta (120 m) y cuya vecina está en otra isla, la ventaja sobre la estación más cercana baja a −0,032 [−0,063; −0,001] mm/día. La ventaja sobre la corrección mensual se mantiene (−0,053 [−0,073; −0,032]).
- **Sin la altitud como entrada**, HGB empeora +0,026 [+0,008; +0,044] mm/día. Sigue ganando a la corrección mensual (−0,024 [−0,039; −0,010]), pero ya no a la estación más cercana (−0,025 [−0,057; +0,003]) y pierde frente a la IDW (+0,024 [+0,006; +0,042]). Quitar la altitud mejora 6 de las 9 estaciones, pero empeora mucho IB08 (+0,136) e IB10 (+0,101), y eso decide el global. Sin altitud, HGB gana a la IDW en una sola estación. La altitud parece servir en parte para identificar el sitio, algo que no tiene por qué repetirse en otra región.
- **Por estación** (figura 1), HGB tiene menos error que la estación más cercana en 7 de las 9 estaciones y que la IDW en 4. La peor servida es IB11, en Formentera (0,630 mm/día).
- **Con los datos operativos del mismo día**, en lugar del reanálisis, HGB empeora +0,023 [+0,002; +0,042] mm/día en 2026. El reanálisis asimila observaciones, así que «sin estación» no equivale a «sin observaciones cercanas».
- **Cambio de modelo en Open-Meteo:** según su documentación, el producto `best_match` pasa de ERA5 al IFS de 9 km hacia 2017. Entrenado solo con 2017–2019, HGB da 0,450 mm/día frente a 0,433 (+0,017 [+0,007; +0,027], equivalente por TOST ±0,05; en 2026, +0,032 [+0,014; +0,052]). Si el cambio de modelo perjudicara, entrenar con el periodo homogéneo debería mejorar, y no lo hace. La prueba mezcla la homogeneidad del periodo con tener 5 veces menos datos.

![Figura 1](figuras/figura_1_rmse_por_estacion.png)

*Figura 1. RMSE diario por estación (2020–2025), en la estación no usada para entrenar.*

### 3.3 Error semanal (descriptivo)

**Tabla 3.** Diferencias de MAE semanal A − B (puntos de %), con IC del 95 % por bloques.

| A − B | 2020–2025 | 2026 |
|---|---|---|
| HGB − Open-Meteo sin corregir | −12,4 [−14,1; −10,8] | −5,1 [−6,9; −3,3] |
| HGB − estación más cercana | −2,4 [−3,4; −1,5] | −1,7 [−2,7; −0,5] |
| HGB − Open-Meteo × coeficiente mensual | −1,1 [−1,9; −0,4] | −1,6 [−2,4; −0,7] |
| HGB − IDW | −1,2 [−2,1; −0,4] | −0,5 [−1,5; +0,4] |
| HGB − Ridge | −2,1 [−3,0; −1,3] | n. d. |
| Media − HGB | −0,5 [−0,9; −0,01] | −0,8 [−1,4; −0,3] |

En la semana, el orden se mantiene: 7,9 % de MAE con HGB frente al 10,4 % de la estación más cercana y el 9,1 % de la IDW. En abril-septiembre el error baja y las diferencias se estrechan: HGB 7,0 %, IDW 7,2 %, coeficiente mensual 7,8 % y estación más cercana 8,3 % (tabla 1); en verano, la IDW iguala o mejora a HGB (6,6 frente a 6,8 %). Que 2026 salga mejor (6,9 %) no se debe a su calendario: con la mezcla de meses de 2020–2025 da lo mismo, y 2020–2025 con los mismos meses de enero a octubre da 7,5 %. 2026 es un año algo más fácil.

El error relativo apenas baja al acumular días (RMSE semanal del 10,6 %, mensual del 9,3 %), porque cada sitio tiene un error propio que persiste. En HGB, el 37 % de la varianza del error semanal es el sesgo medio de cada estación, el 12 % su variación por temporada y el 51 % un residuo semana a semana. En la IDW, el sesgo por estación pesa más (52 %, 8 % y 40 %). Lo que HGB gana a la IDW en la semana viene de ese sesgo por estación; en el residuo, la IDW es algo mejor.

### 3.4 Lejos de la red (indicio)

Dejando fuera una isla entera (3 estaciones), HGB tiene un RMSE diario de 0,509 mm/día en Ibiza, frente a 0,745 de la estación más cercana y 0,612 de la IDW, y de 0,458 en Menorca, frente a 0,561 y 0,568 (IC por debajo de 0). Con tres estaciones y ningún punto entre 32 y 93 km es solo un indicio, y la distancia está mezclada con la identidad del sitio: IB01 está por encima del rango de altitud del entrenamiento e IB08 es donde Open-Meteo tiene más sesgo. Lejos de la red, la media con la IDW es peor que HGB solo (Menorca, 2026: +0,054 [+0,023; +0,083] mm/día).

### 3.5 Agua de riego

Con la ET0 de Open-Meteo sin corregir, el balance hídrico riega de más en todos los cultivos: de +10,2 % en el tomate a +29,2 % en los cítricos (suelo franco-arenoso; riego neto de referencia de 315 a 641 mm/año según el cultivo). Cualquier corrección deja el sesgo en pocos puntos.

**Tabla 4.** Error del riego anual por estación-año (|e|, %), suelo franco-arenoso, 48 estación-años (descriptivo): media y, para HGB, percentil 90.

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| Open-Meteo sin corregir | 23,4 | 16,7 | 23,4 | 20,6 | 29,9 | 12,6 |
| Estación más cercana | 12,4 | 10,8 | 13,3 | 11,5 | 14,4 | 8,4 |
| Open-Meteo × coeficiente mensual | 9,5 | 7,9 | 11,2 | 8,9 | 10,9 | 7,5 |
| IDW de la red | 10,9 | 9,9 | 11,9 | 9,8 | 12,3 | 6,9 |
| Open-Meteo + HGB | 7,8 | 6,9 | 9,1 | 8,4 | 9,1 | 6,3 |
| Media HGB + IDW | 8,2 | 7,6 | 9,4 | 7,8 | 8,9 | 5,7 |
| *HGB, percentil 90* | *16,5* | *14,9* | *26,3* | *24,1* | *24,6* | *15,4* |

HGB tiene la media más baja en los seis cultivos entre las fuentes que no usan la red del día, pero con IC solo gana con claridad a Open-Meteo sin corregir (los 6 cultivos) y a la estación más cercana (4 de 6; no en viña ni tomate). **Frente al coeficiente mensual no hay diferencia significativa en ningún cultivo**, frente a la IDW la hay en 3 (césped, almendro y cítricos) y la media empata con HGB en todos. En el suelo franco-arcilloso, el error medio va del 6 al 21 %.

**La finca peor servida importa más que la media.** En 1 de cada 10 estación-años, HGB se desvía del riego de referencia más de un 15–26 % según el cultivo, frente al 24–52 % de Open-Meteo sin corregir. El peor caso es la viña en IB05 en 2024 (39,2 %). La mediana es pequeña (2–8 %): el error típico es bajo, pero la cola es ancha y se concentra en pocas estación-años.

**Ninguna de las tres hipótesis de riego fijadas de antemano se cumplió:**

- Que Open-Meteo sin corregir regara más de un 10 % de más en todas las combinaciones de cultivo y suelo falló en una de 12 (tomate en suelo franco-arcilloso: +9,996 %).
- Que HGB fuera la fuente más fiel en al menos 4 de 6 cultivos con IC solo se cumplió en 3.
- Que todas las correcciones quedaran a menos de 5 puntos falló por la estación más cercana (hasta 10,4 puntos en el olivo arcilloso).

## 4. Discusión

**Corregir la rejilla es lo que más importa.** El sesgo de Open-Meteo (+18,7 % en la ET0 semanal) cuesta entre un 10 % y un 29 % de agua, y se debe sobre todo al viento. Cualquier corrección lo elimina casi entero, incluso una física que solo corrige el viento. Entre las correcciones, las diferencias en el riego son menores de 5 puntos, salvo con la estación más cercana, que es la peor en todos los casos. También en el Júcar, la estación más cercana se aleja de la ET0 interpolada (Garcia-Prats et al., 2023).

**La ventaja de HGB es pequeña y frágil cerca de la red.** Supera el umbral de relevancia por milésimas, no se sostiene con el IC por estación, depende en parte de IB01 y de la altitud como entrada, y empata con la interpolación del mismo día. En el riego no se distingue del coeficiente mensual. Su valor práctico es que no necesita que SiAR haya publicado el día ni que haya una estación cerca, y que la misma corrección puede aplicarse a una previsión. El posprocesado de previsiones de ET0 está bien documentado (Medina y Tian, 2020; Yang et al., 2021); su evaluación con capturas reales está en curso.

**El error que queda es sobre todo de cada sitio.** Cerca de la mitad del error semanal es sistemático (el sesgo de la estación y su variación por temporada), y la finca peor servida se desvía bastante más que la media. Mejorarlo requiere información sobre el emplazamiento (terreno, entorno regado), no más variables meteorológicas. Para una parcela de secano, cuyo entorno no se parece al de ninguna estación de entrenamiento, el sesgo podría ser distinto.

**Fuente con licencia comercial.** La API gratuita de Open-Meteo solo permite uso no comercial. Con la misma metodología, ERA5 horario de Copernicus (Hersbach et al., 2020) quedó a +0,026 mm/día de Open-Meteo, equivalente con un margen estrecho. AgERA5, la alternativa abierta con la ET0 ya calculada, quedó peor una vez corregido (+0,083 [+0,064; +0,103] mm/día).

**Limitaciones.** La referencia es una ET0 calculada, no medida, y representa un entorno regado. La altura de 2 m del anemómetro está documentada para la red SiAR, no verificada en cada estación. Son 9 estaciones bajas, costeras y en regadío, así que los resultados valen para emplazamientos de ese tipo, no para cualquier parcela. Con 9 estaciones, los IC que tratan el sitio como unidad son poco potentes, y las ventajas de HGB no se pueden generalizar a otros emplazamientos. La métrica semanal y las comprobaciones de robustez se añadieron después. El proyecto se está repitiendo en Andalucía y Extremadura, con más estaciones, relieve y distancias intermedias.

## 5. Conclusiones

1. En Baleares, la ET0 de Open-Meteo sin corregir sobreestima (RMSE diario 0,752 mm/día; sesgo +0,542), sobre todo por el viento. En la semana, el sesgo es del +18,7 %, y en un balance FAO-56 lleva a regar entre un 10 % y un 29 % de más.
2. En emplazamientos de tipo SiAR no usados para entrenar, Open-Meteo corregido con HGB, sin sensor, tiene un RMSE diario de 0,433 mm/día. Gana a la corrección mensual (−0,050 [−0,069; −0,029]) y a la estación más cercana (−0,051 [−0,084; −0,018]) por poco y sin que se pueda generalizar a otros sitios. Gana a un modelo lineal con las mismas entradas (−0,051 [−0,070; −0,032]) y empata con la interpolación de la red del día. En la semana, de abril a septiembre, su error medio absoluto es del 7,0 %, frente al 8,3 % de la estación más cercana y el 7,2 % de la IDW.
3. Cerca de la red, promediar el modelo con la interpolación del día da el menor error diario (−0,056 [−0,070; −0,042] frente a HGB, confirmado en 2026: −0,052 [−0,072; −0,032]). En la semana, de abril a septiembre, el error es del 6,2 %. Lejos de la red hay indicios de que el modelo solo es mejor.
4. La siguiente mejora está en el sesgo propio de cada sitio, que es cerca de la mitad del error semanal, y en la lluvia.

## Declaraciones

**Uso de inteligencia artificial.** El código, el análisis y la redacción se hicieron con ayuda de modelos de lenguaje (ChatGPT en la fase previa del proyecto; Claude, de Anthropic, en los análisis de esta comunicación). Los autores decidieron las preguntas, aprobaron cada protocolo antes de ejecutarlo, revisaron los resultados y son responsables del contenido.

**Datos y código.** Código, criterios, datos derivados y resultados en un repositorio público: https://github.com/lependens/Capitulo-2. El código está bajo licencia Apache-2.0, y los documentos, criterios y datos derivados propios bajo CC BY 4.0. Cada estudio guarda el SHA256 de sus entradas, y las predicciones se reproducen exactamente al volver a ejecutar. La fecha de cada criterio está en el historial del repositorio, que controlan los autores: no es un prerregistro externo. [PENDIENTE: versión archivada con DOI en Zenodo, con las respuestas originales de la API.]

**Agradecimientos.** Al SiAR (Ministerio de Agricultura, Pesca y Alimentación) por los datos de sus estaciones (fuente: SiAR, Ministerio de Agricultura, Pesca y Alimentación), y a Open-Meteo y al Copernicus Climate Change Service por sus datos abiertos (CC BY 4.0). Los datos derivados incluyen modificaciones de los originales.

## Referencias

- Allen, R. G. (1996). Assessing integrity of weather data for reference evapotranspiration estimation. *Journal of Irrigation and Drainage Engineering*, 122(2), 97–106. doi:10.1061/(ASCE)0733-9437(1996)122:2(97)
- Allen, R. G., Pereira, L. S., Raes, D., y Smith, M. (1998). *Crop evapotranspiration: guidelines for computing crop water requirements.* FAO Irrigation and Drainage Paper 56. FAO, Roma.
- Fan, J., Ma, X., Wu, L., Zhang, F., Yu, X., y Zeng, W. (2019). Light Gradient Boosting Machine: an efficient soft computing model for estimating daily reference evapotranspiration with local and external meteorological data. *Agricultural Water Management*, 225, 105758. doi:10.1016/j.agwat.2019.105758
- Gao, R., Safeeq, M., Abatzoglou, J. T., y Viers, J. H. (2026). Multi-scale assessment of wavelet-guided deep learning for reference evapotranspiration forecasting to support vineyard water management. *Agricultural Water Management*, 338. doi:10.1016/j.agwat.2026.110892
- Garcia-Prats, A., Carricondo-Antón, J. M., Jiménez-Bello, M. A., Manzano Juárez, J., López-Pérez, E., y Pulido-Velazquez, M. (2023). Dynamic procedure for daily PM56 ETo mapping conducive to site-specific irrigation recommendations in areas covered by agricultural weather networks. *Agricultural Water Management*, 287, 108415. doi:10.1016/j.agwat.2023.108415
- Garcia-Prats, A., Carricondo-Antón, J. M., Ippolito, M., De Caro, D., Jiménez-Bello, M. A., Manzano-Juárez, J., y Pulido-Velazquez, M. (2025). High-resolution spatially interpolated FAO Penman-Monteith crop reference evapotranspiration maps of Sicily Island (Italy) and Jucar River system (Spain) using AgERA5 and ERA5-Land reanalysis datasets. *Journal of Hydrology: Regional Studies*, 60, 102531. doi:10.1016/j.ejrh.2025.102531
- Hersbach, H., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146, 1999–2049. doi:10.1002/qj.3803
- Iglesias Franco, J. M. (2026). *La ET0 de una parcela sin estación en Baleares: Open-Meteo corregido con aprendizaje automático frente a la red SiAR. Informe técnico.* [PENDIENTE: DOI]
- Ippolito, M., De Caro, D., Cannarozzo, M., Provenzano, G., y Ciraolo, G. (2024). Evaluation of daily crop reference evapotranspiration and sensitivity analysis of FAO Penman-Monteith equation using ERA5-Land reanalysis database in Sicily, Italy. *Agricultural Water Management*, 295, 108732. doi:10.1016/j.agwat.2024.108732
- MAPA (2025). *Manual de uso de la web SiAR* (septiembre de 2025), apartado 4.2.2.1. Ministerio de Agricultura, Pesca y Alimentación. https://servicio.mapa.gob.es/siarweb/documentos/manuales/ManualUsoWebSiAR.pdf
- Medina, H., y Tian, D. (2020). Comparison of probabilistic post-processing approaches for improving numerical weather prediction-based daily and weekly reference evapotranspiration forecasts. *Hydrology and Earth System Sciences*, 24, 1011–1030. doi:10.5194/hess-24-1011-2020
- Muhammad, H., Finkele, K., Flattery, P., Jarmain, C., Lanigan, G., y Sweeney, C. (2025). An adaptive method to estimate evapotranspiration using satellite and reanalysis products. *EGUsphere* (preprint, sin revisión por pares). doi:10.5194/egusphere-2025-4221
- Peddinti, S. R. (2026). Lead-time and cumulative-error evaluation of NBM-derived reference evapotranspiration forecasts using CIMIS records in California. *Agricultural Water Management*, 337, 110857. doi:10.1016/j.agwat.2026.110857
- Pedregosa, F., et al. (2011). Scikit-learn: machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
- Pelosi, A. (2023). Performance of the Copernicus European Regional Reanalysis (CERRA) dataset as proxy of ground-based agrometeorological data. *Agricultural Water Management*, 289, 108556. doi:10.1016/j.agwat.2023.108556
- Pelosi, A., y Chirico, G. B. (2021). Regional assessment of daily reference evapotranspiration: can ground observations be replaced by blending ERA5-Land meteorological reanalysis and CM-SAF satellite-based radiation data? *Agricultural Water Management*, 258, 107169. doi:10.1016/j.agwat.2021.107169
- Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40, 913–929. doi:10.1111/ecog.02881
- SiAR. Sistema de Información Agroclimática para el Regadío. Ministerio de Agricultura, Pesca y Alimentación.
- Tomas-Burguera, M., Vicente-Serrano, S. M., Beguería, S., Reig, F., y Latorre, B. (2019). Reference crop evapotranspiration database in Spain (1961–2014). *Earth System Science Data*, 11, 1917–1930. doi:10.5194/essd-11-1917-2019
- Tunca, E., Novák, V., Šařec, P., y Köksal, E. S. (2026). Optimizing reference evapotranspiration estimation in data-scarce regions using ERA5 reanalysis and machine learning. *Agronomy*, 16(2), 253. doi:10.3390/agronomy16020253
- Vanella, D., et al. (2022). Comparing the use of ERA5 reanalysis dataset and ground-based agrometeorological data under different climates and topography in Italy. *Journal of Hydrology: Regional Studies*, 42, 101182. doi:10.1016/j.ejrh.2022.101182
- Wang, S., Lian, J., Peng, Y., Hu, B., y Chen, H. (2019). Generalized reference evapotranspiration models with limited climatic data based on random forest and gene expression programming in Guangxi, China. *Agricultural Water Management*, 221, 220–230. doi:10.1016/j.agwat.2019.03.027
- Yang, Q., Wang, Q. J., Hakala, K., y Tang, Y. (2021). Bias-correcting input variables enhances forecasting of reference crop evapotranspiration. *Hydrology and Earth System Sciences*, 25, 4773–4788. doi:10.5194/hess-25-4773-2021
- Zippenfenig, P. (2023). *Open-Meteo.com Weather API.* Zenodo. doi:10.5281/zenodo.7970649
- [PENDIENTE: documento concreto de IFAPA o IVIA sobre recomendaciones semanales de riego, si se cita la práctica de asesoramiento.]
- [PENDIENTE tutor: trabajos del grupo relacionados.]

## Material suplementario

**Tabla S1.** Parámetros de los cultivos (FAO-56, tablas 11, 12 y 22). Kc lineal entre fases. Profundidad radicular: el extremo inferior del rango de la tabla 22. p fijo, sin ajuste por ETc.

| Cultivo | Kc ini / med / fin | Fases (días) | Inicio | Kc fuera de temporada | Zr (m) | p |
|---|---|---|---|---|---|---|
| Césped (estación cálida) | 0,80 / 0,85 / 0,85 | todo el año | — | — | 0,5 | 0,50 |
| Almendro (sin cubierta) | 0,40 / 0,90 / 0,65 | 30–50–130–30 | 1 mar | 0,20 | 1,0 | 0,40 |
| Olivo (40–60 % de copa) | 0,65 / 0,70 / 0,70 | 30–90–60–90 | 1 mar | 0,50 | 1,2 | 0,65 |
| Viña (vino) | 0,30 / 0,70 / 0,45 | 30–60–40–80 | 1 abr | 0,20 | 1,0 | 0,45 |
| Cítricos (70 % de copa) | 0,70 / 0,65 / 0,70 | 60–90–120–95 | 1 ene | — | 1,2 | 0,50 |
| Tomate de verano | 0,60 / 1,15 / 0,80 | 30–40–45–30 | 15 abr | — | 0,7 | 0,40 |

---

### Origen de cada cifra (no forma parte del texto enviado)

| Cifra | Fichero |
|---|---|
| RMSE diario 2020–2025, Ridge, contrastes H1 y H2 (IC de bloques), HGB − Ridge, HGB − IDW, por estación | `studies/03_2_loso_openmeteo_ml/results/metrics_global.csv`, `paired_ci.csv`, `metrics_by_station.csv` |
| IC por estación (*bootstrap*, *jackknife*, signos) | `studies/08_robustez_comunicacion/results/e2_ic_por_estacion.csv` |
| Sin IB01 | `studies/03_2_loso_openmeteo_ml/results/diagnostico_sin_IB01.csv` |
| Sin altitud (global; por estación) | `studies/03_3_om_red_residual/results/paired_ci.csv` (`S0_sin_alt|HGB`); `studies/08_robustez_comunicacion/results/e4_3_sin_altitud_por_estacion.csv` |
| Media − HGB en 2020–2025 | README del 03.3 |
| RMSE diario 2026, datos del mismo día (O2), media en 2026 (C1), Menorca en 2026 | `studies/03_5_confirmacion_2026/results/metrics_global.csv` y README del 03.5 |
| `best_match`: HGB entrenado con 2017–2019 | `studies/08_robustez_comunicacion/results/e3_comparaciones.csv` |
| Semanal (MAE, RMSE, sesgo, n) y sus diferencias | `studies/05_1_lluvia_kc_dual/results/error_semanal_mensual.csv`, `error_semanal_mae.csv`, `error_semanal_ic.csv` |
| Ridge semanal y HGB − Ridge semanal | `studies/08_robustez_comunicacion/results/e4_1_ridge_semanal.csv`, `e4_1_ridge_semanal_ic.csv` |
| Abril-septiembre, temporadas, reponderación | `studies/08_robustez_comunicacion/results/e4_2_temporada.csv` |
| Descomposición del error semanal | `studies/08_robustez_comunicacion/results/e4_5_descomposicion.csv` |
| Comparador físico (PM con viento corregido) | `studies/08_robustez_comunicacion/results/e4_7_pm_viento.csv`, `e4_7_pm_viento_ic.csv` |
| Lejos de la red | README del 03.2 (F2) |
| Riego, definición de R, hipótesis B5.1–B5.3 | README del 05 |
| IC de la tabla 4, p90, mediana y máximo por estación-año | `studies/08_robustez_comunicacion/results/e4_6_ic_tabla3.csv`, `e4_4_peor_finca.csv` |
| Umbrales de B5 (texto) | `articulo/DECISIONES_E6_E7.md` |
| PM frente a EtPMon (RMSE 0,028) | Capitulo-1, `scientific_pipeline/results/four-classical-20261024T042250Z/README.md` |
| Cálculo de la PM, QC sin imputación | Capitulo-1, `docs_1.2_Tratamiento de datos y cálculo de estimaciones.md`; `src/openmeteo_et0/pm.py` |
| Anemómetro a 2 m | Manual de uso de la web SiAR (sept. 2025), 4.2.2.1, p. 70; fichas de IB01, IB05, IB08 e IB11 en la web SiAR (consultadas el 2026-12-08) |
| Licencias, condiciones de SiAR y ORCID | `LICENSE`, `LICENCIAS.md`, `CITATION.cff` |
| Hiperparámetros y filas de entrenamiento | `config/thresholds_v3.json`; `studies/03_2_loso_openmeteo_ml/results/model_selection.csv` |
| Tabla S1 y suelos | `config/thresholds_v5.json` |
| Viento y rango diurno | README del 01 |
| ERA5; AgERA5 | README del 03.4.2; README del 03.4 |
| Prueba exploratoria previa | README del 03.2 («Prueba exploratoria previa») |
