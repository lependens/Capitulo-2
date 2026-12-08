# Revisión externa 1 de la comunicación (borrador 0.1)

Revisión simulada hecha el 2026-12-08 en un chat externo con [`PROMPT_REVISOR.md`](PROMPT_REVISOR.md), sobre el borrador 0.1 de [`articulo/comunicacion_riegos.md`](articulo/comunicacion_riegos.md) y el informe técnico. El informe de revisión no está en el repositorio, y las «L» se refieren a líneas del borrador 0.1. **Dictamen:** revisión mayor para el congreso; para AWM, rechazo en su forma actual.

Criterio aplicado al responder: se corrige en el texto todo lo que se puede arreglar con cifras que ya están en el repositorio. Lo que necesita un análisis nuevo, un cambio en el repositorio o una decisión de Josep o del tutor **se eleva al chat director** (sección 3). Resultado: borrador 0.2, con ajustes en el informe técnico (capítulos 1, 2, 4, 5 y 7 y referencias).

## 1. Cambio principal

**La métrica principal pasa a ser el RMSE diario prerregistrado.** El MAE semanal (7,9 % frente a 10,4 %) se presenta como descriptivo post hoc. El revisor lo pone como condición obligatoria. Revierte la decisión que tomó Josep en el índice: si quiere mantener el MAE semanal como titular, hay que decidirlo en el chat director, sabiendo que un revisor del congreso lo marcará.

**Hallazgo de la revisión que conviene tener presente:** sin la altitud como entrada, HGB-S0 sigue ganando a la corrección mensual, pero **deja de ganar a la estación más cercana** (−0,025 [−0,057; +0,003]) y **pierde frente a la IDW** (+0,024 [+0,006; +0,042]). Las filas ya estaban en `studies/03_3_om_red_residual/results/paired_ci.csv`; no se habían leído así. Ahora figura en la comunicación (3.2) y en el informe (4.6 y capítulo 7).

## 2. Punto por punto

Estado: **C** = corregido en el texto; **P** = corregido en parte, el resto se eleva; **E** = elevado al director; **—** = no se aplica (con motivo).

### Debilidades graves

| # | Punto | Estado | Qué se hizo |
|---|---|---|---|
| 1.1 | El prerregistro se declara de forma engañosa; el MAE semanal es post hoc | C | Resumen, 2.4, 2.5 y conclusión 2 con el RMSE diario como principal; semanal descriptivo; se quita «antes de ver los datos» |
| 1.2 | 2020–2025 no estaba sin ver (prueba exploratoria, V2) | C | 2.5 declara la prueba exploratoria y que solo 2026 es nuevo |
| 1.3 | JSON en repo propio ≠ prerregistro | P | Texto: «criterios fijados por escrito y versionados antes de cada análisis». Depósito con sello de tiempo externo (OSF/Zenodo): **E5** |
| 2.1 | Falta cómo se calcula la PM y por qué no EtPMon | C | 2.1 con ecuaciones, QC sin imputación y PM frente a EtPMon (RMSE 0,028; Capitulo-1). También en el informe, cap. 2 |
| 2.2 | El viento como causa depende de la altura del anemómetro y del factor 0,748 | P | 3.1 lo presenta como diagnóstico condicionado a los dos supuestos. Verificar las alturas: **E1** |
| 2.3 | La PM no es el agua «verdadera»; entorno regado | C | 2.1 y Limitaciones (Allen, 1996) |
| 3.1 | IC con 9 sitios fijos; falta bootstrap por estación | P | 2.5 dice qué recogen los IC y qué no; la figura 1 da los 9 valores por fuente. Bootstrap por estación: **E2** |
| 3.2 | La ventaja frente a la estación más cercana depende de IB01 | C | 3.2, robustez (−0,032 [−0,063; −0,001]) |
| 4.1 | «La ventaja crece lejos de la red» con 3 estaciones | C | 3.4 «Lejos de la red (indicio)», con la confusión con la identidad del sitio |
| 4.2 | Alcance: emplazamientos tipo SiAR | C | Resumen, conclusiones y Limitaciones |
| 5.1 | La altitud actúa como identificador | C | 2.2 y 3.2 con el resultado sin altitud (ver sección 1) |
| 5.2 | `best_match` cambia de modelo hacia 2017 | P | Declarado en 3.2. Probar entrenar con 2017–2019 o con una serie homogénea: **E3** |
| 5.3 | `archive` frente a los datos operativos | C | Fila en la tabla 1 y robustez (+0,023 [+0,002; +0,042]); nota sobre la asimilación |
| 6.1 | Falta Ridge | P | Tabla 1 y tabla 2: RMSE 0,484; HGB − Ridge −0,051 [−0,070; −0,032] (03.2). MAE semanal de Ridge: **E4** |
| 6.2 | Comparador PM con entradas de Open-Meteo y viento corregido | E | Recomendable: **E4** |
| 6.3 | «Lo que hace la aplicación SiAR» sin cita | C | Quitado de la comunicación y del informe (1.1, 4.10, 5.1) |
| 6.4 | Una línea sobre AgERA5 | C | Discusión: +0,083 [+0,064; +0,103] (03.4) |
| 7.1 | MAE relativo dominado por el verano; 2026 no es comparable | P | 2.4 y 3.3 lo explican. Error semanal de abril a septiembre y por estación del año: **E4** |
| 7.2 | 8,1 % frente a Medina y Tian con otra métrica | C | Quitado de la comunicación; en el informe (4.9) se dice que no es comparable |
| 7.3 | Falta el error de la finca peor servida | P | IB11 (0,630 mm/día) e IB08/IB11 en riego (−21 a +27 %). Percentil 90 por estación-año: **E4** |
| 7.4 | Se calla el veredicto de B5.1–B5.3 | C | 3.5 con las tres hipótesis no cumplidas |
| 7.5 | La necesidad neta sería más estable; solo un suelo | P | 2.4 aclara que R ya es el riego neto corregido por almacenamiento (= ETc − lluvia efectiva; README del 05), y 3.5 da el rango del suelo franco-arcilloso (6–21 %). Tabla 3 con los dos suelos: si cabe en la extensión |
| 8.1 | Sin corrección por multiplicidad | C | Tablas 2 y 3 descriptivas salvo H1 y H2; se dice en 2.5 |
| 8.2 | H1 y H2 en el filo del umbral | C | 3.2 y Discusión. **Corrección (revisión externa 2):** el 0.2 decía que H1 superaba el umbral por 0,0002; en realidad se queda 0,0002 por debajo (|Δ| = 0,0498) |
| 8.3 | El argumento de errores independientes ignora la autocorrelación | P | Quitado. Descomponer el error (sesgo por estación, estación × temporada, residuo): **E4** |
| 8.4 | Los IC no incluyen el ajuste ni la referencia | C | 2.5 |
| 9.1 | «Abiertos» sin licencia | P | Texto: «repositorio público», licencia pendiente. Poner la licencia: **E5** |
| 9.2 | Condiciones de reutilización de SiAR | E | **E5** |
| 9.3 | El párrafo de Licencias sobra | C | Reducido a la cifra de ERA5 con su margen y la de AgERA5 |
| 10.1 | Sin DOI; depositar las respuestas crudas de la API | E | **E5** |
| 10.2 | Faltan detalles para reproducir | C | 2.2 (rejilla de HGB, filas de entrenamiento, 13 entradas, IDW, sustituciones), 2.4 (balance) y tabla S1. Frase sobre SHA256 y reproducción exacta en Declaraciones |

### Debilidades menores

| Punto | Estado | Qué se hizo |
|---|---|---|
| El sensor se anuncia como opción y no aparece | C | Fuera de la introducción; HGB con termohigrómetro como fila de sensibilidad en la tabla 1 |
| L122 «HGB es la de menos error en la mayoría» y la negrita de la tabla 3 | C | Negrita quitada; texto: HGB gana en los seis cultivos entre las fuentes que no usan la red del día, y la media en tres |
| Incertidumbre del Kc 10–20 % sin cita | C | Quitada |
| «Sensores calibrados» en limitaciones | C | Quitado |
| Título | C | El propuesto por el revisor |
| Demasiadas cifras en el resumen | P | Reescrito alrededor del RMSE diario; sigue siendo denso: recortar cuando se sepa la extensión |
| «Lo que no funcionó» y «Licencias» quitan espacio | C | «Lo que no funcionó» fuera de la comunicación (sigue en el informe, cap. 6); «Licencias» reducido |
| Quitar la nota de borrador, los pendientes, los `>>` y la tabla de origen al enviar | — | Se hará en la versión de envío; está en la nota inicial |
| Métodos L46, L48, L49, L62 | C | 2.2 y 2.4; tabla S1 |
| Figura 1 repite la tabla | C | Nueva figura: RMSE diario por estación de las 4 fuentes principales |
| Tabla 1: columna doble, sin sesgo de 2026 ni n | C | Columnas separadas, sesgo de 2026 y n en el pie |
| Tabla 2: signo sin explicar y orden invertido | C | Pie con el signo; cada fila dice «A − B» |
| Tabla 3 sin IC ni n, un solo suelo | P | n (48) en el título. IC por celda: **E4** si se quieren mostrar |
| Bibliografía incompleta | C | Completadas Fan, Wang, Medina y Tian, Hersbach (citada), Pedregosa (citada). Añadidas Allen (1996), Roberts (2017), Tomas-Burguera (2019), Tunca (2026), Vanella (2022) y Yang (2021). DOI comprobados en la web |
| Pelosi (2023), Ippolito (2024), preprint de Irlanda (egusphere-2025-4221), Peddinti (2026) | E | No verificados todavía; **E6** |
| Informe técnico sin DOI | E | **E5** |
| Novedad: situar el trabajo | C | Introducción reescrita: la aportación es la comparación operativa en SiAR, no el método |

## Respuestas a las preguntas del revisor

1. **Altura de los anemómetros.** No está verificada; se asumen 2 m por convención de SiAR. **E1.**
2. **Ridge.** RMSE diario 0,484 mm/día; HGB − Ridge −0,051 [−0,070; −0,032] (03.2, `paired_ci.csv`). El MAE semanal de Ridge no está calculado. **E4.**
3. **Sin altitud:** 0,459 mm/día (+0,026 [+0,008; +0,044] frente a HGB-S0). Frente a la corrección mensual −0,024 [−0,039; −0,010], frente a la estación más cercana −0,025 [−0,057; +0,003] y frente a la IDW +0,024 [+0,006; +0,042]. **Por estación (con altitud):** HGB gana a la estación más cercana en 7 de 9 y a la IDW en 4 de 9 (`metrics_by_station.csv`). Por estación sin altitud: no se ha mirado. **E4.**
4. **Bootstrap por estación.** No está hecho. **E2.**
5. **Entrenar solo con 2017–2019 o con una serie homogénea.** No está hecho. **E3.**
6. **MAE semanal de abril a septiembre, y 2026 con la mezcla de meses de 2020–2025.** No está hecho. Lo que hay: el RMSE diario por estación del año en 2026 (README del 03.5). **E4.**
7. **¿Por qué no EtPMon?** Para tener una fórmula documentada y reproducible. Las dos difieren: RMSE 0,028 mm/día, sesgo −0,002, en 70.861 estación-días de 2004–2025 (Capitulo-1, `scientific_pipeline/results/four-classical-20261024T042250Z/README.md`).
8. **Peor estación y percentil 90.** RMSE diario de HGB en IB11: 0,630 mm/día. En el riego, IB08 e IB11 se desvían entre −21 y +27 % (README del 05). El percentil 90 por estación-año no está calculado. **E4.**
9. **Aplicación SiAR.** No hay fuente en el repositorio; se ha quitado.
10. **Prueba exploratoria.** Una sola ejecución con HGB, entrenamiento ≤ 2022 y prueba 2023–2025, sin IC. Sí usó años que después son del test (2020–2022 en el entrenamiento, 2023–2025 en la prueba). Decidió el cambio de rumbo hacia Open-Meteo + ML (README del 03.2, «Prueba exploratoria previa»).
11. **¿Por qué «todas» las combinaciones en B5.1 y por qué 5 puntos?** Está fijado en `config/thresholds_v5.json`, pero el porqué no está escrito en el repositorio. Hay que justificarlo o reconocer que era un criterio exigente. **E6.**
12. **Parcela de secano.** No se sabe; la comunicación lo dice en Discusión y Limitaciones. Es una de las preguntas para Andalucía y Extremadura (estudios 06 y 07) y para el estudio de representatividad que pueda aportar el grupo del tutor.

## 3. Elevado al chat director

| Id | Qué | Tipo | Bloquea la comunicación |
|---|---|---|---|
| E1 | Verificar la altura real de los anemómetros de las 9 estaciones (metadatos de SiAR o consulta a la consejería) y, si alguno no está a 2 m, rehacer el diagnóstico del estudio 01 | Dato nuevo | No, ya se declara como supuesto |
| E2 | IC con bootstrap por estación (9 conglomerados) para H1, H2, HGB − IDW y HGB − Ridge, como sensibilidad | Análisis post hoc | Sí (el revisor lo pone como obligatorio) |
| E3 | Efecto del cambio de modelo de `best_match`: entrenar solo con 2017–2019, o con una serie homogénea (ERA5 o un modelo fijo de Open-Meteo) | Análisis nuevo, con su criterio | No (recomendable para el congreso; obligatorio para revista) |
| E4 | Lote de análisis descriptivos post hoc con los resultados que ya existen: MAE semanal de Ridge; MAE semanal de abril a septiembre y por estación del año (2020–2025 y 2026); por estación sin altitud; percentil 90 del error de riego por estación-año; descomposición del error semanal (sesgo por estación, estación × temporada, residuo); IC de la tabla 3. Recomendable: comparador PM con las entradas de Open-Meteo y el viento corregido | Análisis post hoc | Sí, en parte (abril-septiembre y peor estación son obligatorios) |
| E5 | Licencia del repositorio (MIT o Apache-2.0 para el código, CC BY 4.0 para los datos derivados), versión con DOI en Zenodo con el informe técnico y las respuestas crudas de la API, depósito de los criterios con sello de tiempo, y condiciones de reutilización de SiAR | Cambio en el repositorio y decisión | Sí (obligatorio) |
| E6 | Bibliografía pendiente de verificar (Pelosi 2023, Ippolito 2024, egusphere-2025-4221, Peddinti 2026) y justificación de los umbrales de B5.1–B5.3 | Decisión del tutor y de Josep | No |
| E7 | Decidir si la métrica principal se queda en el RMSE diario (lo que pide el revisor) o vuelve al MAE semanal | Decisión de Josep | Sí |

### Prompt para el chat director

> Soy Josep. El chat del artículo ha pasado la revisión externa 1 de la comunicación al Congreso Nacional de Riegos y ha corregido en el texto todo lo que se podía con las cifras del repo (borrador 0.2; ver `articulo/REVISION_EXTERNA_1.md` en lependens/Capitulo-2). Quedan siete cosas que necesitan análisis, cambios en el repo o decisiones (sección 3 de ese fichero, E1–E7). Necesito que las repartas:
>
> 1. **E2 y E4** (análisis post hoc con resultados existentes): ¿un solo estudio «05.2 Robustez para la comunicación», con sus criterios fijados antes de ejecutarlo y marcado post hoc, o se añaden a los estudios 03.2, 03.3, 05 y 05.1? Propón el criterio JSON.
> 2. **E3** (cambio de modelo de `best_match` hacia 2017): ¿estudio propio antes del congreso o se deja para la revista?
> 3. **E5** (licencia, Zenodo con DOI, respuestas crudas de la API, criterios con sello de tiempo, condiciones de SiAR): qué licencia, quién lo hace y cuándo. Ten en cuenta que Open-Meteo es CC BY 4.0 con API no comercial.
> 4. **E1** (altura de los anemómetros): cómo conseguirla.
> 5. **E6 y E7**: los paso al tutor y los decido yo; anótalos en ESTADO.md.
>
> Importante: hay un resultado nuevo, que es solo una lectura de filas que ya estaban en `studies/03_3_om_red_residual/results/paired_ci.csv`. Sin la altitud como entrada, HGB-S0 deja de ganar a la estación más cercana (−0,025 [−0,057; +0,003]) y pierde frente a la IDW (+0,024 [+0,006; +0,042]). Valora si afecta al diseño del estudio 06 (Andalucía y Extremadura) en el uso de la altitud como entrada.
>
> Plazos: resumen al congreso hasta el 12 de marzo de 2027; texto completo hasta el 21 de mayo.

## 4. Seguimiento (2026-12-08)

- **E2, E3 y E4:** hechos en el estudio 08 (post hoc). Incorporados al borrador 0.3: IC por estación en la tabla 2 (H1 y H2 no se sostienen con el *jackknife*), Ridge semanal, `best_match` (sin indicio de perjuicio), abril-septiembre, sin altitud por estación, peor finca (p90), descomposición del error, IC de la tabla de riego y comparador físico con el viento corregido.
- **E1, altura del anemómetro:** consultadas las fichas de IB01, IB05, IB08 e IB11 en la web SiAR (`servicio.mapa.gob.es/siarweb`, ficha de la estación → instrumentos instalados). Las cuatro tienen una anemoveleta R. M. Young 05103, y ni la ficha de la estación ni la del instrumento dan la altura. El *Manual de uso de la web SiAR* (septiembre de 2025, apartado 4.2.2.1, p. 70) dice que la medida real de viento es la hecha a 2 m. La página de presentación del SiAR en mapa.gob.es describe un trípode de 2 m de altura, sin precisar a qué altura va el sensor de viento. Conclusión: **2 m está documentado para la red, pero no verificado estación por estación**. La comunicación y el informe lo dicen así. Para verificarlo en cada estación habría que preguntar al MAPA o a la consejería.
- **E5:** licencias puestas (`LICENSE` Apache-2.0; `LICENCIAS.md`, con CC BY 4.0 para documentos y datos derivados y las condiciones de SiAR). Falta el DOI de Zenodo.
- **E6 y E7:** decididos (`DECISIONES_E6_E7.md`) y aplicados en el borrador 0.3.
- **Pregunta 9 (aplicación SiAR):** el SiAR asigna a cada comunidad de regantes la estación más parecida según tipo climático, distancia (el criterio de más peso, 50 %), altura y orientación, no simplemente la más cercana (*Criterios de asignación de estaciones a las comunidades de regantes*, MAPA, 2025). Confirma que quitar la afirmación fue correcto.
