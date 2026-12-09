# Revisión externa 2 de la comunicación (borrador 0.3)

Revisión hecha el 2026-12-08 en un chat nuevo con [`PROMPT_REVISOR.md`](PROMPT_REVISOR.md), sobre el borrador 0.3 y el informe técnico (con el estudio 08). Los informes de revisión no están en el repositorio. El revisor avisa de que es el mismo modelo que ayudó a hacer el trabajo, así que no es del todo ciego. **Dictamen:** revisión mayor para una revista; aceptable para el congreso tras una revisión menor-moderada.

**Revisor 1, segunda ronda sobre el 0.3** (llegó después, en un PDF aparte): **revisión menor para el congreso**. Da 20 de sus 23 puntos graves por resueltos y 3 a medias (la altitud en el resumen, el comparador físico y el DOI). Con lo obligatorio resuelto, recomienda aceptar sin otra ronda. Sus puntos se responden en la sección 2b, y el resultado es el **borrador 0.5**.

Criterio, igual que en la ronda 1: se corrige en el texto lo que se puede con cifras que ya están en el repositorio. Lo que necesita un análisis nuevo, un cambio en el repositorio o una decisión **se eleva al chat director** (sección 3). Resultado: **borrador 0.4**, figura 1 rehecha y ajustes en el informe técnico (resumen ejecutivo, 3.1, síntesis 5.4, limitaciones y referencias).

## 1. Lo principal

- **Error mío, corregido: H1 no supera el umbral de 0,05.** En el repositorio, H1 da Δ = −0,049809, es decir, |Δ| = 0,0498. El README del 03.2 y el apartado 4.4 del informe lo clasifican bien: «significativa pero pequeña». El resumen y el apartado 3.2 de la comunicación 0.2 y 0.3, y el 3.1 del informe, decían que la «superaba por 0,0002». Corregido en todos los sitios: H1 se queda 0,0002 por debajo y H2 lo supera por 0,001. Además, ningún IC queda entero por debajo de −0,05, así que la relevancia práctica no está demostrada en ninguna de las dos.
- **Cambio de encuadre.** El revisor pide que el titular no sea «el aprendizaje automático corrige Open-Meteo», que es lo que menos aguanta, sino lo sólido: el sesgo de Open-Meteo por el viento, que cualquier corrección lo quita, y que la media con la IDW es lo mejor cerca de la red (confirmado en 2026). HGB pasa a presentarse como una opción equivalente que no depende de la red. Aplicado en el título, el resumen, la discusión y las conclusiones. **Josep lo aceptó el 2026-12-09** (E15).
- **Título nuevo:** «¿Qué ET0 usar en un punto sin estación? Open-Meteo, la red SiAR y su corrección con aprendizaje automático en Baleares». Toma la forma del revisor 2, pero con «punto» en lugar de «parcela», porque el revisor 1 objetó que «parcela» promete más de lo que el diseño permite.

## 2. Punto por punto

Estado: **C** = corregido en el texto; **P** = en parte, el resto se eleva; **E** = elevado; **—** = no se aplica.

| Punto | Estado | Qué se hizo |
|---|---|---|
| 3.1 H1 por debajo del umbral | C | Comunicación (resumen, 3.2, discusión, conclusión 4), informe (0, 3.1, 5.4), REVISION_TUTOR y REVISION_EXTERNA_1. La tabla 2 da −0,0498. La relevancia se define con el IC (2.4) |
| 3.2 Unidad de inferencia; bloques no independientes | P | 2.5: el *jackknife* es la referencia, y los IC de bloques salen algo estrechos porque los bloques de una estación comparten sesgo. Modelo mixto o *bootstrap* jerárquico: **E8** (para revista) |
| 3.3 «Los resultados se comprobaron en 2026» | P | Resumen y 2.5: solo son confirmatorias las hipótesis de 2026 (la media frente a HGB y la estabilidad). La tabla 2 añade H1, H2 y HGB − IDW en 2026 con IC de bloques, que ya estaban en `studies/03_5_confirmacion_2026/results/paired_ci.csv`: −0,064 [−0,089; −0,039], −0,083 [−0,127; −0,036] y −0,017 [−0,057; +0,024]. *Jackknife* de 2026: **E9** |
| 3.4 Altitud como identificador, al resumen | C | En el resumen, en 3.2 (efecto de vecindad, no corrección física) y en la discusión |
| 3.5 Validez del viento SiAR; control de calidad (Allen, 1996); Martí et al. (2015) | P | 2.1 describe el control de calidad que hay (marcas, elegibilidad, sin imputar) y lo que no se hizo. 3.1 y Limitaciones dicen que 1,25 m/s es bajo y que no se ha comprobado. Martí et al. (2015) citado. Tendencia del viento, deriva de HR, Rs/Rso y AEMET: **E10** |
| 3.6 Solo 2026 es confirmatorio | C | 2.5 y conclusiones ordenadas por eso |
| 3.6 *Early stopping* | C | No estaba activado (`early_stopping=False` en `loso_models.py`). Dicho en 2.2 |
| 3.6 El reanálisis asimila observaciones, a Limitaciones | C | En Limitaciones |
| 3.7 IDW de los coeficientes mensuales; regresión con término independiente | P | En 3.2 y la tabla S2 se da lo que ya hay: el coeficiente de la estación más cercana (0,507; HGB −0,074 [−0,092; −0,055]). IDW de coeficientes y regresión con término independiente: **E11** |
| 3.8 Umbral de 0,05 sin justificar | C | 2.4: ~1,7 % de la ET0 diaria media, fijado en los criterios; es un umbral de exactitud de la ET0, no del riego |
| 3.8 MAE de abril-septiembre sin IC | P | La tabla 1 dice que no tiene IC. Calcularlo: **E9** |
| 3.8 El resumen solo compara con la estación más cercana | C | El resumen y la conclusión 2 dan las cuatro fuentes (7,0, 7,2, 7,8 y 8,3 %) |
| 3.9 Estabilidad del sesgo (+0,042 → −0,071) | P | Robustez de 3.2 con las cifras. Sesgo por año y estación, y ciclos del IFS: **E12** |
| 3.10 DOI de Zenodo | E | Sigue pendiente (E5) |
| 3.10 Párrafo de licencia comercial | C | Reducido a una frase |
| Menores: «a petición del revisor» | C | Quitado |
| Menores: «varianza» → «suma de cuadrados» | C | 3.3 |
| Menores: sesgo con signo en el riego | C | 3.5: −0,3 a +4,1 % con las fuentes corregidas; HGB +1,2 a +2,5 % (`metrics_summary.csv` del 05) |
| Menores: franco-arcilloso «6 al 21 %» sin fuente | C | 3.5: fuentes distintas de Open-Meteo crudo, del 6 % (media, tomate) al 21 % (estación más cercana, olivo); HGB del 6 al 10 % |
| Menores: «correcciones» para la estación más cercana y la IDW | C | «Fuentes» en la discusión y en B5.3 |
| Menores: justificar el umbral de B5 | C | 2.4, sin la frase «no se documentó en el momento» |
| Menores: tabla 1 demasiado grande | C | Tabla 1 con 3 columnas; la completa pasa a la tabla S2 |
| Menores: figura 1 | C | Rehecha con las cinco fuentes principales, incluidos el coeficiente mensual (H1) y la media; el pie explica la línea gris |
| Menores: resumen denso | P | Ahora tiene un solo IC (C1). Sigue largo: recortar cuando salga el tercer anuncio |
| Bibliografía | P | Añadidos y verificados: Paredes et al. (2018), Martins et al. (2017), Tomas-Burguera et al. (2018) y Martí et al. (2015). Falta el DOI de Paredes (2018). Muhammad et al. (2025) quitado del texto, como sugiere el revisor. Martí y Gasque (2010) y Shiri et al. (2013), sin verificar: **E13**. **Ojo:** el estudio de *Hydrology* 2025 que el revisor sitúa en Portugal es de Guinea-Bisáu (doi:10.3390/hydrology12070161); no se cita |
| Novedad | C | La introducción sitúa a Paredes et al. (2018) como precedente del coeficiente mensual, y la aportación se formula con los cuatro puntos del revisor |

## 2b. Segunda ronda del revisor 1

| Punto | Estado | Qué se hizo |
|---|---|---|
| 1. H1 y H2 en 2026 con IC (obligatorio) | P | Tabla 2 y resumen: −0,064 [−0,089; −0,039] y −0,083 [−0,127; −0,036], con IC de bloques estación-mes (ya en el 03.5). Por estación en 2026: **E9** |
| 2. El comparador físico cambia el mensaje | C | Ya existía el contraste: HGB − físico −0,030 [−0,064; +0,003], y físico − coeficiente mensual −0,020 [−0,051; +0,007] (`e4_7_pm_viento_ic.csv`). Va en la tabla 2, en el resumen, en la discusión y en la conclusión 2: corregir solo el viento consigue la mayor parte de la mejora. Se quita «la ganancia viene del modelo no lineal» como lectura general. Por estación, en 2026, en abril-septiembre y en el riego: **E16** |
| 3. Altitud en el resumen y en la conclusión | C | Resumen y conclusión 4 |
| 4. L77: el comparador físico sigue suponiendo los 2 m | C | 3.1 |
| 5. L117: la asimilación no explica los +0,023 | C | 3.2: es la diferencia entre reanálisis y previsión a muy corto plazo. La asimilación queda en Limitaciones |
| 6. L175: «la misma corrección para previsión» | C | «una corrección análoga, entrenada con previsiones»; el modelo de reanálisis solo vale hasta D+3–4 (informe, 4.9) |
| 7. Cómo se calculan los IC por estación; Media − HGB por estación | P | Método en 2.5 y en el pie de la tabla 2. IC por estación de Media − HGB: **E17** |
| 8. TOST de `best_match` en 2026 | C | También equivalente (IC 90 % [+0,016; +0,048]; `e3_comparaciones.csv`) |
| 9. Celdas «n. d.» | P | Tabla 1 sin «n. d.» (Ridge y el físico pasan al texto y a S2). Ridge en 2026 y en abril-septiembre, físico en 2026 y abril-septiembre: **E16** y **E18** |
| 10. Resumen largo y orden | P | Reordenado: sesgo y viento, cualquier corrección (incluida la física), la estación más cercana es la peor, la media confirmada, y HGB pequeño y frágil. Tiene unas 345 palabras: recortar con el tercer anuncio |
| 11. Justificación del umbral de B5 | C | Ya en el 0.4 |
| 12. Comparador físico en el riego (tabla 4) | E | **E16** |
| 13. Separar la tabla 1 | C | Tabla 1 diaria y semanal de abril-septiembre (3 columnas); completa en S2 |
| 14. Climatología semanal como referencia (*skill*) | E | **E19** |
| 15. Fases del almendro y Kc fuera de temporada | C | Comprobado en `config/thresholds_v5.json`: FAO-56 tabla 11 no tiene fila de almendro, y se usó «Deciduous Orchard», fila de California (30–50–130–30). La que cita el revisor (20–70–120–60) es la de latitudes bajas. Kc fuera de temporada: tabla 12, notas 18 y 24, y la viña por analogía. Explicado en el pie de la tabla S1 |
| Figura 1: falta el coeficiente mensual; pie; solapamientos | C | Ya rehecha en el 0.4 con el coeficiente mensual y la media. El pie explica marcadores, línea gris y días por estación. El desplazamiento vertical es fijo por serie |
| Figura 1: ordenar por distancia a la red, con km | E | Las distancias por estación no están en los resultados: **E20**. Sí se añade la lectura «centro de Mallorca frente a periferia» en 3.2 |
| Carricondo-Antón et al. (2023) | C | Citado en la introducción (doi:10.17561/XXXIX_CNR.B-05-2023, verificado) |
| Referencia SiAR sin año ni URL | C | Completada |
| DOI de Zenodo y respuestas crudas | E | E5, pendiente |
| Líneas «[PENDIENTE]» | — | Son del tutor y de Josep; se quitan antes del envío |

## Respuestas a las preguntas del revisor 2

1. **¿Por qué el texto decía que H1 supera el umbral?** Fue un error de redacción en el 0.2 y el 0.3. El repositorio siempre la clasificó como «significativa pero pequeña». Corregido.
2. **H1 y H2 en 2026.** Con IC de bloques estación-mes, −0,064 [−0,089; −0,039] y −0,083 [−0,127; −0,036] (descriptivos; `paired_ci.csv` del 03.5). El *jackknife* por estación de 2026 no está calculado: **E9**.
3. **Control de calidad y viento SiAR.** Hay marcas de integridad y de plausibilidad y elegibilidad por método, sin imputar (Capitulo-1, `docs_1.2`). No hay análisis de tendencia ni comparación con AEMET: **E10**.
4. **Celda de Open-Meteo.** Se piden las coordenadas de la estación, con su altitud en `elevation` y la selección de celda por defecto. No se ha estudiado el efecto de las celdas costeras, salvo los sondeos de celdas del 03.4.2 (`tools/probe_0342_celdas.py`).
5. **Definición del día.** Open-Meteo, en UTC+1 fijo (`tools/agg_hourly.py`). La de SiAR no está documentada en el proyecto. En Capitulo-1, `data_quality/siar` deja abierta una discrepancia de huso (CATALOG-TZ-001). **E14**.
6. **Parada temprana.** No: `early_stopping=False`.
7. **Cambio de signo del sesgo.** No analizado: **E12**.
8. **IDW de los coeficientes mensuales.** No calculado: **E11**.
9. **Distancia de la superficie regada a una estación SiAR (SIGPAC).** No calculado: **E14**.
10. **¿Por qué 0,05 si no se nota en el riego?** Porque es un umbral de exactitud de la ET0 diaria fijado antes de los estudios con aprendizaje automático, no del agua. El 05 mostró después que diferencias de ese tamaño no se distinguen en el riego. Así se dice ahora en 2.4.

## 3. Elevado al chat director

| Id | Qué | Tipo | Bloquea la comunicación |
|---|---|---|---|
| E8 | Modelo mixto con la estación como efecto aleatorio o *bootstrap* jerárquico (estaciones, luego años) como análisis principal | Análisis nuevo | No (para revista) |
| E9 | IC por estación (*jackknife*) de H1, H2 y HGB − IDW en 2026, e IC del MAE semanal de abril-septiembre por fuente (2020–2025 y 2026) | Análisis post hoc | Recomendable: es lo que pide el revisor para aceptar |
| E10 | Calidad del viento SiAR: tendencia anual por estación, deriva de HR máxima, Rs/Rso, y comparación con AEMET (aeropuertos de Palma, Menorca e Ibiza) | Análisis nuevo con datos de AEMET | Recomendable; si no se hace, ya está como limitación |
| E11 | Comparadores sin red del día: IDW de los coeficientes mensuales de las estaciones vecinas, y regresión mensual con término independiente | Análisis post hoc | Recomendable: el revisor lo pide para aceptar |
| E12 | Sesgo por año y estación de HGB, del coeficiente mensual y de Open-Meteo crudo en 2020–2026, y si coincide con cambios de ciclo del IFS | Análisis post hoc | No |
| E13 | Verificar Martí y Gasque (2010), Martí et al. (2010, JIDE) y Shiri et al. (2013), y el DOI de Paredes et al. (2018) | Bibliografía | No |
| E14 | Definición del día de SiAR (preguntar al MAPA o mirar la API) y distancia de la superficie regada de SIGPAC a la estación SiAR más cercana | Dato nuevo | No |
| E15 | Josep: ¿acepta el nuevo título y el encuadre? | Decisión | **Resuelto (2026-12-09): Josep acepta el título y el encuadre nuevos** |
| E16 | Comparador físico completo: por estación, en 2026, en abril-septiembre, en el riego (tabla 4) y frente a HGB por estación. El revisor 1 propone además darle un brazo propio en el estudio peninsular (06), porque no depende de la altitud | Análisis post hoc; propuesta de diseño | Sí (lo pide el revisor 1 como recomendable para aceptar) |
| E17 | IC por estación (*bootstrap* y *jackknife*) de Media − HGB, en 2020–2025 y 2026 | Análisis post hoc | Recomendable |
| E18 | Ridge en 2026 y en abril-septiembre | Análisis post hoc | No |
| E19 | Climatología semanal como referencia del error semanal (*skill*) | Análisis post hoc | No |
| E20 | Distancia de cada estación a la estación de entrenamiento más cercana, para ordenar la figura 1 | Dato derivado | No |

### Prompt para el chat director

> Soy Josep. El chat del artículo ha pasado la revisión externa 2 (un revisor nuevo y la segunda ronda del revisor 1, que recomienda revisión menor) y ha dejado el borrador 0.5 con lo que se podía corregir en el texto (`articulo/REVISION_EXTERNA_2.md` en lependens/Capitulo-2). Había un error: H1 no supera el umbral de 0,05 (|Δ| = 0,0498), y la comunicación decía que sí. Ya está corregido. El revisor pide además cambiar el encuadre: el resultado central es el sesgo de Open-Meteo y la media con la IDW, y HGB queda como opción equivalente. Está aplicado desde el 0.4, pendiente de que yo lo acepte (E15).
>
> Un hallazgo que cambia el mensaje, con cifras que ya estaban en el 08: corregir solo el viento (PM con viento corregido) deja el RMSE en 0,463 mm/día, y HGB solo le saca −0,030 [−0,064; +0,003].
>
> Quedan E8–E20 (sección 3 del fichero). Necesito que los repartas:
>
> 1. **E9, E11, E16, E17 y E18** (lo que los dos revisores piden para aceptar): ¿un estudio 08.1 *post hoc*, con sus reglas fijadas antes, que añada el *jackknife* de 2026, los IC del MAE de abril-septiembre, la IDW de los coeficientes mensuales, la regresión con término independiente, el comparador físico completo (por estación, 2026, abril-septiembre y riego), el IC por estación de Media − HGB y Ridge en 2026? Propón el criterio JSON. E19 (*skill* frente a climatología semanal) y E20 (distancias) pueden ir dentro.
> 2. **E10 y E14** (viento SiAR, AEMET, definición del día, SIGPAC): ¿qué se hace antes del congreso y qué queda como limitación?
> 3. **E12** (estabilidad del sesgo y ciclos del IFS): ¿dentro del 08.1 o aparte?
> 4. **E8** (modelo mixto) y el **brazo físico en el 06** (E16): para la revista, con Andalucía y Extremadura. ¿Los añadimos al diseño del 06 como adenda, antes de calcular nada?
> 5. **E13**: verificar la bibliografía.
>
> Plazos: resumen al congreso hasta el 12 de marzo de 2027; texto completo hasta el 21 de mayo.
