# Revisión externa 2 de la comunicación (borrador 0.3)

Revisión hecha el 2026-12-08 en un chat nuevo con [`PROMPT_REVISOR.md`](PROMPT_REVISOR.md), sobre el borrador 0.3 y el informe técnico (con el estudio 08). Los informes de revisión no están en el repositorio. El revisor avisa de que es el mismo modelo que ayudó a hacer el trabajo, así que no es del todo ciego. **Dictamen:** revisión mayor para una revista; aceptable para el congreso tras una revisión menor-moderada.

El revisor de la ronda 1 no devolvió una segunda ronda sobre el 0.3: el PDF solo tiene su revisión del 0.1 y un enlace vacío.

Criterio, igual que en la ronda 1: se corrige en el texto lo que se puede con cifras que ya están en el repositorio. Lo que necesita un análisis nuevo, un cambio en el repositorio o una decisión **se eleva al chat director** (sección 3). Resultado: **borrador 0.4**, figura 1 rehecha y ajustes en el informe técnico (resumen ejecutivo, 3.1, síntesis 5.4, limitaciones y referencias).

## 1. Lo principal

- **Error mío, corregido: H1 no supera el umbral de 0,05.** En el repositorio, H1 da Δ = −0,049809, es decir, |Δ| = 0,0498. El README del 03.2 y el apartado 4.4 del informe lo clasifican bien: «significativa pero pequeña». El resumen y el apartado 3.2 de la comunicación 0.2 y 0.3, y el 3.1 del informe, decían que la «superaba por 0,0002». Corregido en todos los sitios: H1 se queda 0,0002 por debajo y H2 lo supera por 0,001. Además, ningún IC queda entero por debajo de −0,05, así que la relevancia práctica no está demostrada en ninguna de las dos.
- **Cambio de encuadre.** El revisor pide que el titular no sea «el aprendizaje automático corrige Open-Meteo», que es lo que menos aguanta, sino lo sólido: el sesgo de Open-Meteo por el viento, que cualquier corrección lo quita, y que la media con la IDW es lo mejor cerca de la red (confirmado en 2026). HGB pasa a presentarse como una opción equivalente que no depende de la red. Aplicado en el título, el resumen, la discusión y las conclusiones. **Es una decisión de encuadre que Josep puede revertir** (E15).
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
| E15 | Josep: ¿acepta el nuevo título y el encuadre? | Decisión | Sí |

### Prompt para el chat director

> Soy Josep. El chat del artículo ha pasado la revisión externa 2 (borrador 0.3) y ha dejado el borrador 0.4 con lo que se podía corregir en el texto (`articulo/REVISION_EXTERNA_2.md` en lependens/Capitulo-2). Había un error: H1 no supera el umbral de 0,05 (|Δ| = 0,0498), y la comunicación decía que sí. Ya está corregido. El revisor pide además cambiar el encuadre: el resultado central es el sesgo de Open-Meteo y la media con la IDW, y HGB queda como opción equivalente. Está aplicado en el 0.4, pendiente de que yo lo acepte (E15).
>
> Quedan E8–E14 (sección 3 del fichero). Necesito que los repartas:
>
> 1. **E9 y E11** (lo que el revisor pide para aceptar): ¿un estudio 08.1 *post hoc*, con sus reglas fijadas antes, que añada el *jackknife* de 2026, los IC del MAE de abril-septiembre, la IDW de los coeficientes mensuales y la regresión con término independiente? Propón el criterio JSON.
> 2. **E10 y E14** (viento SiAR, AEMET, definición del día, SIGPAC): ¿qué se hace antes del congreso y qué queda como limitación?
> 3. **E12** (estabilidad del sesgo y ciclos del IFS): ¿dentro del 08.1 o aparte?
> 4. **E8** (modelo mixto): para la revista, con Andalucía y Extremadura. ¿Lo añadimos al diseño del 06?
> 5. **E13**: verificar la bibliografía.
>
> Plazos: resumen al congreso hasta el 12 de marzo de 2027; texto completo hasta el 21 de mayo.
