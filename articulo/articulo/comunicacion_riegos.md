# ¿Qué ET0 usar en un punto sin estación? Open-Meteo, la red SiAR y su corrección con aprendizaje automático en Baleares

<!-- Título provisional (Josep, 2026-12-17): se mantiene de momento. Tras el 08.3 (E25) puede cambiar a «¿Qué ET0 usar en un punto sin estación? Open-Meteo corregido y la red SiAR en Baleares». Se decide con el tutor antes del resumen: ver ../REVISION_TUTOR.md, punto 8. -->

*Borrador 1.1 (2026-12-31), con el estudio 08.4 completo: además de la mezcla sin corregir, las mezclas en la semana, el peso igual por estación y las semanas válidas por estación (tabla S3). El 1.0.1 (2026-12-31) añadió: versiones exactas del software y su efecto en H1 (réplica independiente, encargo 13), la mezcla con Open-Meteo sin corregir del estudio 08.4 en 3.2, dos antecedentes nuevos y DOI comprobados ([`../ENCARGOS_13_Y_16.md`](../ENCARGOS_13_Y_16.md)). El 1.0 (2026-12-17) respondió a la revisión externa 5 (revisión menor; [`../REVISION_EXTERNA_5.md`](../REVISION_EXTERNA_5.md)) y la auditoría estadística del proyecto: el IC con la estación como unidad pasa a ser la referencia para generalizar a puntos sin estación; E25 se cuenta como control exploratorio, con su TOST por estación; se retiran las atribuciones físicas no demostradas. El 0.9 (2026-12-16) incorporó el estudio 08.3 (mezclas sencillas, sensibilidad de C1 y C2, diferencias en mm, sesgo por ventana, ET0 frente a lluvia y detalles de filas y riego): la ventaja de la media se atribuye a combinar una corrección del sesgo con la red, no a HGB en particular. El 0.8 (2026-12-13) respondió a la revisión externa 4 ([`../REVISION_EXTERNA_4.md`](../REVISION_EXTERNA_4.md)): sin regla de distancia, sin atribuciones causales, sin «equivalente» para HGB, O3 en el cuerpo, riego como balance simulado, B5 en el resumen y referencias corregidas. El 0.7.1 (2026-12-13) incorporó el estudio 08.2 (tabla 1a pareada, IC por estación de C2, error en mm/semana). El 0.7 (2026-12-12) respondió a la revisión externa 3 ([`../REVISION_EXTERNA_3.md`](../REVISION_EXTERNA_3.md)): C2 como confirmación, tabla del viento, sensibilidad a la lluvia, «sin diferencia concluyente» en lugar de «empate», definición del porcentaje semanal, lectura por estación corregida y licencia de SiAR. El 0.6.1 añadió el DOI general de Zenodo, supuesto del día de SiAR, el estudio 09 como apoyo de la interpretación y marcado para poder quitarlo, y lista de recortes ([`../RECORTES_COMUNICACION.md`](../RECORTES_COMUNICACION.md)). **Todo lo que va entre `<!-- 09 -->` y `<!-- /09 -->` es del estudio 09, pendiente del tutor: si se quita, el texto queda coherente.** El 0.6 (2026-12-11) incorporó el estudio 08.1 (robustez 2, post hoc), el 09 (viento SiAR frente a AEMET y entorno regado), las decisiones E8–E20 ([`../DECISIONES_E8_E20.md`](../DECISIONES_E8_E20.md)) y E15 (título y encuadre, aceptado), y la extensión en curso del 06 y el 06.1. Revisiones anteriores: [`../REVISION_EXTERNA_1.md`](../REVISION_EXTERNA_1.md) y [`../REVISION_EXTERNA_2.md`](../REVISION_EXTERNA_2.md). Comunicación al 41 Congreso Nacional de Riegos (AERYD, Pamplona, 23–25 de junio de 2027): resumen hasta el 12 de marzo de 2027, texto completo hasta el 21 de mayo. Extensión y plantilla: pendientes del tercer anuncio. En la versión que se envíe hay que quitar esta nota, los pendientes de autoría, los comentarios `>>` y la tabla final «Origen de cada cifra».*

**Josep Maria Iglesias Franco**¹ (ORCID 0009-0001-9265-7629), **[PENDIENTE: tutor y otros coautores]**²

¹ [PENDIENTE: afiliación]. ² [PENDIENTE]. Correo de contacto: [PENDIENTE].

---

## Resumen

La programación del riego necesita la evapotranspiración de referencia (ET0), pero la mayoría de parcelas no tienen una estación agroclimática cerca. En las 9 estaciones SiAR de Baleares, cada una evaluada con correcciones ajustadas en las otras ocho, reconstruimos la ET0 diaria de días ya cerrados con varias fuentes. Unas son directas: Open-Meteo sin corregir, la estación SiAR más cercana y la interpolación de la red del mismo día (IDW). Otras corrigen Open-Meteo: con un coeficiente mensual, con una calibración del viento o con aprendizaje automático (*HistGradientBoosting*, HGB). La última es la media de HGB e IDW. La referencia es la ET0 Penman-Monteith FAO-56 calculada con los datos de cada estación. Se entrenó con 2004–2019, se evaluó en 2020–2025 y se comprobó en enero-octubre de 2026, un periodo no usado para entrenar ni para fijar los criterios. Open-Meteo sin corregir sobreestima la ET0 (sesgo +0,542 mm/día), con la mayor contribución del viento. Calibrar solo el viento en la PM con las entradas de Open-Meteo baja el RMSE diario de 0,737 a 0,463 mm/día, y entre esa calibración y HGB (0,433) no se detectó una diferencia concluyente. **En 2026, la media de HGB e IDW redujo el RMSE diario frente a HGB en 0,052 mm/día y frente a la IDW en 0,069**, las dos hipótesis fijadas antes, también con la estación como unidad, aunque los intervalos admiten mejoras menores de 0,05 mm/día. De abril a septiembre de 2026, el error absoluto medio de la ET0 semanal fue de 1,7 mm con la media, 2,0 con HGB y 2,1 con la IDW. En un control exploratorio, la media de la IDW con una corrección sencilla, sin aprendizaje automático, tuvo 0,02–0,03 mm/día más de error que la media con HGB; con la estación como unidad, esa diferencia no se distingue de 0, pero tampoco queda demostrada por debajo de 0,05. Sustituir la red del día por la del día anterior hace que la media sea peor que HGB. En un balance hídrico FAO-56 simulado, Open-Meteo sin corregir da una necesidad neta de riego entre un 10 y un 29 % mayor. Entre las fuentes corregidas no se detectó una reducción concluyente del error de riego anual de la media frente a HGB, y no se cumplió ninguna de las tres hipótesis de riego fijadas antes. Con la lluvia de Open-Meteo en lugar de la de SiAR, las fuentes corregidas pasan a dar una necesidad un 2–12 % menor. Lo que aprenden las correcciones es la ET0 agraria de SiAR, y el sesgo de HGB cambió de signo en 2026. Los resultados valen para emplazamientos como los de SiAR: bajos, costeros y en regadío.

**Palabras clave:** evapotranspiración de referencia; programación del riego; reanálisis; viento; SiAR.

## Abstract

Irrigation scheduling relies on reference evapotranspiration (ET0), yet most farms have no agricultural weather station nearby. At the 9 SiAR stations of the Balearic Islands (Spain), each evaluated with corrections fitted on the other eight, we reconstructed daily ET0 for past days from several sources. Some are direct: uncorrected Open-Meteo, the nearest SiAR station and same-day inverse-distance interpolation of the network (IDW). Others correct Open-Meteo: with a monthly coefficient, with a wind calibration or with machine learning (HistGradientBoosting, HGB). The last is the average of HGB and IDW. The reference was FAO-56 Penman-Monteith ET0 computed from each station's data. Models were trained on 2004–2019, tested on 2020–2025 and checked on January–October 2026, a period used neither for training nor for setting the criteria. Uncorrected Open-Meteo overestimated ET0 (bias +0.542 mm/day), with wind as the largest contribution. Calibrating only the wind in PM with Open-Meteo inputs lowered daily RMSE from 0.737 to 0.463 mm/day, and no conclusive difference was found between that calibration and HGB (0.433). In 2026, the average of HGB and IDW reduced daily RMSE relative to HGB by 0.052 mm/day and relative to IDW by 0.069, the two hypotheses set beforehand, also with the station as the unit, although the intervals allow improvements smaller than 0.05 mm/day. In April–September 2026, the mean absolute error of weekly ET0 was 1.7 mm with the average, 2.0 with HGB and 2.1 with IDW. In an exploratory check, averaging IDW with a simple correction, without machine learning, gave 0.02–0.03 mm/day more error than the average with HGB; with the station as the unit this difference was not distinguishable from zero, nor shown to be below 0.05. Replacing same-day network data with the previous day's made the average worse than HGB. In a simulated FAO-56 water balance, uncorrected Open-Meteo gave a 10–29 % higher net irrigation requirement. Among corrected sources, no conclusive reduction in annual irrigation error was found for the average relative to HGB, and none of the three irrigation hypotheses set beforehand held. With Open-Meteo rainfall instead of SiAR rainfall, corrected sources gave a 2–12 % lower requirement. What the corrections learn is SiAR's agricultural ET0, and the bias of HGB changed sign in 2026. Results apply to sites like those of SiAR: low-lying, coastal and irrigated.

**Keywords:** reference evapotranspiration; irrigation scheduling; reanalysis; wind; SiAR.

---

## 1. Introducción

La ET0 es la base del cálculo de las necesidades de riego con el método FAO-56: multiplicada por un coeficiente de cultivo, estima la evapotranspiración del cultivo en condiciones estándar, y la dosis depende además de la lluvia efectiva, el almacenamiento del suelo y el manejo (Allen et al., 1998, cap. 8). Se calcula con la ecuación de Penman-Monteith a partir de la temperatura, la humedad, el viento y la radiación de una estación agroclimática. En España, la red SiAR del Ministerio de Agricultura publica cada día la ET0 de sus estaciones, situadas en zonas de regadío.

Pero la parcela de un regante rara vez tiene una estación al lado. Sin instalar sensores, sus opciones son tres: copiar la ET0 de la estación más cercana, interpolar la red, o usar la ET0 de un servicio meteorológico en rejilla, gratuito y con previsión, como Open-Meteo (Zippenfenig, 2023). Una cuarta es **corregir la rejilla con la red SiAR**, con un coeficiente, con una corrección física o con un modelo.

Ninguna de estas piezas es nueva. Estimar la ET0 de un punto solo con estaciones vecinas ya se ha estudiado (Martí et al., 2011). En la península ibérica, la ET0 calculada con reanálisis sobreestima la de las estaciones, y una corrección aditiva del sesgo por trimestres basta para usarla en la programación del riego (Martins et al., 2017; Paredes et al., 2018). El coeficiente mensual de este trabajo es de la misma familia de correcciones sencillas, aunque no es el mismo estimador (multiplicativo y transferido desde otras estaciones). En Italia, los reanálisis se han evaluado como sustitutos de las estaciones agrometeorológicas para calcular la ET0 (Pelosi y Chirico, 2021; Vanella et al., 2022; Pelosi, 2023; Ippolito et al., 2024), y el viento es la variable que peor reproducen (Vanella et al., 2022). En la cuenca del Júcar, usar la ET0 de la estación más cercana en lugar de un valor interpolado de la red da en torno a un 10 % de error en las necesidades diarias de agua (Carricondo-Antón et al., 2023; Garcia-Prats et al., 2023). Al interpolar reanálisis, los mapas conservan el sesgo del producto de partida (Garcia-Prats et al., 2025). Tampoco es nuevo corregir el sesgo del ERA5 para calcular la ET0 donde hay pocos datos (Nouri y Homaee, 2022), ni combinar una rejilla corregida con las estaciones y validarla dejando fuera cada estación, como se ha hecho en Ghana (Bonsu et al., 2026). Corregir con aprendizaje automático la ET0 o las entradas de reanálisis está publicado (Veysi et al., 2025, con ERA5 en zonas costeras; Tunca et al., 2026, con partición temporal en las mismas estaciones), y también estimar la ET0 con modelos evaluados en estaciones o lugares no usados para entrenar (Fan et al., 2019; Wang et al., 2019; Raimondi et al., 2026). Para España existen además rejillas históricas de ET0 interpoladas de estaciones, con su incertidumbre (Tomas-Burguera et al., 2018, 2019), aunque no son operativas.

Este trabajo aporta cuatro cosas:

- una evaluación específica de Open-Meteo, muy usado en aplicaciones de riego, con el diagnóstico de su sesgo de viento;
- la comparación pareada de las opciones reales del regante en la red SiAR, en una estación que el modelo no ha visto y en un año nuevo, con los criterios fijados antes de cada análisis;
- la comparación entre una corrección física sencilla y un modelo de aprendizaje automático;
- la traducción a agua de riego, incluida la finca peor servida.

[PENDIENTE tutor: situar frente a los trabajos del grupo.]

El objetivo es la **reconstrucción retrospectiva** de la ET0 de días ya cerrados; la estimación disponible a una hora fija y la previsión son objetivos distintos, que no se evalúan aquí.

La pregunta es: **en un punto sin estación, ¿qué fuente de ET0 tiene menos error frente a la PM FAO-56 de SiAR?**

## 2. Material y métodos

### 2.1 Estaciones, referencia y Open-Meteo

Se usan las 9 estaciones SiAR activas de Baleares: seis en Mallorca, una en Menorca, una en Ibiza y una en Formentera, todas en regadío, entre 4 y 120 m de altitud y a menos de 21 km de la costa. La estación de entrenamiento más cercana está a entre 11 y 32 km, salvo para IB08 (Menorca, 93 km). Periodos: entrenamiento 2004–2019; evaluación 2020–2025 (19.251 estación-días comunes a todos los métodos); y comprobación en enero-octubre de 2026 (2.664 estación-días; se descartan 72 de 2.736: en 70 falta solo la humedad máxima, en 1 la temperatura mínima y en 1 todas las variables; 43 de los 72 son de IB10, y la causa no se ha comprobado).

La referencia (PM_FAO56) es la ET0 Penman-Monteith FAO-56 diaria calculada con los datos de cada estación:

- temperatura media como media de máxima y mínima;
- presión real de vapor a partir de los pares Tmin–HRmax y Tmax–HRmin;
- radiación solar medida, con Rso = (0,75 + 2·10⁻⁵ z)·Ra y Rs/Rso limitado a 1;
- albedo 0,23 y G = 0.

El control de calidad conserva todas las observaciones y les asigna marcas de integridad y de plausibilidad física. Un día solo se usa si tiene todas las entradas de la PM válidas, sin interpolar ni imputar datos. Se usa una PM recalculada, en lugar de la EtPMon que publica SiAR, para tener una fórmula documentada y reproducible. Las dos difieren muy poco: RMSE 0,028 mm/día y sesgo −0,002 mm/día en 67.690 estación-días de las nueve estaciones, 2004–2025.

El viento se usa como medido a 2 m. Es la altura que da el manual de la web SiAR para la medida de la red (MAPA, 2025). Las fichas de las estaciones (IB01, IB05, IB08 e IB11 consultadas) indican la anemoveleta (R. M. Young 05103), pero no su altura. Se asume que el registro diario de SiAR cubre las 00–24 h en hora oficial; es un supuesto, porque el manual de la API no lo especifica (MAPA, s. f.).

**Qué representa la referencia.** Es una ET0 calculada, no medida con lisímetro, en estaciones situadas en regadío (Allen, 1996): la **ET0 agraria de SiAR**, la que usa el regante que sigue a SiAR. Todas las correcciones de este trabajo aprenden esa referencia. <!-- 09 -->Las estaciones SiAR de Baleares registran además menos viento que las de AEMET cercanas (3.6), así que esa ET0 no tiene por qué coincidir con la de un emplazamiento estándar FAO-56, con hierba bien expuesta; la causa de esa diferencia no se ha identificado.<!-- /09 -->

Open-Meteo se pide en las coordenadas de cada estación, con su altitud como parámetro `elevation` (con el que Open-Meteo ajusta la temperatura a esa cota) y la selección de celda por defecto. El día se agrega en UTC+1 fijo, que es lo que devuelve el archivo con `timezone=Europe/Madrid`.

### 2.2 Fuentes de ET0 comparadas

| Fuente | Datos externos que necesita (ninguna usa sensor en la finca) | Cómo se obtiene |
|---|---|---|
| Open-Meteo sin corregir | Open-Meteo | ET0 FAO de Open-Meteo (producto `archive`) en el punto |
| Estación más cercana | SiAR del día (una estación) | PM del mismo día de la estación de entrenamiento más próxima; si no tiene el dato, la siguiente (384 sustituciones) |
| IDW de la red | SiAR del día (la red) | PM del mismo día de las estaciones de entrenamiento con dato, ponderada por el inverso del cuadrado de la distancia |
| Open-Meteo × coeficiente mensual | Open-Meteo y coeficientes calculados con el histórico SiAR | ET0 de Open-Meteo × 12 coeficientes (mínimos cuadrados por el origen), media de los de las estaciones de entrenamiento |
| PM con viento corregido | Open-Meteo y cocientes calculados con el histórico SiAR | PM con las variables de Open-Meteo y su viento a 10 m × un cociente mensual de viento (Σ viento SiAR / Σ viento de Open-Meteo a 10 m en 2004–2019, días con los dos datos, por estación y mes), media de los de las estaciones de entrenamiento |
| Open-Meteo + Ridge | Open-Meteo y modelo entrenado con SiAR | Regresión lineal con las mismas 13 entradas que HGB |
| **Open-Meteo + HGB** | Open-Meteo y modelo entrenado con SiAR | *HistGradientBoosting* con 13 entradas: 9 variables diarias de Open-Meteo (ET0, temperaturas máxima y mínima, radiación, viento medio y máximo, humedad media, máxima y mínima), seno y coseno del día del año, radiación extraterrestre y altitud |
| Media HGB + IDW | Open-Meteo, modelo y SiAR del día (la red) | 0,5 × HGB + 0,5 × IDW |

*Como control post hoc (estudio 08.3) se evalúan dos mezclas sin aprendizaje automático: 0,5 × corrección + 0,5 × IDW, con el viento calibrado o con el coeficiente mensual, sin la estación evaluada; y, como control, con Open-Meteo sin corregir (estudio 08.4).*

Los modelos se ajustaron con scikit-learn 1.9.1 (Pedregosa et al., 2011), NumPy 2.5.3 y pandas 3.0.5, en Python 3.13.18, con unas 42.800–43.600 filas de entrenamiento por partición, 500 iteraciones y sin parada temprana. Los hiperparámetros de HGB (tasa de aprendizaje 0,03 o 0,1; 15 o 31 hojas) se eligieron por validación cruzada dejando fuera cada estación de entrenamiento, sin mirar el periodo de evaluación. Las coordenadas se excluyeron porque, con 8 estaciones de entrenamiento, actúan como identificador de la estación. La altitud tiene el mismo riesgo, y se muestra el resultado sin ella (3.2). La PM con viento corregido no tiene parámetros que ajustar más allá de los 12 cocientes. Se añadió después de ver los resultados, a petición de la revisión externa (post hoc).

Como análisis de sensibilidad se incluyen tres variantes. HGB con un termohigrómetro en la parcela (fuera de la pregunta sin sensor; su hipótesis de 2026, C3, se cumplió con una mejora pequeña, −0,026 mm/día). Tres versiones del coeficiente mensual: el de la estación más cercana, la interpolación de los coeficientes de las vecinas y una regresión mensual con término independiente. Y HGB sin la altitud como entrada.

### 2.3 Validación

**Estación no vista** (principal): para cada estación, el modelo, los coeficientes y la interpolación se calculan solo con las otras 8; la estación evaluada no interviene en ningún año del entrenamiento (validación por bloques espaciales; Roberts et al., 2017). **Isla no vista:** se deja fuera Ibiza con Formentera, o Menorca, de modo que la estación evaluada queda a 93–130 km de la red. **Año nuevo:** los modelos de 2004–2019 se aplican sin reentrenar a 2026.

### 2.4 Métricas

En todo el texto, el error se mide de dos maneras.

- **RMSE diario** (mm/día). Es la métrica prerregistrada. Como umbral de relevancia se fijó en los criterios, antes de los estudios con aprendizaje automático, una diferencia de **0,05 mm/día**, cerca del 1,7 % de la ET0 diaria media (~2,9 mm/día). Una diferencia significativa por debajo del umbral se informa como «significativa pero pequeña». La relevancia solo queda demostrada si todo el IC queda por debajo de −0,05. Es un umbral de exactitud de la ET0 diaria, no del agua de riego: el balance (3.5) muestra que diferencias de ese tamaño no se distinguen en el riego anual.
- **MAE de la suma semanal** (%). Es la escala a la que se programa el riego; las recomendaciones del servicio de asesoramiento al regante del IFAPA, por ejemplo, son semanales y se ajustan con la meteorología de la semana anterior (Ruiz Baena, s. f.). Se calcula sobre semanas completas de lunes a domingo, como MAE del total semanal dividido por el total semanal medio de la referencia en la misma cohorte (× 100); la semana se asigna a la temporada por su jueves. En los IC del porcentaje, el denominador se mantiene fijo (el de la muestra completa). Como el denominador es la media del periodo, el porcentaje de todo el año y el de abril a septiembre no son comparables entre sí, y tampoco 2020–2025 (20,2 mm/semana de media) y 2026 (24,9). Por eso se da también en mm/semana: de abril a septiembre, con una ET0 semanal media de 29,9 mm (2020–2025) y 32,9 mm (2026). Es descriptivo y no estaba prerregistrado en Baleares. La escala acumulada o de varias semanas también se usa al evaluar previsiones de ET0 para el riego (Peddinti, 2026; Gao et al., 2026). Hay 2.719 semanas-estación en 2020–2025 y 353 en 2026. La cifra principal es la de **abril a septiembre**, cuando se riega (1.348 semanas en 2020–2025 y 212 en 2026). Por no estar completas se pierden 89 de 2.808 semanas (3,2 %) en 2020–2025 y 25 de 378 (6,6 %) en 2026; de abril a septiembre, 65 de 1.413 (4,6 %) y 22 de 234 (9,4 %), 11 de ellas en IB10 (11 de sus 26 semanas de riego de 2026). Los contrastes valen para las semanas completas disponibles; no se ha comprobado que las pérdidas sean aleatorias. La tabla S3 da las semanas válidas de cada estación.

Para leer los porcentajes semanales se da el ***skill*** frente a la climatología. Es 1 − MAE de la fuente / MAE de la climatología semanal. La climatología de una semana es 7 × la PM diaria media de esa semana ISO en 2004–2019. Se da con la climatología de la estación de entrenamiento más cercana, la única que tendría una finca sin estación, y con la de la propia estación.

**Riego:** balance diario de la zona radicular FAO-56 (cap. 8) desde el 1 de enero de 2020, con estos supuestos:

- el suelo empieza a capacidad de campo y no hay estrés;
- se aplica el riego neto al alcanzar el agotamiento permisible;
- no hay escorrentía (la lluvia que excede la capacidad percola);
- todas las fuentes usan la misma lluvia, la de la estación (sensibilidad: la de Open-Meteo, que es la que tendría una finca sin pluviómetro).

Se simulan seis cultivos (césped, almendro, olivo, viña, cítricos y tomate) con Kc, fases, profundidad radicular y p de las tablas 11, 12 y 22 de FAO-56 (tabla S1), y dos suelos (agua disponible de 130 y 155 mm/m; tabla 19). El error es e = R_fuente / R_referencia − 1, donde R es el riego neto anual corregido por el cambio de almacenamiento del suelo en el año (equivale a ETc menos lluvia efectiva). La evaluación diaria de la ET0 usa solo días válidos, sin imputar. El balance necesita continuidad: los días sin dato de la estación se rellenan con la estación más cercana, con el mismo valor para todas las fuentes, y se excluyen los años con más de 36 días fuera de la cohorte. Quedan 48 estación-años válidos de 54. Se excluyen IB02 2024 y 2025, IB04 2022, IB05 2022, IB08 2024 e IB10 2025; los seis pierden días entre abril y septiembre, y cuatro en junio-agosto (IB08 2024, 90 de 92). En los 48 válidos se rellena el 0,10 % de los días de ET0 y el 0,01 % de los de lluvia; con los 54, B5.2 pasa de 3 a 4 cultivos y B5.1 falla en el tomate con los dos suelos (sensibilidad). Así, el error no depende de que un riego caiga a un lado u otro del 31 de diciembre. El balance corre seguido de 2020 a 2025, también en los años excluidos, cuyos días sin dato llevan la misma ET0 para todas las fuentes; el almacenamiento al final de un año pasa al siguiente. La excepción es el tomate: cada campaña (15 de abril a 6 de septiembre) empieza a capacidad de campo y no arrastra el balance anterior.

Las hipótesis de riego se fijaron antes del análisis como criterios prácticos; su justificación se explica aquí. Que Open-Meteo sin corregir riegue de más se exigía en **todas** las combinaciones de cultivo y suelo, porque el mensaje que se quería sostener es general. Y 5 puntos de e son la menor diferencia de riego con relevancia práctica.

### 2.5 Estadística y criterios previos

Las diferencias entre fuentes se calculan sobre los mismos días o semanas; el RMSE se calcula con todas las filas juntas antes de la raíz. Se dan dos IC del 95 %:

- **Con la estación como unidad:** *jackknife* dejando fuera cada estación (Δ ± t₀,₉₇₅;₈ × EE). Quita sus filas de evaluación, sin reentrenar. Es la **referencia para generalizar a puntos sin estación**: en una simulación de cobertura con 9 estaciones (auditoría estadística del proyecto, encargo 8), cubre en torno al 95 %, y el de bloques solo el 60–65 %.
- **Por bloques:** *bootstrap* percentil, 2.000 réplicas, de bloques estación-año (2020–2025) o estación-mes (2026), sacados con reemplazo de una bolsa común, sin estratificar por estación. Describe la variación entre años (o meses, en 2026) dentro de estas 9 estaciones. Con un solo año, los bloques de 2026 no recogen variación entre años.

Las hipótesis se prerregistraron con el IC por bloques y sus veredictos se dan con él; el texto dice en cada caso si se sostienen con la estación como unidad. Con 9 estaciones el *jackknife* es limitado, y con un solo año común a todas (2026) ningún método garantiza la cobertura. El *bootstrap* de estaciones, que con tan pocos conglomerados sale estrecho, se da en el material de los estudios 08–08.3 como comprobación. La prueba de signos responde a otra pregunta (en cuántos sitios gana A), no es un intervalo.

Las hipótesis, las métricas y la regla de decisión de cada estudio se fijaron por escrito, y se versionaron en el repositorio, antes de cada análisis. Hay que tener en cuenta dos cosas. Una prueba exploratoria anterior al diseño (entrenamiento hasta 2022, prueba en 2023–2025) ya había usado datos del periodo de evaluación. Y el periodo 2020–2025 se había usado antes en el proyecto, así que **solo 2026 es un periodo realmente nuevo, y solo son confirmatorias las hipótesis fijadas para 2026** (estudio 03.5, criterios del 30 de noviembre): que la media tiene menos error que HGB (C1) y que la IDW (C2). El aviso de estabilidad (C4) solo informaba del cambio de RMSE, sin veredicto propio, y no evaluaba la estabilidad del sesgo.

Los hiperparámetros se eligieron sin mirar el periodo de evaluación, pero la media como candidata se eligió a la vista de los resultados de 2020–2025. Los criterios de 2026 (estudio 03.5) se fecharon el 30 de noviembre de 2026, ya terminado octubre; los datos brutos de SiAR de enero-octubre de 2026, con la EtPMon que publica SiAR, entraron en el repositorio del proyecto el 16 de noviembre por la sincronización automática. Según el historial de git, la PM de 2026 (22:20 UTC), los datos de Open-Meteo de 2026 (22:26) y las predicciones (22:35) se incorporaron al historial después de los criterios (21:58 UTC). El historial acredita el orden en que se guardaron, no la hora del cálculo local ni lo que pudiera consultarse sin guardarse (informe técnico, 3.7.4): es una comprobación temporal retrospectiva con criterios registrados antes de los resultados versionados. Con 9 estaciones y periodos compartidos, el *jackknife* por estación mide la influencia de cada sitio en el resultado agregado (quita sus filas de evaluación, sin reentrenar), no su retirada de la red. Las pruebas posteriores al 03.5 ya no disponen de un 2026 intacto.

**La confirmación en ventanas nuevas (noviembre de 2026 a abril de 2027, estudio 03.5.1) está prerregistrada y se incorporará antes del texto final, informada aparte de enero-octubre de 2026.**

La métrica semanal, los IC por estación, las comparaciones con la corrección física, las mezclas sencillas con la IDW y la mezcla con Open-Meteo sin corregir, el peso igual por estación, la sensibilidad de C1 y C2, el sesgo por ventana, la matriz de ET0 y lluvia, el *skill*<!-- 09 -->, el viento de AEMET<!-- /09 --> y las demás comprobaciones de robustez se calcularon después de ver los resultados. Se presentan como descriptivos, sin corrección por multiplicidad. Todos los resultados, también los negativos, y el código están en el informe técnico (Iglesias Franco, 2026).

## 3. Resultados

### 3.1 El sesgo de Open-Meteo y el viento

En 2020–2025, la ET0 de Open-Meteo sobreestima la de SiAR en las 9 estaciones y en los 12 meses: RMSE diario 0,752 mm/día y sesgo +0,542 mm/día. La tabla 1a separa la fórmula de la corrección del viento.

**Tabla 1a.** ET0 de rejilla frente a la PM de SiAR, 2020–2025.

| Fuente | RMSE diario (mm/día) | Sesgo (mm/día) |
|---|---|---|
| ET0 nativa de Open-Meteo | 0,752 [0,704; 0,801] | +0,542 [+0,484; +0,600] |
| PM con todas las entradas de Open-Meteo, viento pasado de 10 a 2 m con 0,748 (estudio 01) | 0,737 [0,688; 0,787] | +0,521 [+0,462; +0,579] |
| PM de SiAR con solo el viento de Open-Meteo (estudio 01) | 0,658 [0,599; 0,714] | +0,509 [+0,455; +0,565] |
| PM con las entradas de Open-Meteo y el viento calibrado con las otras 8 estaciones (estudio 08.1) | 0,463 [0,426; 0,497] | +0,128 [+0,068; +0,188] |

*Las cuatro filas usan los mismos 19.251 días (estudios 01 y 08.1), así que las diferencias son pareadas; IC 95 % por bootstrap de bloques estación-año.*

Calcular la PM con las variables de la rejilla da casi lo mismo que la ET0 nativa (−0,015 [−0,026; −0,004]; *jackknife* por estación [−0,038; +0,008]): la fórmula explica poco del error, aunque una diferencia pequeña de RMSE no descarta efectos que se compensen. Sustituir solo el viento ya da +0,509 de sesgo, así que el viento es la mayor contribución. Calibrar el viento baja el RMSE −0,274 [−0,299; −0,249] respecto a la PM con todas las entradas de la rejilla (*jackknife* [−0,340; −0,208]), en las 9 estaciones. Además, la temperatura de la rejilla tiene un rango diurno 5 °C más estrecho; su efecto en el error no se ha aislado. A 2 m, la rejilla da 2,60 m/s de viento medio frente a 1,25 m/s medidos en SiAR (estudio 01). <!-- 09 -->Cuánto de esa diferencia es de Open-Meteo y cuánto de SiAR se compara, de forma descriptiva, con AEMET en 3.6.<!-- /09 -->

**Corrección física.** Si en la PM con las entradas de Open-Meteo solo se calibra el viento con un cociente mensual SiAR/Open-Meteo, el sesgo baja de +0,521 a +0,128 mm/día (un 75 % menos) y el RMSE de 0,737 a 0,463 mm/día. No usa el factor 0,748, pero sigue suponiendo que el anemómetro de SiAR está a 2 m, porque el viento corregido entra en la PM como viento a 2 m. Queda un sesgo de +0,128 que esta prueba no atribuye: las sustituciones de una en una no son aditivas (viento +0,509, radiación +0,147, temperatura −0,049 y humedad −0,010, frente a +0,521 al sustituir todo; estudio 01). De esta comparación tampoco se deduce qué aprende HGB.

### 3.2 Error diario

**Tabla 1.** Error por fuente en la estación no usada para entrenar. La tabla S2 da el MAE y el sesgo semanales de todo el año y el resto de variantes.

| Fuente | RMSE diario 2020–2025 (mm/día) | RMSE diario 2026 (mm/día) | MAE semanal abr–sep 2020–2025 | MAE semanal abr–sep 2026 |
|---|---|---|---|---|
| Open-Meteo sin corregir | 0,752 | 0,638 | 12,4 % | 7,7 % |
| Estación más cercana | 0,484 | 0,522 | 8,3 % | 7,4 % |
| IDW de la red | 0,434 | 0,457 | 7,2 % | 6,3 % |
| Open-Meteo × coeficiente mensual | 0,483 | 0,503 | 7,8 % | 7,8 % |
| PM con viento corregido | 0,463 | 0,455 | 7,7 % | 6,3 % |
| Open-Meteo + Ridge | 0,484 | 0,491 | 8,1 % | 7,2 % |
| Open-Meteo + HGB | 0,433 | 0,439 | 7,0 % [6,1; 8,0] | 6,1 % [5,4; 6,9] |
| Media HGB + IDW | 0,377 | 0,388 | 6,2 % | 5,3 % |

*En mm/semana, de abril a septiembre (2020–2025 → 2026; entre corchetes, IC 95 % *jackknife* por estación): media 1,9 [1,2; 2,5] → 1,7 [1,2; 2,3]; HGB 2,1 [1,4; 2,8] → 2,0 [1,5; 2,5]; IDW 2,2 → 2,1; corrección física 2,3 → 2,1; coeficiente mensual 2,3 → 2,6; Ridge 2,4 → 2,4; estación más cercana 2,5 → 2,4; Open-Meteo sin corregir 3,7 → 2,6. En temporada de riego, la media falla unos 2 mm por semana sobre una ET0 de unos 30 mm. n: 19.251 días y 1.348 semanas de abril a septiembre (2020–2025); 2.664 días y 212 semanas de abril a septiembre (2026). En la tabla, IC del 95 % por bloques; los demás, en el material del estudio 08.1. Las diferencias se calculan antes de redondear, así que pueden no coincidir en la última cifra con la resta de los valores impresos. Con la estación como unidad, el MAE de abril a septiembre de HGB en 2020–2025 es de 7,0 % [4,7; 9,3] (jackknife). Diferencias pareadas, en mm/semana de abril a septiembre (IC 95 % por bloques; IC 95 % *jackknife*): media − HGB −0,23 [−0,39; −0,08] / [−0,60; +0,14] en 2020–2025 y −0,27 [−0,51; −0,05] / [−0,71; +0,17] en 2026; media − IDW −0,30 [−0,48; −0,11] / [−0,71; +0,12] y −0,33 [−0,51; −0,14] / [−0,64; −0,01]. La media reduce el error semanal en 0,2–0,3 mm, cerca del 1 % de la ET0 de la semana; con la estación como unidad solo se sostiene frente a la IDW en 2026 (post hoc, estudio 08.3).*

**Tabla 2.** Diferencias de RMSE diario A − B (mm/día; negativo: A tiene menos error), con tres IC del 95 %: por bloques (estación-año en 2020–2025, estación-mes en 2026), por *bootstrap* de las 9 estaciones (percentiles) y por *jackknife* de estación (t con 8 grados de libertad).

| A − B | Periodo | Δ | IC bloques | IC *bootstrap* por estación | IC *jackknife* | Gana A |
|---|---|---|---|---|---|---|
| **Media − HGB** | 2020–25 | −0,056 | [−0,070; −0,042] | [−0,081; −0,028] | [−0,090; −0,022] | 8 de 9 |
| | 2026 | **−0,052** | **[−0,072; −0,032]** | [−0,079; −0,019] | [−0,089; −0,014] | 8 de 9 |
| **Media − IDW** | 2026 | **−0,069** | **[−0,093; −0,046]** | [−0,104; −0,035] | [−0,114; −0,024] | 8 de 9 |
| **H1:** HGB − coeficiente mensual | 2020–25 | **−0,0498** | **[−0,069; −0,029]** | [−0,088; −0,005] | [−0,101; +0,002] | 7 de 9 |
| | 2026 | −0,064 | [−0,089; −0,039] | [−0,093; −0,029] | [−0,104; −0,024] | 8 de 9 |
| **H2:** HGB − estación más cercana | 2020–25 | **−0,051** | **[−0,084; −0,018]** | [−0,100; −0,002] | [−0,115; +0,013] | 7 de 9 |
| | 2026 | −0,083 | [−0,127; −0,036] | [−0,143; −0,031] | [−0,155; −0,011] | 8 de 9 |
| HGB − PM con viento corregido | 2020–25 | −0,030 | [−0,064; +0,003] | [−0,105; +0,043] | [−0,128; +0,068] | 4 de 9 |
| | 2026 | −0,016 | [−0,050; +0,019] | [−0,076; +0,044] | [−0,092; +0,060] | 4 de 9 |
| HGB − IDW | 2020–25 | −0,002 | [−0,030; +0,026] | [−0,050; +0,047] | [−0,062; +0,059] | 4 de 9 |
| | 2026 | −0,017 | [−0,057; +0,024] | [−0,074; +0,023] | [−0,084; +0,049] | 3 de 9 |
| HGB − Ridge | 2020–25 | −0,051 | [−0,070; −0,032] | [−0,091; −0,012] | [−0,101; −0,002] | 6 de 9 |
| | 2026 | −0,052 | [−0,078; −0,023] | [−0,099; +0,003] | [−0,116; +0,013] | 6 de 9 |

*Arriba, la pregunta confirmatoria (C1 y C2, 2026); la media supera a HGB en 8 de 9 estaciones (no en IB08) y a la IDW en 8 de 9 (no en IB02), así que a las dos a la vez en 7 de 9. En negrita, las hipótesis prerregistradas con su IC prerregistrado: H1 y H2 en 2020–2025, y la media frente a HGB (C1) y frente a la IDW (C2) en 2026. Todo lo demás es descriptivo. Prueba de signos bilateral, bajo un supuesto de independencia discutible aquí: 7 de 9, p = 0,18; 8 de 9, p = 0,04. Con la media, la conclusión exige C1 y C2 a la vez (prueba de intersección-unión), así que no requiere corrección por multiplicidad; las demás filas son exploratorias.*

**HGB frente al coeficiente mensual y la estación más cercana (H1, H2).** HGB tiene menos error que los dos, con su IC prerregistrado, pero ninguna de las dos diferencias demuestra relevancia práctica. **H1 (−0,0498) se queda 0,0002 mm/día por debajo del umbral de 0,05, y se informa como significativa pero pequeña.** Esa posición respecto al umbral depende del software: en una réplica independiente, las versiones de este trabajo dan las mismas predicciones, y un entorno con scikit-learn 1.8.0 (y otras versiones de NumPy, pandas y SciPy) da −0,0523, al otro lado del umbral. Ese valor no sustituye al publicado, y la conclusión no cambia: con los dos entornos, el IC por bloques excluye el 0 y el *jackknife* lo incluye. H2 (−0,051) lo supera por 0,001. En ninguna queda el IC entero por debajo de −0,05. En 2020–2025, con la estación como unidad, el *jackknife* incluye el 0 (H1 [−0,101; +0,002]; H2 [−0,115; +0,013]): para puntos sin estación, la ventaja de HGB queda abierta. **En 2026, las dos diferencias son mayores (−0,064 y −0,083) y el *jackknife* excluye el 0** ([−0,104; −0,024] y [−0,155; −0,011]), con HGB mejor en 8 de 9 estaciones; los IC siguen incluyendo mejoras inferiores a 0,05 mm/día (comparación exploratoria). En el MAE semanal de 2026, en cambio, el *jackknife* llega a +0,1 puntos.

**La corrección sencilla consigue casi lo mismo que el modelo.** La PM con el viento corregido tiene 0,463 mm/día, frente a 0,752 de la ET0 nativa de Open-Meteo y 0,737 de la PM con sus entradas sin calibrar. HGB solo le saca −0,030 mm/día en 2020–2025 y −0,016 en 2026, por debajo del umbral y con el IC cruzando el 0 en todas las versiones. No se detectó una diferencia concluyente: los IC por estación admiten diferencias mayores que 0,05 mm/día en los dos sentidos. HGB es mejor en solo 4 de 9 estaciones, y su ventaja sale de dos: en IB08 e IB10, la corrección física tiene 0,21 y 0,20 mm/día más de error que HGB. Entre la corrección física y el coeficiente mensual tampoco hay diferencia concluyente (−0,020 [−0,051; +0,007]). Ridge, con las mismas entradas que HGB, da 0,484, frente a 0,483 del coeficiente mensual. HGB − Ridge se sostiene con los tres IC en 2020–2025, pero no en 2026 (*bootstrap* por estación hasta +0,003).

**La media de HGB e IDW** confirma en 2026 sus dos hipótesis: tiene menos error que HGB (C1, −0,052 [−0,072; −0,032]) y que la IDW (C2, −0,069 [−0,093; −0,046]), cada una en 8 de 9 estaciones. Las dos estimaciones cumplen la regla de interés práctico del protocolo 03.5, que solo pedía una estimación puntual de al menos 0,05 mm/día. Con el criterio más exigente de esta comunicación, todo el IC por debajo de −0,05, los dos IC cruzan el umbral. Las dos se sostienen además con la estación como unidad (*jackknife*: C1 [−0,089; −0,014]; C2 [−0,114; −0,024]), y frente a HGB también en 2020–2025. Con un solo año, esa confirmación queda condicionada a 2026; el segundo año lo aportará el estudio 03.5.1. Entre HGB y la IDW del mismo día no se detectó una diferencia concluyente en ninguno de los dos periodos. El resultado se mantiene con peso igual por estación (C1 −0,053 [−0,071; −0,034]; C2 −0,067 [−0,085; −0,044]), sin IB08, sin IB10, sin las dos (−0,064 [−0,084; −0,046] y −0,046 [−0,066; −0,028]) y dejando fuera cualquiera de los diez meses (C1 de −0,044 a −0,060; C2 de −0,059 a −0,076), siempre con el IC por debajo de 0; la estimación de C1 baja de 0,05 en 5 de esas 14 variantes, y la de C2 en 1 (análisis post hoc). Son sensibilidades solapadas sobre predicciones fijas: no equivalen a reentrenar con otra red.

**Mezclas sin aprendizaje automático (control exploratorio, post hoc).** Con el mismo peso de la IDW, sustituir HGB por una corrección sencilla sube algo el error: la mezcla con el viento calibrado tiene +0,026 mm/día más que la media con HGB en 2020–2025 y +0,022 en 2026; la mezcla con el coeficiente mensual, +0,027 y +0,026. Con IC por bloques, las cuatro diferencias excluyen el 0 y sus IC del 90 % caben en ±0,05 mm/día. Con la estación como unidad, ninguna excluye el 0, y el TOST (IC 90 % *jackknife*) solo demuestra equivalencia en un caso: coeficiente mensual + IDW en 2020–2025, [+0,0040; +0,0497]. En los otros tres, el extremo superior pasa de 0,05: +0,0712 (viento, 2020–2025), +0,0552 (viento, 2026) y +0,0503 (coeficiente, 2026). Las dos mezclas conservan parte de la mejora frente a la IDW sola (2026: −0,047 y −0,043, frente a −0,069 de la media con HGB), con IC por bloques por debajo de 0 pero *jackknife* que llega a +0,0004 y +0,011. Sin las filas de evaluación de IB08 e IB10 (comprobación exploratoria), la mezcla con el viento calibrado da lo mismo que la media con HGB (−0,005 [−0,019; +0,008] en 2020–2025 y 0,000 [−0,013; +0,012] en 2026); con el coeficiente mensual queda +0,017 en 2026. Para separar cuánto aporta corregir antes de promediar se evaluó también la media de la IDW con Open-Meteo sin corregir (estudio 08.4). Su RMSE es de 0,502 mm/día en 2020–2025 y 0,468 en 2026, mayor que el de las dos mezclas corregidas (de +0,054 a +0,099 mm/día, con los cuatro IC por bloques por encima de 0) y no menor que el de la IDW sola (0,434 y 0,457). Con la estación como unidad, sin embargo, no hay diferencia concluyente: solo una de las cuatro comparaciones con las mezclas corregidas excluye el 0 (viento calibrado, 2020–2025, [+0,0312; +0,1660]). El resultado depende del sitio: en 2020–2025, la mezcla sin corregir gana en IB02, IB03 e IB11, donde el sesgo negativo de la IDW compensa el positivo de Open-Meteo, y pierde en las otras seis. No se ha simulado el balance de riego de las mezclas.

**Robustez** (análisis hechos después de ver los resultados):

- **Sin IB01**, la estación más alta (120 m) y cuya vecina está en otra isla, la ventaja sobre la estación más cercana baja a −0,032 [−0,063; −0,001] mm/día. La ventaja sobre el coeficiente mensual se mantiene (−0,053 [−0,073; −0,032]).
- **Sin la altitud como entrada**, HGB empeora +0,026 [+0,008; +0,044] mm/día. Sigue ganando al coeficiente mensual (−0,024 [−0,039; −0,010]), pero ya no a la estación más cercana (−0,025 [−0,057; +0,003]) y pierde frente a la IDW (+0,024 [+0,006; +0,042]). Quitar la altitud mejora 6 de las 9 estaciones, pero empeora mucho IB08 (+0,136) e IB10 (+0,101), y eso decide el global. Con 8 estaciones de entrenamiento, el árbol puede usar la altitud para reconocer el sitio. Parte de la ventaja de HGB es, por tanto, un efecto de vecindad, no una corrección física, y no tiene por qué repetirse en otra región.
- **Otras correcciones mensuales sin la red del día:**
  - El coeficiente de la estación más cercana da 0,507 mm/día.
  - La interpolación de los coeficientes de las vecinas da 0,497, peor que el coeficiente medio (+0,014 [+0,008; +0,020]).
  - Una regresión mensual con término independiente da 0,481, igual que el coeficiente.
  - HGB gana a la interpolación y a la regresión por 0,064 y 0,048 mm/día, con IC por estación por encima de 0. La excepción es la regresión en 2020–2025 con el *jackknife*, que llega a −0,003.
  - En 2026, la interpolación y la regresión dan 0,493 y 0,503 mm/día.
- **Por estación** (figura 1), la IDW tiene menos error que HGB en IB03, IB04, IB05, IB06 e IB11, y HGB menos que la IDW en IB01, IB02, IB08 e IB10. La fuente con menos error es la media en 5 estaciones; la IDW solo en IB04; el coeficiente mensual en IB05; HGB en IB08; y la corrección física en IB11, Formentera, donde HGB tiene su error mayor (0,517 frente a 0,630 mm/día).
- **Con la red del día anterior** (prueba O3 del 03.5), la media da 0,526 mm/día en 2026: +0,139 frente a la media con la red del día y +0,087 frente a HGB solo. Con la red del día anterior la media pierde su ventaja; las demás opciones de disponibilidad no se han probado.
- **Con los datos operativos del mismo día** (`historical_forecast`), HGB empeora +0,023 [+0,002; +0,042] mm/día en 2026 (de 0,439 a 0,462). El modelo se entrenó con el archivo histórico y se aplicó a la salida operativa, que encadena las primeras horas de sucesivas ejecuciones; no equivale a una emisión única disponible a una hora de decisión.
- **Cambio de modelo en Open-Meteo:** según su documentación, la selección automática combina IFS, ERA5 y ERA5-Land, con más peso del IFS en los años recientes; no hay metadatos de la transición por variable. Entrenado solo con 2017–2019, HGB da 0,450 mm/día frente a 0,433 (+0,017, IC 95 % [+0,007; +0,027]), equivalente por TOST ±0,05 (IC 90 % [+0,009; +0,025]). En 2026 da +0,032, con IC 95 % [+0,014; +0,052] e IC 90 % [+0,016; +0,048]; el TOST usa el de 90 %, así que también es equivalente. La prueba mezcla la homogeneidad del periodo con tener 5 veces menos datos.
- **Estabilidad del sesgo.** El sesgo diario de HGB por año fue de +0,01, +0,05, +0,02, +0,01, +0,10 y +0,05 mm/día en 2020–2025, y **de −0,07 en 2026**: cambia de signo. En 7 de las 9 estaciones salta más de 0,1 mm/día entre años consecutivos en algún momento. Hay cambios de ciclo del IFS de ECMWF en el periodo (47r1, 2020; 47r2 y 47r3, 2021; 48r1, 2023; 49r1, 2024; 50r1, mayo de 2026; ECMWF, 2026), pero el análisis es solo descriptivo y no permite atribuirles nada. En la misma ventana de enero-octubre, el sesgo de HGB fue de +0,02 a +0,12 mm/día en 2020–2025 y de −0,07 en 2026, fuera de ese rango en el conjunto y, por debajo, en 6 de las 9 estaciones (lo que no implica que cambie de signo en las seis). Un valor fuera del rango de seis años no demuestra por sí solo una ruptura. El de la mezcla con el viento calibrado sigue positivo (+0,087 en 2020–2025 y +0,018 en 2026).

![Figura 1](figuras/figura_1_rmse_por_estacion.png)

*Figura 1. RMSE diario por estación (2020–2025) de las seis fuentes principales, en la estación no usada para entrenar (2.017–2.192 días por estación). En la figura, la IDW tiene menos error que HGB en cinco estaciones, y la media es la mejor de las seis fuentes dibujadas en cinco. Las estaciones están ordenadas por la distancia desde cada estación evaluada a la estación de entrenamiento más próxima, indicada en la etiqueta. Cada marcador es una fuente, con un desplazamiento vertical fijo para que no se tapen los valores iguales. La barra gris es el rango de RMSE entre las seis fuentes, no un intervalo de confianza. Open-Meteo sin corregir no se dibuja para no comprimir la escala (tabla 1).*

### 3.3 Error semanal (descriptivo)

**Tabla 3.** Diferencias de MAE semanal A − B, periodo completo disponible (puntos de %), con IC del 95 % por bloques.

| A − B | 2020–2025 | 2026 |
|---|---|---|
| HGB − Open-Meteo sin corregir | −12,4 [−14,1; −10,8] | −5,1 [−6,9; −3,3] |
| HGB − estación más cercana | −2,4 [−3,4; −1,5] | −1,7 [−2,7; −0,5] |
| HGB − coeficiente mensual | −1,1 [−1,9; −0,4] | −1,6 [−2,4; −0,7] |
| HGB − PM con viento corregido | −1,3 [−2,5; −0,2] | −0,3 [−1,2; +0,6] |
| HGB − IDW | −1,2 [−2,1; −0,4] | −0,5 [−1,5; +0,4] |
| HGB − Ridge | −2,1 [−3,0; −1,3] | −1,3 [−2,2; −0,5] |
| Media − HGB | −0,5 [−0,9; −0,01] | −0,8 [−1,4; −0,3] |

En todo el año, el MAE semanal es del 7,9 % con HGB, el 9,0 % con el coeficiente mensual, el 9,1 % con la IDW, el 9,2 % con la corrección física y el 10,4 % con la estación más cercana (tabla S2). De abril a septiembre baja y las diferencias se estrechan (tabla 1). En verano, la IDW iguala o mejora a HGB (6,6 frente a 6,8 %). Con la estación como unidad, tampoco en la semana hay diferencia concluyente entre HGB y la corrección física (−1,3; *jackknife* [−4,5; +1,9]), y Media − HGB incluye el 0. Que 2026 salga mejor no se debe a su calendario: con la mezcla de meses de 2020–2025 da lo mismo. No todas las fuentes mejoran: de abril a septiembre, la estación más cercana pasa de 2,5 a 2,4 mm/semana y el coeficiente mensual sube de 2,3 a 2,6.

**Mezclas sencillas en la semana (post hoc, estudio 08.4).** En la semana, las dos mezclas sencillas son equivalentes entre sí con un margen de ±5 puntos: la diferencia (viento calibrado menos coeficiente mensual) es de +0,17 puntos en 2020–2025 (IC 90 % *jackknife* [−0,96; +1,30]) y de −0,26 en 2026 ([−0,85; +0,33]); de abril a septiembre, de +0,07 ([−1,05; +1,19]) y −0,37 ([−0,94; +0,19]). El margen es ancho para errores del 6–9 %, pero los IC caben en ±1,3 puntos. No dice nada de cada mezcla frente a la media con HGB (3.2).

**Mismo peso por estación (post hoc, estudio 08.4).** Como las semanas perdidas se reparten de forma desigual (tabla S3), se repitió la comparación de abril a septiembre con el mismo peso por estación. El resultado no cambia (IC 95 % *jackknife*): media − HGB, −0,21 mm/semana [−0,59; +0,16] en 2020–2025 y −0,29 [−0,72; +0,15] en 2026; media − IDW, −0,31 [−0,72; +0,11] y −0,36 [−0,68; −0,03].

***Skill* frente a la climatología.** Repetir para cada semana la ET0 media de esa semana en 2004–2019 ya da un error del 11,6 % con la climatología de la propia estación, y del 14,0 % con la de la estación más cercana, que es la que tendría una finca sin estación. Frente a esta última, el *skill* es de 0,44 para HGB, 0,47 para la media, 0,36 para el coeficiente mensual, 0,35 para la IDW, 0,34 para la corrección física y 0,26 para la estación más cercana. Open-Meteo sin corregir es peor que la climatología (−0,44). De abril a septiembre, el *skill* de HGB frente a la climatología de la estación más cercana es de 0,39.

En HGB, el 37 % de la suma de cuadrados del error semanal es el sesgo medio de cada estación, el 12 % su variación por temporada y el 51 % un residuo semana a semana. En la IDW, el sesgo por estación pesa más (52 %, 8 % y 40 %). Lo que HGB gana a la IDW en la semana viene de ese sesgo por estación; en el residuo, la IDW es algo mejor.

### 3.4 Dejando fuera una isla (indicio)

Dejando fuera una isla entera (3 estaciones), HGB tiene un RMSE diario de 0,509 mm/día en Ibiza, frente a 0,745 de la estación más cercana y 0,612 de la IDW, y de 0,458 en Menorca, frente a 0,561 y 0,568 (IC por debajo de 0). Con tres estaciones y ningún punto entre 32 y 93 km es solo un indicio, y la distancia está mezclada con la identidad del sitio: IB01 está por encima del rango de altitud del entrenamiento e IB08 es donde Open-Meteo tiene más sesgo. Media − HGB va en sentidos opuestos en los dos grupos de islas: en Ibiza y Formentera, −0,004 en 2020–2025 y −0,045 [−0,075; −0,010] en 2026; en Menorca (IB08, que es a la vez la isla y la estación), +0,015 y +0,054 [+0,023; +0,083]. No permite fijar una regla de distancia.

### 3.5 Agua de riego

Con la ET0 de Open-Meteo sin corregir, la necesidad neta simulada sale mayor en todos los cultivos: el sesgo con signo (media de e por estación-año) va de +10,2 % en el tomate a +29,2 % en los cítricos (suelo franco-arenoso; riego neto de referencia de 315 a 641 mm/año según el cultivo). Con las demás fuentes, el sesgo del riego anual queda entre −0,3 y +4,1 % (con HGB, entre +1,2 y +2,5 %). La excepción es la corrección física, que da una necesidad algo mayor (+4,0 a +6,7 %), en línea con su sesgo diario de +0,128 mm/día. Las dos mezclas sencillas (3.2) no se simularon en el balance.

**Tabla 4.** Error del riego anual por estación-año (|e|, %), suelo franco-arenoso, 48 estación-años (descriptivo): media y, para HGB, percentil 90.

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| Open-Meteo sin corregir | 23,4 | 16,7 | 23,4 | 20,6 | 29,9 | 12,6 |
| Estación más cercana | 12,4 | 10,8 | 13,3 | 11,5 | 14,4 | 8,4 |
| IDW de la red | 10,9 | 9,9 | 11,9 | 9,8 | 12,3 | 6,9 |
| Open-Meteo × coeficiente mensual | 9,5 | 7,9 | 11,2 | 8,9 | 10,9 | 7,5 |
| PM con viento corregido | 10,3 | 9,3 | 11,3 | 8,5 | 11,8 | 7,9 |
| Open-Meteo + HGB | 7,8 | 6,9 | 9,1 | 8,4 | 9,1 | 6,3 |
| Media HGB + IDW | 8,2 | 7,6 | 9,4 | 7,8 | 8,9 | 5,7 |
| *HGB, percentil 90* | *16,5* | *14,9* | *26,3* | *24,1* | *24,6* | *15,4* |

HGB tiene la media más baja en los seis cultivos entre las fuentes que no usan la red del día. Pero con IC solo gana con claridad a Open-Meteo sin corregir (los 6 cultivos) y a la estación más cercana (4 de 6; no en viña ni tomate). **Frente al coeficiente mensual no hay diferencia significativa en ningún cultivo.** Frente a la IDW la hay en 3 (césped, almendro y cítricos). Entre la media y HGB no hay diferencia concluyente en ningún cultivo. Frente a la corrección física, HGB tiene entre 0,2 y 2,8 puntos menos de error. Solo es significativo por bloques en el césped (−2,5 [−4,9; −0,04]), y con el IC por estación incluye el 0 en los 6 cultivos. En el suelo franco-arcilloso, el error medio de las fuentes distintas de Open-Meteo sin corregir va del 6 % (media, tomate) al 21 % (estación más cercana, olivo); con HGB, del 6 al 10 %.

**Sensibilidad a la lluvia.** Con la lluvia de Open-Meteo, que es la que tendría una finca sin pluviómetro, frente al balance de referencia con la lluvia de SiAR, las fuentes de ET0 corregidas pasan a dar una necesidad neta simulada menor (−2 a −12 %), y Open-Meteo sin corregir queda en +5 a +17 %, porque sus dos errores se compensan en parte. La lluvia de Open-Meteo cae repartida en más días con poca cantidad, y en el balance casi toda cuenta como útil. Con ella, HGB sigue teniendo menos error por finca que la IDW (7–15 % frente a 9–19 %), y el error por finca crece con las dos fuentes (estudio 05). En el césped (Kc constante de 0,85 todo el año; franco-arenoso, 48 estación-años, frente a ET0 y lluvia de SiAR), cambiar solo la ET0 por la de HGB da un error absoluto de 50 mm/año [39; 61] y cambiar solo la lluvia, de 60 [48; 71]; con las dos, 63 [50; 76], porque en 33 de 48 estación-años van en sentidos opuestos (la interacción, media de su valor absoluto por estación-año, es de 26 mm). En este ejemplo, el sesgo con signo viene sobre todo de la lluvia (−50 mm/año [−64; −35] solo con la lluvia, +8 [−10; +25] solo con la ET0 y −46 con las dos). No se puede decir que la lluvia pese más que la ET0 en general: en el césped la diferencia es +10 mm [−8; +26]; con IC por bloques pesa más en almendro, olivo y cítricos, y con el *jackknife*, en ninguno de los seis cultivos.

**La finca peor servida importa más que la media.** En 1 de cada 10 estación-años, la necesidad anual simulada con HGB se desvía de la de referencia más de un 15–26 % según el cultivo (percentil 90 del error anual, no del semanal), frente al 24–52 % de Open-Meteo sin corregir. El peor caso es la viña en IB05 en 2024: +84,5 mm (300,0 frente a 215,6; 39,2 %), con un riego más (5 frente a 4), la víspera de 41 mm de lluvia. En suelo franco-arcilloso, el mismo caso da −27 mm (−9,6 %): el máximo depende de un riego discreto. La mediana es pequeña (2–8 %): el error típico es bajo, pero la cola es ancha y se concentra en pocas estación-años.

**Ninguna de las tres hipótesis de riego fijadas de antemano se cumplió:**

- B5.1: que Open-Meteo sin corregir diera un sesgo de la necesidad simulada mayor del +10 %, con el extremo inferior del IC por encima del +5 %, en las 12 combinaciones de cultivo y suelo, falló en una (tomate en suelo franco-arcilloso: +9,996 %).
- B5.2: que HGB tuviera menos error absoluto que la IDW y que la estación más cercana, con los dos IC por debajo de 0, en al menos 4 de los 6 cultivos (suelo franco-arenoso), solo se cumplió en 3.
- B5.3: que las fuentes corregidas del estudio 05 (coeficiente mensual, estación más cercana, IDW, HGB y HGB con termohigrómetro) quedaran a menos de 5 puntos de la mejor en todos los cultivos y suelos falló por la estación más cercana (hasta 10,4 puntos en el olivo arcilloso).

<!-- 09 -->
### 3.6 Apoyo a la interpretación: el viento de SiAR frente a AEMET (estudio 09)

Para separar el error de Open-Meteo del de SiAR se usan 9 pares SiAR–AEMET, a entre 0,2 y 9,7 km, con la velocidad media diaria de AEMET OpenData de 2004 a 2025 (unos 47.600 días). AEMET mide a 10 m según la ficha de la OMM (4 estaciones) o por defecto, y se pasa a 2 m con el factor 0,748 de FAO-56. El entorno regado de cada estación es la fracción regada del SIGPAC de Baleares (FOGAIBA) a 500 m, 1 km y 5 km.

**Viento.** En los días comunes de los 9 pares, el viento medio a 2 m es de 1,25 m/s en SiAR, 2,16 en AEMET y 2,72 en Open-Meteo.

- Open-Meteo da 2,14 veces el viento de SiAR, pero frente a la AEMET vecina el cociente es 1,31 [1,27; 1,35] (mediana de pares). Con el *jackknife* por par, el IC es [0,87; 1,75] e incluye 1; 7 de 9 pares están por encima de 1.
- SiAR registra 0,61 veces el viento de AEMET [0,57; 0,66]. Con el *jackknife* por par, [0,39; 0,83]; 8 de 9 pares están por debajo de 1, y solo IB11 (Formentera) mide como AEMET (1,07).
- En escala logarítmica, y de forma descriptiva, el 64 % de la diferencia entre Open-Meteo y SiAR coincide con lo que SiAR mide por debajo de AEMET y el 36 % con lo que Open-Meteo da por encima. El reparto varía mucho de un par a otro, y AEMET no es una referencia exacta.
- El exceso de Open-Meteo frente a AEMET es de invierno (1,70) y otoño (1,54); en primavera es de 1,27 y **en verano, de 1,05**. SiAR/AEMET apenas cambia con la estación del año (0,59–0,62).
- En los tres aeropuertos, con anemómetros bien expuestos a 10 m, Open-Meteo/AEMET es 0,99 (Ibiza), 1,05 (Menorca) y 0,83 (Palma).

En la temporada de riego, por tanto, la sobreestimación de Open-Meteo frente a SiAR coincide con el viento bajo de las estaciones SiAR; este análisis descriptivo no identifica su origen, ni muestra cuánto aporta el rango diurno estrecho de la rejilla.

**Deriva.** El viento de SiAR baja con los años en 7 de las 9 estaciones (pendiente de Sen, p < 0,05). Las mayores bajadas son las de IB10 (−4,5 %/año), IB08 (−3,6) e IB05 (−2,0). Frente a su AEMET vecina, el cociente deriva más de un 2 %/año en IB10 (−4,9), IB08 (−2,9) e IB04 (−2,1). En esas tres, la referencia no es homogénea en el tiempo; si es por el sensor, por el entorno o por otra causa no se puede saber sin visitarlas. IB08 e IB10 son también las estaciones de las que sale la ventaja de HGB sobre la corrección física (lectura post hoc).

**Entorno regado.** La fracción regada del SIGPAC a 500 m, 1 km y 5 km de cada estación no ordena ni el cociente de viento SiAR/AEMET (ρ de Spearman −0,50, −0,48 y −0,30; p orientativos ≥ 0,17) ni el sesgo de HGB por estación (ρ de +0,20 a +0,33). IB08, la estación más abrigada (0,29 veces el viento de su AEMET), no tiene regadío alrededor. No se ha comprobado la causa del bajo viento de SiAR. Con 9 puntos es ausencia de señal, no prueba de ausencia.

**Cobertura.** De las 19.796 ha regadas de Baleares (SIGPAC, superficie por coeficiente de regadío), el 32 % está a menos de 5 km de una estación SiAR, el 71 % a menos de 10 km y el 95 % a menos de 20 km. Menorca es la excepción: el 27 % está a menos de 10 km y el 28 % a 20–30 km, todo de una sola estación, IB08.
<!-- /09 -->

## 4. Discusión

**¿Qué puede obtenerse sin la red del día?** El sesgo de Open-Meteo frente a SiAR (+18,7 % en la ET0 semanal) se traduce, en el balance simulado, en una necesidad de riego un 10–29 % mayor, con la mayor contribución del viento. <!-- 09 -->Frente a AEMET, de forma descriptiva, Open-Meteo da un 30 % más de viento, y casi nada en verano, mientras que las estaciones SiAR registran un 40 % menos (3.6).<!-- /09 --> Calibrar solo el viento con un cociente mensual baja el RMSE de la PM con las entradas de Open-Meteo de 0,737 a 0,463 mm/día, y no se detectó una diferencia concluyente con HGB, que usa aprendizaje automático y la altitud. El coeficiente mensual, de la misma familia de correcciones sencillas que proponían Paredes et al. (2018) para el ERA-Interim, queda en el mismo nivel. Estos resultados no permiten decir qué aprende HGB.

**Qué ET0 se está aprendiendo.** Todas las correcciones aprenden la ET0 agraria de SiAR. Es la que usa el regante que sigue a SiAR, y por eso es la referencia adecuada para este servicio, pero no conviene presentarla como «la ET0 verdadera». <!-- 09 -->Sus estaciones miden menos viento que las de AEMET cercanas, por causas no identificadas, así que no tiene por qué ser la de un emplazamiento estándar FAO-56, y en tres estaciones deriva con los años (3.6).<!-- /09 -->

**La estación más cercana.** En 2020–2025 tiene el RMSE diario y el error semanal más altos entre las fuentes de la tabla 1 distintas de Open-Meteo sin corregir (empatada con Ridge en RMSE), y en el riego es la única que se aleja más de 5 puntos; en abril-septiembre de 2026 ya no es la peor (7,4 % frente al 7,8 % del coeficiente mensual). En el Júcar también se aleja de la ET0 interpolada (Garcia-Prats et al., 2023).

**¿Qué mejora al combinar?** La media de HGB y la IDW del día es la única fuente cuyas ventajas, fijadas como hipótesis, se confirmaron en un año nuevo: frente a HGB y frente a la IDW, también con la estación como unidad, aunque sin demostrar una mejora de al menos 0,05 mm/día. Es un resultado del conjunto de las 9 estaciones, a 11–93 km de su vecina más próxima: ninguna estación tiene su vecina a menos de 10 km, y los dos grupos de islas apuntan en sentidos opuestos (3.4), así que no permite fijar una regla de distancia. Necesita los datos SiAR del mismo día. El control exploratorio de las mezclas sencillas indica que buena parte de la ventaja viene de combinar una corrección del sesgo con la red: con la IDW y el viento calibrado o el coeficiente mensual, la mejora frente a la IDW se mantiene en parte (−0,047 y −0,043 en 2026). La media con HGB tiene el menor error agregado, pero con la estación como unidad no se distingue de las mezclas sencillas, y tampoco se demuestra la equivalencia salvo en un caso (3.2). Sin corregir la rejilla, la mezcla no mejora a la IDW en la estimación puntual, lo que va en el mismo sentido, pero con nueve estaciones no se demuestra que la corrección previa sea necesaria. No es una descomposición causal.

**HGB no depende de la red del día, pero no es una mejora demostrada.** Su ventaja sobre el coeficiente mensual y la estación más cercana es significativa por bloques en estos 9 sitios. En 2020–2025 no demuestra relevancia ni se sostiene con la estación como unidad. En 2026 los IC por estación excluyen el 0, pero siguen incluyendo mejoras inferiores a 0,05 mm/día. Usa la altitud, que con 8 estaciones de entrenamiento puede actuar como identificador del sitio (en Andalucía y Extremadura lo hizo; véase «Extensión en curso»), y no se detectó una diferencia concluyente con la corrección física ni, en el riego, con el coeficiente mensual. Su valor práctico es que no necesita la red del día ni una estación cerca, y que una corrección análoga, entrenada con previsiones, podría servir para prever la ET0 (Medina y Tian, 2020; Yang et al., 2021). Este trabajo es una reconstrucción retrospectiva: cualquier recomendación operativa, a una hora fija, queda condicionada a las pruebas de disponibilidad y a la evaluación con capturas reales de previsión, en curso.

**El sesgo no es estable.** El sesgo de HGB cambió de signo en 2026, fuera del rango de los seis años anteriores en la misma ventana, y salta más de 0,1 mm/día de un año a otro en 7 de las 9 estaciones. Es un solo año y no se atribuye a nada. Open-Meteo cambia de modelo sin avisar<!-- 09 -->, y la referencia SiAR deriva en algunas estaciones<!-- /09 -->. Un servicio tendría que vigilarlo y probablemente recalibrar; no se ha comprobado que un modelo actualizado mejore al congelado en una ventana posterior.

**¿Cuánto cambia el balance?** Entre las fuentes corregidas, el error del riego anual simulado no distingue la media de HGB, ni HGB del coeficiente mensual, y no se cumplió ninguna de las tres hipótesis de riego. Con la lluvia de Open-Meteo, las fuentes corregidas cambian de signo y dan una necesidad menor; en el césped, con la ET0 de HGB, el sesgo con signo que queda viene sobre todo de la lluvia (3.5), y la lluvia observada importa para un servicio de riego. El balance es una necesidad neta teórica, con dotación completa y parámetros de tabla; no se midieron riegos, drenaje ni rendimiento.

**El error que queda es sobre todo de cada sitio.** Cerca de la mitad del error semanal es sistemático (el sesgo de la estación y su variación por temporada), y la finca peor servida se desvía bastante más que la media. <!-- 09 -->La fracción regada del entorno no lo ordena, y su origen no se ha identificado (3.6).<!-- /09 --> Para una parcela de secano o bien expuesta, el sesgo frente a su ET0 real podría ser distinto.

**Extensión en curso.** El mismo diseño se está aplicando a 127 estaciones SiAR de Andalucía y Extremadura (2020–2025, estación no vista). Allí, la media de HGB e IDW también da el menor error (9,2 % de MAE semanal; RMSE diario 0,544 mm/día), frente al 9,4 % de la IDW. HGB con la altitud como entrada (10,6 %) no mejora al coeficiente mensual (10,1 %). La altitud vuelve a actuar como identificador del sitio y produce fallos sistemáticos en estaciones de altitud parecida. El modelo de Baleares, aplicado sin reentrenar, da un 14,1 %: hay que entrenar con estaciones de la zona. En una segunda lectura del mismo test (06.1), un HGB sin la altitud y entrenado con 2017–2019, elegido solo con 2004–2019, da un 8,8 % y gana al coeficiente mensual (9,8 %), también con la estación como unidad. Mantiene el 8,8 % aunque se escondan las estaciones a menos de 50 o 100 km, mientras la IDW sube al 9,9 y al 10,8 %. Al ser una segunda lectura de datos ya vistos, no es confirmatoria; la confirmación ciega en Castilla-La Mancha y Murcia (estudio 07) está prerregistrada, e incluye la corrección física como brazo propio.

**Licencias.** Los datos de Open-Meteo son CC BY 4.0, pero su API gratuita solo permite uso no comercial; con la misma metodología, ERA5 de Copernicus (Hersbach et al., 2020) quedó a +0,026 mm/día de Open-Meteo con HGB (IC 90 % [+0,005; +0,046]), equivalente con un margen estrecho y peor en 8 de 9 estaciones.

**Limitaciones.**

- **Referencia.** Es una ET0 calculada, no medida, en estaciones de regadío. Los modelos que van bien frente a una ET0 calculada pierden precisión cuando se evalúan con lisímetro (Martí et al., 2015).
- **Viento de SiAR.** La altura de 2 m del anemómetro de SiAR está documentada para la red, no verificada en cada estación. <!-- 09 -->AEMET no es una verdad absoluta: la altura de su anemómetro (10 m) solo está documentada en 4 estaciones, y algunas han cambiado de emplazamiento. La conclusión se apoya en que 8 de 9 pares coinciden y en los aeropuertos. La deriva del viento de SiAR no se puede atribuir al sensor o al entorno sin visitar las estaciones.<!-- /09 --> [PENDIENTE tutor: redacción, por solaparse con trabajos en curso del grupo.]
- **Definición del día.** Se asume que el día de SiAR cubre las 00–24 h en hora oficial, y Open-Meteo se agrega en UTC+1 fijo, así que en verano los dos días pueden desfasarse una hora. Un desfase en el límite del día afectaría a las temperaturas extremas. No se ha medido una sensibilidad de ±1 h: el archivo de Open-Meteo usado no tiene horarias todas las variables.
- **Reanálisis.** Asimila observaciones de superficie, así que «sin estación» no equivale a «sin observaciones cercanas».
- **Emplazamientos.** Son 9 estaciones bajas, costeras y en regadío; los resultados valen para emplazamientos de ese tipo.
- **Estadística.** Con 9 estaciones, la inferencia por estación es limitada. Al generalizar a puntos sin estación, los IC por bloques salen demasiado estrechos (en la simulación de la auditoría estadística cubren el 60–65 %), y con un solo año de confirmación ningún IC garantiza la cobertura. La métrica semanal, la corrección física y las comprobaciones de robustez se añadieron después.

## 5. Conclusiones

1. En las nueve estaciones SiAR de Baleares evaluadas por exclusión espacial, la media de HGB e IDW redujo en enero-octubre de 2026 el RMSE diario frente a HGB en 0,052 mm/día (IC 95 % por bloques [−0,072; −0,032]; por estación [−0,089; −0,014]) y frente a la IDW en 0,069 ([−0,093; −0,046]; [−0,114; −0,024]). Los intervalos admiten mejoras inferiores a 0,05 mm/día. De abril a septiembre de 2026, el error absoluto medio de la suma semanal fue de 1,7 mm con la media, 2,0 con HGB y 2,1 con la IDW. En un control exploratorio, las medias de la IDW con el viento calibrado o con el coeficiente mensual, sin aprendizaje automático, redujeron el RMSE frente a la IDW en 0,047 y 0,043 mm/día; la media con HGB obtuvo el menor error agregado, pero con la estación como unidad no se distingue de ellas. Su utilidad depende de disponer de los datos SiAR del mismo día.
2. La ET0 de Open-Meteo sin corregir sobreestima la de SiAR (sesgo +0,542 mm/día), con la mayor contribución del viento entre las sustituciones de una en una. Calibrar solo el viento en la PM con las entradas de Open-Meteo baja el RMSE de 0,737 a 0,463 mm/día, y no se detectó una diferencia concluyente con HGB (0,433).
3. Las ventajas de HGB sobre el coeficiente mensual y la estación más cercana son pequeñas, de relevancia no demostrada, no se sostienen con la estación como unidad en 2020–2025, y el modelo usa la altitud, que puede actuar como identificador del sitio.
4. En el balance simulado de 2020–2025 no se detectó una reducción concluyente del error de la necesidad neta anual de la media frente a HGB, y no se cumplió ninguna de las tres hipótesis de riego. Con la lluvia de Open-Meteo, las fuentes corregidas dan una necesidad un 2–12 % menor.
5. Las correcciones aprenden la ET0 agraria de SiAR<!-- 09 -->, que no tiene por qué ser la de un emplazamiento estándar<!-- /09 -->, y el sesgo de HGB cambió de signo en 2026.

## Declaraciones

**Uso de inteligencia artificial.** El código, el análisis y la redacción se hicieron con ayuda de modelos de lenguaje (ChatGPT en la fase previa del proyecto; Claude, de Anthropic, en los análisis de esta comunicación y en revisiones simuladas del texto). Los autores decidieron las preguntas, aprobaron cada protocolo antes de ejecutarlo, revisaron los resultados y son responsables del contenido.

**Datos y código.** Código, criterios, datos derivados y resultados en un repositorio público: https://github.com/lependens/Capitulo-2, archivado en Zenodo (doi:10.5281/zenodo.25024994, todas las versiones). La versión archivada de diciembre de 2026 (doi:10.5281/zenodo.25065552) es anterior a los estudios 08.2, 08.3 y 08.4 y a este borrador; el estado de este borrador es el commit de `main` que se indique al enviarlo, y la versión de envío se archivará en Zenodo [PENDIENTE: DOI de esa versión]. El código está bajo licencia Apache-2.0. Los documentos, criterios y datos derivados propios están bajo CC BY 4.0<!-- 09 -->, salvo los agregados del SIGPAC, que van bajo CC BY-SA<!-- /09 -->. La confirmación de 2026 está en `studies/03_5_confirmacion_2026/` y la figura 1 se genera con `articulo/articulo/figuras/figura_1.py`. La ruta de reproducción de cada tabla, hasta el estudio 08.4, está en el informe técnico (3.7.1). Cada estudio guarda el SHA256 de sus entradas, y en la comprobación documentada del 03.5 las 794.286 predicciones de 2020–2025 se reprodujeron exactamente al reajustar. Además, una réplica con código independiente (encargo 13, hecho con ChatGPT; `cierre_chatgpt/resultados/13_replica_baleares.md` en el repositorio Capitulo-1) reentrenó HGB y obtuvo las mismas 21.915 predicciones, sin diferencia, con scikit-learn 1.9.1, NumPy 2.5.3, pandas 3.0.5 y SciPy 1.18.1; el resultado fue idéntico con 20 semillas. Con scikit-learn 1.8.0, NumPy 2.3.5, pandas 2.2.3 y SciPy 1.17.0 cambian los hiperparámetros elegidos en dos particiones (IB05 e IB06) y el RMSE de HGB en 2020–2025 (0,4305 en lugar de 0,4329 mm/día); C1 y C2 se mantienen. No se ha aislado qué biblioteca causa el cambio, así que para reproducir las cifras hay que fijar todas las versiones. La fecha de cada criterio está en el historial del repositorio, que controlan los autores: no es un prerregistro externo.

**Agradecimientos.** Al SiAR por los datos de sus estaciones (Fuente: Sistema de Información Agroclimático para el Regadío. Ministerio de Agricultura, Pesca y Alimentación)<!-- 09 -->; a AEMET por sus datos de viento (fuente: AEMET); al FOGAIBA por el SIGPAC (SIGPAC, FOGAIBA, Govern de les Illes Balears, IDEIB)<!-- /09 -->; y a Open-Meteo y al Copernicus Climate Change Service por sus datos abiertos (CC BY 4.0). Los datos derivados incluyen modificaciones de los originales.

## Referencias

- <!-- 09 -->AEMET. *AEMET OpenData*: valores climatológicos diarios. Agencia Estatal de Meteorología. https://opendata.aemet.es (datos de 2004 a 2025).<!-- /09 -->
- Allen, R. G. (1996). Assessing integrity of weather data for reference evapotranspiration estimation. *Journal of Irrigation and Drainage Engineering*, 122(2), 97–106. doi:10.1061/(ASCE)0733-9437(1996)122:2(97)
- Allen, R. G., Pereira, L. S., Raes, D., y Smith, M. (1998). *Crop evapotranspiration: guidelines for computing crop water requirements.* FAO Irrigation and Drainage Paper 56. FAO, Roma.
- Bonsu, R. B., Quansah, E., Asilevi, P. J., Baffour-Ata, F., y Limantol, A. M. (2026). Development and independent validation of a station-constrained FAO-56 reference evapotranspiration dataset for Ghana. *Journal of Southern Hemisphere Earth Systems Science*, 76(3), ES25064. doi:10.1071/ES25064
- Carricondo-Antón, J. M., Garcia-Prats, A., Jiménez-Bello, M. A., Manzano-Juárez, J., López-Pérez, E., y Pulido-Velazquez, M. (2023). Determinación espacial de ETo mediante procedimientos dinámicos apoyado en estaciones agroclimáticas. *XXXIX Congreso Nacional de Riegos*, Úbeda, B-05. doi:10.17561/XXXIX_CNR.B-05-2023
- ECMWF (2026). *Changes to the forecasting system* (ciclos del IFS 47r1 a 50r1). European Centre for Medium-Range Weather Forecasts. https://www.ecmwf.int/en/forecasts/documentation-and-support/changes-ecmwf-model
- Fan, J., Ma, X., Wu, L., Zhang, F., Yu, X., y Zeng, W. (2019). Light Gradient Boosting Machine: an efficient soft computing model for estimating daily reference evapotranspiration with local and external meteorological data. *Agricultural Water Management*, 225, 105758. doi:10.1016/j.agwat.2019.105758
- Gao, R., Safeeq, M., Abatzoglou, J. T., y Viers, J. H. (2026). Multi-scale assessment of wavelet-guided deep learning for reference evapotranspiration forecasting to support vineyard water management. *Agricultural Water Management*, 338, 110892. doi:10.1016/j.agwat.2026.110892
- Garcia-Prats, A., Carricondo-Antón, J. M., Jiménez-Bello, M. A., Manzano Juárez, J., López-Pérez, E., y Pulido-Velazquez, M. (2023). Dynamic procedure for daily PM56 ETo mapping conducive to site-specific irrigation recommendations in areas covered by agricultural weather networks. *Agricultural Water Management*, 287, 108415. doi:10.1016/j.agwat.2023.108415
- Garcia-Prats, A., Carricondo-Antón, J. M., Ippolito, M., De Caro, D., Jiménez-Bello, M. A., Manzano-Juárez, J., y Pulido-Velazquez, M. (2025). High-resolution spatially interpolated FAO Penman-Monteith crop reference evapotranspiration maps of Sicily Island (Italy) and Jucar River system (Spain) using AgERA5 and ERA5-Land reanalysis datasets. *Journal of Hydrology: Regional Studies*, 60, 102531. doi:10.1016/j.ejrh.2025.102531
- Hersbach, H., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146, 1999–2049. doi:10.1002/qj.3803
- Iglesias Franco, J. M. (2026). *La ET0 de una parcela sin estación en Baleares: Open-Meteo corregido con aprendizaje automático frente a la red SiAR. Informe técnico* (en el repositorio Capitulo-2). Zenodo. doi:10.5281/zenodo.25024994 (todas las versiones; versión citada: doi:10.5281/zenodo.25065552)
- Ippolito, M., De Caro, D., Cannarozzo, M., Provenzano, G., y Ciraolo, G. (2024). Evaluation of daily crop reference evapotranspiration and sensitivity analysis of FAO Penman-Monteith equation using ERA5-Land reanalysis database in Sicily, Italy. *Agricultural Water Management*, 295, 108732. doi:10.1016/j.agwat.2024.108732
- MAPA (s. f.). *Manual técnico de la Web API del SiAR*. Ministerio de Agricultura, Pesca y Alimentación. https://servicio.mapa.gob.es/siarweb/documentos/manuales/ManualTecnico_WEB_API_SIAR.pdf
- MAPA (2025). *Manual de uso de la web SiAR* (septiembre de 2025), apartado 4.2.2.1. Ministerio de Agricultura, Pesca y Alimentación. https://servicio.mapa.gob.es/siarweb/documentos/manuales/ManualUsoWebSiAR.pdf
- Martí, P., González-Altozano, P., López-Urrea, R., Mancha, L. A., y Shiri, J. (2015). Modeling reference evapotranspiration with calculated targets. Assessment and implications. *Agricultural Water Management*, 149, 81–90. doi:10.1016/j.agwat.2014.10.028
- Martí, P., González-Altozano, P., y Gasque, M. (2011). Reference evapotranspiration estimation without local climatic data. *Irrigation Science*, 29(6), 479–495. doi:10.1007/s00271-010-0243-3
- Martins, D. S., Paredes, P., Raziei, T., Pires, C., Cadima, J., y Pereira, L. S. (2017). Assessing reference evapotranspiration estimation from reanalysis weather products. An application to the Iberian Peninsula. *International Journal of Climatology*, 37, 2378–2397. doi:10.1002/joc.4852
- Medina, H., y Tian, D. (2020). Comparison of probabilistic post-processing approaches for improving numerical weather prediction-based daily and weekly reference evapotranspiration forecasts. *Hydrology and Earth System Sciences*, 24, 1011–1030. doi:10.5194/hess-24-1011-2020
- Nouri, M., y Homaee, M. (2022). Reference crop evapotranspiration for data-sparse regions using reanalysis products. *Agricultural Water Management*, 262, 107319. doi:10.1016/j.agwat.2021.107319
- Paredes, P., Martins, D. S., Pereira, L. S., Cadima, J., y Pires, C. (2018). Accuracy of daily estimation of grass reference evapotranspiration using ERA-Interim reanalysis products with assessment of alternative bias correction schemes. *Agricultural Water Management*, 210, 340–353. doi:10.1016/j.agwat.2018.08.003
- Peddinti, S. R. (2026). Lead-time and cumulative-error evaluation of NBM-derived reference evapotranspiration forecasts using CIMIS records in California. *Agricultural Water Management*, 337, 110857. doi:10.1016/j.agwat.2026.110857
- Pedregosa, F., et al. (2011). Scikit-learn: machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
- Pelosi, A. (2023). Performance of the Copernicus European Regional Reanalysis (CERRA) dataset as proxy of ground-based agrometeorological data. *Agricultural Water Management*, 289, 108556. doi:10.1016/j.agwat.2023.108556
- Pelosi, A., y Chirico, G. B. (2021). Regional assessment of daily reference evapotranspiration: can ground observations be replaced by blending ERA5-Land meteorological reanalysis and CM-SAF satellite-based radiation data? *Agricultural Water Management*, 258, 107169. doi:10.1016/j.agwat.2021.107169
- Raimondi, G., Bonato, M., y Maucieri, C. (2026). Machine learning models for reference evapotranspiration estimation in new locations under data-limited conditions in Northeastern Italy. *European Journal of Agronomy*, 178, 128132. doi:10.1016/j.eja.2026.128132
- Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40, 913–929. doi:10.1111/ecog.02881
- Ruiz Baena, N. (s. f.). *Metodología de las orientaciones en riego de los cultivos recomendados por el Sistema de Asesoramiento al Regante (SAR) del IFAPA*. IFAPA, Junta de Andalucía. https://core.ac.uk/download/48516135.pdf
- SiAR (2026). Sistema de Información Agroclimática para el Regadío. Ministerio de Agricultura, Pesca y Alimentación. https://servicio.mapa.gob.es/siarweb/ (datos descargados hasta octubre de 2026).
- <!-- 09 -->SIGPAC de les Illes Balears (2026). FOGAIBA, Govern de les Illes Balears (IDEIB). Cartografía de agosto de 2026, CC BY-SA.<!-- /09 -->
- Tomas-Burguera, M., et al. (2018). Optimal interpolation scheme to generate reference crop evapotranspiration. *Journal of Hydrology*, 560, 202–219. doi:10.1016/j.jhydrol.2018.03.025
- Tomas-Burguera, M., Vicente-Serrano, S. M., Beguería, S., Reig, F., y Latorre, B. (2019). Reference crop evapotranspiration database in Spain (1961–2014). *Earth System Science Data*, 11, 1917–1930. doi:10.5194/essd-11-1917-2019
- Tunca, E., Novák, V., Šařec, P., y Köksal, E. S. (2026). Optimizing reference evapotranspiration estimation in data-scarce regions using ERA5 reanalysis and machine learning. *Agronomy*, 16(2), 253. doi:10.3390/agronomy16020253
- Vanella, D., et al. (2022). Comparing the use of ERA5 reanalysis dataset and ground-based agrometeorological data under different climates and topography in Italy. *Journal of Hydrology: Regional Studies*, 42, 101182. doi:10.1016/j.ejrh.2022.101182
- Veysi, S., Zarei, S., Galehban, E., y Tahooni, A. (2025). Leveraging artificial intelligence and machine-learning methods for bias correction of reference evapotranspiration utilizing ERA5 data. *Journal of Irrigation and Drainage Engineering*, 151(4), 04025021. doi:10.1061/JIDEDH.IRENG-10487
- Wang, S., Lian, J., Peng, Y., Hu, B., y Chen, H. (2019). Generalized reference evapotranspiration models with limited climatic data based on random forest and gene expression programming in Guangxi, China. *Agricultural Water Management*, 221, 220–230. doi:10.1016/j.agwat.2019.03.027
- Yang, Q., Wang, Q. J., Hakala, K., y Tang, Y. (2021). Bias-correcting input variables enhances forecasting of reference crop evapotranspiration. *Hydrology and Earth System Sciences*, 25, 4773–4788. doi:10.5194/hess-25-4773-2021
- Zippenfenig, P. (2023). *Open-Meteo.com Weather API.* Zenodo. doi:10.5281/zenodo.7970649
- [PENDIENTE tutor: trabajos del grupo relacionados; Shiri et al. (2014), propuesto por el revisor 2 como «2013», por confirmar.]

## Material suplementario

**Tabla S1.** Parámetros de los cultivos (FAO-56, tablas 11, 12 y 22). Kc lineal entre fases. Profundidad radicular: el extremo inferior del rango de la tabla 22. p fijo, sin ajuste por ETc. La tabla 11 no tiene fila para el almendro: sus fases son las de «Deciduous Orchard», fila de California (30–50–130–30), de clima mediterráneo y la misma latitud que Baleares; las otras dos filas son 20–70–90–30 (latitudes altas) y 20–70–120–60 (latitudes bajas). Kc fuera de temporada: almendro 0,20 (tabla 12, nota 18: caducifolios tras la caída de hoja, suelo desnudo y seco), olivo 0,50 (nota 24: invierno) y viña 0,20 por analogía con la nota 18, porque FAO-56 no da valor para la viña en reposo.

| Cultivo | Kc ini / med / fin | Fases (días) | Inicio | Kc fuera de temporada | Zr (m) | p |
|---|---|---|---|---|---|---|
| Césped (estación cálida) | 0,80 / 0,85 / 0,85 de la tabla 12; se aplica 0,85 constante | todo el año | — | — | 0,5 | 0,50 |
| Almendro (sin cubierta) | 0,40 / 0,90 / 0,65 | 30–50–130–30 | 1 mar | 0,20 | 1,0 | 0,40 |
| Olivo (40–60 % de copa) | 0,65 / 0,70 / 0,70 | 30–90–60–90 | 1 mar | 0,50 | 1,2 | 0,65 |
| Viña (vino) | 0,30 / 0,70 / 0,45 | 30–60–40–80 | 1 abr | 0,20 | 1,0 | 0,45 |
| Cítricos (70 % de copa) | 0,70 / 0,65 / 0,70 | 60–90–120–95 | 1 ene | — | 1,2 | 0,50 |
| Tomate de verano | 0,60 / 1,15 / 0,80 | 30–40–45–30 | 15 abr | — | 0,7 | 0,40 |

**Tabla S2.** Error por fuente en la estación no usada para entrenar, todas las métricas (n. d.: no calculado; son variantes de sensibilidad). Semanal: % de la ET0 semanal media.

| Fuente | RMSE diario 2020–25 (mm/día) | RMSE diario 2026 (mm/día) | MAE semanal 2020–25 | MAE semanal abr–sep 2020–25 | MAE semanal 2026 | Sesgo semanal 2020–25 | Sesgo semanal 2026 |
|---|---|---|---|---|---|---|---|
| Open-Meteo sin corregir | 0,752 | 0,638 | 20,3 % | 12,4 % | 12,0 % | +18,7 % | +10,6 % |
| Estación más cercana | 0,484 | 0,522 | 10,4 % | 8,3 % | 8,6 % | +1,3 % | +1,4 % |
| Open-Meteo × coeficiente mensual | 0,483 | 0,503 | 9,0 % | 7,8 % | 8,5 % | −0,1 % | −4,4 % |
| Open-Meteo × coeficiente de la estación más cercana | 0,507 | n. d. | n. d. | n. d. | n. d. | n. d. | n. d. |
| Open-Meteo × IDW de los coeficientes mensuales | 0,497 | 0,493 | 9,7 % | n. d. | 8,1 % | n. d. | n. d. |
| Open-Meteo, regresión mensual con término independiente | 0,481 | 0,503 | 9,1 % | n. d. | 8,5 % | n. d. | n. d. |
| IDW de la red | 0,434 | 0,457 | 9,1 % | 7,2 % | 7,5 % | +1,6 % | +1,4 % |
| Open-Meteo + Ridge | 0,484 | 0,491 | 10,1 % | 8,1 % | 8,3 % | n. d. | n. d. |
| Open-Meteo + HGB | 0,433 | 0,439 | 7,9 % | 7,0 % | 6,9 % | +1,4 % | −2,1 % |
| Open-Meteo + HGB, datos del mismo día | — | 0,462 | — | — | 7,3 % | — | −4,4 % |
| Media HGB + IDW | 0,377 | 0,388 | 7,4 % | 6,2 % | 6,1 % | +1,5 % | −0,3 % |
| HGB con termohigrómetro | 0,396 | 0,388 | 7,8 % | n. d. | 6,1 % | +3,0 % | +0,5 % |
| Media viento calibrado + IDW (post hoc) | 0,403 | 0,410 | 8,6 % | 7,0 % | 6,7 % | n. d. | n. d. |
| Media coeficiente mensual + IDW (post hoc) | 0,404 | 0,413 | 8,4 % | 6,9 % | 6,9 % | n. d. | n. d. |
| Media Open-Meteo sin corregir + IDW (post hoc) | 0,502 | 0,468 | 12,2 % | 8,4 % | 8,3 % | n. d. | n. d. |
| PM con viento corregido (post hoc) | 0,463 | 0,455 | 9,2 % | 7,7 % | 7,2 % | n. d. | n. d. |

*n: 19.251 días y 2.719 semanas (2020–2025; 1.348 de abril a septiembre); 2.664 días y 353 semanas (2026). n. d.: no calculado. «Datos del mismo día»: HGB aplicado a la salida operativa de Open-Meteo (`historical_forecast`) en lugar del reanálisis, que llega con unos 5 días de retraso.*

**Tabla S3.** Semanas completas válidas por estación (entre paréntesis, las posibles por estación).

| | IB01 | IB02 | IB03 | IB04 | IB05 | IB06 | IB08 | IB10 | IB11 | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| 2020–2025, todo el año (312) | 312 | 282 | 312 | 300 | 306 | 311 | 295 | 292 | 309 | 2.719 de 2.808 |
| 2020–2025, abril–septiembre (157) | 157 | 133 | 157 | 148 | 151 | 157 | 142 | 146 | 157 | 1.348 de 1.413 |
| 2026, enero–octubre (42) | 42 | 42 | 37 | 41 | 41 | 41 | 42 | 29 | 38 | 353 de 378 |
| 2026, abril–septiembre (26) | 26 | 26 | 21 | 25 | 25 | 26 | 26 | 15 | 22 | 212 de 234 |

---

### Origen de cada cifra (no forma parte del texto enviado)

| Cifra | Fichero |
|---|---|
| RMSE diario 2020–2025, Ridge, H1 (Δ = −0,049809) y H2 con IC de bloques, HGB − Ridge, HGB − IDW, coeficiente de la estación más cercana, sesgo diario 2020–2025 | `studies/03_2_loso_openmeteo_ml/results/metrics_global.csv`, `paired_ci.csv` |
| Por estación (figura 1) | `studies/03_3_om_red_residual/results/metrics_by_station.csv`; físico y distancias del 08.1 |
| IC por estación (*bootstrap*, *jackknife*, signos), 2020–2025 | `studies/08_robustez_comunicacion/results/e2_ic_por_estacion.csv` |
| IC por estación en 2026 (H1, H2, HGB − IDW) | `studies/08_1_robustez_2/results/e9_2026_ic_por_estacion.csv` |
| MAE de abril a septiembre con IC, todas las fuentes, 2020–2025 y 2026 | `studies/08_1_robustez_2/results/e9_abr_sep_mae_ic.csv` |
| IDW de coeficientes y regresión con término independiente | `studies/08_1_robustez_2/results/e11_metricas.csv`, `e11_comparaciones.csv`; README del 08.1 |
| Sesgo por año y estación; ciclos del IFS | `studies/08_1_robustez_2/results/e12_sesgo_anio_estacion.csv`, `e12_ciclos_ifs.csv`; aviso del 08.1 |
| Corrección física: contrastes con HGB (diario, semanal, abr–sep, 2026, por estación), riego | `studies/08_1_robustez_2/results/e16_comparaciones.csv`, `e16_por_estacion.csv`, `e16_riego_resumen.csv`, `e16_riego_ic_por_estacion.csv` |
| Tabla 1a pareada con IC; C2 por estación; mm/semana | `studies/08_2_revision_externa_3/results/` (README del 08.2) |
| C2 (media − IDW, 2026) | `studies/03_5_confirmacion_2026/results/paired_ci.csv`; `config/thresholds_v3_5.json` |
| Tabla 1a (PM con entradas de rejilla, solo viento) | README del 01 |
| Lluvia de Open-Meteo en el balance; continuidad del balance y 54 unidades | README del 05 |
| MAE semanal en mm | informe técnico, 4.11 (README del 05.1) |
| Licencia de SiAR | aviso legal de la web SiAR |
| Media − HGB por estación | `studies/08_1_robustez_2/results/e17_media_ic_por_estacion.csv` |
| Ridge en 2026 y abr–sep | `studies/08_1_robustez_2/results/e18_ridge_metricas.csv`, `e18_ridge_comparaciones.csv` |
| *Skill* frente a la climatología | `studies/08_1_robustez_2/results/e19_skill_climatologia.csv` |
| Distancias (figura 1) | `studies/08_1_robustez_2/results/e20_distancias.csv` |
| Viento SiAR/AEMET/Open-Meteo, reparto, estaciones del año, aeropuertos, deriva, SIGPAC, cobertura | README del 09 y `studies/09_viento_entorno_baleares/results/`; aviso del 09 |
| Andalucía y Extremadura (06, 06.1) | README del 06 y del 06.1; aviso del 06 |
| Día de SiAR: supuesto 00–24 h en hora oficial; el manual de la API no lo define | Manual técnico de la Web API del SiAR, pp. 13–17 (consultado el 2026-12-11) |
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
| Dejando fuera una isla; media − HGB en F2 | README del 03.2 (F2), README del 03.3 (2020–2025) y README del 03.5 (2026) |
| O3 (red del día anterior) y C3 | README del 03.5 |
| Sustituciones de una en una (radiación, temperatura, humedad) | README del 01 |
| Cociente de viento (Σ/Σ) y *jackknife* sin reentrenar | README del 08 (E2, E4.7) |
| Mezclas sencillas (E25), sensibilidad de C1 y C2 (E26), mm pareados (E27), sesgo por ventana (E28), ET0 frente a lluvia (E29), filas, semanas, exclusiones, imputación y viña IB05 (E31) | `studies/08_3_revision_externa_4/results/`: `e25_mezclas_ic.csv`, `e25_mezclas_metricas.csv`, `e25_mezclas_sin_ib08_ib10.csv`, `e26_sensibilidad_c1_c2.csv`, `e27_mm_pareados.csv`, `e28_rango.csv`, `e29_matriz_et0_lluvia.csv`, `e29_lluvia_frente_a_et0.csv`, `e31_*.csv` |
| Mezcla de la IDW con Open-Meteo sin corregir y mezclas en la semana (E33) | `studies/08_4_revision_externa_5/results/`: `e33_mezcla_cruda_ic.csv`, `e33_metricas.csv`, `e33_por_estacion.csv` |
| Mismo peso por estación y semanas por estación, tabla S3 (E34) | `studies/08_4_revision_externa_5/results/`: `e34_contrastes_ic.csv`, `e34_peso_igual.csv`, `e34_semanas.csv` |
| Versiones del software | `env` de las celdas y `run_manifest.json` del 03.2, 03.3 y 03.5 |
| Réplica independiente y entorno alternativo (H1 −0,0523; RMSE 0,4305) | Capitulo-1, `cierre_chatgpt/resultados/13_replica_baleares.md` (B2–B4), `salida_191/` y `salida_180/` |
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
