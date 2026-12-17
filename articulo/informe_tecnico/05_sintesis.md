# 5. Síntesis

Este capítulo junta lo que los estudios dicen por separado. No añade cálculos: las cifras de las tablas salen de los ficheros que se indican.

## 5.1 Qué fuente de ET0 usar en una parcela sin estación

Las mismas fuentes, medidas de tres formas, en estación no vista (F1). Diario y semanal: `studies/05_1_lluvia_kc_dual/results/error_semanal_mensual.csv` y `error_semanal_mae.csv`. Riego: error absoluto medio de e en suelo franco-arenoso, rango entre los seis cultivos (estudio 05, lluvia SIAR).

| Fuente | Qué necesita el usuario | RMSE diario 2020–25 / 2026 (mm/día) | MAE semanal 2020–25 / 2026 | MAE semanal abr–sep 2020–25 (08) | Sesgo semanal 2020–25 | Error de riego (05) |
|---|---|---|---|---|---|---|
| Open-Meteo crudo | nada | 0,752 / 0,638 | 20,3 % / 12,0 % | 12,4 % | +18,7 % | 12,6–29,9 % |
| PM de la estación más cercana | nada | 0,484 / 0,522 | 10,4 % / 8,6 % | 8,3 % | +1,3 % | 8,4–14,4 % |
| Open-Meteo + AHC mensual transferido | nada | 0,483 / 0,503 | 9,0 % / 8,5 % | 7,8 % | −0,1 % | 7,5–11,2 % |
| IDW de la red del día | nada (la red del día) | 0,434 / 0,457 | 9,1 % / 7,5 % | 7,2 % | +1,6 % | 6,9–12,3 % |
| **HGB-S0** | **nada** | **0,433 / 0,439** | **7,9 % / 6,9 %** | **7,0 %** | +1,4 % | **6,3–9,1 %** |
| HGB-S2 | termohigrómetro | 0,396 / 0,388 | 7,8 % / 6,1 % | n. d. | +3,0 % | 6,9–9,9 % |
| Media HGB-S0 + IDW | nada (la red del día) | 0,377 / 0,388 | 7,4 % / 6,1 % | 6,2 % | +1,5 % | 5,7–9,4 % |
| PM con viento corregido (08, 08.1) | nada | 0,463 / 0,455 | 9,2 % / 7,2 % | 7,7 % | n. d. | 7,9–11,8 % |

Ridge-S0, con las mismas entradas que HGB-S0: 0,484 / 0,491 mm/día y 10,1 % semanal (03.2, 08 y 08.1).

Lectura en cinco puntos:

0. **Una corrección sencilla del sesgo, sobre todo del viento, consigue casi lo mismo que el modelo** (08.1). HGB-S0 − físico da −0,030 en 2020–2025 y −0,016 en 2026; con la estación como unidad no hay diferencia concluyente, y en el riego tampoco. Qué aprende el modelo no se deduce de esta comparación.

1. **Corregir Open-Meteo es lo que importa.** Sin corregir, su ET0 sale casi un 19 % alta en la semana y en el riego eso es un 10–29 % de agua de más (05). Cualquier corrección deja el sesgo semanal por debajo del 2 % (salvo HGB-S2, +3 %).
2. **Entre correcciones, las diferencias son pequeñas pero tienen un orden estable.** En las tres métricas la estación más cercana queda la última de las corregidas y HGB-S0 por delante de la IDW y del AHC. En la semana, HGB-S0 gana a la estación más cercana con IC por debajo de 0 en 2020–2025 y en 2026 (−2,4 y −1,7 puntos de MAE). Frente a la IDW, solo en 2020–2025. Pero las ventajas son pequeñas y no se generalizan: con la estación como unidad, H1 y H2 quedan en el límite (*jackknife* hasta +0,002 y +0,013; 08). En abril-septiembre las diferencias se estrechan (HGB-S0 7,0 %, IDW 7,2 %). En el riego, HGB-S0 no se distingue del coeficiente mensual en ningún cultivo, y de la IDW solo en 3 de 6 (B5.2 y B5.3 no se cumplen; IC del 08).
3. **La media con la red del día es la mejor opción cerca de la red** (confirmada en 2026, 03.5), pero depende de que SIAR haya publicado el día: con la red de ayer, en diario, es peor que HGB-S0 solo (O3).
4. **Un termohigrómetro aporta poco** sobre HGB-S0 (−0,037 mm/día) y mete un sesgo positivo (+3 % en la semana).

**Para el servicio:** HGB-S0 como base (no depende de SIAR ni de ningún sensor), la media con la red cuando SIAR ha publicado el día (cómo y a qué hora lo decide el 03.6), y el error publicado en la semana: ~8 % de MAE.

## 5.2 La distancia a la red: las islas como experimento natural

En F1 la estación de entrenamiento más cercana está a 10–32 km, salvo IB08 (Menorca), a 93 km. En F2, al dejar fuera una isla entera, a 93–130 km. Lo que se ve, en tres estudios distintos:

| Fuera Ibiza (RMSE diario) | Estación más cercana | IDW | OM + AHC | HGB-S0 | Media HGB-S0 + IDW |
|---|---|---|---|---|---|
| 2020–2025 (03.2, 03.3) | 0,745 | 0,612 | 0,587 | **0,509** | Δ −0,004 frente a HGB-S0 |

| Fuera Menorca (RMSE diario) | Estación más cercana | IDW | OM + AHC | HGB-S0 | Media |
|---|---|---|---|---|---|
| 2020–2025 (03.2, 03.3) | 0,561 | 0,568 | 0,587 | **0,458** | Δ +0,015 frente a HGB-S0 |
| 2026 (03.5) | — | — | — | — | Δ +0,054 frente a HGB-S0 |

- **El error del modelo cambia menos con la distancia que el de la red.** Lejos de la red, HGB-S0 gana a todos los comparadores de vecindad (03.2, IC < 0), pero la distancia está mezclada con la identidad del sitio: IB01 está por encima del rango de altitud del entrenamiento e IB08 es donde Open-Meteo tiene más sesgo. Lo mismo se vio con los modelos de sensor del 03.1 (descriptivo).
- **La red como *input* del modelo se rompe lejos** (+0,12 a +0,17, 03.3; también con sensor, 03.1.2): la distancia a la red, casi constante por estación, parece actuar como identificador.
- **Media − HGB va en sentidos opuestos en los dos grupos de islas** (F2): pierde al dejar fuera Menorca (+0,015 en 2020–2025, +0,054 en 2026) y gana al dejar fuera Ibiza y Formentera (−0,004 y −0,045). Con una sola estación en Menorca, no permite fijar una regla de distancia; la dependencia de la distancia se estudia con más estaciones (H6.3, estudio 06).
- Con 3 islas y 1–2 estaciones en las pequeñas, esto es una pista, no una curva. La curva de distancia (25–100 km) es el estudio 06.

## 5.3 El error que queda es sesgo local, no ruido

- Sumar días apenas baja el error relativo (RMSE del 10,6 % semanal, 9,3 % mensual; 05.1). En HGB-S0, el 37 % de la suma de cuadrados del error semanal es el sesgo de la estación, el 12 % su variación por temporada y el 51 % residuo; en la IDW, 52, 8 y 40 % (08).
- En la finca peor servida, el error es mucho mayor que el medio: el percentil 90 de |e| del riego anual por estación-año con HGB-S0 va del 15 al 26 % según el cultivo, y la mediana del 2 al 8 % (08).
- En el balance, el error por finca es mayor que el medio: en IB08 e IB11 las fuentes corregidas se desvían entre −21 y +27 % en el total de 2020–2025 (05).
- Cada estación tiene un sesgo propio que ningún modelo entrenado con las demás conoce: es lo que el modelo local de V2 sí tenía (techo de 0,368 con piranómetro) y lo que se pierde fuera de la estación (03.1: +0,05 a +0,10).
- **Consecuencia:** la siguiente mejora tiene que venir de información sobre el sitio (terreno, entorno regado, red cercana), no de más variables meteorológicas. Con 8 estaciones de entrenamiento eso no se puede separar de la identidad de la estación; por eso va a Andalucía (06, adenda 3: terreno y NDVI del entorno).

## 5.4 Qué se puede afirmar y qué no

| Afirmación | Nivel de evidencia |
|---|---|
| Open-Meteo crudo sobreestima la ET0 en Baleares, sobre todo por el viento | Planificado (01), en las 9 estaciones y los 12 meses |
| HGB-S0 gana a la corrección mensual transferida y a la estación más cercana en estación no vista | Planificado (03.2, H1 y H2): H1 significativa pero pequeña (0,0002 por debajo del umbral práctico) y H2 0,001 por encima; ningún IC queda entero por debajo de −0,05; con la estación como unidad, en el límite (08): vale para estos 9 sitios, no se generaliza |
| La ganancia viene del modelo no lineal, no de usar más variables | HGB-S0 − Ridge −0,051, la única que aguanta los tres IC por estación (03.2, 08) |
| HGB-S0 gana lejos de la red | Secundario prerregistrado (03.2, F2), 3 estaciones: indicio |
| La media HGB-S0 + IDW mejora a los dos | **Confirmado** en datos nuevos (03.5) tras ser *post hoc* (03.2, 03.3) |
| Open-Meteo crudo riega un 10–29 % de más | Planificado (05); B5.1 falla en 1 de 12 combinaciones por 0,004 puntos |
| HGB-S0 tiene un error semanal de ~8 % de MAE (7 % de abril a septiembre) | Descriptivo (05.1); el MAE, sus IC y la temporada, *post hoc* (05.1 y 08) |
| El cambio de modelo de `best_match` hacia 2017 no perjudica | *Post hoc* (08): entrenar con 2017–2019 empeora +0,017, equivalente; mezcla homogeneidad y tamaño |
| El sesgo de Open-Meteo es sobre todo el viento | Diagnóstico (01) y comparador físico *post hoc* (08): corregir solo el viento quita el 76 % del sesgo |
| Una corrección física del viento consigue casi lo mismo que HGB-S0 | *Post hoc* (08.1): sin diferencia concluyente con la estación como unidad, en diario, en la semana y en el riego |
| Parte del «viento doble» es de SiAR, no de Open-Meteo | Criterio previo (09, H9.1 y H9.2): SiAR/AEMET 0,61; Open-Meteo/AEMET 1,31 (el *jackknife* incluye 1); pendiente del tutor |
| El sesgo de HGB-S0 es estable | **No** (08.1): cambia de signo en 2026; hay que recalibrar |
| El regadío del entorno explica el sesgo local | **Sin apoyo** (09), con 9 puntos |
| ERA5 del CDS puede sustituir a Open-Meteo con licencia comercial | Planificado (03.4.2), equivalente por 0,004 de margen; pendiente de confirmar en el 06 |
| Previsión semanal con ~8 % de error | Exploratorio (04, fase A); la fase B decide en noviembre de 2027 |
| La ventaja de Open-Meteo es su modelo IFS | Diagnóstico (03.4.2, Q4), por debajo del umbral de la regla |
| La lluvia de Open-Meteo cambió de régimen hacia 2017–2018 | *Post hoc* y descriptivo (05.1) |
