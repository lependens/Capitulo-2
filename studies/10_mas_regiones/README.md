# Estudio 10: más regiones (Comunitat Valenciana) y previsión fuera de Andalucía y Extremadura

Estado: **EN EJECUCIÓN** (criterios congelados el 2026-12-28, PR #310; lista de estaciones publicada; **partes A y B con resultado el 2027-01-02**; falta la C). Criterios en [`config/thresholds_v10.json`](../../config/thresholds_v10.json). Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

Josep quiere ofrecer más sitios en la app y avanzar con las predicciones (28-12-2026). La regla del proyecto es que **ninguna región se sirve sin comprobarla con sus propias estaciones**. Este estudio las comprueba.

| Región | ET0 de la semana pasada | Previsión | Lluvia |
|---|---|---|---|
| Baleares | comprobada: 7,4 % | 8,6 %, primera prueba (04) | comprobada (05.2) |
| Andalucía y Extremadura | comprobada: ~9 % | 06.4, en curso | 05.3, en curso |
| Murcia | **comprobada (07): 8,2 %** | **parte C** | sin comprobar |
| Castilla-La Mancha | **comprobada (07): 9,0 %** | **parte C** | sin comprobar |
| Comunitat Valenciana | **comprobada (parte A): 8,3 %** | **parte C** | sin comprobar |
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

### Corrección de coordenadas (2026-12-29, antes de descargar Open-Meteo)

El catálogo SIAR da cada estación en grados y en UTM. Las 635 se han comparado: en 630 coinciden (la que más se aparta, 0,6 km) y en cinco no. Lo detectó el director. **Regla: si difieren más de 1 km, valen las UTM** (`src/openmeteo_et0/utm.py`).

| Estación | En grados | En UTM (la que se usa) | Error | Dónde estaba |
|---|---|---|---|---|
| CS12, Benicarló | 40,4345 N, 0,3917 O | 40,4364 N, 0,3931 E | 66 km | partes A y B |
| V109, Algimia de Alfara | 39,7668 N | 39,7517 N | 1,7 km | partes A y B; captura de ECMWF |
| HU04, Tamarite de Litera | 0,3771 O | 0,3771 E | 63 km | captura de ECMWF |
| HU06, Selgua | 0,1265 O | 0,1265 E | 21 km | captura de ECMWF |
| GC110, La Granja | 29,0611 N | 29,0011 N | 6,7 km | captura de ECMWF |

- **La lista de estaciones y los criterios no cambian:** `estaciones_incluidas.csv` conserva su SHA256 y los recuentos de días válidos, recalculados, son idénticos. La PM de V109 se ha rehecho fuera del repo con la latitud buena.
- **SHA256 nuevos** (sustituyen a los del 28-12; también en los manifiestos): `catalogo_estaciones.csv` `79802f1e3c3929df960e1e8d1bcf05fc025024cfdb535ec8528ba145de6d1c17`, `catalogo_candidatas.csv` `620d84d56392a62f47f259b5a7557336d00c43883e481a4910c3ef9249a1cc9b`, `catalogo_descarga.csv` `13b8620309d0c1aed256ada89b85945d557a0d6b08d929175b675a3ca8a46068`.
- **No había ningún dato de Open-Meteo descargado.** La parte C, el 06, el 06.4 y el 07 no tienen ninguna de las cinco.
- **Emisiones de ECMWF desde el 28-12:** `estudio10-recaptura` vuelve a pedirlas. Solo guarda si las estaciones no corregidas salen idénticas a la captura original. La original no se borra: **vale la captura más reciente de cada emisión**.
- `tests/test_coordenadas_siar.py` compara grados y UTM en todos los catálogos de los estudios.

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

Criterios: `thresholds_v10.json` y sus adendas 1 (PR #327) y 2 (PR #337). Código: [`parte_c.py`](parte_c.py), que importa el de la fase A del 06.4; decisiones K1–K10 en su docstring.

- **Reproduce el 06.4** con sus predicciones publicadas (`results/c_control_06_4.json`): frente a la climatología interpolada, −2,67 puntos el modelo y −1,85 la corrección sencilla, con los mismos IC. El coeficiente mensual es el de la web.
- **Probado con datos inventados** en 244 estaciones y tres casos: la previsión acierta, no sabe nada o falla según el viento. [`verificar_c.py`](verificar_c.py), la segunda cuenta independiente, coincide.
- **Regla vigente: E1–E4 de la [adenda 2](../../config/thresholds_v10_adenda2.json)** (PR #337), aplicada el 29-12, antes de empezar la descarga de la parte C. Primero se elige un método para las tres regiones y después se juzga ese método en cada una. C1–C3 se informan, sin decidir.
- **Los dos casos que motivaron la adenda, con datos inventados** (hay pruebas de los dos):

  | Caso | Regla anterior (D1–D4) | Regla vigente (E1–E4) |
  |---|---|---|
  | La previsión no sabe nada | sirve la mezcla, que falla más que la media de alrededor; «experimental» | sirve RAW_AHC; «experimental» |
  | El fallo depende del viento | sirve HGB_PL, pero sigue «experimental» | sirve HGB_PL, con su error medido |
  | La previsión acierta | RAW_AHC, con su error medido | igual |

- `c_interpretation.json` dirá siempre qué habría salido con la regla anterior y qué cambia (`regla_adenda_1_informada`).
- **A1020** (bajo malla) sigue dentro, confirmado por Josep el 28-12. También aquí se da el resultado sin ella: está a 20 m de A102 y le regala la climatología.

### Resultados de A y B (2027-01-02)

**Regla A1: la Comunitat Valenciana queda «comprobada» para la ET0 de la semana pasada. Se sirve la media (0,5 × M\* + 0,5 × red), con un error semanal del 8,3 %** (2020–2025, 56 estaciones, 122.226 días). En Murcia y Castilla-La Mancha la misma receta dio 8,2 % y 9,0 %.

Antes de calcular: los 392 trozos de Open-Meteo archive (1 y 2 de enero, dos días de cuota) coinciden con sus SHA256, la tabla diaria rehecha desde los crudos es idéntica, la PM rehecha fuera del repo es idéntica y M\* sigue reproduciendo el 07.

| Método (error semanal) | 2020–2025 | 2026 (ene–oct) |
|---|---|---|
| Red de estaciones sola (IDW) | 7,8 % | 7,0 % |
| **Media (la que se sirve)** | **8,3 %** | **7,2 %** |
| Estación más cercana | 9,0 % | 8,2 % |
| M\* solo | 10,5 % | 9,3 % |
| Open-Meteo corregido por mes | 10,7 % | 9,8 % |
| M\* entrenado con más regiones (informativo) | 11,6 % | 10,4 % |
| Open-Meteo sin corregir | 18,5 % | 15,8 % |

| Hipótesis | Resultado | |
|---|---|---|
| H10_1: M\* mejora a Open-Meteo | −8,0 puntos, IC 95 % de −8,9 a −6,9; en 53 de 56 estaciones y en los 6 años | **se cumple** |
| H10_2: M\* no pasa del 11 % | 10,46 % | **se cumple** |
| H10_3: la media mejora a la red | +0,50 puntos (peor), IC 95 % de −0,20 a +1,24 | **no se cumple** |

- **Cómo leer el «IC 95 %»:** se repite la cuenta 2.000 veces cambiando al azar qué estaciones entran. Si el intervalo entero queda a un lado del cero, la diferencia no depende de qué estaciones tocaron.
- **La red sola acierta más que lo que se sirve.** La regla (A4) solo compara la media con M\*, así que se sirve la media. Quitando las seis estaciones marcadas, A1020 o las vecinas a menos de 1 km, la ventaja de la red ya es firme (0,7–0,8 puntos).
- **Una o dos estaciones no sostienen ningún veredicto.** H10_2, que es la más justa, queda entre 10,0 y 10,7 % quitando dos cualesquiera.
- **Margen de H10_2:** por debajo de 200 m (37 estaciones) M\* solo llega a 11,2 %, y en 2022 y 2023 roza el 11 %. La regla se decide con el total. La media, en esa franja, da 8,9 %.
- **El error no es igual en todas:** con la media, la mitad de las estaciones están en 7,3 % o menos, 13 pasan del 11 % y 7 del 15 %. Las peores: A1020, bajo malla (23 %), A12 (20 %), CS06 (17 %), V07 (16 %) y CS12, con solo 577 días (15 %).
- **Sesgo:** M\* estima de más (+0,24 mm/día); la media, +0,14.
- **Sensibilidades:** las tres dan también A1, con el error servido entre 8,2 y 8,3 %. El detector Q3 marca A02, A06, A1020, A18, V106 y V21; Q1, ninguna.

**Parte B (descriptiva), el examen parecido al de la UPV:** 73 estaciones, 16 apartadas, 500 repeticiones, 2022.

| Método (MAE diario, mm/día) | Mediana | p5–p95 | Lectura frente a 0,24–0,30 |
|---|---|---|---|
| Red (IDW) | 0,31 | 0,26–0,37 | del mismo orden |
| **Media** | **0,32** | **0,27–0,37** | **del mismo orden** |
| Regresión diaria (aproximación nuestra) | 0,35 | 0,30–0,40 | error mayor |
| M\* | 0,40 | 0,36–0,45 | error mayor |

R² de la media, 0,95 (ellos, 0,95). La lectura es la misma frente al 0,30 de su figura 5. No son las mismas estaciones apartadas, y su ET0 media (3,37) es mayor que la nuestra (3,12).

**Segunda cuenta:** [`verificar.py`](verificar.py) rehace la parte A sin el código de los estudios y coincide (diferencia menor de 10⁻⁶ puntos, también por estación). Cubre los errores, no los intervalos ni la parte B. Detalle en [`results/`](results/): `a_interpretation.json`, `a_metrics*.csv`, `a_detectores.csv`, `a_verificacion.json`, `b_interpretation.json` y `b_particiones.csv`.

**Lo que esto no comprueba:** la lluvia, la previsión (parte C) ni la montaña. El error se midió con la red del estudio; si la web usa menos estaciones, no es exactamente el mismo.

## Lo que no hace

- No comprueba la **lluvia** en estas regiones. Hasta que se haga, sale como estimación de Open-Meteo, sin error conocido.
- No entrena un modelo nuevo para servirlo. `MSTAR_AMPLIO` es informativo.
- No comprueba la montaña: las estaciones SIAR están en zonas regables.

## Fuentes

SiAR (Ministerio de Agricultura, Pesca y Alimentación); Open-Meteo.com (CC BY 4.0); ECMWF (CC BY 4.0). García-Prats, A. et al. (2023), *Agricultural Water Management*, [10.1016/j.agwat.2023.108415](https://doi.org/10.1016/j.agwat.2023.108415).
