# 1. Introducción

## 1.1 El problema: la ET0 de una parcela sin estación

La programación del riego con el método FAO-56 multiplica la evapotranspiración de referencia (ET0) por un coeficiente de cultivo (Kc) y resta la lluvia útil (Allen et al., 1998). La ET0 se calcula con la ecuación de Penman-Monteith a partir de temperatura, humedad, viento y radiación. En España, la red SiAR del Ministerio de Agricultura publica cada día la ET0 de sus estaciones agroclimáticas, situadas en zonas de regadío. En Baleares hay 9 activas.

El regante cuya parcela no tiene una estación al lado tiene, en la práctica, cuatro opciones:

| Opción | Qué hace | Coste para el usuario |
|---|---|---|
| Estación más cercana | Usa la ET0 de la estación SIAR más próxima (lo que hace la aplicación SiAR) | Ninguno |
| Interpolar la red | Media de las estaciones ponderada por el inverso de la distancia (IDW) | Ninguno; necesita los datos del día |
| Rejilla meteorológica | ET0 de un modelo meteorológico en su punto (por ejemplo, Open-Meteo, gratis y con previsión) | Ninguno |
| Sensor propio | Termómetro o termohigrómetro en la parcela con una fórmula o un modelo de pocos *inputs* | Compra y mantenimiento |

Este informe compara esas opciones en Baleares y una quinta: **la rejilla corregida con un modelo de ML entrenado con la red SIAR**, que no necesita estación cerca ni sensor.

## 1.2 Origen del proyecto

El proyecto nace del trabajo de fin de grado (Grado en Ingeniería Agroalimentaria y del Medio Rural, UIB, 2018) y del de fin de máster (Máster en Ingeniería Agronómica, UIB, 2021) de Josep Maria Iglesias Franco [PENDIENTE JOSEP, opcional: títulos de los dos trabajos y tutor], que estimaban la ET0 con redes neuronales a partir de pocos *inputs* medidos. Ese trabajo continuó en el repositorio [Capitulo-1](https://github.com/lependens/Capitulo-1) con la versión **ET0 V2**: tres familias de fórmulas de pocos *inputs* (Hargreaves-Samani con radiación extraterrestre, HS-Ra; Hargreaves con radiación medida, HG-Rs; y Valiantzas, con temperatura y humedad), calibradas por estación con un coeficiente (AHC) o sustituidas por modelos de ML y redes neuronales entrenados **en cada estación**. Capitulo-1 también contiene la referencia PM FAO-56 calculada con los datos SIAR de Baleares que usa este informe.

Este informe recoge el trabajo de **Capitulo-2**, que empezó el 25 de noviembre de 2026 con una pregunta: ¿compite la ET0 gratuita de Open-Meteo con los modelos de V2?

## 1.3 Cambio de rumbo

Los tres primeros estudios cambiaron el objetivo del proyecto:

- **Estudio 01:** Open-Meteo sin corregir sobreestima la ET0 en todas las estaciones y todos los meses, sobre todo por el viento de su rejilla (capítulo 4.1).
- **Estudio 02:** corregido con un coeficiente mensual compite con V2, pero las redes de V2 ganan en su propia estación, sobre todo cuando tienen radiación medida (con temperatura y humedad empatan en la resolución mensual). Es el caso de menos valor práctico: quien tiene piranómetro suele poder calcular la PM directamente (capítulo 4.2).
- **Estudio 03.1:** los modelos de pocos *inputs* de V2 empeoran al aplicarse en una estación que no han visto (capítulo 4.3).

De ahí el cambio de rumbo (README del repositorio, 2026-11-26): pasar de «redes neuronales con pocos *inputs* locales» a **«datos de rejilla corregidos para tu ubicación con la referencia SIAR»**, con el sensor del usuario como opción. El resto de estudios evalúa esa idea con validación en estaciones no vistas, la combina con la red, busca una fuente con licencia comercial, la traduce a riego y la extiende a previsión.

## 1.4 Preguntas y hoja de ruta

| Estudio | Pregunta | Capítulo |
|---|---|---|
| 01 | ¿Se parece la ET0 de Open-Meteo a la PM de SIAR? ¿Qué variable falla? | 4.1 |
| 02 | Corregido con un coeficiente por estación (AHC), ¿compite con las redes de V2? | 4.2 |
| 03.1 | ¿Funcionan los modelos de pocos *inputs* SIAR en una estación no vista? | 4.3 |
| 03.2 | Open-Meteo como entrada de un modelo entrenado con otras estaciones, ¿supera a la corrección sencilla? | 4.4 |
| 03.1.2 | Con sensor propio y estaciones vecinas, ¿cuánto mejora la estimación? | 4.5 |
| 03.3 | ¿Mejora añadir la red SIAR del día al modelo? ¿Deja de fallar la red neuronal si predice la corrección? | 4.6 |
| 03.5 | ¿Se confirma en 2026 la media modelo + red? ¿Cómo se monta el servicio? | 4.7 |
| 03.4, 03.4.1, 03.4.2 | ¿Hay una fuente con licencia comercial que iguale a Open-Meteo? | 4.8 |
| 04 (fase A) | ¿Se puede prever la ET0 a 1–7 días? (exploratorio) | 4.9 |
| 05 | ¿Cuánto cambia el riego según la fuente de ET0? | 4.10 |
| 05.1 | ¿Se corrige la lluvia de Open-Meteo? ¿Cambia algo con Kc dual? ¿Cuál es el error de la ET0 semanal? | 4.11 |

El orden de los capítulos sigue el razonamiento, no la numeración: el 03.2 se planteó antes que el 03.1.2 y el 03.3, y el 03.5 confirma resultados de los tres. Los estudios en marcha (03.6, 04 fase B, 05.2) y los de la península (06, 07) se resumen en el capítulo 8 sin resultados.
