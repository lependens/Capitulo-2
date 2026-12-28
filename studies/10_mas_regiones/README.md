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

**La cifra de la UPV, en el original.** Está en la comunicación de Carricondo-Antón, García-Prats y otros, XXXIX Congreso Nacional de Riegos, B-05-2023 ([hdl.handle.net/10953/3003](https://hdl.handle.net/10953/3003)), en el texto; ninguna tabla la recoge:

| Dato | Dónde | Qué dice |
|---|---|---|
| MAE 0,3 mm/día | Resumen | entre la ET0 de las estaciones y la del método |
| MAE 0,24 mm/día | Apartado 3.2 | «anual»; el texto no explica por qué difiere del 0,3 |
| ET0 media 3,37 mm/día | Resumen y apartado 3.2 | media de las estaciones en 2022 |
| R² y NSE 0,95 | Artículo de 2023, apartado 3.1 | en las **14 estaciones apartadas**, 365 × 14 = 5.110 días |

**Aviso, antes de comparar:** la comunicación no dice si su MAE sale solo de las 13–14 estaciones apartadas o de las 63. Su método corrige el mapa con los residuos de las estaciones, así que con las 63 el error saldría optimista. La comparación limpia es la de R² y NSE. La del MAE se hará como manda el JSON y se publicará con este aviso. El artículo da su MAE de validación en la leyenda de la figura 5, que no se ha podido leer (RiuNet bloquea el acceso desde aquí): si Josep pasa el PDF, que es de acceso abierto, se aclara.

## Lo que no hace

- No comprueba la **lluvia** en estas regiones. Hasta que se haga, sale como estimación de Open-Meteo, sin error conocido.
- No entrena un modelo nuevo para servirlo. `MSTAR_AMPLIO` es informativo.
- No comprueba la montaña: las estaciones SIAR están en zonas regables.

## Fuentes

SiAR (Ministerio de Agricultura, Pesca y Alimentación); Open-Meteo.com (CC BY 4.0); ECMWF (CC BY 4.0). García-Prats, A. et al. (2023), *Agricultural Water Management*, [10.1016/j.agwat.2023.108415](https://doi.org/10.1016/j.agwat.2023.108415).
