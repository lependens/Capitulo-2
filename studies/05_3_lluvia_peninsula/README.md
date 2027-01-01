# Estudio 05.3: la lluvia de una finca sin pluviómetro (Andalucía y Extremadura)

Estado: **EJECUTADO (2027-01-01).** Regla 1: **la web de Andalucía y Extremadura debe usar los pluviómetros de SIAR + AEMET** en lugar de Open-Meteo. Criterios en [`config/thresholds_v5_3.json`](../../config/thresholds_v5_3.json), congelados el 2026-12-28 (PR #289), antes de comparar ninguna fuente. Qué debe cambiar en la web: [`AVISO_WEB.md`](AVISO_WEB.md).

## Por qué

En Baleares (05.2), sumar los pluviómetros de AEMET a los de SIAR baja el error semanal de la lluvia de 5,8 mm (Open-Meteo) a 3,6 mm, y Josep lo ha elegido para la web. **La península no se puede dar por hecha:** la red es menos densa, hay relieve y otro tipo de lluvia. Regla del proyecto: ninguna región nueva se sirve sin comprobarla con sus propias estaciones.

Con 126 estaciones en vez de 9, este estudio puede dar una respuesta más firme que el de Baleares.

## Qué se compara

| Fuente | Qué es |
|---|---|
| R0 | Open-Meteo, la de la web hoy |
| R2 | Interpolación de los pluviómetros SIAR |
| **R4** | Interpolación de SIAR + AEMET (candidata) |
| R4 del lunes | R4 de lunes a jueves y R2 de viernes a domingo: lo que se vería el lunes, porque AEMET publica con unos 3 días de retraso |

La verdad es el pluviómetro SIAR de cada estación, que no entra en su propia estimación. Tampoco los pluviómetros a menos de 2 km. Radar y satélite quedan fuera: en el 05.2 no aportaron.

## Hipótesis y decisión (detalle en el JSON)

| | Se cumple si |
|---|---|
| H53.1 | R4 mejora a Open-Meteo en ≥ 1 mm/semana, con los dos intervalos por debajo de 0 |
| H53.2 | R4 mejora a R2, con los dos intervalos por debajo de 0 |
| H53.2b | R2 mejora a Open-Meteo en ≥ 1 mm/semana, con los dos intervalos por debajo de 0 |
| H53.3 | R4 mejora el riego en ≥ 2 puntos en 4 de 6 cultivos |

- **H53.1 y H53.2:** la web usa SIAR + AEMET.
- **Solo H53.2b:** la web usa SIAR.
- **En otro caso:** sigue Open-Meteo con su aviso.
- La decisión se aplica por comunidad, y H53.3 no la cambia.

## Lo aprendido que se aplica aquí

- **Se limpia la verdad antes de comparar**, con una regla fija: un pluviómetro atascado marca 0 mientras a sus vecinos les llueve.
- **La unidad es la estación**, no la estación-año (auditoría estadística). El *bootstrap* remuestrea estaciones enteras; en palabras sencillas, pregunta qué habría salido con otras estaciones parecidas.
- **La regla decide sin tensiones:** en el 05.2 quedaron dos por resolver a mano.

## Lo que ya se sabe

- **Comprobado (2026-12-28), solo recuento de días:** los 126 ficheros SIAR existen; 124 tienen lluvia en al menos el 90 % de los días de 2020–2025, y 122 en enero–octubre de 2026. No se ha mirado ningún error.
- **Expectativa, no resultado:** SIAR + AEMET debería ganar a Open-Meteo, con menos ventaja lejos de los pluviómetros.

## Resultados (2027-01-01)

**En corto:** en una finca sin pluviómetro, la lluvia de la semana se equivoca de media **4,5 mm con Open-Meteo y 2,6 mm con los pluviómetros de SIAR y AEMET** (un 41 % menos). Una semana media trae 9,2 mm. Son 126 estaciones, 38.933 semanas de 2020 a 2025, y cada estación se estima sin usar su propio pluviómetro.

| Fuente | Error medio (mm/semana) | RMSE | Sesgo | 2026 (enero–octubre) |
|---|---|---|---|---|
| Open-Meteo (R0), la de la web hoy | 4,48 | 9,90 | +1,38 (+15 %) | 4,60 |
| SIAR (R2) | 2,95 | 7,71 | −0,06 (−1 %) | 3,18 |
| **SIAR + AEMET (R4)** | **2,64** | 6,74 | +0,24 (+3 %) | 2,80 |
| Lo que se vería el lunes (informativa) | 2,76 | 7,10 | +0,16 (+2 %) | 2,96 |

«Lo que se vería el lunes»: los datos de AEMET llegan con unos 3 días de retraso, así que de viernes a domingo solo cuenta SIAR.

### Hipótesis

| Hipótesis | Diferencia (mm/semana) | IC 95 %, estaciones | IC 95 %, jerárquico | ¿Se cumple? |
|---|---|---|---|---|
| **H53.1** SIAR + AEMET frente a Open-Meteo (≥ 1 mm de mejora) | −1,84 | [−2,00; −1,69] | [−2,00; −1,68] | **sí** |
| **H53.2** AEMET aporta sobre SIAR | −0,31 | [−0,46; −0,18] | [−0,46; −0,17] | **sí** |
| **H53.2b** SIAR sola frente a Open-Meteo (≥ 1 mm) | −1,54 | [−1,71; −1,37] | [−1,72; −1,35] | sí |
| **H53.3** El riego mejora ≥ 2 puntos en al menos 4 de 6 cultivos | 4 de 6 | ver abajo | | **sí, justo** |

- **Cómo leer los intervalos.** Con otras 126 estaciones parecidas, la diferencia no saldría exactamente igual. El intervalo dice entre qué valores sería razonable que cayera. Si no incluye el 0, la ventaja no se explica por la suerte de haber tocado estas estaciones. El primer método sortea estaciones; el segundo sortea también años, y es más exigente. Aquí los dos dicen lo mismo.
- **Es muy estable:** el signo es el mismo los 6 años en las tres comparaciones, y 2026 lo repite. SIAR + AEMET gana a Open-Meteo en 121 de las 126 estaciones, y a SIAR sola en 82.
- **Lo que aporta AEMET es claro pero pequeño:** 0,3 mm por semana; en Baleares eran 0,9.

### Regla

**Punto 1:** se cumplen H53.1 y H53.2, así que la web de la península pasa a **SIAR + AEMET**, con SIAR sola los días sin AEMET y Open-Meteo si no hay pluviómetros, y publica su error semanal. **Por comunidad (punto 4), vale en las dos:**

| | Open-Meteo | SIAR | SIAR + AEMET | El lunes |
|---|---|---|---|---|
| Andalucía (90 estaciones) | 4,26 | 2,61 | **2,34** | 2,45 |
| Extremadura (36) | 5,04 | 3,80 | **3,39** | 3,53 |

### Riego

Error medio del riego anual al cambiar solo la lluvia (misma ET0; 750 casos estación-año de 2020–2025):

| Cultivo | Con Open-Meteo | Con SIAR + AEMET | Mejora (puntos) | IC 95 % |
|---|---|---|---|---|
| Olivo | 7,2 % | 4,1 % | 3,2 | [2,5; 3,9] |
| Cítricos | 7,4 % | 4,3 % | 3,1 | [2,5; 3,7] |
| Césped | 5,3 % | 2,8 % | 2,5 | [2,1; 2,8] |
| Viña | 5,6 % | 3,1 % | 2,5 | [1,9; 3,0] |
| Almendro | 4,2 % | 2,6 % | 1,7 | [1,4; 2,0] |
| Tomate de verano | 2,5 % | 1,4 % | 1,1 | [1,0; 1,3] |

La mejora se nota en el riego, pero es moderada: el error baja entre un 39 y un 46 %, partiendo de un error que ya era pequeño. En almendro y tomate no llega a los 2 puntos.

### Dónde y cuándo falla más

| | Semanas | Open-Meteo | SIAR | SIAR + AEMET |
|---|---|---|---|---|
| Semanas de hasta 30 mm | 35.297 | 3,07 | 1,73 | 1,62 |
| **Semanas de más de 30 mm** | 3.636 | 17,66 | 13,74 | **12,20** |
| Pluviómetro más cercano a < 10 km (64 estaciones) | 19.827 | 4,49 | 2,72 | 2,32 |
| A 10–20 km (57) | 17.566 | 4,55 | 3,20 | 3,00 |
| A > 20 km (solo 5) | 1.540 | 3,64 | 2,98 | 2,68 |

- **En las semanas muy lluviosas todas fallan mucho.** El error medio es de 12 mm, aunque en esas semanas caen 58 de media.
- **Cinco estaciones donde Open-Meteo gana:** CC19 (Zarza de Granadilla), CC10 (Tejeda de Tiétar), GR08 (Zafarraya), BA104 (Fuente de Cantos) y CC09 (Peraleda de la Mata).
- **Días de lluvia (≥ 1 mm):** los tres detectan casi lo mismo (88–90 %), pero Open-Meteo da más falsas alarmas: 32 % de los días en que anuncia lluvia, frente a 22 % de SIAR + AEMET y 18 % de SIAR. R4 mezcla días de 00 a 24 h con días de 07 a 07 h, así que aquí es orientativo.

### Comprobaciones

- **Control de Baleares:** 3,62 mm, repetido justo antes de calcular.
- **Segunda cuenta independiente** (`verificar.py`): coinciden las tres diferencias, los seis errores por comunidad y el número de semanas, con 6 decimales.
- **Sin la limpieza de la lluvia SIAR**, todo igual: −1,84 y −0,31, la misma regla y las mismas hipótesis.
- **Huecos:** a Open-Meteo y a SIAR + AEMET no les falta ningún día; a SIAR sola, 20 días en MA04.

### Mirado después (*post hoc*, 2027-01-01; no decide nada)

- **El norte de Cáceres lleva lluvia de la sierra.** En CC10 y CC19, SIAR + AEMET da unos 7 mm por semana de más. Entre sus pluviómetros AEMET más cercanos están Piornal (1.260 m) y Garganta la Olla (690 m), con unos 1.650 mm al año, cuando en CC10 caen 650 y en CC19, 580. La IDW solo mira la distancia, no la altitud. Por eso en Extremadura AEMET baja el error pero sube el sesgo (de 0 a +1,1 mm/semana). Una corrección por altitud sería otro estudio, con sus criterios.
- **Semanas con la verdad dudosa.** En 31 semanas de 24 estaciones, el pluviómetro SIAR contradice mucho a las tres fuentes a la vez (por ejemplo, CA04 marcó 2,6 mm la semana del 17-3-2025 y las tres fuentes dan más de 100). Sin ellas las diferencias no cambian (−1,84 y −0,31). Criterio: las tres fuentes dan más de 20 mm y la verdad no llega al 20 % de la menor, o la verdad pasa de 30 mm y ninguna fuente llega a su 20 %.

### Lo que no demuestra

- El pluviómetro SIAR es la verdad y también una de las fuentes: puede favorecer a SIAR y a SIAR + AEMET. Esa ventaja no se ha podido medir.
- Las estaciones están en zonas de regadío y casi siempre llanas. De la montaña no se sabe nada, y el caso de Cáceres avisa de que ahí puede ir mal.
- Hay muy pocas estaciones (5) lejos de un pluviómetro.
- Solo vale para Andalucía y Extremadura.

Todo en [`results/`](results/): `interpretation.json`, tablas y `manifest.json` con los SHA256.

## Fase 0 y datos (2026-12-28)

Solo recuentos y distancias: **no se ha comparado ninguna fuente con la lluvia SIAR**. Cifras en [`results/fase0.json`](results/fase0.json).

**Pluviómetros AEMET**

| | |
|---|---|
| En el inventario de las 16 provincias (10 de las dos comunidades y 6 limítrofes) | 296 |
| Con algún dato de lluvia en 2020-01-01 a 2026-10-31 | 275 |
| De ellos, a 50 km o menos de alguna de las 126 estaciones | **203** |
| De esos 203, con dato en al menos el 90 % de los días | 173 |
| De esos 203, con dato en menos de la mitad de los días | 9 |

- Cada estación evaluada tiene entre 3 y 18 pluviómetros AEMET a 50 km o menos (mediana, 9), y ningún día se queda sin AEMET.
- **Límites de AEMET OpenData, comprobados:** 25 pluviómetros y 6 meses por petición; con «todas las estaciones», 16 días funcionaron y 31 no (el mensaje de la API habla de 15).
- **Descarga completa:** 168 peticiones de 25 pluviómetros y 180 días, ninguna sin completar. Ningún pluviómetro tiene un bloque vacío entre dos llenos, que sería la señal de un corte silencioso. Los días con menos datos son del 9 al 12 de enero de 2021 y el 28 de abril de 2025.
- Datos en [`data/raw_053/aemet/`](../../data/raw_053/aemet/), con el SHA256 de cada respuesta (`peticiones.csv`) y de cada fichero (`manifest.json`).

**Distancia al pluviómetro permitido más cercano** (sin la propia estación ni los que están a menos de 2 km)

| Red | Mediana | Máxima | < 10 km | 10–20 km | > 20 km |
|---|---|---|---|---|---|
| SIAR | 15,6 km | 40,3 km | 32 | 55 | 39 |
| AEMET | 12,4 km | 31,0 km | 46 | 62 | 18 |
| SIAR + AEMET | 9,9 km | 27,4 km | 64 | 57 | **5** |

- Con las dos redes juntas solo 5 estaciones quedan a más de 20 km: el desglose por distancia dirá poco de las fincas aisladas.
- Se excluyen por estar a menos de 2 km: un pluviómetro AEMET en 6 estaciones y uno SIAR en 1 (`results/inventario_estaciones.csv`).
- MA04 es la única estación con días sin SIAR (20): solo tiene un pluviómetro SIAR permitido a 50 km.

**Lluvia SIAR**

- 215 estaciones con lluvia en las 16 provincias, 508.078 días, de Capitulo-1 (`datos_siar_v3`, commit `e1e0c92`): [`data/siar_lluvia.csv.gz`](data/siar_lluvia.csv.gz) y su manifiesto con SHA256. Va sin limpiar; la limpieza se aplica al leerla.
- **Limpieza (regla del JSON): 8 meses quitados**, uno por estación. Tres son de estaciones evaluadas (CC07, marzo de 2026; CO01, mayo de 2023; J11, septiembre de 2025). Lista con sus vecinas en [`results/meses_quitados.csv`](results/meses_quitados.csv). No hay días negativos ni de más de 400 mm.
- CR11 (febrero de 2026) también suma 0 con vecinas muy mojadas, pero solo tiene dos vecinas válidas a 50 km y la regla pide tres: se queda ([`results/meses_no_juzgables.csv`](results/meses_no_juzgables.csv)). No es una de las evaluadas.

**Detalles que el JSON no fijaba, decididos antes de comparar nada**

- **Fuera las seis estaciones «bajo plástico»** (H102–H107), como en el 06: su pluviómetro está dentro de un invernadero. Entre todas solo tienen 62 días con dato.
- **J01 cuenta como fuente**, aunque no se evalúa: salió del 06.1 por su viento, no por la lluvia.
- **Un mes «suma 0»** si tiene algún día con dato y todos son 0. Una vecina tiene «el mes completo» si no le falta ningún día.
- **El tope de 400 mm es para SIAR.** AEMET da 440,9 mm en Grazalema el 4 de febrero de 2026, con lluvia fuerte también en las estaciones de alrededor: se mantiene.

**Lo que no se ha podido hacer tal cual**

- Capitulo-1 no tiene ninguna estación SIAR de Ávila ni de Salamanca. Solo dos quedan a 50 km o menos de una evaluada: AV102 (Losar del Barco, a 32 km de CC11) y SA01 (Ciudad Rodrigo, a 38 km de CC101). **Se sigue sin ellas** (decisión de Josep, 2026-12-28, antes de calcular nada): la red SIAR (R2) y la mezcla SIAR + AEMET (R4) no las incluyen. AEMET sí cubre esa zona.

## Cálculo, escrito antes de tener los datos (2026-12-28)

El código está terminado y probado con **datos inventados**. No se ha comparado ninguna fuente con la lluvia real de la península.

| Fichero | Qué hace |
|---|---|
| [`calculo.py`](calculo.py) | Fuentes, semanas, *bootstrap*, riego y regla. Importa la IDW del 05.1, la suma semanal del 05.2 y el balance del 05 |
| [`run.py`](run.py) | `listo`, `real`, `baleares` e `inventado`. Escribe tablas, `interpretation.json` y manifiesto |
| [`verificar.py`](verificar.py) | Segunda cuenta de la cifra principal, sin compartir código con el estudio |
| [`inventado.py`](inventado.py) | Fabrica datos inventados con la misma forma que los reales |

El día que acabe la descarga: `run.py listo`, `run.py real` y `verificar.py`. **`run.py real` se niega a empezar** si falta algún trozo, si algún SHA256 no cuadra, si las entradas no son las de `main` o si el control de Baleares falla.

**Comprobado**

- **Reproduce Baleares:** R4 da **3,62 mm/semana** (3,6210 en 2.727 semanas, igual que lo publicado en el 05.2) y las series diarias coinciden salvo el redondeo del fichero. Se hace sin el límite de 50 km, que en el 05.2 no existía.
- **Reproduce el riego del 05** en las 3 estaciones de Baleares sin días sin lluvia SIAR (108 casos; diferencia máxima, 0,0002 mm).
- **Cuatro mundos inventados** en los que se sabe qué debe salir: gana SIAR + AEMET, gana SIAR sola, gana Open-Meteo, y gana una fuente distinta en cada comunidad. La decisión sale bien en los cuatro.
- **La segunda cuenta coincide** con la principal en los cuatro.
- **La estación evaluada no se ve a sí misma:** cambiar su lluvia no cambia sus estimaciones.

**Detalles que el JSON no fijaba, decididos sin ver ningún error**

| | Decisión |
|---|---|
| C1 | La semana pertenece al año de su lunes, como en el 05.2 |
| C2 | «Mismo peso por estación»: se calcula el error medio de cada estación y luego la media de las 126 |
| C3 | El *bootstrap* de estaciones remuestrea esas 126 diferencias. El jerárquico, además, los años dentro de cada estación |
| C4 | Mejora «≥ 1 mm/semana»: se mira la estimación, y los dos intervalos deben quedar por debajo de 0 |
| C5 | Distancia: la del pluviómetro permitido más cercano, sea SIAR o AEMET. 20 km justos cuentan en la banda 10–20 |
| C6 | Días de lluvia (≥ 1 mm): para R4 es orientativo, porque mezcla días de 00 a 24 h con días de 07 a 07 h |
| C7 | Riego: los días sin lluvia SIAR en la estación, todas las fuentes llevan la misma lluvia (la del pluviómetro SIAR más cercano), para que ese hueco no cuente contra ninguna. Un año no vale con más de 36 días así o sin ET0, como en el 05 |
| C8 | Riego: los huecos de R4 se rellenan con R2 y después con Open-Meteo; los de R2, con Open-Meteo. Un año no vale con más de 18 días rellenos, como en el 05.2. El error es la media de los casos estación-año y su intervalo remuestrea estaciones enteras |
| C9 | Si se cumpliera H53.1 pero no H53.2 ni H53.2b, caso que el JSON no contempla, se aplica el «en otro caso» de este README: sigue Open-Meteo, con un aviso |

La ET0 del riego es la PM_FAO56_V1 del 06 (release `datos-06`, SHA256 comprobado): [`data/et0_pm.csv.gz`](data/et0_pm.csv.gz).

## Coste

- AEMET: gratis, ya descargado; la clave (caduca hacia el 12 de enero) no hace falta para el resto del estudio.
- Open-Meteo: la lluvia de 126 puntos, **unas 22.500 llamadas ponderadas** (3–4 días con un tope de 7.000 diarias). **Orden cambiado el 2026-12-28 (Josep):** empieza ya, porque lo que falta del 06.4 es solo informativo. Respeta el tope de 9.000 diarias entre todos.
- Cálculo: local, sin Kaggle.

## Riesgos

- El pluviómetro SIAR es verdad y también fuente: R2 y R4 comparten con él el tipo de aparato y el día civil, y eso puede favorecerlas.
- Las estaciones están en zonas regables y llanas: en la montaña no se sabe.

Fuentes de datos: SiAR (MAPA), AEMET y Open-Meteo.
