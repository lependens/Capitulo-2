# Estudio 08.4: lo deseable de la revisión externa 5 (post hoc)

**Estado: EJECUTADO (2026-12-21), POST HOC.** Criterios en [`config/thresholds_v8_4.json`](../../config/thresholds_v8_4.json), congelados el 2026-12-21 (PR #265) **antes de calcular**. Prompt de ejecución: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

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

---

# Resultados (post hoc)

**En una frase:** la mezcla de la red con Open-Meteo **sin corregir** sale peor que las dos mezclas corregidas en los dos periodos, pero depende tanto de la estación que, con las 9 estaciones como unidad, **no se puede afirmar que corregir antes sea necesario, ni que mezclar sin corregir mejore a la red sola**; las dos mezclas corregidas son equivalentes en la semana; y dar el mismo peso a cada estación en abril–septiembre no cambia el resultado.

| Regla | Lectura literal |
|---|---|
| E33 (a) ¿hace falta corregir antes de promediar? | **No se cumple** (1 de 4 contrastes): «sin diferencia concluyente con la estación como unidad» |
| E33 (b) ¿mezclar sin corregir mejora a la red sola? | **No se cumple** (0 de 2): «sin diferencia concluyente con la estación como unidad» |
| E33, las dos mezclas corregidas en la semana | **Se cumple** (4 de 4): «las dos mezclas son equivalentes en la semana» |
| E34, peso igual por estación | **No cambia ninguno** de los 4 contrastes: «con el mismo peso por estación el resultado no cambia» |

## Cómo leer los intervalos

- **Diferencia A − B.** Error de A menos error de B. Negativa: A falla menos. Positiva: A falla más.
- **Intervalo de confianza (IC).** Los valores que siguen siendo creíbles con estos datos. Si todo el intervalo está a un lado del 0, la diferencia es firme. Si contiene el 0, no se puede decir quién gana. **Eso no significa que sean iguales.**
- ***Jackknife* de estación (el que decide aquí).** Se quita una estación cada vez y se mira cuánto se mueve el resultado. Responde a «¿pasaría lo mismo en un sitio donde no hay estación?». Con 9 estaciones sale ancho.
- **Bloques (secundario).** Remuestrea años o meses dentro de estas 9 estaciones. Responde a «¿pasaría lo mismo en estas estaciones con otros años?». Sale más estrecho y no sirve para generalizar a otros sitios.
- **Equivalencia (TOST).** Al revés que lo anterior: se fija un margen y se pide que todo el IC del 90 % quede dentro.

## Cómo se ejecutó

```
python studies/08_4_revision_externa_5/run.py     # controles, E33 y E34 -> results/ (~5 s)
```

`run.py` importa el 08.3 sin copiarlo. **No se reentrena ni se descarga nada.** Lo nuevo es `MIX_CRUDO` y el peso igual por estación. El código, los tests y las decisiones de arriba se subieron en un commit anterior al cálculo. Tests: `tests/test_estudio_08_4.py`.

**Comprobado antes de calcular:** el código del 08.3 reproduce `e25_mezclas_ic.csv` (diferencia máxima, 5·10⁻⁷, el redondeo del CSV). **Otros controles** (si alguno falla, el script se para; `results/run_manifest.json`): los niveles de las demás fuentes son los del 08.3; Open-Meteo crudo es el de la tabla 1 de la comunicación (0,752 y 0,638 mm/día); los contrastes agrupados son los de E27; las semanas son las de E31. Todos pasan.

## E33. ¿Cuánto aporta corregir la rejilla antes de promediar?

`e33_mezcla_cruda_ic.csv`, `e33_metricas.csv`, `e33_por_estacion.csv`. RMSE diario (mm/día); positivo = la mezcla sin corregir falla más.

| Mezcla sin corregir − … | Periodo | Δ | **IC 95 % *jackknife*** | IC 95 % bloques | Gana la mezcla sin corregir |
|---|---|---|---|---|---|
| coeficiente mensual + IDW | 2020–25 | +0,0979 | **[−0,0030; +0,1989]** | [+0,0614; +0,1310] | 3 de 9 |
| | 2026 | +0,0545 | **[−0,0503; +0,1592]** | [+0,0215; +0,0861] | 3 de 9 |
| viento calibrado + IDW | 2020–25 | +0,0986 | **[+0,0312; +0,1660]** | [+0,0738; +0,1208] | 3 de 9 |
| | 2026 | +0,0584 | **[−0,0326; +0,1493]** | [+0,0299; +0,0860] | 2 de 9 |
| IDW sola | 2020–25 | +0,0672 | **[−0,0248; +0,1593]** | [+0,0330; +0,0974] | 3 de 9 |
| | 2026 | +0,0113 | **[−0,0665; +0,0891]** | [−0,0166; +0,0392] | 4 de 9 |
| media HGB + IDW | 2020–25 | +0,1248 | **[+0,0168; +0,2327]** | [+0,0852; +0,1618] | 2 de 9 |
| | 2026 | +0,0804 | **[−0,0228; +0,1837]** | [+0,0436; +0,1156] | 2 de 9 |

| Fuente | RMSE 2020–25 | Sesgo | MAE sem. | MAE sem. abr–sep | RMSE 2026 | Sesgo | MAE sem. | MAE sem. abr–sep |
|---|---|---|---|---|---|---|---|---|
| **Sin corregir + IDW** | 0,502 | +0,294 | 12,2 % | 8,4 % (2,5 mm) | 0,468 | +0,222 | 8,3 % | 6,1 % (2,0 mm) |
| Viento calibrado + IDW | 0,403 | +0,087 | 8,6 % | 7,0 % (2,1 mm) | 0,410 | +0,018 | 6,7 % | 5,7 % (1,9 mm) |
| Coef. mensual + IDW | 0,404 | +0,023 | 8,4 % | 6,9 % (2,1 mm) | 0,413 | −0,043 | 6,9 % | 6,1 % (2,0 mm) |
| Media HGB + IDW | 0,377 | +0,044 | 7,4 % | 6,2 % (1,9 mm) | 0,388 | −0,006 | 6,1 % | 5,3 % (1,7 mm) |
| IDW sola | 0,434 | +0,047 | 9,1 % | 7,2 % (2,2 mm) | 0,457 | +0,059 | 7,5 % | 6,3 % (2,1 mm) |
| Open-Meteo crudo | 0,752 | +0,542 | 20,3 % | 12,4 % (3,7 mm) | 0,638 | +0,384 | 12,0 % | 7,7 % (2,5 mm) |

**Regla (a), literal:** pide que `MIX_CRUDO` − `MIX_AHC` y `MIX_CRUDO` − `MIX_FIS` tengan el IC 95 % *jackknife* por encima de 0 en los dos periodos. Solo lo cumple el viento calibrado en 2020–2025. Con el coeficiente mensual en 2020–2025 falla por poco (−0,0030). → **«sin diferencia concluyente con la estación como unidad».**

**Regla (b), literal:** pide que `MIX_CRUDO` − IDW tenga el IC 95 % *jackknife* por debajo de 0 en los dos periodos. No lo cumple en ninguno, y las dos estimaciones son positivas. → **«sin diferencia concluyente con la estación como unidad».**

Lo que hay que decir al lado:
- **En estas 9 estaciones, la mezcla sin corregir sale peor que las corregidas:** con bloques, los cuatro IC quedan por encima de 0. Lo que no se puede asegurar es que pase igual en un punto sin estación.
- **La razón está en el reparto por estaciones.** En 2020–2025 la mezcla sin corregir gana a las otras dos en IB02, IB03 e IB11 y pierde en las otras seis, sobre todo en IB08 e IB10 (0,743 y 0,627, frente a 0,528 y 0,426 con el coeficiente). En esas tres, la IDW se queda corta (sesgo de −0,20 a −0,30) y Open-Meteo crudo se pasa: al promediar, los dos errores se compensan. Es una compensación que depende del sitio, no una corrección.
- **En la semana, la lectura es la misma** con todo el año y con abril–septiembre (comprobación fuera de la regla). En abril–septiembre de 2026 la mezcla sin corregir casi iguala a las corregidas y a la IDW (6,1 %, frente a 5,7–6,3 %).

**Frente a la expectativa.** El sesgo sale como se esperaba (+0,294 y +0,222 mm/día). La pérdida frente a las mezclas corregidas se ve en la estimación, pero no es concluyente por estación. El plan decía que, en ese caso, habría que revisar la lectura de E25: las estimaciones van en su mismo sentido (corregida, la mezcla baja el error de la IDW; sin corregir, no), pero **este control no demuestra que la corrección sea la pieza necesaria**. La regla de E25 y su lectura no cambian; el artículo debe contar las dos cosas juntas.

### Las dos mezclas corregidas, en la semana

MAE semanal, viento calibrado + IDW menos coeficiente mensual + IDW, en puntos de % de la ET0 semanal:

| | Periodo | Δ | **IC 90 % *jackknife*** | IC 95 % *jackknife* | IC 95 % bloques | Gana viento calibrado |
|---|---|---|---|---|---|---|
| Todo el año | 2020–25 | +0,1685 | **[−0,9614; +1,2984]** | [−1,2326; +1,5697] | [−0,3356; +0,6255] | 3 de 9 |
| | 2026 | −0,2590 | **[−0,8504; +0,3325]** | [−0,9924; +0,4745] | [−0,6294; +0,1295] | 6 de 9 |
| Abr–sep | 2020–25 | +0,0722 | **[−1,0468; +1,1912]** | [−1,3155; +1,4599] | [−0,4427; +0,5405] | 4 de 9 |
| | 2026 | −0,3739 | **[−0,9411; +0,1932]** | [−1,0772; +0,3294] | [−0,7684; +0,0394] | 6 de 9 |

**Regla, literal:** los IC 90 % quedan dentro de ±5 puntos → **«las dos mezclas son equivalentes en la semana».**

**El margen de ±5 puntos es ancho** para errores del 6–9 %: en abril–septiembre también lo cumpliría la mezcla sin corregir frente a las corregidas. Lo que de verdad informa es que los IC caben en ±1,3 puntos (unos 0,3–0,4 mm por semana). Se puede elegir la más fácil de mantener.

## E34. Abril–septiembre con el mismo peso por estación

`e34_peso_igual.csv`, `e34_contrastes_ic.csv`, `e34_por_estacion.csv`, `e34_semanas.csv`.

**Por qué.** En el cálculo agrupado, una estación con menos semanas cuenta menos. En 2026, IB10 tiene 15 de 26 semanas y pesa un 7 %; con peso igual pesa como las demás, un 11 %.

| MAE semanal abr–sep: agrupado → peso igual | 2020–25 | 2026 |
|---|---|---|
| Media HGB + IDW | 1,87 → 1,88 mm (6,2 → 6,4 %) | 1,74 → 1,74 mm (5,3 → 5,4 %) |
| HGB | 2,10 → 2,09 mm (7,0 → 7,0 %) | 2,01 → 2,03 mm (6,1 → 6,2 %) |
| IDW | 2,16 → 2,19 mm (7,2 → 7,4 %) | 2,07 → 2,10 mm (6,3 → 6,5 %) |
| Viento calibrado + IDW | 2,10 → 2,13 mm (7,0 → 7,3 %) | 1,88 → 1,91 mm (5,7 → 5,9 %) |
| Coef. mensual + IDW | 2,08 → 2,10 mm (6,9 → 7,1 %) | 2,00 → 2,02 mm (6,1 → 6,2 %) |

Diferencias en mm/semana, IC 95 % *jackknife*:

| A − B | Periodo | Agrupado | Peso igual | IC bloques (peso igual) | Gana A |
|---|---|---|---|---|---|
| Media − HGB | 2020–25 | −0,2309 [−0,6012; +0,1393] | −0,2117 [−0,5871; +0,1637] | [−0,3297; −0,1144] | 6 de 9 |
| Media − IDW | 2020–25 | −0,2984 [−0,7149; +0,1180] | −0,3079 [−0,7210; +0,1052] | [−0,4303; −0,1659] | 6 de 9 |
| Media − HGB | 2026 | −0,2698 [−0,7111; +0,1716] | −0,2876 [−0,7248; +0,1495] | [−0,5098; −0,0774] | 8 de 9 |
| Media − IDW | 2026 | −0,3257 [−0,6417; −0,0096] | −0,3593 [−0,6839; −0,0347] | [−0,5531; −0,1211] | 7 de 9 |

**Regla, literal:** ningún contraste cambia de signo ni de lado del 0 → **«con el mismo peso por estación el resultado no cambia».** En % tampoco. Sigue valiendo lo de E27: con la estación como unidad, solo se sostiene media − IDW en 2026.

**Semanas válidas / posibles por estación:**

| | IB01 | IB02 | IB03 | IB04 | IB05 | IB06 | IB08 | IB10 | IB11 | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| 2020–25, todo el año (de 312) | 312 | 282 | 312 | 300 | 306 | 311 | 295 | 292 | 309 | 2.719 de 2.808 |
| 2020–25, abr–sep (de 157) | 157 | 133 | 157 | 148 | 151 | 157 | 142 | 146 | 157 | 1.348 de 1.413 |
| 2026, todo (de 42) | 42 | 42 | 37 | 41 | 41 | 41 | 42 | **29** | 38 | 353 de 378 |
| 2026, abr–sep (de 26) | 26 | 26 | 21 | 25 | 25 | 26 | 26 | **15** | 22 | 212 de 234 |

El peso igual arregla el reparto entre estaciones, no las semanas perdidas: no se sabe qué error habrían tenido las 11 semanas que le faltan a IB10.

## Qué está comprobado y qué no

- **Comprobado:** las cifras de arriba, sobre las mismas filas que el 08.3, y la compensación de sesgos en IB02, IB03 e IB11 en 2020–2025 (`e33_por_estacion.csv`).
- **No demostrado:** que corregir antes de promediar sea necesario en un punto sin estación; que mezclar sin corregir ayude o perjudique allí.
- **Supuesto:** que las 9 estaciones representan otros puntos de Baleares. Son bajas, costeras y en regadío.

## Salvedades

- **Post hoc**, con datos ya vistos, incluido 2026. No cambia ninguna hipótesis ni ningún veredicto prerregistrado.
- Con 9 estaciones hay poca potencia: «sin diferencia concluyente» no es «da lo mismo».
- 2026 es enero–octubre y un solo año.
- No se simuló el balance de riego de las mezclas.

Aviso al chat del artículo: [`AVISO_PARA_ARTICULO.md`](AVISO_PARA_ARTICULO.md).

Fuentes: SiAR (Ministerio de Agricultura, Pesca y Alimentación) y Open-Meteo (CC BY 4.0).
