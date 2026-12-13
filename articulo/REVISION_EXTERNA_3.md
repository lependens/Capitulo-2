# Revisión externa 3 de la comunicación (borrador 0.6.1)

Revisión hecha el 2026-12-12 con otro modelo (ChatGPT), sobre el borrador 0.6.1, el informe técnico 0.2 y la figura 1. El revisor consultó el repositorio en el commit `134e42a`. Es su segunda lectura: en la primera no pudo abrir el .zip del informe, y la corrigió al recibirlo. El informe de revisión no está en el repositorio.

**Dictamen:** **revisión menor** para el congreso, condicionada a incorporar evidencia que ya existe y a ajustar el alcance de las conclusiones. Para una revista sería **revisión mayor** si se mantienen las recomendaciones de servicio, la extrapolación por distancia o la atribución causal del sesgo del viento.

Criterio, el de siempre: se corrige en el texto lo que se puede con cifras del repositorio (comprobadas antes de usarlas), y se eleva lo demás. Resultado: **borrador 0.7** y dos correcciones en el informe técnico (capítulos 7 y 9: licencia de SiAR).

## 1. Punto por punto

| Punto | Estado | Qué se hizo |
|---|---|---|
| **C2 a la confirmación** | C | Comprobado en `config/thresholds_v3_5.json` y en el `paired_ci.csv` del 03.5: media − IDW en 2026 −0,069 [−0,093; −0,046], 8 de 9 estaciones (README del 03.5). En el resumen, en 2.5 (solo C1 y C2 son confirmatorias; C4 era un aviso sin veredicto, que no evaluaba la estabilidad del sesgo), en la tabla 2, en el texto y en la conclusión 3. Se explica la diferencia entre la regla de interés práctico del 03.5 (estimación puntual de 0,05 o más) y el criterio más exigente de la comunicación (todo el IC por debajo de −0,05) |
| Tabla con las filas del viento | C | Tabla 1a: ET0 nativa 0,752 / +0,542; PM con todas las entradas de Open-Meteo 0,737 / +0,521; solo el viento de Open-Meteo 0,658 / +0,509 (README del 01); viento calibrado 0,463 / +0,128 (08.1). Se dice que no son diferencias pareadas (son estudios distintos) y que de ahí no se deduce qué explica la mejora de HGB. Comprobar que el 01 y el 08.1 usan los mismos días: **E23** |
| Quitar el reparto causal 64/36 y los «obstáculos junto al mástil» | C | El 64/36 queda solo en 3.6, como descriptivo y con la salvedad de que AEMET no es exacto. La frase del mástil se sustituye por «no se ha comprobado la causa». La conclusión 1 ya no habla de abrigo |
| Continuidad del balance y las 54 unidades | C | 2.4: la evaluación diaria usa solo días válidos; el balance rellena con la estación más cercana, igual para todas las fuentes, y excluye los años con más de 36 días fuera de la cohorte. Con los 54 años, B5.2 pasa a 4 de 6 cultivos y B5.1 falla en el tomate con los dos suelos (README del 05) |
| **La lluvia en el riego** | C | 3.5, discusión y conclusión 5: con la lluvia de Open-Meteo, las fuentes de ET0 corregidas riegan un 2–12 % de menos y Open-Meteo sin corregir queda en +5 a +17 % (README del 05); HGB sigue teniendo menos error por finca que la IDW (7–15 % frente a 9–19 %). También en el resumen |
| «Empate» → «no se detectó una diferencia concluyente» | C | En el resumen, 3.2, 3.3, 3.5 y las conclusiones |
| TOST de `best_match` con los dos IC | C | 2020–2025: IC 95 % [+0,007; +0,027] e IC 90 % [+0,009; +0,025]. 2026: IC 95 % [+0,014; +0,052] e IC 90 % [+0,016; +0,048]. El TOST usa el de 90 % (`e3_comparaciones.csv`) |
| Definición del porcentaje semanal; la frase sobre el invierno; mm | P | 2.4: MAE del total semanal entre el total semanal medio de la referencia en la cohorte. El porcentaje de todo el año y el de abril a septiembre no son comparables, y tampoco 2020–2025 (20,2 mm/semana) y 2026 (24,9). Se da 1,60 mm/semana con HGB y 1,51 con la media (2020–2025, informe 4.11). Se quita la frase sobre el invierno. Abril-septiembre y 2026 en mm: **E24** |
| Figura 1: la lectura «la IDW es la mejor en el centro de Mallorca» | C | Comprobado con `metrics_by_station.csv` (03.3) y `e16_por_estacion.csv` (08.1). La fuente con menos error es la media en 5 estaciones, la IDW solo en IB04, el coeficiente en IB05, HGB en IB08 y la corrección física en IB11 (0,517 frente a 0,630 de HGB). La IDW supera a HGB en IB03–IB06 |
| Pie de la figura 1 | C | La barra gris es el «rango de RMSE entre las seis fuentes, no un intervalo de confianza»; los km se miden desde cada estación evaluada a la estación de entrenamiento más próxima; Open-Meteo sin corregir no se dibuja para no comprimir la escala |
| O2: datos del mismo día | C | 3.2: el modelo se entrenó con el archivo histórico y se aplicó a `historical_forecast` (de 0,439 a 0,462) |
| Quitar el límite de «3–4 días» y condicionar la recomendación operativa | C | Discusión: la recomendación queda condicionada a las pruebas de disponibilidad (O1, 03.6) y a la evaluación con capturas reales; la fase A es exploratoria |
| **Licencia de SiAR** | C | Comprobado en el aviso legal de la web SiAR: permite la reutilización comercial y no comercial, citando «Fuente: Sistema de Información Agroclimático para el Regadío. Ministerio de Agricultura, Pesca y Alimentación». Corregido en el informe (capítulos 7 y 9) y en los agradecimientos de la comunicación |
| Enlace a la revisión congelada, comandos de 03.5 y de la figura | C | Declaraciones: la versión citada de Zenodo congela el repositorio; rutas de 03.5 y de `figura_1.py` |
| ERA5 con su IC | C | Discusión: +0,026 (IC 90 % [+0,005; +0,046]), peor en 8 de 9 estaciones (informe 4.8) |
| «Sobreestima en los 12 meses» → indicar 2020–2025 | C | 3.1 |
| Día: UTC+1 fijo frente al día civil de SiAR; sensibilidad de ±1 h | P | Limitaciones: en verano los dos días pueden desfasarse una hora. Sensibilidad de ±1 h: **E21** |
| IC por estación de C2 | E | No calculado: **E22** (la tabla 2 dice n. d.) |
| Distancia a partir de la cual conviene la media | — | La discusión dice que necesitaría otras geometrías de red (es lo que hará la península) |
| Para revista: ERA5 en la tabla principal, con las variables y estaciones de cada producto (ERA5-Land no tiene IB11) | — | Para la revista |

## 2. Elevado al chat director

| Id | Qué | Tipo | Bloquea |
|---|---|---|---|
| E21 | Sensibilidad del día: desplazar ±1 h la agregación de Open-Meteo (o pasar a hora oficial con cambio de horario) y ver el efecto en el RMSE diario y en H1, H2, C1 y C2 | Análisis post hoc | No (limitación declarada) |
| E22 | IC por estación (*bootstrap* y *jackknife*) de C2 (media − IDW) en 2026 | Análisis post hoc | No |
| E23 | Comprobar que la tabla 1a usa los mismos días en el estudio 01 y en el 08.1 (cohorte común de 19.251) y, si es así, darla como pareada con IC | Comprobación | No |
| E24 | MAE semanal en mm/semana de abril a septiembre y de 2026, por fuente | Análisis post hoc | No |

### Prompt para el chat director

> Soy Josep. La revisión externa 3 (otro modelo, segunda lectura) da **revisión menor** para el congreso. El chat del artículo ha dejado el borrador 0.7 con todo lo que se podía corregir con cifras del repo. Lo más importante: C2 (media − IDW en 2026, −0,069) entra como confirmación junto a C1; se añaden la tabla del viento (PM con entradas de rejilla 0,737, solo viento 0,658) y la sensibilidad a la lluvia (con la lluvia de Open-Meteo, las fuentes corregidas riegan un 2–12 % de menos); «empate» pasa a «sin diferencia concluyente»; y se corrige la licencia de SiAR (su aviso legal permite el uso comercial) en el informe. Detalle en `articulo/REVISION_EXTERNA_3.md`.
>
> Quedan E21–E24 (sección 2), ninguno bloqueante. ¿Los hacemos en un 08.2 *post hoc* antes del envío del resumen (12 de marzo), o se quedan como limitaciones?

## 3. Seguimiento (2026-12-13)

E21–E24 resueltos por el chat director en el estudio 08.2 (post hoc). Borrador 0.7.1: tabla 1a pareada con IC (mismos 19.251 días); C2 se sostiene con la estación como unidad (*jackknife* [−0,114; −0,024]); MAE semanal en mm/semana de abril a septiembre; E21 no se pudo hacer (el archivo de Open-Meteo no tiene horarias todas las variables) y queda como limitación.
