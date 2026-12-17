# Estudio 07.1: M\* transferido frente a M\* entrenado en la región (post hoc)

Estado: **EJECUTADO (2026-12-17)**, post hoc. Resultados [más abajo](#resultados-2026-12-17). Reglas de lectura en [`config/thresholds_estudio_07_1.json`](../../config/thresholds_estudio_07_1.json), fijadas antes de calcular (2026-12-17). Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

En el 07, el «techo local» (HGB-S0-L: un modelo entrenado dentro de cada región) **llevaba la altitud**, el diseño que ya sabemos que falla. Por eso, que M\* le gane no dice si transferir vale lo mismo que entrenar en la región: mezcla dos efectos, la altitud y el origen de los datos. Aquí se compara **de igual a igual**: la misma receta de M\* (S0 sin altitud, entrenada con 2017–2019), pero entrenada con las estaciones de la propia región.

**Post hoc y declarado:** el TEST de estas regiones ya se miró en el 07. No cambia ningún veredicto del 07.

## Qué se compara

| | Pregunta | Comparación |
|---|---|---|
| **Q1** | ¿Transferir M\* vale lo mismo que entrenarlo en la región? | M\* transferido − M\* local |
| **Q2** | ¿Quitar la altitud también ayuda dentro de la región? | M\* local − HGB-S0-L (con altitud) |
| Q3 | ¿Importa el periodo de entrenamiento dentro de la región? | M\* local 2017–2019 − M\* local 2004–2019 (informativo) |

Por regiones: Castilla-La Mancha y Murcia; Galicia, solo descriptiva (4 estaciones). Métrica del 07: RMSE semanal en %, con el MAE semanal al lado. IC de bloques y, para decir «sólido», el bootstrap jerárquico.

## Cómo se leerá (fijado antes)

- **Equivalentes** (dentro de ±5 % de la ET0 semanal): «transferir M\* vale lo mismo que entrenarlo en la región». Es lo mejor para el servicio: un solo modelo sirve en regiones nuevas sin estaciones propias.
- **Gana el local con solidez:** «los datos locales mejoran en X; transferir cuesta X».
- **Gana el transferido con solidez:** «con los datos de una sola región el modelo aprende peor que con Andalucía y Extremadura».
- Si no, «sin diferencia concluyente».

Coste: unos 146 ajustes pequeños de HGB en local (~45 min, como el 07).

## Resultados (2026-12-17)

**En una frase:** en Castilla-La Mancha y en Murcia, M\* transferido vale lo mismo que la misma receta entrenada con las estaciones de la propia región. En Galicia (4 estaciones, descriptiva) no: allí tres estaciones locales dan casi la mitad de error.

**Cómo se calculó.** `run.py fit` (146 ajustes nuevos; además se repiten 74 del 07, porque sus predicciones no se publicaron) y `run.py report`. Misma cohorte, filas y semanas que el 07. **Control:** 8 métodos × 3 regiones reproducen `results/metrics.csv` del 07 (diferencia máxima 5·10⁻⁷ puntos de RMSE semanal). PM reconstruida con los crudos de Capitulo-1 `870f751`: recuentos y QA idénticos a los publicados.

**Error semanal, TEST 2020–2025** (RMSE de la suma lunes–domingo, % de la ET0 semanal media; entre paréntesis, MAE semanal en %):

| Método | CLM | Murcia | Galicia (descr.) |
|---|---|---|---|
| **M\* transferido** (06.1, sin reentrenar) | 13,3 (9,7) | 11,1 (8,6) | 20,1 (16,6) |
| **M\* local** (2017–2019) | 13,4 (9,4) | 11,4 (8,9) | 11,1 (8,4) |
| M\* local (2004–2019) | 14,4 (10,3) | 11,7 (9,1) | 11,7 (8,8) |
| HGB-S0-L (con altitud, 2004–2019) | 17,0 (11,9) | 14,9 (11,3) | 13,3 (9,8) |
| IDW | 12,5 (8,9) | 10,9 (8,5) | 34,0 (27,6) |
| Open-Meteo × AHC (06) | 14,9 (10,4) | 11,4 (8,8) | 14,6 (11,0) |
| PM_VIENTO_T | 15,9 (11,0) | 11,7 (9,0) | 18,9 (14,5) |
| 0,5 M\* local + 0,5 IDW | 12,4 (8,8) | 10,7 (8,4) | 20,6 (16,3) |
| 0,5 M\* transferido + 0,5 IDW | 12,5 (9,0) | 10,4 (8,2) | 25,9 (21,8) |
| Open-Meteo crudo | 20,2 (15,3) | 14,2 (11,2) | 21,6 (17,4) |

### Comparaciones (Δ del RMSE semanal en mm/semana)

Un valor negativo significa que gana el primero. El margen del 5 % es ±1,17 mm en CLM y ±1,25 en Murcia.

| | CLM | Murcia |
|---|---|---|
| **Q1** M\* transferido − M\* local | −0,02; IC 90 % [−0,06; +0,02]; jerárquico 90 % [−0,11; +0,06] → **equivalentes** | −0,07; IC 90 % [−0,20; +0,06]; jerárquico 90 % [−0,38; +0,24] → **equivalentes** |
| **Q2** M\* local − HGB-S0-L | −0,84; IC 95 % [−1,04; −0,61]; jerárquico [−1,31; −0,34] → **sí, sólido** | −0,88; IC 95 % [−1,11; −0,62]; jerárquico [−1,47; −0,31] → **sí, sólido** |
| **Q2b** (añadida, informativa) local 2004–2019 − HGB-S0-L: solo altitud | −0,61 [−0,81; −0,40]; jerárquico [−1,06; −0,14] | −0,81 [−1,04; −0,56]; jerárquico [−1,39; −0,24] |
| **Q3** (informativa) local 2017–2019 − local 2004–2019: solo periodo | −0,22 [−0,28; −0,16]; jerárquico [−0,34; −0,07] | −0,07 [−0,11; −0,03]; jerárquico [−0,16; +0,03] |

### Regla aplicada (literal)

- **Q1, en las dos regiones: «transferir M\* vale lo mismo que entrenarlo en la región».** Pasa con los bloques y también con la estación como unidad, al contrario que H7.1 del 07 en CLM.
- **Cuánto podría costar transferir, en el peor caso razonable** (extremo del IC 90 % jerárquico): 0,06 mm/semana en CLM y 0,24 en Murcia. Importa decirlo porque el margen del 5 % es ancho: la mejora de Q2, que es real, también cabría en él. La igualdad de Q1 es mucho más estrecha que el margen.
- **Q2, en las dos: «quitar la altitud también mejora entrenando en la propia región».** Q2b confirma que es sobre todo la altitud: explica unas tres cuartas partes de la mejora en CLM y nueve décimas en Murcia. El resto es el periodo.
- **Q3:** entrenar solo con 2017–2019 es algo mejor que con 2004–2019, pese a tener 4–5 veces menos filas. Es sólido en CLM y no en Murcia.

### Informativos

- **Galicia (3 estaciones para entrenar; sin veredicto).** M\* local da 11,1 % y el transferido 20,1 %: +1,38 mm/semana [+1,14; +1,58], y el local gana en las 4 estaciones. El transferido se pasa +0,35 mm/día; el local, +0,07.
- **En MAE, el local gana por poco en CLM:** 9,4 frente a 9,7 % (0,26 puntos [0,12; 0,39]). Por estación, su RMSE semanal es menor en 25 de 40. No contradice Q1: la diferencia existe, pero es muy pequeña frente al margen. En Murcia no hay diferencia en MAE (−0,31 puntos [−0,82; +0,18]); por estación, el RMSE del local es menor en 15 de 29.
- **La media con la IDW tampoco depende del origen:** CLM 12,4 % (local) y 12,5 % (transferido); Murcia 10,7 y 10,4 %.
- **Por altitud en CLM,** el tramo de más de 800 m (5 estaciones) es donde más fallan los dos: 16,5 % el local y 17,6 % el transferido. Son pocas estaciones y no se ha hecho contraste.
- **2026 (enero–octubre):** mismo orden. CLM 14,1 % local y 13,6 % transferido; Murcia 9,8 y 9,5 %; Galicia 9,0 y 17,2 %.

### Qué significa

- **Corrige la lectura del «techo local» del 07.** El 17,0 % de CLM y el 14,9 % de Murcia (14,95; el README del 07 lo redondea a 15,0) no eran un techo: cargaban con la altitud y, en menor parte, con el periodo. Con la receta de M\*, entrenar en la región da 13,4 % y 11,4 %, y M\* transferido ya está ahí. Los veredictos del 07 no cambian.
- **Para el servicio:** en CLM y Murcia no hace falta un modelo por región; basta M\*.
- **No vale para cualquier región.** Donde se ha probado M\* sin reentrenar, transfiere bien a dos regiones (CLM y Murcia) y mal a otras dos: Galicia (aquí) y Baleares ([06.1, punto 4](../06_1_limpieza_hgb/README.md)). Una región nueva sigue necesitando una comprobación con sus estaciones.

### Salvedades

- **Post hoc:** el TEST de estas regiones ya se había mirado en el 07.
- **Q1 no separa origen y cantidad de datos:** M\* transferido entrenó con 3–4 veces más filas. Un modelo local con más estaciones podría mejorar.
- **El local juega con ventaja:** al dejar fuera una sola estación, entrena con sus vecinas. Que aun así empaten refuerza Q1.
- **Referencia sin limpiar en las tres regiones** (la limpieza del 06.1 fue de Andalucía y Extremadura).
- **Q2b no estaba en el JSON.** Se añadió y se declaró en un commit anterior a los ajustes; no decide nada.

Ficheros: [`interpretation.json`](results/interpretation.json), [`metrics.csv`](results/metrics.csv) (TEST y 2026), [`metrics_by_station.csv`](results/metrics_by_station.csv), [`metrics_altitud.csv`](results/metrics_altitud.csv). Datos: SiAR (MAPA) y Open-Meteo.

### Reproducir

```
PYTHONPATH=src python studies/07_validacion_externa/referencia.py calcular --capitulo1 C1 --out PM07
PYTHONPATH=src python studies/07_validacion_externa/run.py preparar --pm07 PM07 --pm06 PM06 --work W
PYTHONPATH=src python studies/07_1_local_sin_altitud/run.py fit --work W
PYTHONPATH=src python studies/07_1_local_sin_altitud/run.py report --work W
```

`C1` es Capitulo-1 en `870f751` y `PM06`, los ficheros `reference_ae.csv.gz` y `siar_inputs_ae.csv.gz` de la release `datos-06`.

## Antes de calcular (2026-12-17, commit propio, sin ningún ajuste hecho)

**Estaciones que entrenan** (`run.py conteos`, [`results/conteos_entrenamiento.csv`](results/conteos_entrenamiento.csv); cada ajuste deja fuera la estación evaluada):

| Región | Estaciones por ajuste | Filas 2017–2019 (M\* local) | Filas 2004–2019 |
|---|---|---|---|
| Castilla-La Mancha | 39 de 40 | 43.761 | 226.093 |
| Murcia | 28 de 29 | 31.697 | 123.920 |
| Galicia (descriptiva) | 3 de 4 | 4.336 | 20.956 |

Filas: las de toda la región, antes de dejar fuera la estación evaluada. Todas las estaciones tienen datos en 2017–2019 (mínimo 1.064 días). M\* transferido entrenó con 136.933 filas de Andalucía y Extremadura.

**Precisiones fijadas aquí** (detalle en el docstring de `run.py`, F1–F6; el JSON no se toca):

- **Q2 cambia dos cosas a la vez.** HGB-S0-L entrenó con 2004–2019 y M\* local con 2017–2019: la diferencia mezcla altitud y periodo. Q2 se lee con su regla literal, y se **añade Q2b (informativa)**: M\* local 2004–2019 − HGB-S0-L, que solo quita la altitud.
- **Signo de Q1.** La diferencia es transferido − local: gana el local si el IC 95 % es > 0 y gana el transferido si es < 0. El JSON escribe «IC95 < 0» en los dos casos; se lee como «el IC queda del lado del que gana».
- **Equivalencia.** Manda el IC 90 % de bloques, como dice el JSON. Se dice además si el jerárquico cabe en el margen.
- **Q1 no separa origen y cantidad:** M\* transferido tiene unas 3 veces más filas que el local de Castilla-La Mancha y unas 4 más que el de Murcia.
