# Aviso del estudio 08.4 al chat del artículo (2026-12-21)

El estudio 08.4 (E33 y E34 de la revisión externa 5, **post hoc**, criterios `config/thresholds_v8_4.json`) está en `main`. Informe: `studies/08_4_revision_externa_5/README.md`; cifras: `studies/08_4_revision_externa_5/results/`. **No cambia ninguna hipótesis ni ningún veredicto.** Del borrador 1.0 sale una frase de 3.2 (la que dice que la mezcla sin corregir no se ha evaluado); lo demás se añade. Las frases entre comillas son propuestas. El IC es el *jackknife* de estación salvo que se diga otra cosa.

## 1. La mezcla con Open-Meteo sin corregir (E33)

**Regla, literal:** (a) y (b) no se cumplen → las dos partes se cuentan como «sin diferencia concluyente con la estación como unidad».

| Mezcla sin corregir − … (RMSE diario, mm/día) | 2020–25: Δ, IC 95 % *jackknife* / bloques | 2026: Δ, IC 95 % *jackknife* / bloques |
|---|---|---|
| Coeficiente mensual + IDW | +0,0979, [−0,0030; +0,1989] / [+0,0614; +0,1310] | +0,0545, [−0,0503; +0,1592] / [+0,0215; +0,0861] |
| Viento calibrado + IDW | +0,0986, [+0,0312; +0,1660] / [+0,0738; +0,1208] | +0,0584, [−0,0326; +0,1493] / [+0,0299; +0,0860] |
| IDW sola | +0,0672, [−0,0248; +0,1593] / [+0,0330; +0,0974] | +0,0113, [−0,0665; +0,0891] / [−0,0166; +0,0392] |
| Media HGB + IDW | +0,1248, [+0,0168; +0,2327] / [+0,0852; +0,1618] | +0,0804, [−0,0228; +0,1837] / [+0,0436; +0,1156] |

- **Sección 3.2, «Mezclas sin aprendizaje automático».** Se quita: *«No se ha evaluado la media de la IDW con Open-Meteo sin corregir, que separaría cuánto aporta corregir antes de promediar, ni el balance de riego de las mezclas.»* Entra: *«Para separar cuánto aporta corregir antes de promediar se evaluó también la media de la IDW con Open-Meteo sin corregir. Su RMSE es de 0,502 mm/día en 2020–2025 y 0,468 en 2026, mayor que el de las dos mezclas corregidas (de +0,054 a +0,099 mm/día, con los cuatro IC por bloques por encima de 0) y no menor que el de la IDW sola (0,434 y 0,457). Con la estación como unidad, sin embargo, no hay diferencia concluyente: solo una de las cuatro comparaciones con las mezclas corregidas excluye el 0 (viento calibrado, 2020–2025, [+0,0312; +0,1660]). El resultado depende del sitio: en 2020–2025, la mezcla sin corregir gana en IB02, IB03 e IB11, donde el sesgo negativo de la IDW compensa el positivo de Open-Meteo, y pierde en las otras seis. No se ha simulado el balance de riego de las mezclas.»*
- **Sección 4, «¿Qué mejora al combinar?».** Después de la frase del control exploratorio, añadir: *«Sin corregir la rejilla, la mezcla no mejora a la IDW en la estimación puntual, lo que va en el mismo sentido, pero con nueve estaciones no se demuestra que la corrección previa sea necesaria.»*
- **No escribir:** «corregir antes de promediar es necesario» (la regla lo reservaba para el caso en que se cumpliera (a)), ni tampoco «no hace falta corregir» o «da lo mismo».
- **Resumen, *abstract* y conclusiones:** sin cambios.
- **Tabla 2.2, línea al pie:** añadir *«y, como control, con Open-Meteo sin corregir (estudio 08.4)»*.
- **Tabla S2, una fila nueva** (post hoc):

  | Fuente | RMSE 2020–25 | RMSE 2026 | MAE sem. 2020–25 | abr–sep 2020–25 | MAE sem. 2026 |
  |---|---|---|---|---|---|
  | Media Open-Meteo sin corregir + IDW | 0,502 | 0,468 | 12,2 % | 8,4 % | 8,3 % |

  Sesgo **diario**: +0,294 y +0,222 mm/día (las columnas de sesgo de S2 son semanales en %: n. d.).

## 2. Las dos mezclas corregidas, en la semana (E33)

**Regla, literal:** el IC 90 % queda dentro de ±5 puntos en los dos periodos → «las dos mezclas son equivalentes en la semana».

- **Sección 3.3, añadir:** *«En la semana, las dos mezclas sencillas son equivalentes con un margen de ±5 puntos: la diferencia (viento calibrado menos coeficiente mensual) es de +0,17 puntos en 2020–2025 (IC 90 % jackknife [−0,9614; +1,2984]) y de −0,26 en 2026 ([−0,8504; +0,3325]); de abril a septiembre, +0,07 ([−1,0468; +1,1912]) y −0,37 ([−0,9411; +0,1932]) (post hoc).»*
- **Honestidad con el margen:** ±5 puntos es ancho para errores del 6–9 %. Conviene dar los IC, que caben en ±1,3 puntos, y no solo la palabra «equivalentes».
- Es la equivalencia **entre las dos mezclas**. No cambia lo que dice 3.2 de cada mezcla frente a la media con HGB.

## 3. Peso igual por estación en abril–septiembre (E34)

**Regla, literal:** ningún contraste cambia de signo ni de lado del 0 → una frase.

- **Sección 3.3** (o nota de la tabla 1): *«Con el mismo peso por estación el resultado no cambia (media − HGB: −0,21 mm/semana [−0,5871; +0,1637] en 2020–2025 y −0,29 [−0,7248; +0,1495] en 2026; media − IDW: −0,31 [−0,7210; +0,1052] y −0,36 [−0,6839; −0,0347]).»*
- **Sección 2.4, semanas:** remitir a la tabla del suplemento. Mantener la frase de que no se ha comprobado que las pérdidas sean aleatorias: el peso igual no la resuelve.
- **Suplemento, tabla nueva: semanas válidas por estación.**

  | | IB01 | IB02 | IB03 | IB04 | IB05 | IB06 | IB08 | IB10 | IB11 | Total |
  |---|---|---|---|---|---|---|---|---|---|---|
  | 2020–2025, todo el año (de 312) | 312 | 282 | 312 | 300 | 306 | 311 | 295 | 292 | 309 | 2.719 de 2.808 |
  | 2020–2025, abr–sep (de 157) | 157 | 133 | 157 | 148 | 151 | 157 | 142 | 146 | 157 | 1.348 de 1.413 |
  | 2026, ene–oct (de 42) | 42 | 42 | 37 | 41 | 41 | 41 | 42 | 29 | 38 | 353 de 378 |
  | 2026, abr–sep (de 26) | 26 | 26 | 21 | 25 | 25 | 26 | 26 | 15 | 22 | 212 de 234 |

## 4. Otras secciones

- **2.5:** añadir la mezcla sin corregir y el peso igual por estación a la lista de análisis post hoc.
- **«Datos y código»:** la ruta de reproducción llega al 08.4, y la versión de Zenodo de diciembre es anterior también al 08.4.
- **Origen de cada cifra:** E33 `e33_mezcla_cruda_ic.csv`, `e33_metricas.csv` y `e33_por_estacion.csv`; E34 `e34_contrastes_ic.csv`, `e34_peso_igual.csv` y `e34_semanas.csv`, en `studies/08_4_revision_externa_5/results/`.
- **Informe técnico:** 3.7.1, comando `python studies/08_4_revision_externa_5/run.py`; apartado nuevo 4.17 con estos resultados.
- **`REVISION_EXTERNA_5.md`, sección 5:** E33 hecho salvo el balance de riego de las mezclas; E34 hecho salvo la exposición de cada estación y las marcas de calidad (no están en el repositorio).

## Qué no cambia

H1, H2, C1, C2 y B5.1–B5.3 con sus veredictos; las reglas y cifras de E25–E31; las tablas 1, 1a, 2, 3 y 4.

Fuentes: SiAR (MAPA) y Open-Meteo.
