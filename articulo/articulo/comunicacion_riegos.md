# ¿De dónde sacar la ET0 de una parcela sin estación? Open-Meteo corregido con aprendizaje automático frente a la red SiAR en Baleares

*Borrador 0.1 (2026-12-08) de la comunicación al 41 Congreso Nacional de Riegos (AERYD, Pamplona, 23–25 de junio de 2027). Resumen hasta el 12 de marzo de 2027; texto completo hasta el 21 de mayo. Extensión y plantilla: pendientes del tercer anuncio. Comentarios con `>> JOSEP:` o `>> TUTOR:`.*

**Josep Maria Iglesias Franco**¹, **[PENDIENTE: tutor y otros coautores]**²

¹ [PENDIENTE: afiliación]. ² [PENDIENTE]. Correo de contacto: [PENDIENTE].

---

## Resumen

La programación del riego necesita la evapotranspiración de referencia (ET0), pero la mayoría de parcelas no tienen una estación agroclimática al lado. El regante puede copiar la ET0 de la estación SiAR más cercana, interpolar la red, usar una rejilla meteorológica gratuita o corregir esa rejilla con un modelo entrenado con la red. Comparamos estas opciones en las 9 estaciones SiAR de Baleares, tomando como referencia la ET0 Penman-Monteith FAO-56 calculada con sus datos. Cada estación se evaluó sin haberla usado para entrenar (2004–2019 para entrenar, 2020–2025 para evaluar) y los resultados se confirmaron en 2026. Los criterios de cada comparación se fijaron por escrito antes de ver los datos. La ET0 de Open-Meteo sin corregir sobreestima en todas las estaciones, sobre todo por el viento de la rejilla, y en un balance hídrico FAO-56 lleva a regar entre un 10 % y un 29 % de más según el cultivo. Corregida con un modelo de *gradient boosting* entrenado con las demás estaciones, sin ningún sensor en la parcela, el error medio absoluto de la ET0 semanal es del 7,9 % (6,9 % en 2026), frente al 10,4 % (8,6 %) de la estación más cercana. La ventaja crece lejos de la red. Promediar el modelo con la interpolación de la red del mismo día mejora a los dos. Todo el código y los datos derivados son abiertos.

**Palabras clave:** evapotranspiración de referencia; programación del riego; reanálisis; aprendizaje automático; SiAR.

## Abstract

Irrigation scheduling relies on reference evapotranspiration (ET0), yet most farms have no agricultural weather station nearby. Growers can copy the ET0 of the nearest SiAR station, interpolate the network, use a free gridded weather product, or correct that product with a model trained on the network. We compared these options at the 9 SiAR stations of the Balearic Islands (Spain), using FAO-56 Penman-Monteith ET0 computed from station data as reference. Each station was evaluated without being used for training (training 2004–2019, testing 2020–2025), and results were confirmed on 2026 data. Success criteria were registered before looking at the data. Uncorrected Open-Meteo ET0 overestimated at every station, mainly because of gridded wind speed, and led to 10–29 % over-irrigation in an FAO-56 water balance depending on the crop. Corrected with a gradient boosting model trained on the other stations, with no on-farm sensor, the mean absolute error of weekly ET0 was 7.9 % (6.9 % in 2026), versus 10.4 % (8.6 %) for the nearest station. The advantage grew with distance from the network. Averaging the model with same-day network interpolation improved on both. All code and derived data are open.

**Keywords:** reference evapotranspiration; irrigation scheduling; reanalysis; machine learning; SiAR.

---

## 1. Introducción

La ET0 es la base del cálculo de las necesidades de riego con el método FAO-56: multiplicada por un coeficiente de cultivo y descontada la lluvia útil, da el agua que hay que aplicar (Allen et al., 1998). Se calcula con la ecuación de Penman-Monteith a partir de la temperatura, la humedad, el viento y la radiación de una estación agroclimática. En España, la red SiAR del Ministerio de Agricultura publica cada día la ET0 de sus estaciones, situadas en zonas de regadío.

Pero la parcela de un regante rara vez tiene una estación al lado. Las opciones que tiene en la práctica son cuatro: copiar la ET0 de la estación más cercana (lo que hace la aplicación SiAR), interpolar la red, usar la ET0 de un servicio meteorológico en rejilla, gratuito y con previsión (por ejemplo, Open-Meteo; Zippenfenig, 2023), o instalar un sensor barato. La quinta opción, que estudiamos aquí, es **corregir la rejilla con un modelo de aprendizaje automático entrenado con la red SiAR**, de modo que no haga falta ni estación cerca ni sensor.

Corregir reanálisis o previsiones con aprendizaje automático para estimar la ET0 no es nuevo, y tampoco evaluar los modelos fuera de las estaciones de entrenamiento (por ejemplo, Wang et al., 2019; Fan et al., 2019). Lo que aporta este trabajo es comparar, en una ubicación **sin estación** y con un protocolo fijado antes de ver los datos, las opciones reales del regante (la estación vecina, la interpolación, la rejilla cruda y corregida), traducir la diferencia a **agua de riego** con un balance hídrico, y medir cómo cambia con la **distancia a la red**, aprovechando que en un archipiélago se puede dejar fuera una isla entera. [PENDIENTE tutor: situar frente a los trabajos del grupo sobre la representatividad de las estaciones y el sesgo de los productos en rejilla en zonas regadas.]

La pregunta es: **en una parcela sin estación, ¿qué fuente de ET0 da el menor error en la ET0 semanal y en el agua de riego?**

## 2. Material y métodos

### 2.1 Estaciones y referencia

Se usan las 9 estaciones SiAR activas de Baleares: seis en Mallorca, una en Menorca, una en Ibiza y una en Formentera, todas en regadío y entre 4 y 120 m de altitud. La referencia es la ET0 Penman-Monteith FAO-56 diaria calculada con los datos de cada estación (PM_FAO56). Es una ET0 calculada, no medida con lisímetro. Periodos: entrenamiento 2004–2019; evaluación 2020–2025, con 19.251 pares estación-día comunes a todos los métodos; y confirmación en enero-octubre de 2026 (2.664 pares), un periodo que no se usó en ninguna decisión anterior.

### 2.2 Fuentes de ET0 comparadas

| Fuente | Qué necesita el usuario | Cómo se obtiene |
|---|---|---|
| Open-Meteo sin corregir | nada | ET0 FAO de Open-Meteo (`archive`) en el punto |
| Estación más cercana | nada | PM del mismo día de la estación de entrenamiento más próxima |
| Open-Meteo × coeficiente mensual | nada | ET0 de Open-Meteo por 12 coeficientes mensuales (mínimos cuadrados por el origen), media de las estaciones de entrenamiento |
| Interpolación de la red (IDW) | nada (la red del día) | PM del mismo día de las estaciones de entrenamiento, ponderada por el inverso de la distancia al cuadrado |
| **Open-Meteo corregido con HGB** | nada | *HistGradientBoosting* con 9 variables diarias de Open-Meteo (ET0, temperaturas máxima y mínima, radiación, viento medio y máximo, humedad media, máxima y mínima), el día del año, la radiación extraterrestre y la altitud |
| Media HGB + IDW | nada (la red del día) | 0,5 × HGB + 0,5 × IDW |

El modelo se entrenó con scikit-learn, con hiperparámetros elegidos por validación cruzada agrupada por estación dentro del entrenamiento. Se probaron también Ridge, Random Forest y redes neuronales, y escenarios con termómetro o termohigrómetro en la parcela; se resumen en la discusión.

### 2.3 Validación

**Estación no vista** (principal): para cada estación, el modelo, los coeficientes y la interpolación se calculan solo con las otras 8, de modo que la estación evaluada no interviene en ningún año del entrenamiento. **Isla no vista:** se deja fuera Ibiza (con Formentera) o Menorca entera, de modo que la estación evaluada queda a 93–130 km de la red. **Año nuevo:** los modelos de 2004–2019 se aplican sin reentrenar a 2026.

### 2.4 Métricas

**Principal:** el error medio absoluto (MAE) de la ET0 acumulada en semanas completas de lunes a domingo, relativo a la ET0 semanal media de la referencia (2.719 semanas-estación en 2020–2025, con 20,2 mm/semana de media; 353 en 2026). Es la escala a la que se programa el riego. Al lado se da el RMSE de la suma semanal. **Secundaria:** el RMSE diario (mm/día).

**Riego:** balance diario de la zona radicular FAO-56 (cap. 8), sin estrés, riego al alcanzar el agotamiento permisible, seis cultivos de Baleares (césped, almendro, olivo, viña, cítricos y tomate) con Kc por fases de FAO-56, dos suelos, la misma lluvia de la estación para todas las fuentes. Error: e = riego anual con la fuente / riego anual con la referencia − 1, por estación y año (48 estación-años válidos).

### 2.5 Estadística y prerregistro

Las diferencias entre fuentes se calculan sobre las mismas semanas o días, con intervalos de confianza del 95 % por *bootstrap* de bloques (estación-año en 2020–2025 y estación-mes en 2026; 2.000 réplicas) para respetar la autocorrelación del error. Las hipótesis, los modelos, las métricas y la regla de decisión de cada estudio se fijaron por escrito antes de ver los datos. La métrica semanal es descriptiva y sus intervalos se añadieron después de ver los resultados; los contrastes prerregistrados son los del RMSE diario y los del balance hídrico. Más detalle, todos los resultados (también los negativos) y el código, en el informe técnico (Iglesias Franco, 2026).

## 3. Resultados

### 3.1 Open-Meteo sin corregir

La ET0 de Open-Meteo sobreestima en las 9 estaciones y en los 12 meses: RMSE diario 0,752 mm/día con un sesgo de +0,542 mm/día. Sustituyendo uno a uno los datos de la estación por los de la rejilla en la ecuación de Penman-Monteith, casi todo el sesgo viene del **viento** (a 2 m, 2,60 m/s en la rejilla frente a 1,25 medidos); la temperatura de la rejilla tiene además un rango diurno 5 °C más estrecho.

### 3.2 Error de la ET0 semanal

![Figura 1](figuras/figura_1_mae_semanal.png)

*Figura 1. MAE de la ET0 semanal por fuente, en una estación no usada para entrenar. Azul: 2020–2025; naranja: 2026 (enero-octubre).*

**Tabla 1.** Error por fuente en la estación no vista.

| Fuente | MAE semanal 2020–25 | MAE semanal 2026 | RMSE semanal 2020–25 | Sesgo semanal 2020–25 | RMSE diario 2020–25 / 2026 (mm/día) |
|---|---|---|---|---|---|
| Open-Meteo sin corregir | 20,3 % (4,10 mm) | 12,0 % | 23,0 % | +18,7 % | 0,752 / 0,638 |
| Estación más cercana | 10,4 % (2,10 mm) | 8,6 % | 13,0 % | +1,3 % | 0,484 / 0,522 |
| Open-Meteo × coeficiente mensual | 9,0 % (1,83 mm) | 8,5 % | 12,5 % | −0,1 % | 0,483 / 0,503 |
| IDW de la red | 9,1 % (1,85 mm) | 7,5 % | 11,6 % | +1,6 % | 0,434 / 0,457 |
| **Open-Meteo corregido con HGB** | **7,9 % (1,60 mm)** | **6,9 %** | **10,6 %** | +1,4 % | **0,433 / 0,439** |
| Media HGB + IDW | 7,4 % (1,51 mm) | 6,1 % | 9,7 % | +1,5 % | 0,377 / 0,388 |

**Tabla 2.** Diferencia de MAE semanal (puntos de %) entre Open-Meteo corregido con HGB y cada alternativa, con su IC del 95 %.

| HGB − alternativa | 2020–2025 | 2026 |
|---|---|---|
| Open-Meteo sin corregir | −12,4 [−14,1; −10,8] | −5,1 [−6,9; −3,3] |
| Estación más cercana | −2,4 [−3,4; −1,5] | −1,7 [−2,7; −0,5] |
| Open-Meteo × coeficiente mensual | −1,1 [−1,9; −0,4] | −1,6 [−2,4; −0,7] |
| IDW de la red | −1,2 [−2,1; −0,4] | −0,5 [−1,5; +0,4] |
| Media HGB + IDW − HGB | −0,5 [−0,9; −0,01] | −0,8 [−1,4; −0,3] |

Corregido con HGB, sin ningún sensor en la parcela, Open-Meteo tiene el menor error semanal de las opciones que no dependen de la red del día. Gana a la estación más cercana y a la corrección mensual en los dos periodos, y a la interpolación de la red en 2020–2025, pero no en 2026. En el RMSE diario, los contrastes prerregistrados dan el mismo orden: −0,050 [−0,069; −0,029] mm/día frente a la corrección mensual y −0,051 [−0,084; −0,018] frente a la estación más cercana, y un empate con la IDW (−0,002 [−0,030; +0,026]). La media del modelo con la IDW del día se fijó como hipótesis antes de mirar 2026 y se confirmó ese año (RMSE diario −0,052 [−0,072; −0,032] frente al modelo y −0,069 [−0,093; −0,046] frente a la IDW).

### 3.3 Lejos de la red

Cuando se deja fuera una isla entera, la red queda a 93–130 km. Fuera Ibiza, el RMSE diario de HGB es 0,509 mm/día, frente a 0,745 de la estación más cercana, 0,612 de la IDW y 0,587 de la corrección mensual; fuera Menorca, 0,458 frente a 0,561, 0,568 y 0,587. HGB gana a las tres en las dos islas (IC por debajo de 0): el error del modelo casi no cambia con la distancia, y el de las opciones basadas en la red sí. Fuera Menorca, la media con la IDW es peor que el modelo solo (+0,054 [+0,023; +0,083] mm/día en 2026): lejos de la red, conviene no usarla.

### 3.4 Agua de riego

Con la ET0 de Open-Meteo sin corregir, el balance hídrico riega de más en todos los cultivos: de +10,2 % en el tomate a +29,2 % en los cítricos (suelo franco-arenoso; riego neto de referencia entre 315 y 641 mm/año según el cultivo). Cualquier corrección reduce el sesgo a unos pocos puntos. El error absoluto medio por estación y año se resume en la tabla 3.

**Tabla 3.** Error absoluto medio del riego anual (%), suelo franco-arenoso.

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| Open-Meteo sin corregir | 23,4 | 16,7 | 23,4 | 20,6 | 29,9 | 12,6 |
| Estación más cercana | 12,4 | 10,8 | 13,3 | 11,5 | 14,4 | 8,4 |
| Open-Meteo × coeficiente mensual | 9,5 | 7,9 | 11,2 | 8,9 | 10,9 | 7,5 |
| IDW de la red | 10,9 | 9,9 | 11,9 | 9,8 | 12,3 | 6,9 |
| **Open-Meteo corregido con HGB** | **7,8** | **6,9** | **9,1** | 8,4 | 9,1 | 6,3 |
| Media HGB + IDW | 8,2 | 7,6 | 9,4 | 7,8 | 8,9 | 5,7 |

HGB es la fuente corregida con menos error en la mayoría de casos, pero su ventaja sobre la IDW (0,6–3,2 puntos) solo es significativa en tres cultivos y nunca llega a los 5 puntos fijados como relevantes. La estación más cercana es siempre la peor de las correcciones.

## 4. Discusión

**Corregir la rejilla es lo que importa.** El sesgo de Open-Meteo (+18,7 % en la semana) cuesta entre un 10 % y un 29 % de agua, del orden de la incertidumbre habitual de un coeficiente de cultivo (10–20 %) o mayor. Cualquier corrección lo elimina casi entero. Elegir entre correcciones cambia mucho menos: en litros, las diferencias caben en esa incertidumbre, con una excepción, la estación más cercana, que es lo que más se usa.

**El modelo corregido no necesita la red.** Su ventaja sobre la interpolación es pequeña cerca de la red, pero no depende de que SiAR haya publicado el día ni de que haya una estación cerca, y crece lejos de ella. Además, la misma corrección se puede aplicar a una previsión: un modelo entrenado con previsiones de Open-Meteo dio, en una fase exploratoria, un 8,1 % de error en la ET0 de la semana siguiente, en el rango de la literatura (8–11 % semanal; Medina y Tian, 2020). Esa evaluación se está confirmando con previsiones capturadas en tiempo real.

**El error que queda es sesgo local.** Con errores diarios independientes, el RMSE semanal de HGB sería de ~1,1 mm y es de 2,2 mm: cada sitio tiene un sesgo propio que persiste semanas. Mejorarlo requiere información sobre el sitio (terreno, entorno regado), no más variables meteorológicas.

**Lo que no funcionó.** Las redes neuronales no mejoraron a HGB y fallaron al extrapolar la altitud de una estación fuera del rango de entrenamiento. Usar la red del día como entrada del modelo no mejoró cerca de la red y empeoró lejos; promediarla, sí. Un termohigrómetro en la parcela mejoró poco el modelo (−0,037 mm/día) e introdujo sesgo. Corregir la lluvia de Open-Meteo con su propio histórico no mejoró el riego, porque su lluvia cambió de régimen hacia 2017–2018; corregida la ET0, la lluvia pasa a ser la mayor fuente de error del balance.

**Licencias.** La API gratuita de Open-Meteo solo permite uso no comercial. Con la misma metodología, ERA5 horario de Copernicus (CC BY 4.0) quedó a +0,026 mm/día de Open-Meteo, equivalente por un margen estrecho, lo que abre una vía para un servicio con licencia comercial.

**Limitaciones.** La referencia es una ET0 calculada, no medida; son 9 estaciones, bajas, costeras y en regadío; los sensores de la referencia están calibrados; y la validación dentro de una isla es optimista frente a una parcela cualquiera. La métrica semanal y sus intervalos se añadieron después de ver los resultados. Se está repitiendo el estudio en Andalucía y Extremadura, con más estaciones, relieve y distancias intermedias.

## 5. Conclusiones

1. En Baleares, la ET0 de Open-Meteo sin corregir sobreestima y, en un balance FAO-56, lleva a regar entre un 10 % y un 29 % de más.
2. Corregida con un modelo de *gradient boosting* entrenado con la red SiAR, sin ningún sensor, el error de la ET0 semanal en una parcela sin estación es del 7,9 % (6,9 % en 2026), menor que el de copiar la estación más cercana (10,4 % y 8,6 %).
3. Lejos de la red, el modelo mantiene su error y gana con claridad a las opciones basadas en la red. Cerca de ella, promediarlo con la interpolación del mismo día da el menor error.
4. La siguiente mejora para el regante está en la lluvia y en el sesgo propio de cada sitio.

## Declaraciones

**Uso de inteligencia artificial.** El código, el análisis y la redacción se hicieron con ayuda de modelos de lenguaje (ChatGPT en la fase previa del proyecto; Claude, de Anthropic, en todos los análisis de esta comunicación). Los autores decidieron las preguntas, aprobaron cada protocolo antes de ejecutarlo, revisaron los resultados y son responsables del contenido.

**Datos y código.** Código, criterios prerregistrados, datos derivados y resultados en https://github.com/lependens/Capitulo-2 [PENDIENTE: DOI de Zenodo del informe técnico].

**Agradecimientos.** Al SiAR (Ministerio de Agricultura, Pesca y Alimentación) por los datos de sus estaciones, y a Open-Meteo y al Copernicus Climate Change Service por sus datos abiertos (CC BY 4.0). Los datos derivados incluyen modificaciones de los originales.

## Referencias

- Allen, R. G., Pereira, L. S., Raes, D., y Smith, M. (1998). *Crop evapotranspiration: guidelines for computing crop water requirements.* FAO Irrigation and Drainage Paper 56. FAO, Roma.
- Fan et al. (2019). *Agricultural Water Management*, 225, 105758. [PENDIENTE: cita completa]
- Hersbach, H., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146, 1999–2049. [comprobar]
- Iglesias Franco, J. M. (2026). *La ET0 de una parcela sin estación en Baleares: Open-Meteo corregido con aprendizaje automático frente a la red SiAR. Informe técnico.* [PENDIENTE: DOI]
- Medina, H., y Tian, D. (2020). *Hydrology and Earth System Sciences*, 24. [PENDIENTE: cita completa]
- Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830. [comprobar]
- SiAR. Sistema de Información Agroclimática para el Regadío. Ministerio de Agricultura, Pesca y Alimentación.
- Wang et al. (2019). *Agricultural Water Management*. doi:10.1016/j.agwat.2019.03.027. [PENDIENTE: cita completa]
- Zippenfenig, P. (2023). *Open-Meteo.com Weather API.* Zenodo. doi:10.5281/zenodo.7970649.
- [PENDIENTE tutor: trabajos del grupo relacionados.]

---

### Origen de cada cifra (no forma parte del texto enviado)

| Cifra | Fichero |
|---|---|
| MAE y RMSE semanales, sesgo semanal, RMSE diario por fuente (tabla 1, figura 1) | `studies/05_1_lluvia_kc_dual/results/error_semanal_mae.csv` y `error_semanal_mensual.csv` |
| Diferencias de MAE semanal con IC (tabla 2) | `studies/05_1_lluvia_kc_dual/results/error_semanal_ic.csv` |
| Contrastes del RMSE diario y fuera de isla | README del estudio 03.2 (H1, H2, F2) |
| Confirmación de la media en 2026 | README del estudio 03.5 (C1, C2, F2) |
| Riego (tabla 3, sesgos de Open-Meteo, riego de referencia) | README del estudio 05 |
| Viento y rango diurno | README del estudio 01 |
| ERA5 | README del estudio 03.4.2 |
| Previsión semanal 8,1 % | README del estudio 04, fase A (exploratorio) |
| Termohigrómetro, redes neuronales, red como entrada | README de los estudios 03.2 y 03.3 |
| Lluvia | README del estudio 05.1 |
