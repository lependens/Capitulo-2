# Estudio 10: más regiones (Comunitat Valenciana) y previsión fuera de Andalucía y Extremadura

Estado: **EN EJECUCIÓN** (criterios congelados el 2026-12-28, PR #310; lista de estaciones publicada). Criterios en [`config/thresholds_v10.json`](../../config/thresholds_v10.json). Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

Josep quiere ofrecer más sitios en la app y avanzar con las predicciones (28-12-2026). La regla del proyecto es que **ninguna región se sirve sin comprobarla con sus propias estaciones**. Este estudio las comprueba.

| Región | ET0 de la semana pasada | Previsión | Lluvia |
|---|---|---|---|
| Baleares | comprobada: 7,4 % | 8,6 %, primera prueba (04) | comprobada (05.2) |
| Andalucía y Extremadura | comprobada: ~9 % | 06.4, en curso | 05.3, en curso |
| Murcia | **comprobada (07): 8,2 %** | **parte C** | sin comprobar |
| Castilla-La Mancha | **comprobada (07): 9,0 %** | **parte C** | sin comprobar |
| Comunitat Valenciana | **parte A** | **parte C** | sin comprobar |
| Galicia | el modelo no sirve (07): 22 %; necesita uno propio | — | — |
| Aragón, Navarra, Castilla y León, Madrid y Canarias | faltan los datos SIAR | la captura ya está en marcha | — |

Los porcentajes son el error absoluto medio de la suma semanal, con 0,5 × modelo + 0,5 × red (2020–2025). En Murcia y Castilla-La Mancha salen de `studies/07_validacion_externa/results/metrics.csv`, método `media_M_estrella`.

## Las tres partes

**A. Comunitat Valenciana, a ciegas.** Se aplica M\* (el modelo de la península) sin reentrenar y se compara con las estaciones SIAR de Alicante, Castellón y Valencia. Hay 81 en el repo; un recuento previo, sin mirar la ET0, da unas 50 utilizables. Decide si la región se sirve y con qué error.

**B. El mismo examen que la UPV (descriptiva).** García-Prats y colaboradores (2023) interpolan la red SiAR del Júcar. No usan una IDW, sino una **regresión que se reajusta cada día**. Validaron en 2022, con 14 de 63 estaciones apartadas al azar. Aquí se repite un examen parecido 500 veces y se ve dónde cae su cifra publicada. **No es una competición:** ellos hacen un mapa de 100 m con otras estaciones apartadas.

**C. Previsión de la semana que viene en Valencia, Murcia y Castilla-La Mancha.** Se prueba el método que elija el 06.4, sin tocarlo. Empieza cuando el 06.4 cierre.

**Adenda 1 de la parte C (2026-12-28):** [`thresholds_v10_adenda1.json`](../../config/thresholds_v10_adenda1.json). El 06.4 no ganó con solidez a la climatología de la propia estación, y la regla C4 habría cancelado esta parte. Una finca sin estación no tiene esa climatología, así que se compara también con la **interpolada de las estaciones de alrededor**. Se decide con regiones en las que nadie ha mirado una previsión.

**Adenda 2 (2026-12-29, sin ninguna previsión descargada):** [`thresholds_v10_adenda2.json`](../../config/thresholds_v10_adenda2.json). **Se juzga lo que se sirve:** primero se elige un método para las tres regiones y después se mira, en cada una, si ese método gana a la media de las estaciones de alrededor. La mezcla solo se sirve si también le gana. Sustituye D1–D4 de la adenda 1.

## Cómo se decide

| Si… | Entonces |
|---|---|
| M\* corrige la rejilla **y** su error semanal es ≤ 11 % | la C. Valenciana se sirve como «comprobada», con su error |
| corrige, pero el error queda entre el 11 y el 15 % | se sirve como «experimental», con el error a la vista |
| no corrige la rejilla | no se sirve con este modelo |
| la previsión gana a la climatología en una región | esa región enseña el error medido de su previsión |

Los resultados que se puedan publicar van a [`prototipo_web/contrato_v1/regiones.json`](../../prototipo_web/contrato_v1/regiones.json), y la app los lee sola.

## Datos y cupo

| Descarga de Open-Meteo | Llamadas | Cuándo |
|---|---|---|
| 05.3 (lluvia) | ~22.500 | primero, desde el 29-12, 3–4 días |
| **10, parte A** (*archive* 2020–2026, ~56 estaciones) | ~10.000 | después, ~1–2 días |
| **10, parte C** (*previous runs* 2024–2026, ~120 estaciones) | ~42.000 | después, ~5–6 días |
| 06.4, `ecmwf_ifs025` (informativo) | ~22.400 | después, 3–4 días |

Las cifras de este estudio son una estimación con `client.call_weight`. Con la web y las capturas, ningún día debe pasar de 9.000 llamadas.

**Captura de ECMWF, en marcha desde el 28-12:** [`captura_espana.py`](captura_espana.py) y el workflow `estudio10_ecmwf` guardan dos veces al día la previsión abierta de ECMWF en 383 estaciones SIAR activas del resto de España. No gasta cupo de Open-Meteo. Solo guarda: no se compara con nada. Servirá para comprobar la previsión de cualquier región cuando lleguen sus datos SIAR. Fuente: ECMWF, CC BY 4.0.

## Ejecución

### Fase 1: lista de estaciones (2026-12-28, antes de mirar ninguna ET0 de la Comunitat Valenciana)

Código: [`datos.py`](datos.py) (catálogo), [`referencia.py`](referencia.py) (el del 07, con otra lista) y [`lista.py`](lista.py) (solo lee recuentos de días y QA).

| | Comprobado |
|---|---|
| Datos SIAR | Capitulo-1 `e1e0c92`, `datos_siar_v3`. SHA256 de cada fichero en `data/qa_automatico.csv` |
| Control de Baleares | **Superado**: 19.272 filas de 2020–2025 iguales; diferencia máxima 3·10⁻⁸ mm/día (`results/control_baleares.json`) |
| Catálogo | 81 estaciones de A, CS y V; 57 con fechas compatibles con la regla; QA: 57 PASS, 0 FAIL |
| **Parte A** | **56 incluidas** (≥ 20: confirmatoria). La única candidata que no entra es V15, sin datos en 2020–2025. 37 están por debajo de 200 m, 15 entre 200 y 500 m y 4 a 500 m o más |
| Parte B | 73 con ≥ 300 días en 2022: 56 de la C. Valenciana y 17 de Albacete y Cuenca. La UPV usó 63 |
| Parte C | 118 con climatología: 49 de la C. Valenciana, 29 de Murcia y 40 de Castilla-La Mancha |

Lista: [`data/estaciones_incluidas.csv`](data/estaciones_incluidas.csv), SHA256 `4539a53c8b3bb3976628efdbf5ba5a65b451288fdb21fc399a68988e2fd974b9`. Los demás SHA256, en `data/lista.manifest.json`. La PM se calculó **fuera del repo**; nadie la ha abierto. El inventario de ChatGPT (`15_inventario_valencia.md`) no existe todavía en Capitulo-1: no hay con qué contrastar.

**Avisos vistos en el catálogo y sensibilidades, declaradas antes de calcular ningún error (no cambian la regla ni la lista):**

- **A1020 (Callosa d'en Sarrià, «malla»)** es, por su nombre, una estación bajo malla. La regla congelada solo quita las «bajo plástico», así que **entra**. Está a 0,02 km de A102, que lleva el mismo nombre sin «malla». Se repetirá todo sin A1020, ni evaluada ni en la red (`sin_A1020`).
- **Parejas casi en el mismo sitio:** A102–A1020 y V101–V108 (0,3 km). Ahí la red del día acierta por fuerza. Se repetirá IDW, MEDIA y PM_vecina escondiendo a cada estación las que tenga a menos de 1 km (`sin_red_a_menos_de_1_km`).

### Fase 2: código de A y B, descarga y cifra de la UPV (2026-12-28, sin datos de la C. Valenciana)

- **Lista en `main`** desde el PR #315 (2026-12-28, 22:31 hora local), con el SHA256 de arriba. [`run.py`](run.py) se niega a leer la PM de la C. Valenciana si la lista local no es la de `main`.
- **La cadena reproduce el 07** (`results/reproduce_07.json`): los mismos días (62.772 y 87.362) y el mismo error semanal de M\*, **8,61 % en Murcia y 9,67 % en Castilla-La Mancha**; también la IDW, la media, la vecina y Open-Meteo crudo. La receta de M\* con las 126 estaciones devuelve M\* exacto.
- **Probado con datos inventados** en las 56 estaciones (los de Murcia y Castilla-La Mancha con ruido): partes A y B de principio a fin, y [`verificar.py`](verificar.py), la segunda cuenta hecha sin el código de los estudios, coincide.
- **Lo que el JSON no fija** está escrito en el docstring de `run.py` (G1–G11), antes de ver ninguna ET0. Lo principal: las hipótesis se deciden con el MAE semanal en % (la métrica principal), no con el RMSE del 07; en la parte B se apartan 16 de 73 estaciones y la lectura se aplica a la media.
- **Descarga** ([`openmeteo.py`](openmeteo.py), workflow `estudio10-openmeteo`, 02:47 UTC): 9.984 llamadas para A y B y 41.000 para C. Orden desde el 28-12 (Josep): lluvia del 05.3, partes A y B, parte C y, al final, `ecmwf_ifs025` del 06.4. La parte C necesita `data/parte_C_autorizada.json`. Tope de 6.500 al día; con la web (~1.660), unas 8.200. Son ~2 días para A y B y ~7 para C.

**La cifra de la UPV, en el original.** Josep pasó el PDF del artículo (García-Prats et al., 2023) el 28-12, y la **figura 5 (p. 7)** la aclara:

| Dato | Dónde | Qué mide |
|---|---|---|
| **MAE 0,30 mm/día**, RMSE 0,42, sesgo −0,09, R² y NSE 0,95 | Artículo, figura 5 (p. 7); R² y NSE también en el texto (p. 10) | su método (DRI) en las **14 estaciones apartadas**, 2022, 365 × 14 = 5.110 días |
| MAE 0,3 mm/día | Comunicación B-05-2023 del XXXIX Congreso Nacional de Riegos ([hdl.handle.net/10953/3003](https://hdl.handle.net/10953/3003)), resumen | coincide con el del artículo |
| MAE 0,24 mm/día («anual») | La misma comunicación, apartado 3.2 | el texto no dice en qué estaciones: **no se puede tomar como error de validación** |
| ET0 media 3,37 mm/día | La misma comunicación, resumen y apartado 3.2 | media de las estaciones en 2022 |

La cifra comparable es **0,30**. La lectura de la regla se hace con el rango congelado (0,24–0,30) y, al lado, con el 0,30. El «9,14 %» del artículo (p. 16) no es un error: es la diferencia entre la estación más cercana y su mapa.

### Fase 3: código de la parte C (2026-12-28, antes de descargar ninguna previsión)

Criterios: `thresholds_v10.json` y su [adenda 1](../../config/thresholds_v10_adenda1.json) (PR #327). Código: [`parte_c.py`](parte_c.py), que importa el de la fase A del 06.4; decisiones K1–K9 en su docstring.

- **Reproduce el 06.4** con sus predicciones publicadas (`results/c_control_06_4.json`): frente a la climatología interpolada, −2,67 puntos el modelo y −1,85 la corrección sencilla, con los mismos IC. El coeficiente mensual es el de la web.
- **Probado con datos inventados** en 244 estaciones y tres casos: si la previsión acierta, las tres regiones pasan a D1; si no sabe nada, se quedan en D2; si su fallo depende del viento, D4 elige el modelo. [`verificar_c.py`](verificar_c.py), la segunda cuenta independiente, coincide.
- **Lo que decide el código y los JSON no fijan:** D4 (qué método se sirve) se mira con las tres regiones juntas, como H10.8. Manda la adenda; C1–C3 se informan.
- **Hueco de la adenda, visto con datos inventados:** D1 y D2 miran siempre a RAW_AHC, aunque D4 sirva otro método.
  - Si la previsión fuera muy mala, D4 podría servir la mezcla aunque fallara más que la media de las estaciones de alrededor (H10.8 solo la compara con RAW_AHC).
  - Si se sirviera HGB_PL y RAW_AHC no ganara, la región quedaría «experimental» aunque HGB_PL sí ganara.
  - El código aplica la regla literal y añade un aviso (`aviso_servido_no_gana_a_CLIMA_IDW`). **Propuesta, para una adenda 2 antes de ver los datos:** que D1 y D2 miren al método servido, y que la mezcla solo se sirva si también gana a CLIMA_IDW. Si sale RAW_AHC, como hoy, no cambia nada.
- **A1020** (bajo malla) sigue dentro, confirmado por Josep el 28-12. También aquí se da el resultado sin ella: está a 20 m de A102 y le regala la climatología.

## Lo que no hace

- No comprueba la **lluvia** en estas regiones. Hasta que se haga, sale como estimación de Open-Meteo, sin error conocido.
- No entrena un modelo nuevo para servirlo. `MSTAR_AMPLIO` es informativo.
- No comprueba la montaña: las estaciones SIAR están en zonas regables.

## Fuentes

SiAR (Ministerio de Agricultura, Pesca y Alimentación); Open-Meteo.com (CC BY 4.0); ECMWF (CC BY 4.0). García-Prats, A. et al. (2023), *Agricultural Water Management*, [10.1016/j.agwat.2023.108415](https://doi.org/10.1016/j.agwat.2023.108415).
