# Revisión externa 4 de la comunicación (borrador 0.7.1)

Revisión anónima hecha el 2026-12-13 sobre el borrador 0.7.1, el informe técnico 0.2 y la figura 1. El informe de revisión está en Capitulo-1, `cierre_chatgpt/resultados/01_revision_articulo.md`.

**Dictamen:** **revisión mayor**. El revisor no pone en duda la validación espacial ni las cifras. Pide que el texto no diga más de lo que demuestran: nada de regla por distancia, nada de «equivalente», nada de atribución causal al viento y nada de «agua aplicada». Pide también que los tres resultados negativos de riego se vean.

Criterio, el de siempre: se corrige en el texto lo que se puede con cifras del repositorio (comprobadas antes de usarlas), y se eleva lo demás. Resultado: **borrador 0.8** y dos correcciones de redacción en el informe técnico (03_metodos: «nunca se mira el TEST»; 04b: el p90).

## 1. Observaciones mayores

| Punto | Estado | Qué se hizo |
|---|---|---|
| 3.1 La regla de distancia contradice dos resultados | **corregido** | El revisor tiene razón. En F2, media − HGB da −0,004 (2020–25) y −0,045 [−0,075; −0,010] (2026) fuera Ibiza, y +0,015 y +0,054 [+0,023; +0,083] fuera Menorca (READMEs del 03.3, línea 183, y del 03.5, líneas 114–115). Se quitan «cerca de la red» y «lejos de la red sumar la IDW empeora» del resumen, la discusión y las conclusiones. La sección 3.4 pasa a «Dejando fuera una isla» y presenta los dos grupos juntos. La discusión dice que las 9 estaciones están a 11–93 km de su vecina (e20_distancias.csv) y que no se puede fijar una regla de distancia. |
| 3.2 Concordancia con SiAR, viento y mecanismo de HGB | **corregido** | Se quita «lo que más aprende el modelo es bajar el viento». En 3.1, el sesgo que queda tras calibrar el viento (+0,128) ya no se atribuye al rango diurno. Se dan las sustituciones de una en una del estudio 01: viento +0,509, radiación +0,147, temperatura −0,049 y humedad −0,010, que no son aditivas frente a +0,521 con todo. «Se debe sobre todo al viento» pasa a «la mayor contribución es el viento». |
| 3.3 Falta el control de las mezclas sencillas | **texto limitado; mezclas elevadas (E25)** | La discusión dice que no se ha comprobado una media de la IDW con el coeficiente mensual o con el viento calibrado. La conclusión se limita a la media frente a sus dos componentes. |
| 3.4.1 Selección | **corregido** | En 2.5, los hiperparámetros se eligieron sin mirar la evaluación, pero la media como candidata se eligió a la vista de 2020–2025. IT 03_metodos, línea 27: se restringe a los hiperparámetros. |
| 3.4.2 Cronología | **texto prudente; elevado (E30)** | `git log` solo muestra el commit de datos 0e4a536 (2026-12-08) para `reference_2026.csv` y `thresholds_v3_5.json`. No acredita el momento del primer cruce. Por eso 2.5 dice que el repositorio no permite acreditarlo por sí solo. |
| 3.4.3 Disponibilidad | **corregido** | Se añade O3 al cuerpo: 0,526 mm/día con la red del día anterior, +0,139 frente a la media y +0,087 frente a HGB (README del 03.5, línea 125). En el resumen: la media solo sirve con los datos SiAR del mismo día. `historical_forecast` encadena ejecuciones: no equivale a una emisión a hora fija. La introducción enmarca el estudio como reconstrucción retrospectiva. |
| 3.5 Superioridad, equivalencia y relevancia | **corregido** | «Equivalente» desaparece para HGB (discusión y conclusión 4); solo queda en la etiqueta TOST de `best_match` del suplemento. La tabla 2 se reordena con C1 y C2 primero. La nota dice que C1 y C2 se ganan a la vez en 7 de 9 estaciones: la media pierde frente a HGB en IB08 (+0,054) y frente a la IDW en IB02 (+0,005); fuentes: README del 03.5, línea 138, y e22_c2_por_estacion.csv. También dice que la conclusión es una prueba de intersección-unión y que la prueba de signos supone una independencia discutible. C3 se menciona fuera de la pregunta sin sensor (−0,026). |
| 3.6 Métrica útil para el regante | **parcial; contrastes pareados en mm elevados (E27)** | El resumen y la conclusión 1 dan el MAE semanal de abril a septiembre de 2026 en mm (1,7 / 2,0 / 2,1, de la nota de la tabla 1). Los IC pareados de las diferencias en mm no están en el repositorio. |
| 3.6 Riego | **corregido** | «Agua» o «riega de más» pasa a «necesidad neta simulada». La tabla 4 se identifica como error absoluto, y el +10–29 % como sesgo con signo (media de e por estación-año). Los tres resultados negativos de riego (B5) y la ausencia de diferencia entre la media y HGB pasan al resumen, la discusión y la conclusión 4. «La lluvia pesa tanto como la ET0» pasa a «Sensibilidad a la lluvia», con el cambio de signo observado y sin reparto del error. |
| 3.7 Reproducibilidad | **corregido** (2026-12-16, a petición del director) | La reproducción exacta se limita a las 794.286 predicciones de la comprobación del 03.5. El informe técnico tiene ahora la sección 3.7 con la ruta mínima de reproducción: de la instantánea a las tablas 1a, 1, 2 y 4 y la figura 1, incluidos el 03.5 y el 08.2. El nivel 1, desde las celdas guardadas, se comprobó el 2026-12-16: los resultados no cambian salvo las marcas de tiempo. La sección incluye también la definición completa del cociente de viento y la configuración de Ridge. Zenodo lleva un [PENDIENTE] de versión nueva (E32). |
| 3.7 Licencias | **corregido** | Datos de Open-Meteo CC BY 4.0, frente a la API gratuita de uso no comercial. |
| 3.7 `best_match` | **corregido** | Según su documentación, combina IFS, ERA5 y ERA5-Land. Se quita «pasa de ERA5 al IFS hacia 2017». |

## 2. Observaciones menores

| Punto | Estado |
|---|---|
| «La estación más cercana es la peor» | **corregido**: se dan métrica y periodo. En 2020–25 es la de más RMSE (empatada con Ridge) y error semanal; en abril-septiembre de 2026 ya no lo es (7,4 % frente a 7,8 %). |
| Kc × ET0 | **corregido** en la introducción (ETc en condiciones estándar; lluvia efectiva, almacenamiento y manejo; FAO-56, cap. 8). |
| Tabla 2.2, «nada» | **corregido**: la columna pasa a «Datos externos que necesita», y la estación más cercana necesita SiAR del día. Se añade la definición del cociente de viento (Σ/Σ, 2004–2019, por estación y mes; README del 08). |
| «Todo el año» en 2026 | **corregido** en la tabla 3 («periodo completo disponible»). Separar más los IC en columnas no hace falta: la tabla 2 ya los tiene en tres columnas. |
| Minuendo de +0,21 / +0,20 | **corregido**: «la corrección física tiene 0,21 y 0,20 mm/día más de error que HGB». |
| −0,0 | **corregido**: −0,04 (e16_riego_ic_por_estacion.csv, −0,044737). |
| Figura 1 | **corregido**: «Calvià», y figura regenerada. El texto enumera IB03, IB04, IB05, IB06 e IB11 sin etiqueta geográfica. |
| p90 | **corregido**: se dice que es el error anual por estación-año, en la comunicación y en IT 04b. |
| 06 y 06.1 al suplemento | **preferencia editorial**: se deja para el recorte del tercer anuncio (RECORTES_COMUNICACION.md). |
| Instrucciones internas y [PENDIENTE] | se retiran al preparar el envío; el suplemento conserva el origen de las cifras. |
| Discusión en tres preguntas | **hecho**: «¿Qué mejora al combinar?», «¿Qué puede obtenerse sin la red del día?» y «¿Cuánto cambia el balance?». |
| Recalibración | **suavizado**: «tendría que vigilarlo y probablemente recalibrar; no se ha comprobado que un modelo actualizado mejore». |

## 3. Literatura

| Referencia | Estado |
|---|---|
| Paredes et al. (2018) | **corregido**: «misma familia de correcciones sencillas, no el mismo estimador». |
| Tunca et al. (2026) | **corregido**: partición temporal en las mismas estaciones; ya no se cita como transferencia espacial. |
| Raimondi, Bonato y Maucieri (2026), *Eur. J. Agron.* | **añadida**. El título y la revista están verificados en el repositorio de la Universidad de Padua. Falta comprobar el volumen y el DOI (el revisor da 10.1016/j.eja.2026.128132). |
| Veysi et al. (2025), *J. Irrig. Drain. Eng.* 151(4) | **verificada y añadida** (2026-12-16): Veysi, Zarei, Galehban y Tahooni, corrección del sesgo de la ET0 diaria de ERA5 con IA y aprendizaje automático en zonas costeras (página del editor, ASCE). Se cita junto a Tunca. La alternativa Veysi, Nouri y Jabbari (PMC10901012) no hace falta. |
| IFAPA, recomendaciones semanales | **pendiente de verificar**; se deja en [PENDIENTE]. |
| Moratiel et al. (2013), NHESS 13, 1401–1410 | **verificada** (doi:10.5194/nhess-13-1401-2013): efecto del ruido de los sensores en la ET0 y en las necesidades netas de riego en el Ebro. Encaja en el informe técnico, en la incertidumbre de la referencia. No se añade a la comunicación para no alargarla. |

## 4. Respuestas a las preguntas del revisor

1. **Cronología de 2026.** El protocolo del 03.5 está fechado el 30 de noviembre. El repositorio no acredita cuándo se cruzaron por primera vez los datos de 2026 con la PM. Elevado (E30).
2. **Jackknife.** Solo se quitan las filas de evaluación de la estación; no se reentrena ni se recalcula la IDW (README del 08, línea 46). Ahora está en 2.5.
3. **C1 y C2 por estación.** Se ganan los dos a la vez en 7 de 9: pierde C1 en IB08 y C2 en IB02. La ponderación igual por estación, la retirada de IB08 e IB10 y las medias sencillas no están calculadas. Elevado (E25, E26).
4. **Factor de viento.** Es Σ viento SiAR / Σ viento de Open-Meteo a 10 m por estación y mes, 2004–2019, días con los dos datos, aplicado como media de las otras 8 (README del 08, línea 52). Ahora está en la tabla 2.2. Exposición, altura y mantenimiento: la altura de 2 m se revisó en las fichas SiAR (E1); el resto no se ha revisado.
5. **Semanas perdidas y estación-años excluidos.** No se ha comprobado aquí. Elevado (E31).
6. **Viña en IB05 en 2024 (39,2 %).** La cifra está en el README del 08 (línea 166), pero sin mm ni signo. Elevado (E31).
7. **Valor a las 08:00 del lunes.** No se sabe. Sí: el texto se formula ahora como reconstrucción retrospectiva.

## 5. Lo que se eleva al chat director

| Id | Qué hace falta | Por qué |
|---|---|---|
| **E25** | Mezclas 50/50 de la IDW con la corrección física y con el coeficiente mensual, con IC pareados frente a la media HGB + IDW (2020–25 y 2026) | Condición 4 del revisor: sin ellas, la superioridad solo vale frente a los dos componentes |
| **E26** | Sensibilidad de C1 y C2: peso igual por estación, influencia de cada estación (IB08, IB10), dejar fuera un mes (2026) y un año (2020–25) | Condición 2 |
| **E27** | Diferencias semanales pareadas media − HGB y media − IDW en mm, abril a septiembre, con IC | Condición 3 |
| **E28** | Comparar el sesgo de HGB en las ventanas enero-octubre de 2020–2025 frente a 2026, antes de recomendar recalibrar | 3.4 y la recalibración |
| **E29** | Matriz 2 × 2 (ET0 SiAR o corregida × lluvia SiAR u Open-Meteo) para un cultivo | Repartir el error entre la ET0 y la lluvia |
| **E30** | Cronología: primera extracción de 2026 y primer cruce con la PM frente a `thresholds_v3_5.json` | Pregunta 1; si no se puede acreditar, el texto ya lo dice |
| **E31** | Detalles del riego: unidades excluidas (6 estación-años, ¿en verano?), fracción imputada, semanas perdidas, tomate entre campañas, viña en IB05 en 2024 en mm y signo; las 72 filas descartadas en 2026 y 70.861 frente a 67.721 | Preguntas 5 y 6, condición 3 |
| **E32** | Versión nueva de Zenodo con el 08.2 y el borrador 0.8; versión de la licencia SIGPAC; corregir la línea 101 del README del 08.2 (el IC *jackknife* no es un rango entre fincas) | Reproducibilidad (3.7) |

## 6. Mensaje para el chat director

> Revisión externa 4 (borrador 0.7.1), dictamen **revisión mayor**. Corregido en el texto con cifras del repositorio: borrador 0.8 (sin regla de distancia, sin «equivalente», sin atribución causal, O3 en el cuerpo, riego como necesidad neta simulada, B5 en el resumen, referencias corregidas). Detalle en `articulo/REVISION_EXTERNA_4.md`.
>
> Necesito estudio nuevo para las condiciones que no se resuelven con texto, por orden de prioridad:
> 1. **E25** mezclas IDW + física e IDW + coeficiente, con IC pareados frente a la media.
> 2. **E26** sensibilidad de C1 y C2 (peso igual, retirar IB08 e IB10, dejar fuera un mes o un año).
> 3. **E27** diferencias semanales pareadas en mm (abril a septiembre).
> 4. **E31** detalles del riego y de las filas descartadas.
> 5. **E28** sesgo en enero-octubre de 2020–25 frente a 2026, y **E29** matriz 2 × 2 de ET0 y lluvia.
> 6. **E30** cronología de 2026, si hay forma de acreditarla.
> 7. **E32** Zenodo nuevo, licencia SIGPAC y la línea 101 del README del 08.2.
>
> ¿Se abre un estudio 08.3 con E25–E29, o se reparten?

**Cierre de pendientes (2026-12-17):**
- **E30, cronología:** reconstruida con el historial de git de los dos repositorios (informe técnico, 3.7.4; comunicación, 2.5). Los datos brutos de SiAR de 2026 entraron en Capitulo-1 el 16 de noviembre. Los criterios del 03.5 se fijaron el 30 de noviembre a las 21:58 UTC. Después llegaron la PM de 2026 (22:20), Open-Meteo de 2026 (22:26) y las predicciones (22:35). Lo que se pudiera consultar sin guardarlo no queda acreditado, y el texto lo dice.
- **E32, SIGPAC:** la ficha del servicio del FOGAIBA dice «CC BY-SA» sin versión. Se documenta tal cual (iteminfo.json, capa con caché «Agost2026») y los derivados se publican con CC BY-SA 4.0 (LICENCIAS.md e informe técnico, cap. 9).
- **E32, línea 101 del README del 08.2:** corregida: 1,2–2,5 mm es el IC del MAE agregado por *jackknife*, no el rango entre estaciones.
- **E32, Zenodo:** pendiente de crear la versión nueva cuando el texto de envío esté cerrado; necesita la autorización de Josep.
- **Referencias:** se confirma el DOI de Raimondi et al. (2026), sin volumen en la ficha de la Universidad de Padua. En lugar del documento de Sevilla sin verificar, se cita la metodología del SAR del IFAPA (Ruiz Baena, s. f.): recomendaciones semanales ajustadas con la semana previa.

**Incorporado en el borrador 0.9 (2026-12-16):** el estudio 08.3 resolvió E25–E29 y E31 (aviso en `studies/08_3_revision_externa_4/AVISO_PARA_ARTICULO.md`). Cambia una lectura: según E25, la ventaja de la media viene de combinar una corrección del sesgo con la red, no de HGB en particular, porque las mezclas sencillas con la IDW quedan a 0,02–0,03 mm/día, dentro de ±0,05. El resto se añade: C1 y C2 se mantienen en las 14 variantes de 2026; diferencias pareadas en mm; sesgo de 2026 fuera del rango de enero-octubre; matriz ET0 × lluvia; filas, semanas, exclusiones, tomate y viña IB05. EtPMon pasa a 67.690 estación-días de las nueve estaciones. Siguen pendientes E30 y E32.

**Respuesta del director (2026-12-16):** E25–E31 llegarán con el estudio 08.3. Se cierra 3.7 en el informe técnico (sección 3.7). Veysi (2025): verificarla o quitarla; quedó verificada.
