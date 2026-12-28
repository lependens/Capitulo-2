# Estudio 10: más regiones (Comunitat Valenciana) y previsión fuera de Andalucía y Extremadura

Estado: **PREPARADO (2026-12-28)**. Criterios en [`config/thresholds_v10.json`](../../config/thresholds_v10.json), que se congelan cuando Josep fusiona el PR que los crea. Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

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
| 06.4 (*previous runs*, lo que falta) | — | hasta el ~31-12 |
| 05.3 (lluvia) | ~22.500 | después, 3–4 días |
| **10, parte A** (*archive* 2020–2026, ~56 estaciones) | ~10.000 | después, ~1–2 días |
| **10, parte C** (*previous runs* 2024–2026, ~120 estaciones) | ~42.000 | después, ~5–6 días |

Las cifras de este estudio son una estimación con `client.call_weight`. Con la web y las capturas, ningún día debe pasar de 9.000 llamadas.

**Captura de ECMWF, en marcha desde el 28-12:** [`captura_espana.py`](captura_espana.py) y el workflow `estudio10_ecmwf` guardan dos veces al día la previsión abierta de ECMWF en 383 estaciones SIAR activas del resto de España. No gasta cupo de Open-Meteo. Solo guarda: no se compara con nada. Servirá para comprobar la previsión de cualquier región cuando lleguen sus datos SIAR. Fuente: ECMWF, CC BY 4.0.

## Lo que no hace

- No comprueba la **lluvia** en estas regiones. Hasta que se haga, sale como estimación de Open-Meteo, sin error conocido.
- No entrena un modelo nuevo para servirlo. `MSTAR_AMPLIO` es informativo.
- No comprueba la montaña: las estaciones SIAR están en zonas regables.

## Fuentes

SiAR (Ministerio de Agricultura, Pesca y Alimentación); Open-Meteo.com (CC BY 4.0); ECMWF (CC BY 4.0). García-Prats, A. et al. (2023), *Agricultural Water Management*, [10.1016/j.agwat.2023.108415](https://doi.org/10.1016/j.agwat.2023.108415).
