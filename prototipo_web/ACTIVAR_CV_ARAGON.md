# C. Valenciana y Aragón: preparadas y apagadas

Preparado el 2027-01-02 (encargo de Josep). **No hay ningún error medido**: la C. Valenciana espera al estudio 10 y Aragón, al 11. La página no enseña ninguna cifra ni media histórica, y no se ha calculado ninguna ET0 de sus estaciones.

| | C. Valenciana | Aragón |
|---|---|---|
| Rejilla de 0,1° | 237 puntos | 516 puntos |
| Estaciones SIAR | 52 (activas de la lista del 10) | 47 (candidatas activas del 11) |
| Altitud de las estaciones | 0–746 m | 96–989 m |
| Puntos por encima de la estación más alta | 68 | 172 |
| Open-Meteo, llamadas al día | 289 | 563 |
| Interruptor | `CV_ACTIVA` | `ARAGON_ACTIVA` |

Mismo cálculo que Murcia (0,5 × M\* + 0,5 × IDW). La IDW usa Andalucía, Extremadura, Murcia, Castilla-La Mancha y la C. Valenciana; en Aragón, también Aragón. Murcia y Castilla-La Mancha no cambian. Lluvia de Open-Meteo.

## Open-Meteo: cuánto y a qué hora

**En la ejecución de las 08:15 UTC (09:15 en Madrid)**, aparte de las demás zonas, que descargan en la primera (05:15 UTC).

| | Al día | Su hora |
|---|---|---|
| Web y capturas con Murcia y CLM | ~2.690 | ~2.680 (05:15 UTC) |
| C. Valenciana y Aragón | 852 | 852 (08:15 UTC) |
| **Total sin estudios** | **~3.540** | |

- **Por hora:** con un estudio descargando a 2.000, son ~2.850 en la hora de las nuevas. GitHub retrasa a veces las ejecuciones varias horas: si todo cayera en la misma hora serían ~5.530, **por encima de 5.000**. Para que no dependa del reloj: estudios a **1.400 por hora** (~4.930 en el peor caso).
- **Al día:** con los estudios a 6.000 serían ~9.540, **por encima de 9.000**. Al encender las dos, estudios a **5.000 al día** (~8.540).

## Para encender (cada una por separado)

1. Su estudio, cerrado y con permiso para servirla. Poner la cifra, y revisar la receta (regla A4), la lista de estaciones y las franjas sin error (en Aragón, también las de viento).
2. Media histórica (`datos/clima_<zona>.json`), si el estudio ya ha abierto la ET0.
3. Captura SIAR en el servidor, dos noches antes ([`servidor/README.md`](servidor/README.md)). **Con el permiso de Josep.**
4. Bajar los topes de los estudios (arriba).
5. Workflow `prototipo-web`: pasar la variable, descargar en la segunda ejecución y guardar el registro. Hoy no la conoce.
6. Textos: sustituir los `_sm` por los de la cifra medida, añadir la zona a `h5_zonas` y subir `?v=`.
7. El director añade la región a `contrato_v1/regiones.json`.
