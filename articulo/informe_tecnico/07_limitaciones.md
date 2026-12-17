# 7. Limitaciones

**La referencia es calculada, no medida.** Todo el informe mide el parecido con la PM FAO-56 calculada con los sensores de cada estación SIAR (PM_FAO56_V1), no con la evapotranspiración real (lisímetro). Los errores de los sensores de la propia estación entran en la referencia: según Moratiel et al. (2013), hacen variar la ET0 diaria menos de un 5 % y en torno a un ±1 % a escala anual. Validar con lisímetro sería una colaboración natural con el grupo del tutor (línea L10).

**Nueve estaciones, bajas, costeras y en regadío.** Ninguna supera los 120 m; todas están a menos de 21 km de la costa (IB11, a 0,04 km; estudio 03.1.2) y en zonas regadas y bien mantenidas. Con 8 estaciones de entrenamiento, cualquier dato fijo por estación (altitud, coordenadas, costa, distancia a la red) actúa como identificador, y no se puede estudiar el efecto del sitio. Se ve en la altitud: sin ella, HGB-S0 deja de ganar a la estación más cercana y pierde frente a la IDW (estudio 03.3, `paired_ci.csv`); por estación, quitarla mejora 6 de 9, pero empeora mucho IB08 e IB10, que es lo que decide el global (estudio 08). Los resultados no dicen nada de la Serra de Tramuntana ni del interior peninsular: eso es el estudio 06.

**F1 es optimista.** La estación evaluada está casi siempre a 10–32 km de otra de la red. Una parcela cualquiera puede estar más lejos, en otro entorno (secano, ladera, abrigo) y con peor exposición. F2 es más realista, pero solo tiene 3 particiones y 1–2 estaciones en las islas pequeñas.

**Altura del anemómetro.** Se toma 2 m. El manual de la web SiAR lo da para la red, pero las fichas de las estaciones no indican la altura (capítulo 2). El diagnóstico del viento (01) depende de ello; el comparador físico del 08, que no usa el 0,748, lo confirma.

**Viento de SIAR y definición del día.** El estudio 09 confirma que SIAR mide poco viento (0,61 veces el de AEMET), así que la referencia es la ET0 agraria de SIAR, que no tiene por qué ser la de un emplazamiento estándar FAO-56; la causa del viento bajo no se ha identificado. En IB10, IB08 e IB04, el viento de SIAR deriva frente a AEMET más de un 2 %/año, y la referencia no es homogénea en el tiempo. No se puede separar si es el sensor o el entorno sin visitar las estaciones. AEMET tampoco es una verdad absoluta: la altura de su anemómetro solo está documentada en 4 estaciones, y algunas han cambiado de emplazamiento. No se ha analizado la deriva de la HR máxima ni de Rs/Rso. Se asume que el día de SIAR cubre las 00–24 h en hora oficial, porque el manual de su API no lo especifica; Open-Meteo se agrega en UTC+1 fijo.

**Estabilidad del sesgo.** El sesgo de HGB-S0 cambió de signo en 2026 (08.1), y Open-Meteo cambia de modelo sin avisar: cualquier corrección tendría que recalibrarse con datos recientes. La referencia calculada tiene además un límite conocido: los modelos que van bien frente a la PM pierden precisión frente a lisímetro (Martí et al., 2015).

**Sensores calibrados.** Los escenarios con sensor usan los sensores SIAR. Un sensor de usuario (peor calibrado, mal ventilado, al sol) daría más error: S1, S2 y los modelos de sensor son un límite superior.

**El entorno regado de las estaciones.** Al estar en regadío, la referencia representa una superficie regada. La rejilla meteorológica no simula el riego, así que parte del sesgo de Open-Meteo puede deberse a ese contraste y no solo al modelo. La corrección aprende ese contraste para estaciones en regadío; en una parcela de secano el sesgo podría ser distinto (estudio 06, adenda 3: NDVI del entorno).

**Reanálisis, no previsión.** Los estudios 01 a 05.1 usan reanálisis (`archive`), que incorpora observaciones y llega con unos 5 días de retraso. El 03.5 (O2) muestra que con los datos del mismo día se pierde poco (+0,023), y la previsión a 1–7 días está en el 04.

**Datos mirados muchas veces.** El TEST 2020–2025 se ha mirado en todos los estudios desde el 03.2. Los criterios se fijan antes de cada estudio, pero las ideas nuevas salen de mirar ese mismo periodo. Por eso las conclusiones principales se confirmaron en 2026 (03.5) y las fuentes candidatas deben repetirse en otra región.

**Multiplicidad sin corregir.** 39 hipótesis en 10 estudios, cada una con su criterio; alguna podría cumplirse por azar. El 08 añade comprobaciones *post hoc* sin hipótesis. Además, varios resultados quedan a milésimas del umbral (H1 del 03.2, C1 del 03.5, ERA5 del 03.4.2, B5.1 del 05).

**El IC no recoge toda la incertidumbre.** El *bootstrap* de bloques no incluye la incertidumbre del entrenamiento (un solo ajuste por celda) ni la de la referencia. Las diferencias por estación tienen solo 6 bloques-año. Y los bloques remuestrean años en 9 estaciones fijas: con la estación como unidad (08), H1 y H2 quedan en el límite y no se pueden generalizar a otros sitios.

**Balance hídrico simplificado.** Necesidades netas a plena dotación (Ks = 1), eficiencia 1, Kc tabulados de FAO-56 sin ajuste local, sin escorrentía y la lluvia SIAR como verdad. En olivo, almendro y viña el riego real en Baleares suele ser deficitario.

**Open-Meteo, de uso no comercial.** La API gratuita solo permite uso no comercial; sus datos son CC BY 4.0. El modelo del proyecto está entrenado con ella. Un servicio con anuncios o de pago necesitaría su suscripción, un servidor propio o una fuente con licencia: la candidata es ERA5 del CDS (03.4.2), equivalente por poco. Además, `best_match` cambia de modelo con el tiempo sin avisar: la lluvia ya muestra un cambio hacia 2017–2018 (05.1). En la ET0 no hay indicio de que perjudique (08: entrenar solo con 2017–2019 da +0,017, equivalente), aunque esa prueba mezcla la homogeneidad con tener menos datos.

**SiAR.** El aviso legal de la web SiAR permite la reutilización comercial y no comercial, citando la fuente («Fuente: Sistema de Información Agroclimático para el Regadío. Ministerio de Agricultura, Pesca y Alimentación»), sin desnaturalizar la información ni sugerir aval del MAPA. La limitación comercial del servicio viene de la API gratuita de Open-Meteo, no de SiAR.

**Uso de IA.** El código, el análisis y la redacción se hicieron con ayuda de modelos de lenguaje (capítulo 0). Los criterios congelados, el código versionado y los *tests* reducen el riesgo de error, pero la revisión independiente de un experto (el tutor) es parte necesaria del proceso.
