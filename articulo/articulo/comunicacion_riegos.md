# Corrección de Open-Meteo con aprendizaje automático para estimar la ET0 en puntos sin estación: validación en la red SiAR de Baleares

*Borrador 0.2 (2026-12-08), tras la primera revisión externa ([`../REVISION_EXTERNA_1.md`](../REVISION_EXTERNA_1.md)). Comunicación al 41 Congreso Nacional de Riegos (AERYD, Pamplona, 23–25 de junio de 2027): resumen hasta el 12 de marzo de 2027, texto completo hasta el 21 de mayo. Extensión y plantilla: pendientes del tercer anuncio. En la versión que se envíe hay que quitar esta nota, los pendientes de autoría, los comentarios `>>` y la tabla final «Origen de cada cifra».*

**Josep Maria Iglesias Franco**¹, **[PENDIENTE: tutor y otros coautores]**²

¹ [PENDIENTE: afiliación]. ² [PENDIENTE]. Correo de contacto: [PENDIENTE].

---

## Resumen

La programación del riego necesita la evapotranspiración de referencia (ET0), pero la mayoría de parcelas no tienen una estación agroclimática cerca. En las 9 estaciones SiAR de Baleares comparamos varias fuentes de ET0 para un punto sin estación: Open-Meteo sin corregir, la estación más cercana, Open-Meteo por un coeficiente mensual, la interpolación de la red del mismo día (IDW), Open-Meteo corregido con un modelo lineal (Ridge) y con *HistGradientBoosting* (HGB), y la media de HGB e IDW. La referencia es la ET0 Penman-Monteith FAO-56 calculada con los datos de cada estación. Cada estación se evaluó con modelos entrenados con las otras ocho (2004–2019 para entrenar, 2020–2025 para evaluar) y los resultados se comprobaron en enero-octubre de 2026, el único periodo que no se había usado antes. Open-Meteo sin corregir sobreestima la ET0 (RMSE diario 0,752 mm/día; sesgo +0,542). Corregido con HGB, sin ningún sensor, el RMSE diario baja a 0,433 mm/día: mejor que el coeficiente mensual (−0,050 mm/día; IC 95 %: −0,069 a −0,029), que la estación más cercana (−0,051; −0,084 a −0,018) y que Ridge (−0,051; −0,070 a −0,032), y empatado con la IDW. Las dos primeras diferencias se fijaron como hipótesis antes del análisis y superan por muy poco el umbral de relevancia de 0,05 mm/día. En la ET0 semanal (análisis descriptivo añadido después), el error medio absoluto es del 7,9 % con HGB y del 10,4 % con la estación más cercana. En un balance FAO-56, Open-Meteo sin corregir lleva a regar un 10–29 % de más; entre las fuentes corregidas, las diferencias son menores. Los resultados valen para emplazamientos como los de SiAR: bajos, costeros y en regadío.

**Palabras clave:** evapotranspiración de referencia; programación del riego; reanálisis; aprendizaje automático; SiAR.

## Abstract

Irrigation scheduling relies on reference evapotranspiration (ET0), yet most farms have no agricultural weather station nearby. At the 9 SiAR stations of the Balearic Islands (Spain) we compared ET0 sources for a location without a station: uncorrected Open-Meteo, the nearest station, Open-Meteo times a monthly coefficient, same-day inverse-distance interpolation of the network (IDW), Open-Meteo corrected with a linear model (Ridge) and with HistGradientBoosting (HGB), and the average of HGB and IDW. The reference was FAO-56 Penman-Monteith ET0 computed from each station's data. Each station was evaluated with models trained on the other eight (training 2004–2019, testing 2020–2025), and results were checked on January–October 2026, the only period not used before. Uncorrected Open-Meteo overestimated ET0 (daily RMSE 0.752 mm/day; bias +0.542). Corrected with HGB, with no on-farm sensor, daily RMSE fell to 0.433 mm/day: better than the monthly coefficient (−0.050 mm/day; 95 % CI −0.069 to −0.029), the nearest station (−0.051; −0.084 to −0.018) and Ridge (−0.051; −0.070 to −0.032), and tied with IDW. The first two differences were hypotheses fixed before the analysis and exceed the 0.05 mm/day relevance threshold by a very small margin. For weekly ET0 (a descriptive analysis added afterwards), the mean absolute error was 7.9 % with HGB and 10.4 % with the nearest station. In an FAO-56 water balance, uncorrected Open-Meteo led to 10–29 % over-irrigation; differences among corrected sources were smaller. Results apply to sites like those of SiAR: low-lying, coastal and irrigated.

**Keywords:** reference evapotranspiration; irrigation scheduling; reanalysis; machine learning; SiAR.

---

## 1. Introducción

La ET0 es la base del cálculo de las necesidades de riego con el método FAO-56: multiplicada por un coeficiente de cultivo y descontada la lluvia, da el agua que hay que aplicar (Allen et al., 1998). Se calcula con la ecuación de Penman-Monteith a partir de la temperatura, la humedad, el viento y la radiación de una estación agroclimática. En España, la red SiAR del Ministerio de Agricultura publica cada día la ET0 de sus estaciones, situadas en zonas de regadío.

Pero la parcela de un regante rara vez tiene una estación al lado. Sin instalar sensores, sus opciones son tres: copiar la ET0 de la estación más cercana, interpolar la red, o usar la ET0 de un servicio meteorológico en rejilla, gratuito y con previsión, como Open-Meteo (Zippenfenig, 2023). Una cuarta es **corregir la rejilla con un modelo entrenado con la red SiAR**.

Ninguna de estas piezas es nueva. Los reanálisis reproducen mal el viento y sobreestiman la ET0 frente a estaciones agrometeorológicas (Vanella et al., 2022). Corregirlos con aprendizaje automático y evaluar los modelos fuera de las estaciones de entrenamiento también está publicado (Fan et al., 2019; Wang et al., 2019; Tunca et al., 2026), y para España existe una base de ET0 en rejilla interpolada de estaciones (Tomas-Burguera et al., 2019), aunque no es operativa. Lo que aporta este trabajo es **la comparación operativa**: en la red SiAR, con las opciones que tiene de verdad el regante, evaluadas en una estación que el modelo no ha visto y en un año nuevo, con los criterios fijados antes de cada análisis, y traducidas a agua de riego. [PENDIENTE tutor: situar frente a los trabajos del grupo.]

La pregunta es: **en un punto sin estación, ¿qué fuente de ET0 tiene menos error frente a la PM FAO-56?**

## 2. Material y métodos

### 2.1 Estaciones y referencia

Se usan las 9 estaciones SiAR activas de Baleares: seis en Mallorca, una en Menorca, una en Ibiza y una en Formentera, todas en regadío, entre 4 y 120 m de altitud y a menos de 21 km de la costa. Periodos: entrenamiento 2004–2019; evaluación 2020–2025 (19.251 estación-días comunes a todos los métodos); y comprobación en enero-octubre de 2026 (2.664 estación-días).

La referencia (PM_FAO56) es la ET0 Penman-Monteith FAO-56 diaria calculada con los datos de cada estación: temperatura media como media de máxima y mínima, presión real de vapor a partir de los pares Tmin–HRmax y Tmax–HRmin, radiación solar medida, Rso = (0,75 + 2·10⁻⁵ z)·Ra con Rs/Rso limitado a 1, albedo 0,23 y G = 0. No se interpolan ni se imputan datos: un día sin alguna entrada no tiene PM y queda fuera. El viento se toma como medido a 2 m, que es la convención de SiAR, pero **la altura real de cada anemómetro no se ha verificado**. Se usa una PM recalculada, en lugar de la EtPMon que publica SiAR, para tener una fórmula documentada y reproducible; las dos difieren muy poco (RMSE 0,028 mm/día; sesgo −0,002 mm/día; 70.861 estación-días de 2004–2025). Es una ET0 calculada, no medida con lisímetro, y representa una superficie regada, como el entorno de las estaciones (Allen, 1996).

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

Los modelos se ajustaron con scikit-learn (Pedregosa et al., 2011), con unas 42.800–43.600 filas de entrenamiento por partición. Los hiperparámetros de HGB (tasa de aprendizaje 0,03 o 0,1; 15 o 31 hojas; 500 iteraciones) se eligieron por validación cruzada dejando fuera cada estación de entrenamiento, sin mirar el periodo de evaluación. Las coordenadas se excluyeron porque, con 8 estaciones de entrenamiento, actúan como identificador de la estación; la altitud tiene el mismo riesgo y se muestra el resultado sin ella (3.2). Como análisis de sensibilidad se incluye HGB con un termohigrómetro en la parcela.

### 2.3 Validación

**Estación no vista** (principal): para cada estación, el modelo, los coeficientes y la interpolación se calculan solo con las otras 8; la estación evaluada no interviene en ningún año del entrenamiento (validación por bloques espaciales; Roberts et al., 2017). **Isla no vista:** se deja fuera Ibiza con Formentera, o Menorca, de modo que la estación evaluada queda a 93–130 km de la red. **Año nuevo:** los modelos de 2004–2019 se aplican sin reentrenar a 2026.

### 2.4 Métricas

**Principal (prerregistrada):** el RMSE diario (mm/día). **Descriptiva:** el error de la ET0 acumulada en semanas completas de lunes a domingo (2.719 semanas-estación en 2020–2025, con 20,2 mm/semana de media, y 353 en 2026, con 24,9 mm/semana porque pesa más el verano): MAE, RMSE y sesgo relativos a la ET0 semanal media. El MAE relativo está dominado por el verano, por lo que 2020–2025 y 2026 no son comparables directamente.

**Riego:** balance diario de la zona radicular FAO-56 (cap. 8) desde el 1 de enero de 2020 con el suelo a capacidad de campo, sin estrés, riego neto al alcanzar el agotamiento permisible, sin escorrentía (la lluvia que excede la capacidad percola) y la misma lluvia de la estación para todas las fuentes. Seis cultivos (césped, almendro, olivo, viña, cítricos y tomate) con Kc, fases, profundidad radicular y p de las tablas 11, 12 y 22 de FAO-56 (tabla S1), y dos suelos (agua disponible de 130 y 155 mm/m; tabla 19). Error: e = R_fuente / R_referencia − 1, donde R es el riego neto anual corregido por el cambio de almacenamiento del suelo en el año (equivale a ETc menos lluvia efectiva), en 48 estación-años válidos de 54. Así, el error no depende de que un riego caiga a un lado u otro del 31 de diciembre.

### 2.5 Estadística y criterios previos

Las diferencias entre fuentes se calculan sobre los mismos días o semanas, con IC del 95 % por *bootstrap* de bloques (estación-año en 2020–2025, estación-mes en 2026; 2.000 réplicas). Los IC recogen la variabilidad entre años en estas 9 estaciones, no la variabilidad entre emplazamientos, y tampoco la del ajuste del modelo ni la de la referencia. Las hipótesis, las métricas y la regla de decisión de cada estudio se fijaron por escrito, y se versionaron en el repositorio, antes de cada análisis. Hay que tener en cuenta dos cosas. Una prueba exploratoria anterior al diseño (entrenamiento hasta 2022, prueba en 2023–2025) ya había usado datos del periodo de evaluación. Y el periodo 2020–2025 se había usado antes en el proyecto, así que **solo 2026 es un periodo realmente nuevo**. La métrica semanal y sus IC se añadieron después de ver los resultados y se presentan como descriptivos, sin corrección por multiplicidad. Todos los resultados, también los negativos, y el código están en el informe técnico (Iglesias Franco, 2026).

## 3. Resultados

### 3.1 Open-Meteo sin corregir

La ET0 de Open-Meteo sobreestima en las 9 estaciones y en los 12 meses: RMSE diario 0,752 mm/día y sesgo +0,542 mm/día. Sustituyendo de uno en uno los datos de la estación por los de la rejilla en la ecuación de Penman-Monteith, el viento explica casi todo el sesgo: a 2 m, 2,60 m/s en la rejilla frente a 1,25 medidos. La temperatura de la rejilla tiene además un rango diurno 5 °C más estrecho. Este diagnóstico depende de dos supuestos no verificados: que los anemómetros de SiAR estén a 2 m y que el factor 0,748 de FAO-56 sirva para pasar el viento de la rejilla de 10 a 2 m en celdas que mezclan mar y tierra.

### 3.2 Error diario (contrastes prerregistrados)

**Tabla 1.** Error por fuente en la estación no usada para entrenar. Semanal: % de la ET0 semanal media.

| Fuente | RMSE diario 2020–25 (mm/día) | RMSE diario 2026 (mm/día) | MAE semanal 2020–25 | MAE semanal 2026 | Sesgo semanal 2020–25 | Sesgo semanal 2026 |
|---|---|---|---|---|---|---|
| Open-Meteo sin corregir | 0,752 | 0,638 | 20,3 % | 12,0 % | +18,7 % | +10,6 % |
| Estación más cercana | 0,484 | 0,522 | 10,4 % | 8,6 % | +1,3 % | +1,4 % |
| Open-Meteo × coeficiente mensual | 0,483 | 0,503 | 9,0 % | 8,5 % | −0,1 % | −4,4 % |
| IDW de la red | 0,434 | 0,457 | 9,1 % | 7,5 % | +1,6 % | +1,4 % |
| Open-Meteo + Ridge | 0,484 | n. d. | n. d. | n. d. | n. d. | n. d. |
| Open-Meteo + HGB | 0,433 | 0,439 | 7,9 % | 6,9 % | +1,4 % | −2,1 % |
| Open-Meteo + HGB, datos del mismo día | — | 0,462 | — | 7,3 % | — | −4,4 % |
| Media HGB + IDW | 0,377 | 0,388 | 7,4 % | 6,1 % | +1,5 % | −0,3 % |
| *Sensibilidad: HGB con termohigrómetro* | *0,396* | *0,388* | *7,8 %* | *6,1 %* | *+3,0 %* | *+0,5 %* |

*n: 19.251 días y 2.719 semanas (2020–2025); 2.664 días y 353 semanas (2026). n. d.: no calculado. «Datos del mismo día»: HGB aplicado a la salida operativa de Open-Meteo (`historical_forecast`) en lugar del reanálisis, que llega con unos 5 días de retraso.*

**Tabla 2.** Diferencias A − B (negativo: A tiene menos error), con IC del 95 %. RMSE diario en mm/día; MAE semanal en puntos de %.

| A − B | RMSE diario 2020–25 | MAE semanal 2020–25 | MAE semanal 2026 |
|---|---|---|---|
| HGB − Open-Meteo × coeficiente mensual | **−0,050 [−0,069; −0,029]** (H1) | −1,1 [−1,9; −0,4] | −1,6 [−2,4; −0,7] |
| HGB − estación más cercana | **−0,051 [−0,084; −0,018]** (H2) | −2,4 [−3,4; −1,5] | −1,7 [−2,7; −0,5] |
| HGB − IDW | −0,002 [−0,030; +0,026] | −1,2 [−2,1; −0,4] | −0,5 [−1,5; +0,4] |
| HGB − Ridge | −0,051 [−0,070; −0,032] | n. d. | n. d. |
| HGB − Open-Meteo sin corregir | — | −12,4 [−14,1; −10,8] | −5,1 [−6,9; −3,3] |
| Media − HGB | −0,056 [−0,070; −0,042] | −0,5 [−0,9; −0,01] | −0,8 [−1,4; −0,3] |

*En negrita, las hipótesis prerregistradas (H1, H2). Todo lo demás es descriptivo. En 2026, la media frente a HGB era una hipótesis prerregistrada: −0,052 [−0,072; −0,032] mm/día de RMSE diario.*

Corregido con HGB, Open-Meteo gana a la corrección mensual y a la estación más cercana. Las dos hipótesis se cumplen, pero **superan el umbral de relevancia de 0,05 mm/día por 0,0002 y 0,001 mm/día**. HGB empata con la IDW del mismo día. Ridge, con las mismas entradas, queda igual que la corrección mensual (0,484): la ganancia viene del modelo no lineal, no solo de usar más variables.

**Robustez** (análisis hechos después de ver los resultados):

- **Sin IB01**, la estación más alta (120 m) y cuya vecina está en otra isla, la ventaja sobre la estación más cercana baja a −0,032 [−0,063; −0,001] mm/día. La ventaja sobre la corrección mensual se mantiene (−0,053 [−0,073; −0,032]).
- **Sin la altitud como entrada**, HGB empeora +0,026 [+0,008; +0,044] mm/día. Sigue ganando a la corrección mensual (−0,024 [−0,039; −0,010]), pero ya no a la estación más cercana (−0,025 [−0,057; +0,003]) y pierde frente a la IDW (+0,024 [+0,006; +0,042]). Parte de la ventaja puede venir de asignar a cada estación el sesgo de las de altitud parecida, algo que no tiene por qué repetirse en otra región.
- **Por estación** (figura 1), HGB tiene menos error que la estación más cercana en 7 de las 9 estaciones y que la IDW en 4. La peor servida es IB11, en Formentera (0,630 mm/día).
- **Con los datos operativos del mismo día**, en lugar del reanálisis, HGB empeora +0,023 [+0,002; +0,042] mm/día en 2026. El reanálisis asimila observaciones, así que «sin estación» no equivale a «sin observaciones cercanas».
- **Cambio de modelo en Open-Meteo:** según su documentación, el producto `best_match` pasa de ERA5 al IFS de 9 km hacia 2017, de modo que el entrenamiento y la evaluación vienen en parte de modelos distintos. No se ha probado el efecto en la ET0; en la lluvia se ve un cambio claro hacia 2017–2018.

![Figura 1](figuras/figura_1_rmse_por_estacion.png)

*Figura 1. RMSE diario por estación (2020–2025), en la estación no usada para entrenar.*

### 3.3 Error semanal (descriptivo)

En la semana, el orden se mantiene (tablas 1 y 2): HGB 7,9 % de MAE frente al 10,4 % de la estación más cercana y el 9,1 % de la IDW. Frente a la IDW, la diferencia solo es distinta de cero en 2020–2025. El error relativo apenas baja al acumular días (RMSE semanal del 10,6 %, mensual del 9,3 %), lo que indica un sesgo propio de cada sitio que persiste durante semanas. Esa descomposición del error no se ha cuantificado. El 6,9 % de 2026 no indica una mejora: 2026 tiene más peso del verano, cuando el error relativo es menor.

### 3.4 Lejos de la red (indicio)

Dejando fuera una isla entera (3 estaciones), HGB tiene un RMSE diario de 0,509 mm/día en Ibiza, frente a 0,745 de la estación más cercana y 0,612 de la IDW, y de 0,458 en Menorca, frente a 0,561 y 0,568 (IC por debajo de 0). Con tres estaciones y ningún punto entre 32 y 93 km es solo un indicio, y la distancia está mezclada con la identidad del sitio: IB01 está por encima del rango de altitud del entrenamiento e IB08 es donde Open-Meteo tiene más sesgo. Lejos de la red, la media con la IDW es peor que HGB solo (Menorca, 2026: +0,054 [+0,023; +0,083] mm/día).

### 3.5 Agua de riego

Con la ET0 de Open-Meteo sin corregir, el balance hídrico riega de más en todos los cultivos: de +10,2 % en el tomate a +29,2 % en los cítricos (suelo franco-arenoso; riego neto de referencia de 315 a 641 mm/año según el cultivo). Cualquier corrección deja el sesgo en pocos puntos.

**Tabla 3.** Error absoluto medio del riego anual (%), suelo franco-arenoso, 48 estación-años (descriptivo).

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| Open-Meteo sin corregir | 23,4 | 16,7 | 23,4 | 20,6 | 29,9 | 12,6 |
| Estación más cercana | 12,4 | 10,8 | 13,3 | 11,5 | 14,4 | 8,4 |
| Open-Meteo × coeficiente mensual | 9,5 | 7,9 | 11,2 | 8,9 | 10,9 | 7,5 |
| IDW de la red | 10,9 | 9,9 | 11,9 | 9,8 | 12,3 | 6,9 |
| Open-Meteo + HGB | 7,8 | 6,9 | 9,1 | 8,4 | 9,1 | 6,3 |
| Media HGB + IDW | 8,2 | 7,6 | 9,4 | 7,8 | 8,9 | 5,7 |

De las fuentes que no dependen de la red del día, HGB es la de menos error en los seis cultivos; la media con la IDW lo es en tres (viña, cítricos y tomate). En el suelo franco-arcilloso, el error va del 6 al 21 %. El error por sitio es mayor que el medio: en IB08 e IB11, las fuentes corregidas se desvían entre −21 y +27 % del riego total de 2020–2025.

**Ninguna de las tres hipótesis de riego fijadas de antemano se cumplió:**

- Que Open-Meteo sin corregir regara más de un 10 % de más en todas las combinaciones de cultivo y suelo falló en una de 12 (tomate en suelo franco-arcilloso: +9,996 %).
- Que HGB fuera la fuente más fiel en al menos 4 de 6 cultivos con IC solo se cumplió en 3.
- Que todas las correcciones quedaran a menos de 5 puntos falló por la estación más cercana (hasta 10,4 puntos en el olivo arcilloso).

## 4. Discusión

**Corregir la rejilla es lo que más importa.** El sesgo de Open-Meteo (+18,7 % en la ET0 semanal) cuesta entre un 10 % y un 29 % de agua. Cualquier corrección lo elimina casi entero. Entre las correcciones, las diferencias en el riego son menores de 5 puntos, salvo con la estación más cercana, que es la peor en todos los casos.

**La ventaja de HGB es pequeña y frágil cerca de la red.** Supera el umbral de relevancia por milésimas, depende en parte de una estación (IB01) y de la altitud como entrada, y empata con la interpolación del mismo día. Su valor práctico es que no necesita que SiAR haya publicado el día ni que haya una estación cerca, y que la misma corrección puede aplicarse a una previsión. El posprocesado de previsiones de ET0 está bien documentado (Medina y Tian, 2020; Yang et al., 2021); su evaluación con capturas reales está en curso.

**El error que queda es sesgo de cada sitio.** Mejorarlo requiere información sobre el emplazamiento (terreno, entorno regado), no más variables meteorológicas. Para una parcela de secano, cuyo entorno no se parece al de ninguna estación de entrenamiento, el sesgo podría ser distinto.

**Fuente con licencia comercial.** La API gratuita de Open-Meteo solo permite uso no comercial. Con la misma metodología, ERA5 horario de Copernicus (Hersbach et al., 2020) quedó a +0,026 mm/día de Open-Meteo, equivalente con un margen estrecho. AgERA5, la alternativa abierta con la ET0 ya calculada, quedó peor una vez corregido (+0,083 [+0,064; +0,103] mm/día).

**Limitaciones.** La referencia es una ET0 calculada, no medida, y representa un entorno regado. Son 9 estaciones bajas, costeras y en regadío, así que los resultados valen para emplazamientos de ese tipo, no para cualquier parcela. Los IC no recogen la variabilidad entre emplazamientos. La métrica semanal se añadió después. El proyecto se está repitiendo en Andalucía y Extremadura, con más estaciones, relieve y distancias intermedias.

## 5. Conclusiones

1. En Baleares, la ET0 de Open-Meteo sin corregir sobreestima, sobre todo por el viento, y en un balance FAO-56 lleva a regar entre un 10 % y un 29 % de más.
2. En emplazamientos de tipo SiAR no usados para entrenar, Open-Meteo corregido con HGB, sin sensor, tiene un RMSE diario de 0,433 mm/día. Gana por poco a la corrección mensual y a la estación más cercana, gana a un modelo lineal con las mismas entradas y empata con la interpolación de la red del día. En la ET0 semanal, el error medio absoluto es del 7,9 % (10,4 % con la estación más cercana).
3. Cerca de la red, promediar el modelo con la interpolación del día da el menor error, y se confirmó en 2026. Lejos de la red hay indicios de que el modelo solo es mejor.
4. La siguiente mejora está en el sesgo propio de cada sitio y en la lluvia.

## Declaraciones

**Uso de inteligencia artificial.** El código, el análisis y la redacción se hicieron con ayuda de modelos de lenguaje (ChatGPT en la fase previa del proyecto; Claude, de Anthropic, en los análisis de esta comunicación). Los autores decidieron las preguntas, aprobaron cada protocolo antes de ejecutarlo, revisaron los resultados y son responsables del contenido.

**Datos y código.** Código, criterios, datos derivados y resultados en un repositorio público: https://github.com/lependens/Capitulo-2. Cada estudio guarda el SHA256 de sus entradas, y las predicciones se reproducen exactamente al volver a ejecutar. [PENDIENTE: licencia del repositorio y versión con DOI en Zenodo, con las respuestas originales de la API.]

**Agradecimientos.** Al SiAR (Ministerio de Agricultura, Pesca y Alimentación) por los datos de sus estaciones, y a Open-Meteo y al Copernicus Climate Change Service por sus datos abiertos (CC BY 4.0). Los datos derivados incluyen modificaciones de los originales.

## Referencias

- Allen, R. G. (1996). Assessing integrity of weather data for reference evapotranspiration estimation. *Journal of Irrigation and Drainage Engineering*, 122(2), 97–106. doi:10.1061/(ASCE)0733-9437(1996)122:2(97)
- Allen, R. G., Pereira, L. S., Raes, D., y Smith, M. (1998). *Crop evapotranspiration: guidelines for computing crop water requirements.* FAO Irrigation and Drainage Paper 56. FAO, Roma.
- Fan, J., Ma, X., Wu, L., Zhang, F., Yu, X., y Zeng, W. (2019). Light Gradient Boosting Machine: an efficient soft computing model for estimating daily reference evapotranspiration with local and external meteorological data. *Agricultural Water Management*, 225, 105758. doi:10.1016/j.agwat.2019.105758
- Hersbach, H., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146, 1999–2049. doi:10.1002/qj.3803
- Iglesias Franco, J. M. (2026). *La ET0 de una parcela sin estación en Baleares: Open-Meteo corregido con aprendizaje automático frente a la red SiAR. Informe técnico.* [PENDIENTE: DOI]
- Medina, H., y Tian, D. (2020). Comparison of probabilistic post-processing approaches for improving numerical weather prediction-based daily and weekly reference evapotranspiration forecasts. *Hydrology and Earth System Sciences*, 24, 1011–1030. doi:10.5194/hess-24-1011-2020
- Pedregosa, F., et al. (2011). Scikit-learn: machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
- Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40, 913–929. doi:10.1111/ecog.02881
- SiAR. Sistema de Información Agroclimática para el Regadío. Ministerio de Agricultura, Pesca y Alimentación.
- Tomas-Burguera, M., Vicente-Serrano, S. M., Beguería, S., Reig, F., y Latorre, B. (2019). Reference crop evapotranspiration database in Spain (1961–2014). *Earth System Science Data*, 11, 1917–1930. doi:10.5194/essd-11-1917-2019
- Tunca, E., Novák, V., Šařec, P., y Köksal, E. S. (2026). Optimizing reference evapotranspiration estimation in data-scarce regions using ERA5 reanalysis and machine learning. *Agronomy*, 16(2), 253. doi:10.3390/agronomy16020253
- Vanella, D., et al. (2022). Comparing the use of ERA5 reanalysis dataset and ground-based agrometeorological data under different climates and topography in Italy. *Journal of Hydrology: Regional Studies*, 42, 101182. doi:10.1016/j.ejrh.2022.101182
- Wang, S., Lian, J., Peng, Y., Hu, B., y Chen, H. (2019). Generalized reference evapotranspiration models with limited climatic data based on random forest and gene expression programming in Guangxi, China. *Agricultural Water Management*, 221, 220–230. doi:10.1016/j.agwat.2019.03.027
- Yang, Q., Wang, Q. J., Hakala, K., y Tang, Y. (2021). Bias-correcting input variables enhances forecasting of reference crop evapotranspiration. *Hydrology and Earth System Sciences*, 25, 4773–4788. doi:10.5194/hess-25-4773-2021
- Zippenfenig, P. (2023). *Open-Meteo.com Weather API.* Zenodo. doi:10.5281/zenodo.7970649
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
| RMSE diario 2020–2025, Ridge, contrastes H1 y H2, HGB − Ridge, HGB − IDW, por estación | `studies/03_2_loso_openmeteo_ml/results/metrics_global.csv`, `paired_ci.csv`, `metrics_by_station.csv` |
| Sin IB01 | `studies/03_2_loso_openmeteo_ml/results/diagnostico_sin_IB01.csv` |
| Sin altitud | `studies/03_3_om_red_residual/results/paired_ci.csv` (`S0_sin_alt|HGB`) |
| Media − HGB en 2020–2025 | README del 03.3 |
| RMSE diario 2026, datos del mismo día (O2), media en 2026 (C1), Menorca en 2026 | `studies/03_5_confirmacion_2026/results/metrics_global.csv` y README del 03.5 |
| Semanal (MAE, RMSE, sesgo, n) y sus diferencias | `studies/05_1_lluvia_kc_dual/results/error_semanal_mensual.csv`, `error_semanal_mae.csv`, `error_semanal_ic.csv` |
| Lejos de la red | README del 03.2 (F2) |
| Riego, definición de R, hipótesis B5.1–B5.3, peor sitio | README del 05 |
| PM frente a EtPMon (RMSE 0,028) | Capitulo-1, `scientific_pipeline/results/four-classical-20261024T042250Z/README.md` |
| Cálculo de la PM, QC sin imputación, viento a 2 m por convención | Capitulo-1, `docs_1.2_Tratamiento de datos y cálculo de estimaciones.md`; `src/openmeteo_et0/pm.py` |
| Hiperparámetros y filas de entrenamiento | `config/thresholds_v3.json`; `studies/03_2_loso_openmeteo_ml/results/model_selection.csv` |
| Tabla S1 y suelos | `config/thresholds_v5.json` |
| Viento y rango diurno | README del 01 |
| ERA5; AgERA5 | README del 03.4.2; README del 03.4 |
| Prueba exploratoria previa | README del 03.2 («Prueba exploratoria previa») |
