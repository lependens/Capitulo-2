# Estudio 08.4: lo deseable de la revisión externa 5 (post hoc)

**Estado:** plan. Criterios en [`config/thresholds_v8_4.json`](../../config/thresholds_v8_4.json), que se congelan al fusionar el PR que los crea, **antes de calcular**. Prompt de ejecución: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

**Post hoc y declarado (2026-12-20; motivo: la revisión externa 5 los propone como «deseables» después de leer los resultados).** No cambia ninguna hipótesis ni ningún veredicto prerregistrado. Solo Baleares, con los mismos datos, predicciones y cohortes que el 08.3. Nada se reentrena ni se descarga.

## Por qué

La revisión externa 5 (`articulo/REVISION_EXTERNA_5.md`, sección 5) acepta la comunicación con revisión menor y deja dos cosas como deseables:

- **E33.** Las mezclas sencillas de la IDW con una corrección (08.3, E25) quedan cerca de la media con HGB. Falta saber **cuánto se debe a corregir la rejilla antes de promediar**: la mezcla con Open-Meteo sin corregir es el control que lo separa. El revisor pide además los contrastes semanales entre las dos mezclas, por si se quiere elegir una.
- **E34.** En abril–septiembre faltan semanas de IB10 (11 de 26 en 2026). El revisor pide el resultado de temporada **con el mismo peso por estación** y el número de semanas por estación.

## Qué se calcula

| | Qué | Lectura (fijada en el JSON) |
|---|---|---|
| E33 | `MIX_CRUDO` = 0,5 · Open-Meteo crudo + 0,5 · IDW, frente a IDW, `MIX_AHC`, `MIX_FIS` y la media con HGB; contrastes semanales `MIX_FIS` − `MIX_AHC` | (a) corregir antes de promediar es necesario si `MIX_CRUDO` pierde frente a las dos mezclas corregidas; (b) promediar sin corregir ya mejora a la red sola si `MIX_CRUDO` gana a la IDW; las dos mezclas son equivalentes en la semana si el IC 90 % queda en ±5 puntos |
| E34 | MAE semanal de abril–septiembre por estación, promediado con peso igual; media − HGB y media − IDW con peso igual; semanas válidas por estación | Si el peso igual cambia el signo o la conclusión del IC, el artículo lo dice con las dos cifras |

## Estadística

Por la auditoría estadística (encargo 8 de ChatGPT, `Capitulo-1/cierre_chatgpt/resultados/08_estadistica.md`), el **IC principal es el *jackknife* de estación con t de 8 grados de libertad**: es el que cubre bien cuando se generaliza a puntos sin estación. El IC por bloques (estación-año o estación-mes, 2.000 réplicas, semilla 20261126) se da como secundario, igual que en el 08.3. Los extremos se publican con 4 decimales y la regla se aplica sin redondear (lo pide el revisor).

En palabras sencillas: el *jackknife* quita una estación cada vez y mira cuánto se mueve el resultado; si se mueve mucho, la conclusión depende de pocas estaciones y el intervalo sale ancho.

## Expectativa (escrita antes de calcular)

Open-Meteo crudo tiene un sesgo de +0,54 mm/día en Baleares, así que `MIX_CRUDO` debería arrastrar unos +0,27 mm/día de sesgo y perder frente a las mezclas corregidas. Si no fuera así, habría que revisar la lectura de E25. Es una suposición, no un resultado.

## Qué queda fuera

El balance de riego de las mezclas (habría que simular; queda como limitación) y la exposición y las marcas de calidad de cada estación (no están en el repositorio).

Fuentes de datos: SiAR (MAPA) y Open-Meteo.

---

## Decisiones de implementación (no fijadas en el JSON; escritas el 2026-12-21, antes de calcular)

1. **E33, (a) y (b).** La regla no dice con qué métrica se lee. Se usa el **RMSE diario**, la métrica prerregistrada y la de E25. El MAE semanal va al lado; si diera otra lectura, se dice.
2. **E33, las dos mezclas en la semana.** «±5 puntos» = puntos de % de la ET0 semanal media (el margen del 5 % del 04 y del 07), con el denominador fijo. Tiene que cumplirse **en todo el año y en abril–septiembre**, en los dos periodos: es la lectura más exigente de «semanal».
3. **E34, peso igual.** Se calcula el MAE de cada estación y se hace la media de los 9. En %, cada estación se divide por su propia ET0 semanal media. La regla se aplica en mm/semana, como E27; los % van al lado.
4. **E34, regla.** Se mira en cada contraste y periodo por separado (4 casos). Basta con que cambie uno para que el artículo lo diga.
5. **Semanas.** El recuento es el de E31 del 08.3: semanas de lunes a domingo completas; una semana es de abril–septiembre si su jueves cae en esos meses.
