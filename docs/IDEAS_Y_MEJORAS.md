# Ideas, mejoras y cómo rentabilizar el proyecto

Documento **vivo e interno**. Recoge lo que se ha aprendido, las líneas que se podrían investigar y las formas de sacar algún provecho del trabajo. No es un plan congelado: cualquier idea que pase a estudio necesita su propio protocolo y criterios antes de ejecutarse.

**Cómo se mantiene:** al cerrar cada estudio se actualizan «Lo que sabemos hoy» y el estado de las líneas afectadas, y se añade una línea al registro de cambios del final. Las propuestas detalladas siguen en cada estudio (03.1 Parte V, 03.2 Parte V, 03.1.2); aquí solo se resumen y se priorizan.

Última actualización: 2026-12-02: estudio 07 (validación externa) preparado con criterios congelados; L27 (comparación en el Júcar). Antes, 2026-12-02: anotadas las decisiones pendientes tras el 03.4.2 y el 05.1 (L22–L26, adenda 3 del 06, estudio 07). Antes, 2026-12-02: cierre del estudio 03.4.2 (ERA5 horario del CDS, candidata abierta). Antes, 2026-12-01: cierre del estudio 03.4.1 (con los mismos inputs AgERA5 sigue peor). Antes, 2026-12-01: cierre del estudio 03.4 (AgERA5 no sustituye a Open-Meteo). Antes, 2026-12-01: cierre del estudio 05.1 (lluvia corregida, Kc dual, error semanal). Antes, 2026-12-01: estudios 06 (Andalucía y Extremadura), 03.4 (AgERA5) y 05.1 (lluvia, Kc dual, error semanal) preparados con criterios congelados. Antes, 2026-12-01: cierre del estudio 03.5 (confirmación 2026; O1 en curso). Antes, 2026-12-01: cierre del estudio 05 (balance hídrico, L1). Antes, 2026-11-30: 03.5 (confirmación 2026) preparado, fuentes del 05 ampliadas y prioridades revisadas. Antes, 2026-11-28: cierre del 03.3 (L3 y L5); 04 (fase A) y 05 preparados con sus prompts. Cómo se mantiene este documento: `docs/COMO_ACTUALIZAR.md`.

## 1. Lo que sabemos hoy

Cifras en mm/día de RMSE frente a PM_FAO56_V1, TEST 2020–2025, estación no vista (F1), salvo que se diga otra cosa.

1. **Open-Meteo crudo sobreestima la ET0 en Baleares un ~19 %** (unos 1.257 mm/año frente a 1.060; sesgo +0,54 mm/día). La causa es el viento de la rejilla (el doble que el medido) y un rango diurno de temperatura 5 °C demasiado estrecho (estudio 01). En el balance hídrico FAO-56 eso es regar un 10–29 % de más según el cultivo (+10 % en el tomate de verano, +29 % en los cítricos), y hasta un 57 % en la peor estación (estudio 05).
2. **Cualquier corrección quita casi todo ese error.** Coeficiente mensual transferido 0,483; estación SIAR más cercana 0,484; IDW del día 0,434; HGB-S0 (Open-Meteo + ML, sin sensor) 0,433 (03.2).
3. **En riego, todas las correcciones se parecen** (estudio 05). HGB-S0 es la fuente corregida con menos error por finca en 11 de 12 casos (6–9 % en suelo franco-arenoso), pero solo saca 0,6–3,2 puntos a la IDW, con significación en 3 de 6 cultivos. La PM de la estación más cercana, lo que hace la app SiAR, es siempre la peor corrección: hasta 10 puntos peor en el olivo arcilloso. Las medias del 03.3 y `residuo_IDW` no cambian el riego: menos de 2,1 puntos frente a HGB-S0.
4. **Lejos de la red, HGB-S0 gana con claridad.** Fuera Ibiza 0,51 frente a 0,61 (IDW) y 0,75 (estación más cercana); fuera Menorca 0,46 frente a 0,57 y 0,56 (03.2, F2). El error del modelo casi no cambia con la distancia y el de la red sí.
5. **Los modelos de pocos inputs de V2 transfieren, pero peor:** +0,05 a +0,10 al salir de su estación. Con solo temperatura no vale la pena; con piranómetro sí, pero es caro (03.1).
6. **Un termohigrómetro barato añade poco** a Open-Meteo + ML (−0,037) y mete un sesgo positivo de +0,09 (03.2).
7. **Las ANN no son mejores que los árboles con estos datos** y se rompen al extrapolar inputs estáticos (altitud o coordenadas fuera del rango de entrenamiento, sesgo de −2,5 en IB01). Predecir la corrección (PM − ET0_OM) no lo arregla; quitar la altitud sí, pero siguen peor que HGB (0,452 frente a 0,433). Un control de dominio (inputs fuera del rango de entrenamiento) separa exactamente esos fallos. HGB es el modelo de referencia (03.1, 03.2, 03.3).
8. **Las diferencias entre métodos corregidos (0,03–0,05 mm/día, 1–2 %) son despreciables en la práctica** frente a la incertidumbre del Kc (10–20 %) o la eficiencia del riego. Confirmado en litros (05): el sesgo de riego de las correcciones queda entre −0,4 y +6,6 % y su error por finca, en el 6–14 %. Lo que importa es corregir el sesgo de Open-Meteo y la robustez lejos de la red (en IB08 e IB11 las correcciones se desvían entre −21 y +27 %).
9. **Meter la red SIAR del día como input del modelo no ayuda** (HGB-S0 + IDW + distancia: 0,444 frente a 0,433) y empeora mucho fuera de isla (+0,12 a +0,17), probablemente porque la distancia a la red actúa de identificador de estación. **Promediar** HGB-S0 y la IDW del día sí, y **está confirmado en 2026** (03.5), datos que ningún estudio había mirado: 0,388 frente a 0,439 (HGB-S0) y 0,457 (IDW), Δ −0,052 y −0,069 con IC 95 % por debajo de 0. En 2020–2025 (post hoc) daba 0,377. Con termohigrómetro la media HGB-S2 + IDW también se confirma, pero gana poco (0,362 frente a 0,388). Pierde donde la red está lejos: IB08 (Menorca) en 2020–2025 y en 2026 (+0,054), y fuera Menorca en F2.
10. **Con sensor propio pasa lo mismo que con Open-Meteo (03.1.2).** La red mejora siempre al sensor solo (−0,06 a −0,18), pero sensor + red mínima como input solo gana a la IDW con piranómetro (0,362 frente a 0,434); con termohigrómetro empata (0,435) y fuera de la isla empeora (Ibiza 0,608 frente a 0,532 del sensor solo). La media simple termohigrómetro + IDW (post hoc) da 0,410 y 0,489 en Ibiza (IDW 0,612). La red del día anterior hace perder casi todo (+0,094). A d+1 se gana a la persistencia (−0,04 a −0,06) pero el sensor no aporta sobre la red.

11. **Con la ET0 corregida, el error que manda en el riego es la lluvia** (05, 05.1). Con la lluvia de Open-Meteo, que reparte la lluvia en más días (21 % frente a 14 % de días con más de 1 mm) y da más lluvia útil, las fuentes corregidas riegan un 2–12 % de menos que con la PM y la lluvia SIAR, y su error por finca sube 1–6 puntos. En Open-Meteo crudo los dos errores se compensan en parte (+5 a +17 %). **No se corrige con el histórico de Open-Meteo** (05.1, L1 0 de 6): su lluvia `archive` cambió hacia 2017–2018 (del 74 % al ~104 % de la de SIAR, con más días de lluvia), y el mapeo de cuantiles aprendido en 2004–2019 la sube un 30 %. Un umbral de 2 mm quita el sesgo pero no el error por finca; la IDW de la lluvia SIAR es la mejor señal cerca de la red (sin significación). Con **Kc dual** la penalización se reduce a la mitad donde hay suelo desnudo (almendro, olivo, tomate), pero no en el césped ni en los cítricos (L2, 1 de 6): la conclusión del 05 se mantiene. Un servicio de riego necesita lluvia observada (SIAR cercana o radar) o una corrección entrenada solo con el régimen actual de Open-Meteo.
12. **Para servir «la ET0 de ayer»** (03.5): HGB-S0 aplicado a la Open-Meteo del mismo día (`historical_forecast`), sin esperar al reanálisis, pierde solo +0,023, así que el modelo entrenado con `archive` vale en el servicio. La media con la red **de ayer** no sirve (+0,139 frente a la media con la red del día y peor que HGB-S0 solo): la media depende de que SIAR haya publicado el día. A qué hora lo publica (O1) se está midiendo con una consulta propia cada hora (resultado hacia enero de 2027).
13. **Error de la ET0 semanal, la cifra de precisión del servicio** (05.1): con HGB-S0, unos 2,2 mm por semana (10,6 % en 2020–2025, 8,7 % en 2026) y unos 8 mm por mes (9 %); con la media HGB-S0 + IDW, 9,7 % y 7,8 %; Open-Meteo crudo, 23 % y 15 %. Acumular apenas baja el error relativo: es sesgo local que persiste, no ruido.

## 2. Líneas de investigación

Viabilidad: **alta** (indicio a favor o base sólida), **media** o **baja**. Coste: **bajo** (sin datos nuevos ni entrenamiento pesado), **medio** o **alto**.

| # | Línea | Por qué interesa | Viabilidad | Coste | Estado |
|---|---|---|---|---|---|
| L1 | **Balance hídrico por fuente de ET0** (estudio 05) | Traduce los deltas de RMSE a agua y euros; es el mensaje para vender el trabajo | alta | bajo | **ejecutado** (2026-11-30, PR #40); ver «Lo que sabemos hoy» 1, 3, 8 y 11 |
| L2 | **Previsión D+1…D+7** (estudio 04) | Es lo que la red no da y lo más útil para programar el riego | media-alta | medio | fase A preparada; capturas Open-Meteo y ECMWF en marcha |
| L3 | **ML + red: corrección residual de HGB-S0 con la red del día** (regresión-kriging o IDW de los residuos) | La media simple HGB-S0 + IDW ya da 0,377 (−0,056); interpolar los residuos es la forma con base geoestadística | alta | bajo | **03.3: la red como input no aporta (caso 4). 03.5: la media HGB-S0 + IDW queda confirmada en 2026 (0,388, caso 1 con interés práctico) y pasa a brazo principal prerregistrado en L4**. Propuestas del 03.3 (valoración en su README): peso de la red que baje con la distancia (L21), ablación sin `d1_km` y variante S0+R3, media con la red de ayer |
| L4 | **Andalucía: distancia de cruce** (a partir de qué distancia a la red gana cada fuente, con y sin sensor propio) | ~100 estaciones, relieve y distancias de 50–100 km; base de un artículo serio y de un mapa de decisión. Método: exclusión por radio (ver abajo) | alta | medio | datos en captura (SIAR Sync V3) |
| L5 | **Objetivo residual y control de dominio** (predecir PM − ET0_OM, quitar o recortar altitud, avisar fuera de rango) | Evita los fallos silenciosos de las ANN; imprescindible en un servicio | alta | bajo | **03.3: objetivo residual equivalente con HGB e insuficiente para la ANN; ANN aparcadas; control de dominio adoptado**. Pendiente: aviso de dominio por modelo, no por input (con HGB el error fuera de dominio es el mismo; hoy salta en el 32 % de las filas) |
| L6 | **Incertidumbre por predicción** (cuantiles o intervalos conformes en LOSO) | «4,2 ± 0,4 mm» vale más que «4,2»; pocos servicios lo dan | alta | bajo | idea |
| L7 | **Reconstrucción histórica de la ET0 de Baleares desde 1940** con el reanálisis corregido, y su tendencia | Muy divulgable; serie insular de 85 años; ya tenemos el pipeline. Supone que la corrección de 2004–2019 vale hacia atrás | media | bajo | idea |
| L8 | **Control de calidad de la red SIAR** con los residuos de Open-Meteo + ML (detectar sensores que derivan o fallan) | Útil para el MAPA y para depurar nuestra propia referencia; publicable | media | medio | idea |
| L9 | **Dónde faltan estaciones** (diseño de red con la distancia de cruce) | Interesa a la administración | media | medio | depende de L4 |
| L10 | **Validación con lisímetro** (Albacete, Badajoz) | Responde a la crítica de que la referencia es PM calculada; con el grupo del tutor | media | medio | idea; depende de acceso a datos |
| L11 | **Robustez a un sensor de usuario** (degradar T y HR con errores típicos de sensores baratos) | Saber cuánto sobrevive la mejora de S2 | alta | bajo | idea (03.2 Parte V-E) |
| L12 | **Altura e interior** (estaciones > 120 m) | Ninguna estación de entrenamiento supera 120 m; la Tramuntana pasa de 1.000 | media | medio | idea (03.2 Parte V-C) |
| L13 | **ANN con contexto temporal o espacial** (varios días seguidos, rejilla alrededor del punto) | Es donde las redes sí suelen ganar a los árboles; tiene sentido con Andalucía | media | alto | idea |
| L14 | **Fuentes con licencia comercial** (ERA5/ERA5-Land, datos abiertos de ECMWF, AEMET) en lugar de la API gratuita de Open-Meteo | Requisito para cualquier uso con anuncios o de pago (ver sección 4) | alta | medio | captura ECMWF en marcha; **03.4 y 03.4.1 ejecutados: AgERA5 empeora el modelo (+0,083) y con los mismos inputs que Open-Meteo también (+0,086)**; **03.4.2: ERA5 horario del CDS (CC-BY) agregado como Open-Meteo es equivalente por poco (+0,026); candidata**; ERA5-Land +0,050 no; la ventaja de Open-Meteo es sobre todo el IFS; queda confirmarla en el 06 y, si se quiere cerrar la distancia, el IFS histórico |
| L15 | **Sesgo positivo con sensor (S1, S2)** | +0,09 mm/día; se acumula en el balance | media | bajo | sin investigar |
| L16 | **Resolución subdiaria** (datos horarios de Open-Meteo y SIAR) | Antes «03.4» en la Parte V del 03.1; el rango diurno es la variable que más falla | media | medio | idea |
| L17 | **Terreno y emplazamiento como inputs** (altitud relativa a la celda del reanálisis, pendiente, orientación, posición en el relieve a 1/5/20 km, distancia a la costa, cobertura del suelo; modelo digital de elevación) | La orografía suavizada del reanálisis explica parte del error de temperatura y viento; hay base en la literatura (reducción de escala de ERA5 con topografía y descriptores de satélite). Con 9 estaciones bajas es solo un identificador: se prueba en Andalucía, por ablación (ver abajo) | media-alta | medio | idea; depende de L4; comprobar licencia del MDE para uso comercial |
| L18 | **Satélite y radar** como datos adicionales: radiación de satélite (CM SAF SARAH-3), ET0 de satélite (LSA SAF METREF), radar de lluvia de AEMET, NDVI/Kcb de Sentinel-2 | Radiación y ET0 de satélite como fuente alternativa o comparador; lluvia de radar para el balance hídrico; Kcb para el cultivo real | media | medio | idea; ver abajo |
| L19 | **Presión, tendencia, gradiente y nubosidad como inputs adicionales** (de Open-Meteo `archive`: presión a nivel del mar y en superficie, nubosidad) | La presión no entra en PM, pero describe la situación sinóptica que condiciona viento y nubosidad, las variables que más fallan. Más informativas: la tendencia a 24 h y el gradiente entre dos puntos alejados (viento geostrófico). A diferencia de los datos estáticos, es igual para todas las estaciones el día dado: no identifica estación | media | bajo | idea; variante de la propuesta H del 03.2 |
| L20 | **ET0 de satélite (LSA SAF METREF) como comparador** | ET0 diaria independiente a 3 km, 2004–hoy, CC BY 4.0, con registro. Comparador gratuito y con licencia clara frente a HGB-S0, la IDW y Open-Meteo | media-alta | bajo | idea; comprobar primero que cubre Baleares y su calidad |
| L21 | **Peso de la red que baje con la distancia** (w(d1): media 0,5 · HGB-S0 + 0,5 · IDW cerca de la red y solo HGB-S0 lejos, con rampa o corte ajustado en DESARROLLO) | La media empeora donde la red está lejos (IB08 a 93 km: 0,474 frente a 0,458; fuera Menorca +0,015). Recoge eso sin meter `d1_km` en el modelo | media-alta | bajo | idea (03.3); se diseña aquí y se estima en Andalucía con L4 |
| L22 | **Entorno regado de la estación** (fracción regada o NDVI de verano en 1 y 5 km, Sentinel-2 o cartografía de regadío) | Las estaciones SIAR están en parcelas regadas: el «efecto oasis» enfría y humedece el aire y Open-Meteo no lo ve. Principal sospechoso del sesgo local persistente (05.1) | media-alta | medio | idea; ablación en el 06 (adenda 3) |
| L23 | **Homogeneidad de la fuente** (régimen de `best_match`: ERA5 hasta ~2016, IFS 9 km desde 2017) | HGB-S0 se entrena sobre todo con ERA5 y se usa con IFS; la lluvia ya mostró el salto (05.1). Probar entrenar solo con 2017–2019 en el 06 (130 estaciones × 3 años) y documentar qué modelo sirve Open-Meteo cada año | alta | bajo | idea; verificación pendiente |
| L24 | **Entrenar con varias redes o regiones a la vez** (Baleares + península; o península sola aplicada a Baleares) | Baleares solo tiene 8 estaciones de entrenamiento: más estaciones podrían reducir el sesgo local. Probar LOSO en Baleares con el entrenamiento ampliado y la transferencia sin ninguna estación balear | alta | bajo | idea; **transferencia península → Baleares incluida como informativo en el 07** |
| L25 | **ET0 semanal operativa con las latencias reales** (lo que se sabe el lunes a primera hora de la semana anterior, con el retraso real de SIAR, de Open-Meteo `archive` y de ERA5) | El regante suele programar por semanas; con la red de ayer la media sigue ganando en la semana (05.1). Repetir el error semanal con las latencias medidas en O1 | alta | bajo | idea; espera O1 (~28 días) |
| L26 | **Archivo IFS propio con licencia** (capturar ECMWF abierto a máxima resolución, CC-BY desde oct-2025) | Open-Meteo construyó su archivo IFS 9 km desde 2017 guardando las ejecuciones de ECMWF; con datos abiertos nosotros podemos hacer lo mismo desde ahora. Fuente operativa con licencia del mismo tipo (IFS) que la que mejor funciona. Pasar la captura `ecmwf_ifs` de 0,25° a la resolución nativa si está disponible | media-alta | bajo | idea |
| L27 | **Comparación con la interpolación dinámica de la UPV en el Júcar** (García-Prats et al., *Agric. Water Manag.* 287, 2023: 63 estaciones SIAR, 13–14 retenidas, 2022; en su comunicación al Congreso Nacional de Riegos 2023 dan un **MAE diario de 0,24–0,30 mm/día** con ET0 media de 3,37: ~7–9 %. Nuestro HGB-S0 en Baleares, sin red: MAE 0,315 con media 2,88, ~11 %; la estación vecina 0,363) | Es el método publicado más cercano a nuestra IDW y media, de un grupo cercano al del tutor: comparar HGB-S0 y la media en sus mismas estaciones y año. Sus cifras de validación están solo en una figura (R² y NSE 0,95); su «~10 %» no es un error de validación, sino la diferencia entre la estación asignada y su mapa | media-alta | bajo | idea; **después del 07** (el Júcar incluye estaciones de Albacete y Cuenca, que son ciegas para el 07); mejor proponerlo con el tutor |

### Método para L4: exclusión por radio

Para cada estación evaluada se quitan del entrenamiento y de la IDW todas las estaciones a menos de r km (r = 0, 25, 50, 75, 100). Así la curva de error frente a distancia es **controlada**, no limitada a las distancias que haya por casualidad. Se comparan: estación más cercana, IDW, Open-Meteo/ERA5 + ML sin sensor y con sensor (T; T + HR). El resultado es una regla de decisión: «si tu estación SIAR está a menos de X km, úsala; si no, usa esto; el sensor propio compensa solo si…». Protocolo prerregistrado, como los estudios 03.

### L17: terreno y emplazamiento (diseño previsto para Andalucía)

Ablación sobre Open-Meteo/ERA5 + ML, validada con estaciones retenidas: (1) sin datos estáticos; (2) + altitud relativa a la celda; (3) + descriptores de terreno; (4) + distancia a la costa; (5) + cobertura del suelo. Error por tipo de lugar (costa, interior, ladera, valle). No se usan curvas de nivel en bruto: se derivan descriptores de un modelo digital de elevación. Con pocos puntos de entrenamiento, cualquier dato estático actúa como identificador (03.1 y 03.2); por eso no se prueba en Baleares. Una ANN con parches de terreno solo tiene sentido con cientos de estaciones. Referencia: arXiv 2608.12271 (topografía explica la mayor parte del residuo de temperatura; descriptores de satélite ayudan al viento).

### L18: satélite y radar (qué aporta cada uno)

| Dato | Para qué sirve aquí | Valoración |
|---|---|---|
| **CM SAF SARAH-3** (radiación en superficie, 0,05°, cada 30 min, 1983 hasta hoy en tiempo casi real; gratuito, hay que mostrar «copyright EUMETSAT») | Mejor radiación que la del reanálisis en días con nubes. En el estudio 01 la radiación de Open-Meteo ya era buena, así que el margen es pequeño | media-baja para corregir. **No se abre línea propia**: se añade como variante de L19 solo si los errores de radiación de Open-Meteo resultan relevantes |
| **LSA SAF METREF** (ET0 diaria de satélite a 3 km, 2004–hoy, CC BY 4.0, con registro) | Es una ET0 independiente ya calculada: comparador gratuito y con licencia clara | **se apunta como L20** (comprobar cobertura de Baleares) |
| **Radar de lluvia de AEMET** (conjuntos abiertos; licencia por confirmar) | Lluvia observada para el balance hídrico (estudio 05); no afecta a la ET0 | **media-alta tras el 05**: con la lluvia de Open-Meteo el riego se desvía un 2–12 %, tanto como entre fuentes de ET0. Sin línea propia todavía: variante del 05 (lluvia de radar frente a SIAR) al montar el prototipo |
| **Sentinel-2 (NDVI, Kcb)** | Cultivo real de la parcela (la app SiAR ya los usa) | **fuera de alcance por ahora**: es coeficiente de cultivo, no ET0 (la app SiAR ya lo ofrece) |
| **Presión atmosférica** | En FAO-56 solo entra por la constante psicrométrica y se obtiene de la altitud. La presión absoluta no aporta; su tendencia y su gradiente sí podrían | **se apunta como L19** |

Satélite y radar mejoran sobre todo la **nubosidad y la lluvia** (previsión a corto plazo y balance), no el sesgo de viento que domina el error de Open-Meteo.

### Próximos estudios

| Estudio | Líneas | Estado | Necesita Kaggle |
|---|---|---|---|
| 03.1.2 sensor + red | L3, L4, L11 | **ejecutado** (2026-11-28, PR #27); conclusiones y propuestas en las Partes X y XI de su README | hecho (4 sesiones) |
| 03.3 Open-Meteo + ML + red, objetivo residual | L3, L5 | **ejecutado** (2026-11-28, PR #28; valoración y propuestas en PR #29) | hecho (1 sesión) |
| ~~03.3.1 complementos baratos del 03.3~~ | L3, L5 | **absorbido o aparcado (2026-11-30)**: (1) la media con la red de ayer pasa al 03.5 (O3); (2) la ablación de `d1_km` y S0+R3 se hace en Andalucía (L4), no en Baleares; (3) el aviso de dominio por modelo se define al montar el prototipo | — |
| 03.5 confirmación 2026 | L3, L4 | **ejecutado** (2026-12-01, PR #36 datos, #38 resultados, #39 sonda O1): C1, C2 y C3 se cumplen (caso 1, con interés práctico); O2 usable (+0,023); O3 no sirve (+0,139); **O1 en curso** (28 días de capturas propias) | no (local) |
| 05 balance hídrico | L1 | **ejecutado** (2026-11-30, criterios PR #35, código PR #37, resultados PR #40): B5.1, B5.2 y B5.3 no se cumplen (B5.1 por 0,004 puntos en el tomate arcilloso); B5.4: las medias no cambian el riego | hecho (local) |
| 04 fase A previsión | L2 | prompt listo | probablemente no |
| **03.4 AgERA5** (Copernicus, CC-BY) | L14 | **ejecutado (2026-12-01)**: A1 no se cumple, AgERA5 peor en +0,083 (2026: +0,076); no pasa a fuente del servicio ni del 06. Descarga por punto en `tools/fetch_agera5.py` (sirve para el 06) | no |
| **03.4.1 AgERA5 con los mismos inputs** | L14 | **ejecutado (2026-12-01)**: con paridad (8 y 8, sin viento máximo) AgERA5 sigue peor (+0,086; 2026 +0,082); caso 3, el 03.4 se mantiene. El viento máximo no aporta (+0,000) y la HR no mejora AgERA5 (+0,003) | no |
| **03.4.2 Fuente abierta que iguale a Open-Meteo** | L14 | **ejecutado (2026-12-02)**: caso 1, ERA5 horario del CDS +0,026 [−0,000; +0,050], equivalente por TOST (2026 +0,015); ERA5-Land +0,050 y AgERA5 +0,087 no; HR horarias sin efecto; Open-Meteo-ERA5 +0,048 (la ventaja es sobre todo el IFS); procesado validado (Q5 +0,000) | no (Actions) |
| **06 Andalucía y Extremadura** | L4, L17, L21, L14 | **plan, criterios congelados antes de los datos, prompt listo (2026-12-01)**: distancia de cruce con exclusión por radio, réplica de la media, peso según distancia, terreno y AgERA5 en paralelo. Fase 0 (catálogo y descargas de Open-Meteo y AgERA5) puede empezar ya | sí (HGB con ~1 M de filas) |
| 05.1 lluvia corregida, Kc dual y error semanal | L1 | **ejecutado** (2026-12-01, PR #46 tabla de Kc dual, #59 datos y código, resultados en el PR de cierre): L1 no (0 de 6, la lluvia de Open-Meteo no es estacionaria), L2 no (1 de 6); regla: lluvia de Open-Meteo con aviso; ET0 semanal con HGB-S0 ~10 % | hecho (local) |
| **07 validación externa** (Castilla-La Mancha, Murcia; Galicia descriptiva) | L24, L4 | **plan, criterios congelados (2026-12-02)** antes de calcular ninguna PM de esas regiones y antes de los resultados del 06; ERA5 ya, Open-Meteo cuando acabe la descarga del 06; cálculo cuando el 06 esté cerrado | probablemente no |
| **05.2 lluvia de una finca sin pluviómetro** (Baleares) | L18 (radar), lluvia del servicio | **plan (2026-12-03)**, criterios congelados al fusionar su PR: SIAR + AEMET, radar OPERA ajustado, EURADCLIM (techo), IMERG; efecto en el riego del 05 | no |

**Orden recomendado (2026-12-01, tras el 05 y el 03.5):**
14. **AgERA5 (Copernicus, CC-BY) no sustituye a Open-Meteo en el modelo** (03.4). Crudo es algo mejor (0,711 frente a 0,752, sesgo +0,43 frente a +0,54; mismo origen: viento doble y rango diurno 5 °C estrecho), pero HGB-S0 con AgERA5 da 0,516 frente a 0,433 (+0,083, IC 95 % [+0,064; +0,103]), y 2026 lo confirma (+0,076). La validación interna ya lo anticipaba y empeora en 8 de 9 estaciones; con termohigrómetro la diferencia baja a +0,027. Publica con 8 días de retraso. **El 03.4.1 descarta que fuera por los inputs:** con los mismos 8 en las dos fuentes, +0,086 [+0,065; +0,108] (2026 +0,082); quitar el viento máximo a Open-Meteo no cambia nada y darle la HR a AgERA5 tampoco; su HR cruda es además peor frente al sensor (RMSE de la HR media 8,9 % frente a 7,3 %). **El 03.4.2 encuentra una vía abierta:** ERA5 horario del CDS (CC-BY, 0,25°), agregado al día como Open-Meteo (corrección de altitud incluida), queda a +0,026 [−0,000; +0,050] (2026 +0,015), equivalente por TOST pero por poco: pierde en 8 de 9 estaciones y compensa con IB11. ERA5-Land (0,1°) queda a +0,050 y no pasa; las HR horarias no aportan. La ventaja de Open-Meteo es sobre todo el IFS de 9 km (su propio ERA5: +0,048). Para un servicio comercial hay ahora dos vías: **ERA5 del CDS (candidata; conviene confirmarla en el 06)** o la suscripción de Open-Meteo / servidor propio. El 06 sigue con Open-Meteo como fuente principal.

La ET0 de Baleares está resuelta en lo que importa para regar: corregir Open-Meteo quita el 10–29 % de riego de más, y entre correcciones las diferencias caben en la incertidumbre del Kc. Lo que queda por ganar está en **otra región** (06), en **la licencia** (03.4), en **la lluvia** (05.1) y en **la previsión** (04).

1. **Ya:** la **fase 0 del 06** (el 03.4 ya está hecho, 2026-12-01: AgERA5 no sustituye a Open-Meteo). El 05.1 ya está hecho (2026-12-01) (catálogo y descargas de Open-Meteo y AgERA5 para Andalucía y Extremadura, que llevan días).
2. **06, Andalucía y Extremadura**, en cuanto llegue la PM: criterios ya congelados.
3. **O1** (latencia de SIAR, ~28 días): decide si el servicio ofrece la media o solo HGB-S0. **Propuesta para el servicio: HGB-S0 por defecto** (no depende de SIAR y da el mismo riego; 05, B5.4); la media, como opción diaria cerca de la red cuando SIAR haya publicado.
4. **Prototipo personal** con HGB-S0, la previsión y el balance, sobre Open-Meteo (el 03.4 y el 03.4.1 descartan AgERA5, también con los mismos inputs; para cobrar o poner anuncios hace falta la suscripción de Open-Meteo o un servidor propio).
5. **04 fase A** (previsión).

**Regla de coste:** no se prerregistran brazos de ANN salvo con contexto temporal o espacial (L13).

**Ideas nuevas (2026-12-01), sin estudio todavía:**
- **Calibración de finca:** el error de riego por finca es mayor que el medio (IB08, IB11: hasta ±20 %). Medir cuánto baja con pocas semanas de datos del sitio y, a largo plazo, con un sensor de humedad del suelo barato del usuario, que mide el resultado real (ET0 × Kc).
- **Lluvia de satélite y radar** para el servicio: IMERG (NASA, ~10 km, desde 1998; la versión final llega con meses de retraso, sirve para entrenar) y el radar de AEMET (licencia e histórico por verificar). El 05.1 refuerza la idea: la lluvia cuesta 1–6 puntos de error por finca y la de Open-Meteo no se corrige con su propio histórico.
- **Corrección de la lluvia de Open-Meteo con su régimen actual** (tras el 05.1, post hoc): entrenar el umbral o el mapeo solo con 2018 en adelante y confirmarlo en 2026, que tiene lluvia SIAR y de Open-Meteo. Pocos años; prerregistrar antes de mirar 2026.
- **Avisar en el servicio** de que la lluvia de Open-Meteo reparte la lluvia en más días (regla del 05.1) y publicar el error semanal de la ET0 junto a la recomendación de riego.
- **Producto «cuánto regar esta semana»:** previsión (04) + balance + error semanal publicado (~10 % con HGB-S0, 05.1). La lluvia, de momento la de Open-Meteo con aviso o la SIAR cercana.

### Pendiente de decidir (anotado el 2026-12-02, revisión tras el 03.4.2 y el 05.1)

**Hallazgo que orienta todo:** el error que queda es **sesgo local persistente**, no ruido. El error semanal de HGB-S0 es de 2,2 mm; con errores diarios independientes sería ~1,1 mm (05.1). La siguiente mejora tiene que venir de información sobre el sitio (terreno L17, entorno regado L22, red cercana), no de más variables meteorológicas.

1. **Adenda 3 del 06** — **congelada el 2026-12-02** (`config/thresholds_v6_3.json`). (solo informativos, sin cambiar hipótesis). **Ojo: debe fusionarse antes de calcular ninguna PM de Andalucía o Extremadura**; si no, queda como *post hoc* en esas regiones.
   - Brazo ERA5 del CDS, para confirmar fuera de Baleares la vía con licencia (03.4.2: equivalente por poco, gracias sobre todo a IB11; pierde en 8 de 9 estaciones y tiene más sesgo).
   - HGB-S0 entrenado solo con 2017–2019 (régimen IFS, L23), junto a la adenda 2 (2000–2019): «¿más datos o datos homogéneos?».
   - Entorno regado de la estación (L22), en ablación junto al terreno.
   - Error semanal y sesgo por estación en todos los métodos.
2. **Estudio 07, validación externa** — **preparado y congelado el 2026-12-02** (`config/thresholds_v7.json`, `studies/07_validacion_externa/`): Galicia descriptiva (solo 4 estaciones SIAR), margen semanal del 5 %, predicción del error registrada antes de calcular. Planteamiento original: en Castilla-La Mancha, Murcia y Galicia: entrenar con Andalucía y Extremadura y aplicar **sin reentrenar** a regiones nunca vistas. Galicia, atlántica y nublada, es la prueba más dura y donde la radiación de satélite (SARAH-3) podría aportar. Prerregistrar antes de calcular su PM y empezar ya las descargas de Open-Meteo y ERA5 para esos puntos.
3. **L24:** Baleares con entrenamiento ampliado (Baleares + península) y transferencia península → Baleares.
4. **Métrica principal de los próximos criterios:** error semanal y sesgo por estación; el RMSE diario, secundario. **Aplicado por primera vez en el 07** (margen del 5 % de la ET0 semanal, justificado con la incertidumbre de la propia estación, la eficiencia del riego y el Kc).
5. **Verificar el régimen de `best_match`** por año (L23).
6. **Vía comercial, sin estudio:** preguntar a Open-Meteo el precio de la licencia comercial y si es aceptable entrenar con datos descargados de su API gratuita (datos CC BY) y servir con la de pago; valorar el archivo IFS propio (L26).
7. **L25:** error semanal operativo con las latencias reales, cuando termine O1.

### No recomendado

- Más estudios en Baleares sobre el contexto del sitio (costa, terreno, peso según distancia, ablación de `d1_km`): con 8 estaciones de entrenamiento no se puede separar de la identidad de la estación. Van a Andalucía.
- Más brazos con la red como *input* del modelo: falla en tres variantes y dos estudios (03.1.2, 03.3).

- Seguir partiendo en subestudios diferencias de 0,02–0,04 mm/día de RMSE diario: no cambian ninguna decisión de riego (punto 8).
- ANN tal cual con altitud o coordenadas como input (fallan dos veces: 03.1 y 03.2). Tampoco como modelo de punto con objetivo residual o sin altitud: quedan por detrás de HGB (03.3); solo con contexto temporal o espacial (L13).
- Más brazos con la red SIAR como input del modelo, salvo la ablación del 03.3.1: Ridge, HGB y HGB con sensor fallan igual (03.3).
- Recortar la altitud con árboles: no hace nada por construcción (03.3).
- Coordenadas o identificadores de estación como input con pocas estaciones de entrenamiento (memorizan).

## 3. Publicación

**Qué es nuevo y qué no.** Validar ML de ET0 en estaciones no vistas está establecido. Corregir reanálisis con ML también: un estudio de 2026 en Turquía entrena RF y XGBoost con variables de ERA5-Land contra la PM de 33 estaciones y obtiene RMSE 0,43 mm/día, como nosotros, pero con separación **temporal**, no espacial (Agronomy 16(2), 253). Lo que distingue a este proyecto:

1. Comparación, en una ubicación **sin estación** y con **protocolo prerregistrado**, de las opciones reales del usuario: sensor barato, red (vecina, IDW) y reanálisis corregido.
2. Dependencia de la **distancia a la red**, con las islas como experimento natural (y, después, Andalucía).
3. **Traducción a riego** (balance hídrico) en lugar de solo RMSE.
4. Código y datos abiertos y reproducibles.

**Artículo posible.** «¿De dónde sacar la ET0 en una finca sin estación: interpolar la red, corregir un reanálisis o instalar un sensor barato?». Con Baleares sola: revista modesta (Agronomy, Water, Atmosphere, Spanish Journal of Agricultural Research). Con Andalucía y el balance hídrico: Agricultural Water Management o Computers and Electronics in Agriculture. Escribirlo con el tutor (grupo UIB/UPV) mejora mucho las opciones.

**Debilidades que señalará un revisor:** 9 estaciones bajas y costeras, referencia calculada, efectos pequeños en RMSE. Se responden con Andalucía (L4), el balance (L1) y, si se puede, el lisímetro (L10).

## 4. Cómo rentabilizar (aunque sea poco)

**Condición previa de licencia.** La API gratuita de Open-Meteo es solo no comercial, y sus condiciones cuentan como comercial **cualquier web o app con suscripciones o anuncios**. Las **donaciones voluntarias sí están permitidas**. Con anuncios o cobro hay que pagar su API o cambiar de fuente (L14). SiAR: citar siempre la fuente; el uso comercial no se menciona de forma explícita y hay que confirmarlo con el MAPA antes de cobrar.

| Opción | Qué es | Ingresos esperables | Esfuerzo | Licencia |
|---|---|---|---|---|
| R1. Proyecto con la UIB (innovación agraria, grupos operativos, digitalización) | Proyecto financiado con el tutor y una comunidad de regantes o un ayuntamiento | El único camino con dinero real a corto plazo | medio-alto | sin problema |
| R2. Web gratuita + donaciones (Ko-fi, GitHub Sponsors) | ET0 corregida por zona, mapa y aviso del sesgo de Open-Meteo | Simbólicos | bajo | compatible con la API gratuita |
| R3. Boletín semanal por Telegram o correo («cuánto regar esta semana en tu zona») | ET0 de la semana y la previsión, por zona y cultivo | Simbólicos; un patrocinador local (vivero, tienda agrícola) pagaría más que la publicidad | bajo | patrocinio = comercial: revisar |
| R4. Integración con riego doméstico inteligente (Home Assistant, OpenSprinkler) | Endpoint de ET0 corregida para Baleares; mensaje: «tu riego inteligente riega un ~19 % de más» | Donaciones; visibilidad | medio | donaciones sí; de pago, no |
| R5. Auditorías de riego (golf, hoteles, ayuntamientos, comunidades de regantes) | Agua aplicada frente a ET0 corregida y balance (L1) | Por encargo | alto (trabajo activo) | uso comercial: fuente con licencia (L14) |
| R6. Reputación: artículo, repo abierto, divulgación | Artículo con el tutor, notas de prensa (L7), charlas | Indirecto: consultoría, colaboraciones, empleo en el sector | medio | sin problema |
| R7. Curso o material docente («ML con datos agroclimáticos abiertos») | Basado en este repo reproducible | Bajos | medio | educativo: no comercial si es gratuito |
| R8. Publicidad programática | Anuncios en la web | Muy bajos (nicho de pocas miles de visitas al mes) | bajo | **no** con la API gratuita |

**Fuentes con licencia que permiten cobrar o poner anuncios** (comprobado el 2026-11-27; confirmar siempre el texto vigente):

| Fuente | Uso | Condición |
|---|---|---|
| ERA5 / ERA5-Land (Copernicus) | Histórico para entrenar | CC-BY desde el 2 de julio de 2025; citar la fuente |
| ECMWF datos abiertos en tiempo real (IFS, AIFS) | Previsión diaria | CC-BY-4.0 desde octubre de 2025; citar a ECMWF |
| AEMET OpenData | Observación y previsión municipal | Reutilización comercial permitida citando «Fuente: AEMET» y sin sugerir aval; sus salidas de modelo no son abiertas |
| Météo-France AROME | — | Abierto pero solo Francia: no sirve |

Camino para un servicio de pago o con anuncios: entrenar con ERA5, predecir con ECMWF y **revalidar con la misma fuente que se usará en producción** (un modelo entrenado con Open-Meteo no se traslada sin comprobarlo). **El 03.4 lo comprobó con AgERA5 y no pasa** (+0,083), ni con los mismos inputs que Open-Meteo (03.4.1, +0,086): el 03.4.2 encuentra que **ERA5 horario del CDS** (CC-BY), agregado como Open-Meteo, sí es equivalente (+0,026, por poco): es la vía abierta candidata, con ERA5 publicado unos 5 días tarde y la previsión abierta de ECMWF para los días recientes. La alternativa sigue siendo la suscripción comercial de Open-Meteo. La referencia SIAR exige además confirmar con el MAPA el uso comercial. Los puntos de L14 y de la captura ECMWF están en `studies/04_prevision_et0/`.

**Recomendación:** R2 + R3 como escaparate y para validar interés, R1 con el tutor como vía de financiación y R6 como objetivo de fondo. R8 no compensa.

## 5. Preguntas abiertas

- ¿Qué fuente con licencia comercial reproduce mejor a Open-Meteo en Baleares (L14)? AgERA5 no (03.4, +0,083; con los mismos inputs, 03.4.1, +0,086). ERA5 horario del CDS sí, por poco (03.4.2, +0,026). ¿Se confirma en Andalucía (06), sin islas pequeñas? ¿Cerraría la distancia el IFS histórico de ECMWF? ¿Compensa frente al precio de la API comercial de Open-Meteo?
- ¿Qué ET0 prevista da ECMWF con sus variables abiertas (T, Td, viento, radiación) frente a la de Open-Meteo, y falta Tmax/Tmin para el modelo?
- ¿Con qué retardo publica SIAR los datos del día, y los corrige después? Ya se sabe que la media necesita la red del día (03.5, O3: con la de ayer +0,139). Se mide con la sonda de O1 del 03.5 (`O1_DISENO.md`); resultado hacia enero de 2027.
- ¿Falla `S0+R1` por la distancia a la red (`d1_km`) como identificador de estación? Ablación propuesta en el 03.3 (punto 2 del 03.3.1), no ejecutada. Ojo: IB03, con el mismo d1 que IB05, mejora con S0+R1.
- ¿Qué lluvia usa el servicio para el balance? Con la de Open-Meteo el riego sale un 2–12 % por debajo (05) y su histórico no sirve para corregirla porque cambió hacia 2017–2018 (05.1). ¿Radar de AEMET, IMERG, SIAR más cercana (la IDW fue la mejor señal en el 05.1) o una corrección entrenada solo desde 2018, y cómo se valida en una finca sin pluviómetro?
- ¿Por qué cambió la lluvia de Open-Meteo `archive` hacia 2017–2018 (¿cambio del modelo que sirve, p. ej. IFS a 9 km?), y afecta también a otras variables que usa HGB-S0?
- ¿Hay acceso a datos de lisímetro a través del tutor (L10)?
- ¿Mantiene HGB-S0 su ventaja con previsión en lugar de reanálisis (L2)?

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-11-27 | Creación tras cerrar el 03.2; exploratorio de balance hídrico (estudio 05) |
| 2026-11-27 | Licencias comerciales (ERA5, ECMWF, AEMET), método de exclusión por radio (L4), captura ECMWF y plan de previsión |
| 2026-11-27 | L17 (terreno y emplazamiento) y L18 (satélite y radar) |
| 2026-11-27 | L19 (presión, tendencia, gradiente y nubosidad) y L20 (ET0 de satélite como comparador); decisión sobre cada dato de L18 |
| 2026-11-27 | Estudio 03.3 (L3 + L5) con criterios congelados; 04 fase A y 05 con prompts; 03.4 propuesto (L14); L16 subdiaria; renumeración 03.3/03.4; guía `docs/COMO_ACTUALIZAR.md` |
| 2026-11-28 | Cierre del estudio 03.1.2 (PR #27; cierre documental en el PR de análisis): punto 10 de «Lo que sabemos hoy»; la media sensor + IDW y la ablación de d₁ pasan a L4; L11 gana peso (el termohigrómetro SIAR ya no mejora a la red cerca de ella) |
| 2026-11-28 | Cierre del estudio 03.3: L3 caso (4) con la red como input; media HGB-S0 + IDW post hoc (0,377) como candidata para L4; L5 con ANN aparcadas y control de dominio adoptado; puntos 7 y 9 de «Lo que sabemos hoy» |
| 2026-11-28 | Valoración del 03.3 (PR #29): L21 (peso de la red según la distancia), 03.3.1 propuesto (media con red de ayer, ablación de `d1_km` y S0+R3, aviso de dominio por modelo), estado de L3 y L5, no recomendados; aclarado que `media_fija` es un recálculo del 03.2, no una réplica |
| 2026-11-30 | Revisión tras el 03.1.2 y el 03.3: estudio 03.5 (confirmación 2026 de las medias y comprobaciones operativas O1–O3) con criterios congelados; fuentes del 05 ampliadas (medias y `residuo_IDW`, B5.4); 03.3.1 absorbido por el 03.5 o aparcado; nuevo orden recomendado; regla de coste de ANN; contexto del sitio solo en Andalucía |
| 2026-12-01 | Cierre del estudio 05 (PR #35 criterios, #37 datos y código, #40 resultados): puntos 1, 3 y 8 de «Lo que sabemos hoy» reescritos con el balance y punto 11 nuevo (la lluvia manda tras corregir la ET0); L1 ejecutada; radar de lluvia (L18) sube de prioridad; pregunta abierta sobre la lluvia del servicio; orden recomendado actualizado |
| 2026-12-01 | Cierre del estudio 03.5 (PR #36 datos, #38 reajuste y resultados, #39 sonda O1): punto 9 de «Lo que sabemos hoy» reescrito (la media se confirma en 2026) y punto 12 nuevo (cómo servir la ET0 de ayer); L3 pasa la media a brazo principal de L4; O1 cambia a una consulta propia a SIAR cada hora (aprobado por Josep) y sigue en curso; pregunta abierta de la latencia actualizada; orden recomendado actualizado |
| 2026-12-01 | Revisión tras el 05 y el 03.5: estudios 06 (Andalucía y Extremadura, criterios congelados antes de los datos), 03.4 (AgERA5, Copernicus CC-BY) y 05.1 (lluvia corregida, Kc dual, error semanal) con prompts; nuevo orden; HGB-S0 propuesto como método por defecto del servicio; ideas: calibración de finca, lluvia de satélite y radar, producto semanal |
| 2026-12-01 | Cierre del estudio 05.1 (PR #46 tabla de Kc dual, #59 datos y código, resultados en el PR de cierre): punto 11 de «Lo que sabemos hoy» reescrito (la lluvia de Open-Meteo no se corrige con su histórico: cambio de régimen hacia 2017–2018; Kc dual solo explica una parte) y punto 13 nuevo (error de la ET0 semanal, cifra del servicio); ideas: corrección de la lluvia con el régimen actual y aviso en el servicio; preguntas abiertas sobre la lluvia del servicio y el cambio de Open-Meteo |
| 2026-12-01 | Cierre del estudio 03.4 (PR #45–#55 descarga y lanzamiento, #56 informativo, resultados en el PR de cierre): punto 14 nuevo de «Lo que sabemos hoy» (AgERA5 no sustituye a Open-Meteo: +0,083; retraso de 8 días); L14 actualizada; 03.4 ejecutado; orden recomendado y prototipo sobre Open-Meteo; pregunta abierta de L14 reescrita; idea: S0_AG con humedad relativa como estudio nuevo |
| 2026-12-01 | Estudio 03.4.1 (AgERA5 con los mismos inputs que Open-Meteo) con criterios congelados (aprobados por Josep; HR media de AgERA5 desde presión de vapor y T media; P2 decide): el S0_AG del 03.4 no tenía HR; paridad de 8 variables por fuente |
| 2026-12-01 | Cierre del estudio 03.4.1 (PR #63 criterios, #64 descarga de `agera5_hr`, resultados en el PR de cierre): caso 3, con los mismos inputs AgERA5 sigue peor (+0,086; 2026 +0,082); el viento máximo no aporta y la HR no mejora AgERA5; punto 14, L14, tabla de estudios, sección 4 y pregunta abierta actualizados |
| 2026-12-01 | Estudio 03.4.2 (fuente abierta que iguale a Open-Meteo) con criterios congelados (Josep: sin repetición obligatoria en el 06; referencia HGB-S0, media con IDW informativa): AgERA5 no tiene viento máximo (no es omisión); `best_match` de Open-Meteo sería IFS desde 2017 (por verificar); ERA5-Land y ERA5 horarios del CDS como candidatas, con humedades horarias |
| 2026-12-02 | Cierre del estudio 03.4.2 (PR #67–#77; ajuste en GitHub Actions): caso 1, ERA5 horario del CDS candidata abierta (+0,026, equivalente por poco; 2026 +0,015); ERA5-Land y AgERA5 no; HR horarias sin efecto; ventaja de Open-Meteo sobre todo del IFS; convenciones de Open-Meteo documentadas (día UTC+1 fijo, ventanas, corrección de altitud); punto 14, L14, tabla, sección 4 y pregunta abierta |
| 2026-12-02 | Anotado para decidir: sesgo local persistente como hallazgo guía; L22 entorno regado, L23 homogeneidad de la fuente, L24 entrenamiento con varias regiones, L25 semanal operativo, L26 archivo IFS propio; adenda 3 del 06 y estudio 07 propuestos (sin preparar) |
| 2026-12-02 | Estudio 07 (validación externa en Castilla-La Mancha y Murcia; Galicia descriptiva) con criterios congelados antes de calcular su PM y antes de los resultados del 06: error semanal y sesgo por estación como métricas principales, margen del 5 % de la ET0 semanal (bibliografía en el JSON), techo local, error anunciado (H7.3) y predicción registrada; L24 como informativo; L27 nueva (comparación con la interpolación de la UPV en el Júcar, después del 07) |
| 2026-12-03 | Estudio 05.2 (lluvia de una finca sin pluviómetro, Baleares) preparado: SIAR + AEMET, radar OPERA ajustado, EURADCLIM, IMERG y efecto en el riego; L27 con las cifras de validación de la UPV (MAE 0,24–0,30 mm/día) |
