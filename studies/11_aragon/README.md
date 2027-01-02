# Estudio 11: Aragón a ciegas

Estado: **EN EJECUCIÓN** (lista publicada y código listo el 2027-01-02; falta Open-Meteo; ningún error de Aragón calculado). Criterios congelados el 2026-12-29 (PR #341): [`config/thresholds_v11.json`](../../config/thresholds_v11.json). Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

Queremos ofrecer la ET0 de la semana pasada en más sitios, y **ninguna región se sirve sin comprobarla con sus propias estaciones**. El modelo de la península (M\*) no ha visto ninguna estación de Aragón: es una prueba a ciegas completa.

Aragón añade algo que las otras regiones no tienen: **el viento del valle del Ebro**. M\* aprendió en Andalucía y Extremadura. Si falla por el viento, aquí se verá.

## Qué se hace

Lo mismo que la parte A del [estudio 10](../10_mas_regiones/README.md), en otra región. Se aplica M\* sin reentrenar y se compara con la ET0 calculada en cada estación SIAR, de 2020 a 2025.

| Método | Qué es |
|---|---|
| **M\*** | el modelo de la península, sin tocar |
| Red (IDW) | media de las estaciones de alrededor, sin la que se evalúa |
| **Media de los dos** | lo que serviría la web |
| Open-Meteo sin corregir | la referencia que hay que mejorar |
| Coeficiente mensual, estación vecina, PM con el viento corregido y M\* ampliado | comparadores |

## Las estaciones

De los metadatos del catálogo SIAR, sin mirar ningún dato:

| | |
|---|---|
| Candidatas | **48**: 47 activas y HU11 (Grañén), de baja en julio de 2025 |
| Por provincia | Huesca 21, Zaragoza 21, Teruel 6 |
| Altitud | 4 por debajo de 200 m; 36 entre 200 y 500; 5 entre 500 y 800; 3 por encima de 800 (todas en Teruel) |
| Distancia a la estación más cercana | 15 km de mediana; entre 8 y 57 km |

**HU11 hay que pedirla aparte.** El recolector solo baja las activas. Quedarse solo con las que siguen en marcha podría favorecer al resultado.

**Dos estaciones tienen mal la longitud en el catálogo.** SIAR da las coordenadas en grados y en UTM, y en dos no coinciden: los grados dicen «oeste» donde es «este».

| Estación | En grados | En UTM (la buena) | Diferencia |
|---|---|---|---|
| HU04, Tamarite de Litera | 0,3771 O | 0,3771 E | 63 km |
| HU06, Selgua | 0,1265 O | 0,1265 E | 21 km |

Sin corregirlo, se pediría a Open-Meteo el tiempo de otro sitio y la red daría vecinas falsas. La comprobación se hizo con las 635 estaciones del catálogo: también falla CS12 (Benicarló), que es del estudio 10. Las de los estudios 06 y 07 están bien.

## Cómo se decide

| Si… | Entonces |
|---|---|
| M\* corrige la rejilla **y** su error semanal es ≤ 11 % | Aragón se puede servir como «comprobada», con su error |
| corrige, pero el error queda entre el 11 y el 15 % | como «experimental», con el error a la vista |
| no corrige la rejilla, o el error pasa del 15 % | no se sirve con este modelo |

Además, una franja de altitud o de viento se marca **«sin error conocido»** si tiene menos de 5 estaciones, si M\* no mejora allí a Open-Meteo o si el error pasa del 15 %. Por eso la zona de más de 800 m saldrá sin error conocido: solo hay 3 estaciones.

**«Corrige la rejilla»** quiere decir que gana a Open-Meteo sin corregir en las dos formas de calcular el margen de duda: repitiendo la cuenta con estaciones al azar, y con estaciones y años al azar. Si solo gana en una, no vale.

Como orientación, no como criterio: en Castilla-La Mancha M\* falló un 9,7 % y en Murcia un 8,6 % (07).

## De dónde sale la referencia

De `datos_siar_v3` de Capitulo-1, **no del CSV del recolector**. Es el mismo camino que las demás regiones, con commit y SHA256. No retrasa nada: Open-Meteo tiene cola hasta mediados de enero y la importación puede empezar el 31-12 por la tarde.

## Orden y cupo

| Paso | Cuándo (estimado) |
|---|---|
| Aragón en `datos_siar_v3`, con HU11 | primeros días de enero |
| Lista de estaciones en `main`, con SHA256 | al día siguiente |
| Descarga de Open-Meteo: ~8.600 llamadas, 2 días | detrás de la parte C del 10, hacia el 11 de enero |
| Cálculo e informe | hacia el 14 de enero |

La cola queda así: lluvia del 05.3 → 10 A y B → 10 C → **11** → `ecmwf_ifs025` del 06.4, que es informativo.

## Ejecución

### Fase 1: lista de estaciones (2027-01-02, antes de calcular ningún error)

Código: [`datos.py`](datos.py) (catálogo), [`referencia.py`](referencia.py) (el del 07, con otra lista) y [`lista.py`](lista.py) (solo lee recuentos de días y QA).

| | Resultado |
|---|---|
| Datos SIAR | Capitulo-1 `759100e`, `datos_siar_v3`. SHA256 de cada fichero en `data/qa_automatico.csv` |
| HU11 | **Está** y entra |
| Web y API | `CUMPLE` según `ESTADO.md` (HU18, TE04 y Z02; 810 valores, ninguno difiere en más de 0,05). **Aquí no se ha repetido** y no hay fichero de salida en ningún repo; sí se ha comprobado que el sorteo da esas 3 estaciones |
| Control de Baleares | **Superado**: 19.272 filas, diferencia máxima 3·10⁻⁸ mm/día (`results/control_baleares.json`) |
| Horas de las 00:00 | **No quitan días:** con las 30.468 horas vacías rellenadas, la PM sale idéntica byte a byte. Los 47 días con hora vacía y sin PM (2020–2025) tienen además vacía alguna entrada de la PM (`results/control_horas_00.json`) |
| Catálogo | 56 estaciones HU, TE y Z; 48 candidatas. HU04 y HU06 con las UTM |
| QA | 48 PASS, 0 FAIL |
| **Lista** | **48 incluidas** (≥ 20: confirmatoria) |

Lista: [`data/estaciones_incluidas.csv`](data/estaciones_incluidas.csv), SHA256 `4651929eca12b3a87c666db74edd534dcce8f2e99c8e5a6e712fd2424ec0af69`. Los demás, en `data/lista.manifest.json`. La PM se calculó **fuera del repo** y no se ha abierto.

**Incidente declarado (2027-01-02).** Antes de publicar la lista, al mirar el formato de los ficheros crudos, el chat de ejecución imprimió 6 filas completas, que incluyen `EtPMon`: HU11 (1 y 2-1-2004, 2 y 3-7-2025) y Z02 (1 y 2-1-2004). La regla del estudio dice que no se mira. No puede haber cambiado la lista (sale de una regla automática y entran las 48) ni los criterios (congelados el 29-12).

### Fase 2: código, probado antes de tener datos (2027-01-02)

| Fichero | Qué hace |
|---|---|
| [`openmeteo.py`](openmeteo.py) y `estudio11_openmeteo.yml` | descarga: 335 trozos, ~8.540 llamadas; solo empieza cuando el 10 acaba su parte C |
| [`run.py`](run.py) | `preparar`, `reproducir`, `cortes` y `a`. Importa el código del 10, 07 y 06, sin copiarlo |
| [`verificar.py`](verificar.py) | segunda cuenta de la cifra principal, sin ese código |

| Prueba | Resultado |
|---|---|
| M\* en Murcia y Castilla-La Mancha | **8,61 % y 9,67 %**, idéntico al 07 (`results/reproduce_07.json`) |
| Filas de entrenamiento de M\* | 136.933, las de su ficha; su percentil 99 de viento es 6,8 m/s |
| Cadena entera con datos inventados (copias con ruido de Murcia y CLM) | corre, y `verificar.py` da las mismas cifras |

**Lo que el JSON no fijaba** está en el docstring de `run.py` (D1–D12), escrito antes de ver ninguna ET0 de Aragón. Lo que más conviene saber:

- Un día solo cuenta si **todos** los métodos tienen valor, para compararlos sobre los mismos días.
- PM con el viento corregido usa las 126 estaciones que dice el JSON; el 07 usó 127.
- Se mira si una o dos estaciones cambian algún veredicto, probando a quitar cada una y cada pareja.

**Cambios en ficheros de otros estudios:** `estudio064_openmeteo.yml` ahora espera también al 11, y `10_mas_regiones/subir.sh` admite la carpeta como segundo argumento.

Al terminar la descarga, en este orden:

1. `run.py cortes`, y los cortes de viento a `main` (antes de calcular errores; `a` lo exige).
2. La PM de las estaciones del 06, 07, 10 y 11, fuera del repo, con Capitulo-1 en `759100e`.
3. `run.py preparar --pm06 … --pm07 … --pm10 … --pm11 … --work …`, después `a` y `verificar.py`.

## Lo que no hace

- No comprueba la **previsión** ni la **lluvia** de Aragón. La captura diaria de ECMWF del estudio 10 ya guarda la previsión en sus 47 estaciones activas desde el 28-12; hay que corregir allí HU04 y HU06.
- No dice nada del Pirineo.
- No entrena un modelo para servirlo.
- No activa nada en la web: eso lo decide Josep con el resultado.

## Fuentes

Sistema de Información Agroclimática para el Regadío (SiAR), Ministerio de Agricultura, Pesca y Alimentación. Open-Meteo.com (CC BY 4.0). Sobre el viento y la ET0 en el valle medio del Ebro: Martínez-Cob, A. y Tejero-Juste, M. (2004), *Agricultural Water Management* 64(3), 251–264, que separa estaciones ventosas y no ventosas (leído solo el resumen).
