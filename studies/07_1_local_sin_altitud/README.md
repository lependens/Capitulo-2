# Estudio 07.1: M\* transferido frente a M\* entrenado en la región (post hoc)

Estado: **PLAN**. Reglas de lectura en [`config/thresholds_estudio_07_1.json`](../../config/thresholds_estudio_07_1.json), fijadas antes de calcular (2026-12-17). Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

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
