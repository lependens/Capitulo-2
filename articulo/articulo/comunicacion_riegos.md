# ¿Qué ET0 usar en un punto sin estación? Open-Meteo, la red SiAR y su corrección con aprendizaje automático en Baleares

*Borrador 0.5 (2026-12-08), tras la revisión externa 2: revisor nuevo sobre el 0.3 y segunda ronda del revisor 1 ([`../REVISION_EXTERNA_2.md`](../REVISION_EXTERNA_2.md)). El 0.3 incorporó el estudio 08 (robustez, post hoc) y las decisiones E6 y E7 ([`../DECISIONES_E6_E7.md`](../DECISIONES_E6_E7.md)); el 0.2 respondió a la revisión externa 1 ([`../REVISION_EXTERNA_1.md`](../REVISION_EXTERNA_1.md)). Comunicación al 41 Congreso Nacional de Riegos (AERYD, Pamplona, 23–25 de junio de 2027): resumen hasta el 12 de marzo de 2027, texto completo hasta el 21 de mayo. Extensión y plantilla: pendientes del tercer anuncio. En la versión que se envíe hay que quitar esta nota, los pendientes de autoría, los comentarios `>>` y la tabla final «Origen de cada cifra».*

**Josep Maria Iglesias Franco**¹ (ORCID 0009-0001-9265-7629), **[PENDIENTE: tutor y otros coautores]**²

¹ [PENDIENTE: afiliación]. ² [PENDIENTE]. Correo de contacto: [PENDIENTE].

---

## Resumen

La programación del riego necesita la evapotranspiración de referencia (ET0), pero la mayoría de parcelas no tienen una estación agroclimática cerca. En las 9 estaciones SiAR de Baleares comparamos las fuentes de ET0 que tiene un regante sin estación: Open-Meteo sin corregir, la estación SiAR más cercana, la interpolación de la red del mismo día (IDW), Open-Meteo corregido con un coeficiente mensual, con una corrección física del viento o con aprendizaje automático (*HistGradientBoosting*, HGB), y la media de HGB e IDW. La referencia es la ET0 Penman-Monteith FAO-56 calculada con los datos de cada estación. Cada estación se evaluó con modelos entrenados con las otras ocho (2004–2019 para entrenar, 2020–2025 para evaluar), y en enero-octubre de 2026, el único periodo no usado antes. Open-Meteo sin corregir sobreestima la ET0 (RMSE diario 0,752 mm/día; sesgo +0,542), sobre todo por el viento, y en un balance FAO-56 lleva a regar un 10–29 % de más. Cualquier corrección elimina casi todo ese sesgo: solo corregir el viento, sin aprendizaje automático, deja el RMSE en 0,463 mm/día. La estación más cercana es la peor de las fuentes corregidas (0,484 mm/día; 8,3 % de error medio absoluto en la ET0 semanal de abril a septiembre). Cerca de la red, la media de HGB e IDW da el menor error (0,377 mm/día; 6,2 %), y su ventaja sobre HGB, fijada como hipótesis, se confirmó en 2026. HGB (0,433 mm/día; 7,0 %) gana por poco al coeficiente mensual (0,483; 7,8 %) y a la estación más cercana, también en 2026 (0,439 frente a 0,503 y 0,522), y empata con la IDW (0,434; 7,2 %). Esa ventaja es real en estas 9 estaciones, pero pequeña y frágil: no demuestra relevancia práctica, depende en parte de la altitud como entrada, no se sostiene cuando la estación es la unidad de análisis, apenas mejora la corrección física del viento y en el riego no se distingue del coeficiente mensual. Los resultados valen para emplazamientos como los de SiAR: bajos, costeros y en regadío.

**Palabras clave:** evapotranspiración de referencia; programación del riego; reanálisis; aprendizaje automático; SiAR.

## Abstract

Irrigation scheduling relies on reference evapotranspiration (ET0), yet most farms have no agricultural weather station nearby. At the 9 SiAR stations of the Balearic Islands (Spain) we compared the ET0 sources available to a farmer without a station: uncorrected Open-Meteo, the nearest SiAR station, same-day inverse-distance interpolation of the network (IDW), Open-Meteo corrected with a monthly coefficient, with a physical wind correction or with machine learning (HistGradientBoosting, HGB), and the average of HGB and IDW. The reference was FAO-56 Penman-Monteith ET0 computed from each station's data. Each station was evaluated with models trained on the other eight (training 2004–2019, testing 2020–2025), and on January–October 2026, the only period not used before. Uncorrected Open-Meteo overestimated ET0 (daily RMSE 0.752 mm/day; bias +0.542), mainly because of wind, which in an FAO-56 water balance led to 10–29 % over-irrigation. Any correction removed almost all of that bias: correcting the wind alone, without machine learning, brought RMSE down to 0.463 mm/day. The nearest station was the worst of the corrected sources (0.484 mm/day; 8.3 % mean absolute error in April–September weekly ET0). Near the network, the average of HGB and IDW gave the lowest error (0.377 mm/day; 6.2 %), and its advantage over HGB, set as a hypothesis, was confirmed in 2026. HGB (0.433 mm/day; 7.0 %) narrowly beat the monthly coefficient (0.483; 7.8 %) and the nearest station, also in 2026 (0.439 vs 0.503 and 0.522), and tied with IDW (0.434; 7.2 %). That advantage is real at these 9 stations, but small and fragile: its practical relevance was not demonstrated, it depended partly on elevation as an input, it did not hold when the station was the unit of analysis, it barely improved on the physical wind correction, and for irrigation HGB was indistinguishable from the monthly coefficient. Results apply to sites like those of SiAR: low-lying, coastal and irrigated.

**Keywords:** reference evapotranspiration; irrigation scheduling; reanalysis; machine learning; SiAR.

---

## 1. Introducción

La ET0 es la base del cálculo de las necesidades de riego con el método FAO-56: multiplicada por un coeficiente de cultivo y descontada la lluvia, da el agua que hay que aplicar (Allen et al., 1998). Se calcula con la ecuación de Penman-Monteith a partir de la temperatura, la humedad, el viento y la radiación de una estación agroclimática. En España, la red SiAR del Ministerio de Agricultura publica cada día la ET0 de sus estaciones, situadas en zonas de regadío.

Pero la parcela de un regante rara vez tiene una estación al lado. Sin instalar sensores, sus opciones son tres: copiar la ET0 de la estación más cercana, interpolar la red, o usar la ET0 de un servicio meteorológico en rejilla, gratuito y con previsión, como Open-Meteo (Zippenfenig, 2023). Una cuarta es **corregir la rejilla con la red SiAR**, con un coeficiente o con un modelo.

Ninguna de estas piezas es nueva. En la península ibérica, la ET0 calculada con reanálisis sobreestima la de las estaciones, y una corrección aditiva del sesgo por trimestres basta para usarla en la programación del riego (Martins et al., 2017; Paredes et al., 2018). Es, en esencia, el comparador del coeficiente mensual de este trabajo. En Italia, los reanálisis se han evaluado como sustitutos de las estaciones agrometeorológicas para calcular la ET0 (Pelosi y Chirico, 2021; Vanella et al., 2022; Pelosi, 2023; Ippolito et al., 2024), y el viento es la variable que peor reproducen (Vanella et al., 2022). En la cuenca del Júcar, usar la ET0 de la estación más cercana en lugar de un valor interpolado de la red da en torno a un 10 % de error en las necesidades diarias de agua (Carricondo-Antón et al., 2023; Garcia-Prats et al., 2023). Al interpolar reanálisis, los mapas conservan el sesgo del producto de partida (Garcia-Prats et al., 2025). Corregir reanálisis con aprendizaje automático y evaluar los modelos fuera de las estaciones de entrenamiento también está publicado (Fan et al., 2019; Wang et al., 2019; Tunca et al., 2026). Para España existen además rejillas históricas de ET0 interpoladas de estaciones, con su incertidumbre (Tomas-Burguera et al., 2018, 2019), aunque no son operativas.

Lo que aporta este trabajo es: una evaluación específica de Open-Meteo, muy usado en aplicaciones de riego, con el diagnóstico de su sesgo; la comparación pareada de las opciones reales del regante en la red SiAR, en una estación que el modelo no ha visto y en un año nuevo, con los criterios fijados antes de cada análisis; y la traducción a agua de riego, incluida la finca peor servida. [PENDIENTE tutor: situar frente a los trabajos del grupo.]

La pregunta es: **en un punto sin estación, ¿qué fuente de ET0 tiene menos error frente a la PM FAO-56?**

## 2. Material y métodos

### 2.1 Estaciones, referencia y Open-Meteo

Se usan las 9 estaciones SiAR activas de Baleares: seis en Mallorca, una en Menorca, una en Ibiza y una en Formentera, todas en regadío, entre 4 y 120 m de altitud y a menos de 21 km de la costa. Periodos: entrenamiento 2004–2019; evaluación 2020–2025 (19.251 estación-días comunes a todos los métodos); y comprobación en enero-octubre de 2026 (2.664 estación-días).

La referencia (PM_FAO56) es la ET0 Penman-Monteith FAO-56 diaria calculada con los datos de cada estación: temperatura media como media de máxima y mínima, presión real de vapor a partir de los pares Tmin–HRmax y Tmax–HRmin, radiación solar medida, Rso = (0,75 + 2·10⁻⁵ z)·Ra con Rs/Rso limitado a 1, albedo 0,23 y G = 0. El control de calidad conserva todas las observaciones y les asigna marcas de integridad y de plausibilidad física. Un día solo se usa si tiene todas las entradas de la PM válidas, sin interpolar ni imputar datos. No se analizó la deriva de los sensores (tendencia del viento, deriva de la HR máxima) ni se compararon con estaciones de AEMET (Allen, 1996; véase Limitaciones). El viento se usa como medido a 2 m. Las fichas de las estaciones (IB01, IB05, IB08 e IB11 consultadas) indican la anemoveleta (R. M. Young 05103), pero no su altura. La altura de 2 m la da el manual de la web SiAR para la medida de la red (MAPA, 2025); no está verificada estación por estación. Se usa una PM recalculada, en lugar de la EtPMon que publica SiAR, para tener una fórmula documentada y reproducible. Las dos difieren muy poco: RMSE 0,028 mm/día y sesgo −0,002 mm/día en 70.861 estación-días de 2004–2025. Es una ET0 calculada, no medida con lisímetro, y representa una superficie regada, como el entorno de las estaciones (Allen, 1996).

Open-Meteo se pide en las coordenadas de cada estación, con su altitud como parámetro `elevation` (con el que Open-Meteo ajusta la temperatura a esa cota) y la selección de celda por defecto. El día se agrega en UTC+1 fijo, que es lo que devuelve el archivo con `timezone=Europe/Madrid`. Cómo define SiAR el día (UTC, hora local u hora solar) no está documentado en el proyecto (véase Limitaciones).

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
| PM con viento corregido (post hoc) | nada | PM con las variables de Open-Meteo y su viento a 10 m × un cociente mensual SiAR/Open-Meteo, media de los de las estaciones de entrenamiento |

Los modelos se ajustaron con scikit-learn (Pedregosa et al., 2011), con unas 42.800–43.600 filas de entrenamiento por partición, 500 iteraciones y sin parada temprana. Los hiperparámetros de HGB (tasa de aprendizaje 0,03 o 0,1; 15 o 31 hojas) se eligieron por validación cruzada dejando fuera cada estación de entrenamiento, sin mirar el periodo de evaluación. Las coordenadas se excluyeron porque, con 8 estaciones de entrenamiento, actúan como identificador de la estación. La altitud tiene el mismo riesgo, y se muestra el resultado sin ella (3.2). Como análisis de sensibilidad se incluyen HGB con un termohigrómetro en la parcela y el coeficiente mensual de la estación más cercana en lugar de la media de la red.

### 2.3 Validación

**Estación no vista** (principal): para cada estación, el modelo, los coeficientes y la interpolación se calculan solo con las otras 8; la estación evaluada no interviene en ningún año del entrenamiento (validación por bloques espaciales; Roberts et al., 2017). **Isla no vista:** se deja fuera Ibiza con Formentera, o Menorca, de modo que la estación evaluada queda a 93–130 km de la red. **Año nuevo:** los modelos de 2004–2019 se aplican sin reentrenar a 2026.

### 2.4 Métricas

La métrica prerregistrada es el **RMSE diario** (mm/día). Como umbral de relevancia se fijó en los criterios, antes de los estudios con aprendizaje automático, una diferencia de **0,05 mm/día**, cerca del 1,7 % de la ET0 diaria media (~2,9 mm/día). Una diferencia significativa por debajo del umbral se informa como «significativa pero pequeña». La relevancia solo queda demostrada si todo el IC queda por debajo de −0,05. Es un umbral de exactitud de la ET0 diaria, no del agua de riego: el balance (3.5) muestra que diferencias de ese tamaño no se distinguen en el riego anual.

Como el riego se programa por semanas, se informa además el **error de la suma semanal** de lunes a domingo: MAE, RMSE y sesgo relativos a la ET0 semanal media de la referencia. Es descriptivo y no estaba prerregistrado en Baleares. La escala acumulada o de varias semanas también se usa al evaluar previsiones de ET0 para el riego (Peddinti, 2026; Gao et al., 2026). Hay 2.719 semanas-estación en 2020–2025, con 20,2 mm/semana de media, y 353 en 2026, con 24,9 mm/semana porque pesa más el verano. Las semanas de invierno, con poca ET0, inflan el MAE relativo anual, así que se da también el de **abril a septiembre**, cuando se riega.

**Riego:** balance diario de la zona radicular FAO-56 (cap. 8) desde el 1 de enero de 2020 con el suelo a capacidad de campo, sin estrés, riego neto al alcanzar el agotamiento permisible, sin escorrentía (la lluvia que excede la capacidad percola) y la misma lluvia de la estación para todas las fuentes. Seis cultivos (césped, almendro, olivo, viña, cítricos y tomate) con Kc, fases, profundidad radicular y p de las tablas 11, 12 y 22 de FAO-56 (tabla S1), y dos suelos (agua disponible de 130 y 155 mm/m; tabla 19). Error: e = R_fuente / R_referencia − 1, donde R es el riego neto anual corregido por el cambio de almacenamiento del suelo en el año (equivale a ETc menos lluvia efectiva), en 48 estación-años válidos de 54. Así, el error no depende de que un riego caiga a un lado u otro del 31 de diciembre. Las hipótesis de riego se fijaron antes del análisis con criterios de práctica, no estadísticos. Que Open-Meteo sin corregir riegue de más se exigía en **todas** las combinaciones de cultivo y suelo, porque el mensaje que se quería sostener es general. Y 5 puntos de e se eligieron como la menor diferencia de riego con relevancia práctica.

### 2.5 Estadística y criterios previos

Las diferencias entre fuentes se calculan sobre los mismos días o semanas, con IC del 95 % por *bootstrap* de bloques (estación-año en 2020–2025, estación-mes en 2026; 2.000 réplicas). Estos IC recogen la variabilidad entre años en estas 9 estaciones, no la variabilidad entre emplazamientos, y tampoco la del ajuste del modelo ni la de la referencia. Además, como cada estación tiene un sesgo propio (3.3), los bloques de una misma estación no son independientes, y estos IC salen algo estrechos. Para la variabilidad entre emplazamientos se añade, como sensibilidad post hoc, un IC que trata la estación como unidad: *bootstrap* de las 9 estaciones (IC por percentiles), *jackknife* dejando fuera una estación (Δ ± t₀,₉₇₅;₈ × EE) y prueba de signos. Con 9 estaciones, estas pruebas tienen poca potencia, y el *bootstrap* de tan pocos conglomerados es optimista, así que la referencia es el *jackknife*.

Las hipótesis, las métricas y la regla de decisión de cada estudio se fijaron por escrito, y se versionaron en el repositorio, antes de cada análisis. Hay que tener en cuenta dos cosas. Una prueba exploratoria anterior al diseño (entrenamiento hasta 2022, prueba en 2023–2025) ya había usado datos del periodo de evaluación. Y el periodo 2020–2025 se había usado antes en el proyecto, así que **solo 2026 es un periodo realmente nuevo, y solo son confirmatorias las hipótesis fijadas para 2026**: la ventaja de la media sobre HGB y la estabilidad de los modelos. La métrica semanal, los IC por estación, los IC de 2026 de las demás diferencias y las comprobaciones de robustez se calcularon después de ver los resultados. Se presentan como descriptivos, sin corrección por multiplicidad. Todos los resultados, también los negativos, y el código están en el informe técnico (Iglesias Franco, 2026).

## 3. Resultados

### 3.1 Open-Meteo sin corregir

La ET0 de Open-Meteo sobreestima en las 9 estaciones y en los 12 meses: RMSE diario 0,752 mm/día y sesgo +0,542 mm/día. Si en la ecuación de Penman-Monteith se sustituyen de uno en uno los datos de la estación por los de la rejilla, el viento explica casi todo el sesgo: a 2 m, 2,60 m/s en la rejilla frente a 1,25 medidos. La temperatura de la rejilla tiene además un rango diurno 5 °C más estrecho. Este diagnóstico supone que el viento medido por SiAR es correcto y está a 2 m. Un valor medio de 1,25 m/s es bajo para estaciones costeras. Puede deberse al abrigo del entorno o a obstáculos y sensores envejecidos, y no se ha comprobado (véase Limitaciones). El comparador físico confirma el diagnóstico sin usar el factor 0,748 de FAO-56 para pasar el viento de 10 a 2 m, aunque sigue suponiendo que el anemómetro de SiAR está a 2 m, porque el viento corregido entra en la PM como viento a 2 m. Si solo se corrige el viento con un cociente mensual, el sesgo baja a +0,128 mm/día (el 76 % menos) y el RMSE a 0,463 mm/día. El sesgo que queda encaja con el rango diurno estrecho, que no se corrige.

### 3.2 Error diario

**Tabla 1.** Error por fuente en la estación no usada para entrenar. La tabla S2 da el MAE y el sesgo semanales de todo el año y el resto de fuentes.

| Fuente | RMSE diario 2020–2025 (mm/día) | RMSE diario 2026 (mm/día) | MAE semanal, abril–septiembre 2020–2025 |
|---|---|---|---|
| Open-Meteo sin corregir | 0,752 | 0,638 | 12,4 % |
| Estación más cercana | 0,484 | 0,522 | 8,3 % |
| Open-Meteo × coeficiente mensual | 0,483 | 0,503 | 7,8 % |
| IDW de la red | 0,434 | 0,457 | 7,2 % |
| Open-Meteo + HGB | 0,433 | 0,439 | 7,0 % |
| Media HGB + IDW | 0,377 | 0,388 | 6,2 % |

*n: 19.251 días y 1.348 semanas de abril a septiembre (2020–2025); 2.664 días (2026). El MAE semanal de abril a septiembre no tiene IC. Ridge (0,484 mm/día) y el comparador físico (0,463), en el texto y en la tabla S2.*

**Tabla 2.** Diferencias de RMSE diario A − B (mm/día; negativo: A tiene menos error), con IC del 95 %. 2020–2025: por bloques estación-año (principal), por *bootstrap* de las 9 estaciones y por *jackknife* de estación. 2026: por bloques estación-mes.

| A − B | Δ 2020–25 | IC bloques | IC *bootstrap* por estación | IC *jackknife* | Gana A | Δ 2026 [IC bloques] |
|---|---|---|---|---|---|---|
| **H1:** HGB − coeficiente mensual | **−0,0498** | **[−0,069; −0,029]** | [−0,088; −0,005] | [−0,101; +0,002] | 7 de 9 | −0,064 [−0,089; −0,039] |
| **H2:** HGB − estación más cercana | **−0,051** | **[−0,084; −0,018]** | [−0,100; −0,002] | [−0,115; +0,013] | 7 de 9 | −0,083 [−0,127; −0,036] |
| HGB − IDW | −0,002 | [−0,030; +0,026] | [−0,050; +0,047] | [−0,062; +0,059] | 4 de 9 | −0,017 [−0,057; +0,024] |
| HGB − Ridge | −0,051 | [−0,070; −0,032] | [−0,091; −0,012] | [−0,101; −0,002] | 6 de 9 | n. d. |
| HGB − PM con viento corregido | −0,030 | [−0,064; +0,003] | n. d. | n. d. | n. d. | n. d. |
| **Media − HGB** | −0,056 | [−0,070; −0,042] | n. d. | n. d. | n. d. | **−0,052 [−0,072; −0,032]** (C1) |

*En negrita, las hipótesis prerregistradas: H1 y H2 en 2020–2025, y la media frente a HGB en 2026 (C1). Todo lo demás es descriptivo. IC por estación: *bootstrap* por percentiles de las 9 estaciones (con tan pocos conglomerados suele salir estrecho, por eso el *jackknife*, con t de 8 grados de libertad, es más ancho). Prueba de signos con 7 de 9: p = 0,18. n. d.: no calculado.*

Corregido con HGB, Open-Meteo tiene menos error que el coeficiente mensual y que la estación más cercana, con su IC prerregistrado. Pero ninguna de las dos diferencias demuestra relevancia práctica. **H1 (−0,0498) se queda 0,0002 mm/día por debajo del umbral de 0,05, y se informa como significativa pero pequeña.** H2 (−0,051) lo supera por 0,001. En ninguna queda el IC entero por debajo de −0,05. Con la estación como unidad, el *jackknife* incluye el 0 en las dos (hasta +0,002 y +0,013). Las ventajas valen para estos 9 sitios, pero **no se puede afirmar que se extiendan a otros emplazamientos de la red**. En 2026, las dos diferencias son mayores (−0,064 y −0,083), aunque eran descriptivas y no tienen IC por estación. HGB empata con la IDW del mismo día en los dos periodos. Ridge, con las mismas entradas, queda igual que el coeficiente mensual (0,484), y HGB − Ridge es la única diferencia que se sostiene con los tres IC. Pero **la mayor parte de la mejora sobre Open-Meteo sin corregir no necesita aprendizaje automático**: la PM con el viento corregido baja de 0,752 a 0,463 mm/día, y HGB solo le saca −0,030 [−0,064; +0,003], por debajo del umbral y con el IC cruzando el 0. Frente al coeficiente mensual, el comparador físico empata (−0,020 [−0,051; +0,007]).

**Robustez** (análisis hechos después de ver los resultados):

- **Sin IB01**, la estación más alta (120 m) y cuya vecina está en otra isla, la ventaja sobre la estación más cercana baja a −0,032 [−0,063; −0,001] mm/día. La ventaja sobre el coeficiente mensual se mantiene (−0,053 [−0,073; −0,032]).
- **Sin la altitud como entrada**, HGB empeora +0,026 [+0,008; +0,044] mm/día. Sigue ganando al coeficiente mensual (−0,024 [−0,039; −0,010]), pero ya no a la estación más cercana (−0,025 [−0,057; +0,003]) y pierde frente a la IDW (+0,024 [+0,006; +0,042]). Quitar la altitud mejora 6 de las 9 estaciones, pero empeora mucho IB08 (+0,136) e IB10 (+0,101), y eso decide el global. Sin altitud, HGB gana a la IDW en una sola estación. Con 8 estaciones de entrenamiento, el árbol puede usar la altitud para reconocer el sitio. Parte de la ventaja de HGB es, por tanto, un efecto de vecindad, no una corrección física, y no tiene por qué repetirse en otra región.
- **Coeficiente de la estación más cercana** en lugar de la media de la red: 0,507 mm/día, peor que el coeficiente medio (0,483). HGB − este coeficiente: −0,074 [−0,092; −0,055]. No se ha probado una interpolación de los coeficientes de las estaciones vecinas.
- **Por estación** (figura 1), HGB tiene menos error que el coeficiente mensual y que la estación más cercana en 7 de las 9 estaciones, y que la IDW en 4. En el centro de Mallorca (IB03 a IB06), la IDW es mejor que HGB; la ventaja global de HGB viene de las estaciones periféricas (IB01, IB08 e IB10). La peor servida es IB11, en Formentera (0,630 mm/día).
- **Con los datos operativos del mismo día**, en lugar del reanálisis, HGB empeora +0,023 [+0,002; +0,042] mm/día en 2026. Es la diferencia entre el reanálisis y la previsión a muy corto plazo, con la que se entrenó el modelo.
- **Cambio de modelo en Open-Meteo:** según su documentación, el producto `best_match` pasa de ERA5 al IFS de 9 km hacia 2017. Entrenado solo con 2017–2019, HGB da 0,450 mm/día frente a 0,433 (+0,017 [+0,007; +0,027], equivalente por TOST ±0,05; en 2026, +0,032 [+0,014; +0,052], también equivalente). Si el cambio de modelo perjudicara, entrenar con el periodo homogéneo debería mejorar, y no lo hace. La prueba mezcla la homogeneidad del periodo con tener 5 veces menos datos.
- **Estabilidad del sesgo:** el sesgo diario de HGB pasa de +0,042 mm/día en 2020–2025 a −0,071 en 2026 (semanal: de +1,4 % a −2,1 %). Puede deberse a cambios del modelo de Open-Meteo dentro del periodo de evaluación. El sesgo por año y estación no se ha analizado.

![Figura 1](figuras/figura_1_rmse_por_estacion.png)

*Figura 1. RMSE diario por estación (2020–2025) de las cinco fuentes principales, en la estación no usada para entrenar (2.017–2.192 días por estación). Cada marcador es una fuente, con un desplazamiento vertical fijo para que no se tapen los valores iguales. La línea gris va de la fuente con menos error a la que tiene más.*

### 3.3 Error semanal (descriptivo)

**Tabla 3.** Diferencias de MAE semanal A − B (puntos de %), con IC del 95 % por bloques.

| A − B | 2020–2025 | 2026 |
|---|---|---|
| HGB − Open-Meteo sin corregir | −12,4 [−14,1; −10,8] | −5,1 [−6,9; −3,3] |
| HGB − estación más cercana | −2,4 [−3,4; −1,5] | −1,7 [−2,7; −0,5] |
| HGB − coeficiente mensual | −1,1 [−1,9; −0,4] | −1,6 [−2,4; −0,7] |
| HGB − IDW | −1,2 [−2,1; −0,4] | −0,5 [−1,5; +0,4] |
| HGB − Ridge | −2,1 [−3,0; −1,3] | n. d. |
| Media − HGB | −0,5 [−0,9; −0,01] | −0,8 [−1,4; −0,3] |

En todo el año, el MAE semanal es del 7,9 % con HGB, el 9,0 % con el coeficiente mensual, el 9,1 % con la IDW y el 10,4 % con la estación más cercana (tabla S2). De abril a septiembre baja y las diferencias se estrechan: 7,0, 7,8, 7,2 y 8,3 % (tabla 1). En verano, la IDW iguala o mejora a HGB (6,6 frente a 6,8 %). Que 2026 salga mejor (6,9 %) no se debe a su calendario. Con la mezcla de meses de 2020–2025 da lo mismo, y 2020–2025 con los mismos meses de enero a octubre da 7,5 %. 2026 es un año algo más fácil.

El error relativo apenas baja al acumular días (RMSE semanal del 10,6 %, mensual del 9,3 %), porque cada sitio tiene un error propio que persiste. En HGB, el 37 % de la suma de cuadrados del error semanal es el sesgo medio de cada estación, el 12 % su variación por temporada y el 51 % un residuo semana a semana. En la IDW, el sesgo por estación pesa más (52 %, 8 % y 40 %). Lo que HGB gana a la IDW en la semana viene de ese sesgo por estación; en el residuo, la IDW es algo mejor.

### 3.4 Lejos de la red (indicio)

Dejando fuera una isla entera (3 estaciones), HGB tiene un RMSE diario de 0,509 mm/día en Ibiza, frente a 0,745 de la estación más cercana y 0,612 de la IDW, y de 0,458 en Menorca, frente a 0,561 y 0,568 (IC por debajo de 0). Con tres estaciones y ningún punto entre 32 y 93 km es solo un indicio, y la distancia está mezclada con la identidad del sitio: IB01 está por encima del rango de altitud del entrenamiento e IB08 es donde Open-Meteo tiene más sesgo. Lejos de la red, la media con la IDW es peor que HGB solo (Menorca, 2026: +0,054 [+0,023; +0,083] mm/día).

### 3.5 Agua de riego

Con la ET0 de Open-Meteo sin corregir, el balance hídrico riega de más en todos los cultivos: de +10,2 % en el tomate a +29,2 % en los cítricos (suelo franco-arenoso; riego neto de referencia de 315 a 641 mm/año según el cultivo). Con cualquier otra fuente, el sesgo del riego anual queda entre −0,3 y +4,1 % (con HGB, entre +1,2 y +2,5 %).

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

HGB tiene la media más baja en los seis cultivos entre las fuentes que no usan la red del día. Pero con IC solo gana con claridad a Open-Meteo sin corregir (los 6 cultivos) y a la estación más cercana (4 de 6; no en viña ni tomate). **Frente al coeficiente mensual no hay diferencia significativa en ningún cultivo**, frente a la IDW la hay en 3 (césped, almendro y cítricos), y la media empata con HGB en todos. En el suelo franco-arcilloso, el error medio de las fuentes distintas de Open-Meteo sin corregir va del 6 % (media, tomate) al 21 % (estación más cercana, olivo); con HGB, del 6 al 10 %.

**La finca peor servida importa más que la media.** En 1 de cada 10 estación-años, HGB se desvía del riego de referencia más de un 15–26 % según el cultivo, frente al 24–52 % de Open-Meteo sin corregir. El peor caso es la viña en IB05 en 2024 (39,2 %). La mediana es pequeña (2–8 %): el error típico es bajo, pero la cola es ancha y se concentra en pocas estación-años.

**Ninguna de las tres hipótesis de riego fijadas de antemano se cumplió:**

- Que Open-Meteo sin corregir regara más de un 10 % de más en todas las combinaciones de cultivo y suelo falló en una de 12 (tomate en suelo franco-arcilloso: +9,996 %).
- Que HGB fuera la fuente más fiel en al menos 4 de 6 cultivos con IC solo se cumplió en 3.
- Que todas las fuentes corregidas quedaran a menos de 5 puntos falló por la estación más cercana (hasta 10,4 puntos en el olivo arcilloso).

## 4. Discusión

**Corregir la rejilla es lo que más importa.** El sesgo de Open-Meteo (+18,7 % en la ET0 semanal) cuesta entre un 10 % y un 29 % de agua, y se debe sobre todo al viento. Cualquier corrección lo elimina casi entero. Corregir solo el viento, sin aprendizaje automático, consigue la mayor parte de la mejora, y el coeficiente mensual, como ya proponían Paredes et al. (2018) para el ERA-Interim, queda igual. Como no depende de la altitud, la corrección física podría transferirse mejor a otras regiones. Entre las demás fuentes, la estación más cercana es la que más se desvía en el riego. También en el Júcar se aleja de la ET0 interpolada (Garcia-Prats et al., 2023).

**Cerca de la red, lo mejor es combinar.** La media de HGB y la IDW del día es la única ventaja fijada como hipótesis que se confirmó en un año nuevo. Necesita que SiAR haya publicado el día; lejos de la red, sumar la IDW empeora.

**HGB es una opción equivalente que no depende de la red, no una mejora demostrada.** Su ventaja sobre el coeficiente mensual y la estación más cercana es significativa en estos 9 sitios, pero no demuestra relevancia, no se sostiene con la estación como unidad y depende en parte de la altitud como identificador del sitio. Empata con la IDW, y en el riego no se distingue del coeficiente mensual. Corregir reanálisis con aprendizaje automático, por tanto, no supera aquí de forma generalizable a una corrección mensual. Su valor práctico es que no necesita la red del día ni una estación cerca, y que una corrección análoga, entrenada con previsiones, sirve para prever la ET0: el modelo entrenado con reanálisis solo vale hasta 3–4 días de plazo. El posprocesado de previsiones de ET0 está bien documentado (Medina y Tian, 2020; Yang et al., 2021); su evaluación con capturas reales está en curso.

**El error que queda es sobre todo de cada sitio.** Cerca de la mitad del error semanal es sistemático (el sesgo de la estación y su variación por temporada), y la finca peor servida se desvía bastante más que la media. Mejorarlo requiere información sobre el emplazamiento (terreno, entorno regado), no más variables meteorológicas. Para una parcela de secano, cuyo entorno no se parece al de ninguna estación de entrenamiento, el sesgo podría ser distinto.

**Fuente con licencia comercial.** La API gratuita de Open-Meteo solo permite uso no comercial; con la misma metodología, ERA5 de Copernicus (Hersbach et al., 2020) quedó a +0,026 mm/día de Open-Meteo, equivalente con un margen estrecho.

**Limitaciones.**

- **Referencia.** La referencia es una ET0 calculada, no medida, y representa un entorno regado. Los modelos que van bien frente a una ET0 calculada pierden precisión cuando se evalúan con lisímetro (Martí et al., 2015).
- **Viento de SiAR.** El diagnóstico depende de que el viento de SiAR sea correcto y esté a 2 m. Esa altura está documentada para la red, no verificada en cada estación. No se ha analizado la tendencia del viento ni se ha comparado con AEMET.
- **Definición del día.** No se sabe cómo define SiAR el día, y un desfase en el límite del día afectaría a las temperaturas extremas.
- **Reanálisis.** Asimila observaciones de superficie, así que «sin estación» no equivale a «sin observaciones cercanas».
- **Emplazamientos.** Son 9 estaciones bajas, costeras y en regadío, y no se sabe a qué distancia de ellas está la superficie regada típica de Baleares. Los resultados valen para emplazamientos de ese tipo, no para cualquier parcela.
- **Estadística.** Con 9 estaciones, los IC que tratan el sitio como unidad son poco potentes, y los de bloques salen algo estrechos. La métrica semanal y las comprobaciones de robustez se añadieron después.
- **Más allá de Baleares.** El proyecto se está repitiendo en Andalucía y Extremadura, con más estaciones, relieve y distancias intermedias.

## 5. Conclusiones

1. En Baleares, la ET0 de Open-Meteo sin corregir sobreestima (sesgo +0,542 mm/día; +18,7 % en la semana), sobre todo por el viento, y en un balance FAO-56 lleva a regar entre un 10 % y un 29 % de más.
2. Cualquier corrección elimina casi todo ese sesgo, también una corrección física del viento sin aprendizaje automático (0,463 mm/día). La estación más cercana es la peor de las fuentes corregidas. En emplazamientos de tipo SiAR no usados para entrenar, las fuentes corregidas quedan cerca: RMSE diario de 0,433 mm/día con HGB, 0,434 con la IDW, 0,483 con el coeficiente mensual y 0,484 con la estación más cercana. De abril a septiembre, el error de la ET0 semanal es del 7,0, 7,2, 7,8 y 8,3 %.
3. Cerca de la red, la media de HGB y la IDW del día da el menor error (0,377 mm/día; 6,2 % semanal de abril a septiembre), y su ventaja sobre HGB se confirmó en 2026 (−0,052 [−0,072; −0,032]).
4. Open-Meteo corregido con HGB es una opción equivalente que no necesita la red del día. Su ventaja sobre el coeficiente mensual y la estación más cercana se repite en 2026 (−0,064 y −0,083 mm/día), pero es pequeña, de relevancia no demostrada y no generalizable con 9 estaciones. Depende en parte de la altitud (sin ella, deja de ganar a la estación más cercana y pierde frente a la IDW), apenas mejora la corrección física del viento y en el riego no se distingue del coeficiente mensual.
5. La siguiente mejora está en el sesgo propio de cada sitio, que es cerca de la mitad del error semanal, y en la lluvia.

## Declaraciones

**Uso de inteligencia artificial.** El código, el análisis y la redacción se hicieron con ayuda de modelos de lenguaje (ChatGPT en la fase previa del proyecto; Claude, de Anthropic, en los análisis de esta comunicación y en revisiones simuladas del texto). Los autores decidieron las preguntas, aprobaron cada protocolo antes de ejecutarlo, revisaron los resultados y son responsables del contenido.

**Datos y código.** Código, criterios, datos derivados y resultados en un repositorio público: https://github.com/lependens/Capitulo-2. El código está bajo licencia Apache-2.0, y los documentos, criterios y datos derivados propios bajo CC BY 4.0. Cada estudio guarda el SHA256 de sus entradas, y las predicciones se reproducen exactamente al volver a ejecutar. La fecha de cada criterio está en el historial del repositorio, que controlan los autores: no es un prerregistro externo. [PENDIENTE: versión archivada con DOI en Zenodo, con las respuestas originales de la API.]

**Agradecimientos.** Al SiAR (Ministerio de Agricultura, Pesca y Alimentación) por los datos de sus estaciones (fuente: SiAR, Ministerio de Agricultura, Pesca y Alimentación), y a Open-Meteo y al Copernicus Climate Change Service por sus datos abiertos (CC BY 4.0). Los datos derivados incluyen modificaciones de los originales.

## Referencias

- Allen, R. G. (1996). Assessing integrity of weather data for reference evapotranspiration estimation. *Journal of Irrigation and Drainage Engineering*, 122(2), 97–106. doi:10.1061/(ASCE)0733-9437(1996)122:2(97)
- Allen, R. G., Pereira, L. S., Raes, D., y Smith, M. (1998). *Crop evapotranspiration: guidelines for computing crop water requirements.* FAO Irrigation and Drainage Paper 56. FAO, Roma.
- Carricondo-Antón, J. M., Garcia-Prats, A., Jiménez-Bello, M. A., Manzano-Juárez, J., López-Pérez, E., y Pulido-Velazquez, M. (2023). Determinación espacial de ETo mediante procedimientos dinámicos apoyado en estaciones agroclimáticas. *XXXIX Congreso Nacional de Riegos*, Úbeda, B-05. doi:10.17561/XXXIX_CNR.B-05-2023
- Fan, J., Ma, X., Wu, L., Zhang, F., Yu, X., y Zeng, W. (2019). Light Gradient Boosting Machine: an efficient soft computing model for estimating daily reference evapotranspiration with local and external meteorological data. *Agricultural Water Management*, 225, 105758. doi:10.1016/j.agwat.2019.105758
- Gao, R., Safeeq, M., Abatzoglou, J. T., y Viers, J. H. (2026). Multi-scale assessment of wavelet-guided deep learning for reference evapotranspiration forecasting to support vineyard water management. *Agricultural Water Management*, 338. doi:10.1016/j.agwat.2026.110892
- Garcia-Prats, A., Carricondo-Antón, J. M., Jiménez-Bello, M. A., Manzano Juárez, J., López-Pérez, E., y Pulido-Velazquez, M. (2023). Dynamic procedure for daily PM56 ETo mapping conducive to site-specific irrigation recommendations in areas covered by agricultural weather networks. *Agricultural Water Management*, 287, 108415. doi:10.1016/j.agwat.2023.108415
- Garcia-Prats, A., Carricondo-Antón, J. M., Ippolito, M., De Caro, D., Jiménez-Bello, M. A., Manzano-Juárez, J., y Pulido-Velazquez, M. (2025). High-resolution spatially interpolated FAO Penman-Monteith crop reference evapotranspiration maps of Sicily Island (Italy) and Jucar River system (Spain) using AgERA5 and ERA5-Land reanalysis datasets. *Journal of Hydrology: Regional Studies*, 60, 102531. doi:10.1016/j.ejrh.2025.102531
- Hersbach, H., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146, 1999–2049. doi:10.1002/qj.3803
- Iglesias Franco, J. M. (2026). *La ET0 de una parcela sin estación en Baleares: Open-Meteo corregido con aprendizaje automático frente a la red SiAR. Informe técnico.* [PENDIENTE: DOI]
- Ippolito, M., De Caro, D., Cannarozzo, M., Provenzano, G., y Ciraolo, G. (2024). Evaluation of daily crop reference evapotranspiration and sensitivity analysis of FAO Penman-Monteith equation using ERA5-Land reanalysis database in Sicily, Italy. *Agricultural Water Management*, 295, 108732. doi:10.1016/j.agwat.2024.108732
- MAPA (2025). *Manual de uso de la web SiAR* (septiembre de 2025), apartado 4.2.2.1. Ministerio de Agricultura, Pesca y Alimentación. https://servicio.mapa.gob.es/siarweb/documentos/manuales/ManualUsoWebSiAR.pdf
- Martí, P., González-Altozano, P., López-Urrea, R., Mancha, L. A., y Shiri, J. (2015). Modeling reference evapotranspiration with calculated targets. Assessment and implications. *Agricultural Water Management*, 149, 81–90. doi:10.1016/j.agwat.2014.10.028
- Martins, D. S., Paredes, P., Raziei, T., Pires, C., Cadima, J., y Pereira, L. S. (2017). Assessing reference evapotranspiration estimation from reanalysis weather products. An application to the Iberian Peninsula. *International Journal of Climatology*, 37, 2378–2397. doi:10.1002/joc.4852
- Medina, H., y Tian, D. (2020). Comparison of probabilistic post-processing approaches for improving numerical weather prediction-based daily and weekly reference evapotranspiration forecasts. *Hydrology and Earth System Sciences*, 24, 1011–1030. doi:10.5194/hess-24-1011-2020
- Paredes, P., Martins, D. S., Pereira, L. S., Cadima, J., y Pires, C. (2018). Accuracy of daily estimation of grass reference evapotranspiration using ERA-Interim reanalysis products with assessment of alternative bias correction schemes. *Agricultural Water Management*, 210, 340–353. [PENDIENTE: DOI]
- Peddinti, S. R. (2026). Lead-time and cumulative-error evaluation of NBM-derived reference evapotranspiration forecasts using CIMIS records in California. *Agricultural Water Management*, 337, 110857. doi:10.1016/j.agwat.2026.110857
- Pedregosa, F., et al. (2011). Scikit-learn: machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
- Pelosi, A. (2023). Performance of the Copernicus European Regional Reanalysis (CERRA) dataset as proxy of ground-based agrometeorological data. *Agricultural Water Management*, 289, 108556. doi:10.1016/j.agwat.2023.108556
- Pelosi, A., y Chirico, G. B. (2021). Regional assessment of daily reference evapotranspiration: can ground observations be replaced by blending ERA5-Land meteorological reanalysis and CM-SAF satellite-based radiation data? *Agricultural Water Management*, 258, 107169. doi:10.1016/j.agwat.2021.107169
- Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40, 913–929. doi:10.1111/ecog.02881
- SiAR (2026). Sistema de Información Agroclimática para el Regadío. Ministerio de Agricultura, Pesca y Alimentación. https://servicio.mapa.gob.es/siarweb/ (datos descargados hasta octubre de 2026).
- Tomas-Burguera, M., et al. (2018). Optimal interpolation scheme to generate reference crop evapotranspiration. *Journal of Hydrology*, 560, 202–219. doi:10.1016/j.jhydrol.2018.03.025
- Tomas-Burguera, M., Vicente-Serrano, S. M., Beguería, S., Reig, F., y Latorre, B. (2019). Reference crop evapotranspiration database in Spain (1961–2014). *Earth System Science Data*, 11, 1917–1930. doi:10.5194/essd-11-1917-2019
- Tunca, E., Novák, V., Šařec, P., y Köksal, E. S. (2026). Optimizing reference evapotranspiration estimation in data-scarce regions using ERA5 reanalysis and machine learning. *Agronomy*, 16(2), 253. doi:10.3390/agronomy16020253
- Vanella, D., et al. (2022). Comparing the use of ERA5 reanalysis dataset and ground-based agrometeorological data under different climates and topography in Italy. *Journal of Hydrology: Regional Studies*, 42, 101182. doi:10.1016/j.ejrh.2022.101182
- Wang, S., Lian, J., Peng, Y., Hu, B., y Chen, H. (2019). Generalized reference evapotranspiration models with limited climatic data based on random forest and gene expression programming in Guangxi, China. *Agricultural Water Management*, 221, 220–230. doi:10.1016/j.agwat.2019.03.027
- Yang, Q., Wang, Q. J., Hakala, K., y Tang, Y. (2021). Bias-correcting input variables enhances forecasting of reference crop evapotranspiration. *Hydrology and Earth System Sciences*, 25, 4773–4788. doi:10.5194/hess-25-4773-2021
- Zippenfenig, P. (2023). *Open-Meteo.com Weather API.* Zenodo. doi:10.5281/zenodo.7970649
- [PENDIENTE: documento concreto de IFAPA o IVIA sobre recomendaciones semanales de riego, si se cita la práctica de asesoramiento.]
- [PENDIENTE tutor: trabajos del grupo relacionados; Martí y Gasque (2010) y Shiri et al. (2013), propuestos por el revisor 2, sin verificar.]

## Material suplementario

**Tabla S1.** Parámetros de los cultivos (FAO-56, tablas 11, 12 y 22). Kc lineal entre fases. Profundidad radicular: el extremo inferior del rango de la tabla 22. p fijo, sin ajuste por ETc. La tabla 11 no tiene fila para el almendro: sus fases son las de «Deciduous Orchard», fila de California (30–50–130–30), de clima mediterráneo y la misma latitud que Baleares; las otras dos filas son 20–70–90–30 (latitudes altas) y 20–70–120–60 (latitudes bajas). Kc fuera de temporada: almendro 0,20 (tabla 12, nota 18: caducifolios tras la caída de hoja, suelo desnudo y seco), olivo 0,50 (nota 24: invierno) y viña 0,20 por analogía con la nota 18, porque FAO-56 no da valor para la viña en reposo.

| Cultivo | Kc ini / med / fin | Fases (días) | Inicio | Kc fuera de temporada | Zr (m) | p |
|---|---|---|---|---|---|---|
| Césped (estación cálida) | 0,80 / 0,85 / 0,85 | todo el año | — | — | 0,5 | 0,50 |
| Almendro (sin cubierta) | 0,40 / 0,90 / 0,65 | 30–50–130–30 | 1 mar | 0,20 | 1,0 | 0,40 |
| Olivo (40–60 % de copa) | 0,65 / 0,70 / 0,70 | 30–90–60–90 | 1 mar | 0,50 | 1,2 | 0,65 |
| Viña (vino) | 0,30 / 0,70 / 0,45 | 30–60–40–80 | 1 abr | 0,20 | 1,0 | 0,45 |
| Cítricos (70 % de copa) | 0,70 / 0,65 / 0,70 | 60–90–120–95 | 1 ene | — | 1,2 | 0,50 |
| Tomate de verano | 0,60 / 1,15 / 0,80 | 30–40–45–30 | 15 abr | — | 0,7 | 0,40 |

**Tabla S2.** Error por fuente en la estación no usada para entrenar, todas las métricas. Semanal: % de la ET0 semanal media.

| Fuente | RMSE diario 2020–25 (mm/día) | RMSE diario 2026 (mm/día) | MAE semanal 2020–25 | MAE semanal abr–sep 2020–25 | MAE semanal 2026 | Sesgo semanal 2020–25 | Sesgo semanal 2026 |
|---|---|---|---|---|---|---|---|
| Open-Meteo sin corregir | 0,752 | 0,638 | 20,3 % | 12,4 % | 12,0 % | +18,7 % | +10,6 % |
| Estación más cercana | 0,484 | 0,522 | 10,4 % | 8,3 % | 8,6 % | +1,3 % | +1,4 % |
| Open-Meteo × coeficiente mensual | 0,483 | 0,503 | 9,0 % | 7,8 % | 8,5 % | −0,1 % | −4,4 % |
| Open-Meteo × coeficiente de la estación más cercana | 0,507 | n. d. | n. d. | n. d. | n. d. | n. d. | n. d. |
| IDW de la red | 0,434 | 0,457 | 9,1 % | 7,2 % | 7,5 % | +1,6 % | +1,4 % |
| Open-Meteo + Ridge | 0,484 | n. d. | 10,1 % | n. d. | n. d. | n. d. | n. d. |
| Open-Meteo + HGB | 0,433 | 0,439 | 7,9 % | 7,0 % | 6,9 % | +1,4 % | −2,1 % |
| Open-Meteo + HGB, datos del mismo día | — | 0,462 | — | — | 7,3 % | — | −4,4 % |
| Media HGB + IDW | 0,377 | 0,388 | 7,4 % | 6,2 % | 6,1 % | +1,5 % | −0,3 % |
| HGB con termohigrómetro | 0,396 | 0,388 | 7,8 % | n. d. | 6,1 % | +3,0 % | +0,5 % |
| PM con viento corregido (post hoc) | 0,463 | n. d. | 9,2 % | n. d. | n. d. | n. d. | n. d. |

*n: 19.251 días y 2.719 semanas (2020–2025; 1.348 de abril a septiembre); 2.664 días y 353 semanas (2026). n. d.: no calculado. «Datos del mismo día»: HGB aplicado a la salida operativa de Open-Meteo (`historical_forecast`) en lugar del reanálisis, que llega con unos 5 días de retraso.*

---

### Origen de cada cifra (no forma parte del texto enviado)

| Cifra | Fichero |
|---|---|
| RMSE diario 2020–2025, Ridge, H1 (Δ = −0,049809) y H2 con IC de bloques, HGB − Ridge, HGB − IDW, coeficiente de la estación más cercana, sesgo diario 2020–2025 | `studies/03_2_loso_openmeteo_ml/results/metrics_global.csv`, `paired_ci.csv` |
| Por estación (figura 1) | `studies/03_3_om_red_residual/results/metrics_by_station.csv` |
| IC por estación (*bootstrap*, *jackknife*, signos) | `studies/08_robustez_comunicacion/results/e2_ic_por_estacion.csv` |
| Sin IB01 | `studies/03_2_loso_openmeteo_ml/results/diagnostico_sin_IB01.csv` |
| Sin altitud (global; por estación) | `studies/03_3_om_red_residual/results/paired_ci.csv` (`S0_sin_alt|HGB`); `studies/08_robustez_comunicacion/results/e4_3_sin_altitud_por_estacion.csv` |
| Media − HGB en 2020–2025 | README del 03.3 |
| RMSE diario 2026, sesgo diario 2026, H1 y H2 y HGB − IDW en 2026, datos del mismo día (O2), media en 2026 (C1), Menorca en 2026 | `studies/03_5_confirmacion_2026/results/metrics_global.csv`, `paired_ci.csv` y README del 03.5 |
| `best_match`: HGB entrenado con 2017–2019 | `studies/08_robustez_comunicacion/results/e3_comparaciones.csv` |
| Semanal (MAE, RMSE, sesgo, n) y sus diferencias | `studies/05_1_lluvia_kc_dual/results/error_semanal_mensual.csv`, `error_semanal_mae.csv`, `error_semanal_ic.csv` |
| Ridge semanal y HGB − Ridge semanal | `studies/08_robustez_comunicacion/results/e4_1_ridge_semanal.csv`, `e4_1_ridge_semanal_ic.csv` |
| Abril-septiembre, temporadas, reponderación | `studies/08_robustez_comunicacion/results/e4_2_temporada.csv` |
| Descomposición del error semanal (suma de cuadrados) | `studies/08_robustez_comunicacion/results/e4_5_descomposicion.csv` |
| Comparador físico (PM con viento corregido) y sus contrastes con HGB y el coeficiente mensual | `studies/08_robustez_comunicacion/results/e4_7_pm_viento.csv`, `e4_7_pm_viento_ic.csv` |
| `best_match` 2026 equivalente por TOST | `studies/08_robustez_comunicacion/results/e3_comparaciones.csv` (`tost_equivalente_005`) |
| Fases del almendro y Kc fuera de temporada | `config/thresholds_v5.json` (`_fases`, `_fuera`) |
| Modelo de reanálisis aplicado a previsiones (vale hasta D+3–4) | informe técnico, 4.9 (estudio 04, fase A) |
| Lejos de la red | README del 03.2 (F2) |
| Riego: media, sesgo con signo, franco-arcilloso, definición de R, B5.1–B5.3 | README del 05; `studies/05_balance_hidrico/results/metrics_summary.csv` (F1_loso, lluvia SIAR, válidas, R) |
| IC de la tabla 4, p90, mediana y máximo por estación-año | `studies/08_robustez_comunicacion/results/e4_6_ic_tabla3.csv`, `e4_4_peor_finca.csv` |
| Umbrales de B5 (texto) | `articulo/DECISIONES_E6_E7.md` |
| Umbral práctico de 0,05 y ET0 media ~2,9 mm/día | `config/thresholds_v3.json`; informe técnico, 3.4 y 4.10 |
| PM frente a EtPMon (RMSE 0,028) | Capitulo-1, `scientific_pipeline/results/four-classical-20261024T042250Z/README.md` |
| Cálculo de la PM, control de calidad con marcas y elegibilidad, sin imputación | Capitulo-1, `docs_1.2_Tratamiento de datos y cálculo de estimaciones.md`; `src/openmeteo_et0/pm.py` |
| Petición a Open-Meteo (`elevation`, zona horaria) y día UTC+1 fijo | `src/openmeteo_et0/client.py`; `tools/agg_hourly.py` |
| Sin parada temprana en HGB | `studies/03_2_loso_openmeteo_ml/loso_models.py` (`early_stopping=False`) |
| Anemómetro a 2 m | Manual de uso de la web SiAR (sept. 2025), 4.2.2.1, p. 70; fichas de IB01, IB05, IB08 e IB11 en la web SiAR (consultadas el 2026-12-08) |
| Licencias, condiciones de SiAR y ORCID | `LICENSE`, `LICENCIAS.md`, `CITATION.cff` |
| Hiperparámetros y filas de entrenamiento | `config/thresholds_v3.json`; `studies/03_2_loso_openmeteo_ml/results/model_selection.csv` |
| Tabla S1 y suelos | `config/thresholds_v5.json` |
| Viento y rango diurno | README del 01 |
| ERA5 | README del 03.4.2 |
| Prueba exploratoria previa | README del 03.2 («Prueba exploratoria previa») |
