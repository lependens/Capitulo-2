# Estudio 08.2: análisis pedidos por la revisión externa 3 (post hoc)

Estado: **EJECUTADO (2026-12-12), POST HOC.** Reglas de lectura en [`config/thresholds_v8_2.json`](../../config/thresholds_v8_2.json), fijadas antes de calcular (2026-12-12). Origen: [`articulo/REVISION_EXTERNA_3.md`](../../articulo/REVISION_EXTERNA_3.md), sección 2. Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

**Post hoc y declarado (2026-12-12; motivo: la revisión externa 3 los pide después de leer los resultados):** no cambia ninguna hipótesis ni ningún veredicto prerregistrado. Solo decide cómo se cuenta cada cosa en el artículo.

| | Qué | Cómo se lee |
|---|---|---|
| **E22** | C2 (media − IDW en 2026, −0,069) con la estación como unidad: bootstrap de estaciones y *jackknife* | Si los dos intervalos quedan por debajo de 0, C2 se cuenta como confirmación sin más. Si no, sigue siendo confirmación prerregistrada (03.5), pero el texto dice «sin confirmar con la estación como unidad», como con H1 y H2 |
| **E23** | ¿Usa la tabla 1a los mismos días en el 01 y en el 08.1 (cohorte común de 19.251)? | Si coinciden, se da pareada con intervalo; si no, se dice |
| **E24** | Error semanal en mm/semana de abril a septiembre y en 2026, por fuente | Descriptivo |
| **E21** | Mover ±1 h el corte del día de Open-Meteo | **Solo si los datos horarios ya están**, sin descargar nada. Si no, queda como limitación declarada |

Sin Kaggle: todo es local y con datos que ya existen (SiAR, MAPA; Open-Meteo). Solo Baleares.

---

# Resultados (post hoc)

**En una frase:** la tabla 1a ya era pareada (el 01 y el 08.1 usan los mismos 19.251 días, mismo SHA256), así que se da con IC; **C2 aguanta con la estación como unidad** (*bootstrap* [−0,104; −0,035], *jackknife* [−0,114; −0,024]; la media gana en 8 de 9); el error semanal de abril a septiembre es de 1,9 mm/semana con la media y 2,1 con HGB-S0 (2020–2025); y **E21 no se hace**: el archivo guardado de Open-Meteo solo tiene horarias la humedad y el viento.

## Cómo se ejecutó

```
python studies/08_2_revision_externa_3/run.py     # todo -> results/ (~4 s)
```

`run.py` importa el 08.1 (y con él el 08, 03.2, 03.3, 03.5, 05 y 05.1) y no copia código: series diarias y semanales, motor de IC (bloques, *bootstrap* por estación, *jackknife* con t de 8 g. l., signos) y PM con viento corregido. Del 01 usa su PM (`src/openmeteo_et0/pm.py`) y su `cohort_hash`, y rehace su cohorte con su misma regla (`diagnose_inputs.py`). Semilla 20261126, 2.000 réplicas.

**Controles** (si alguno falla, el script se para; `results/run_manifest.json`):

| Control | Resultado |
|---|---|
| La cohorte del 01 rehecha da su SHA256 publicado (`7f24e7d9…`) y sus tres filas (0,752/+0,542; 0,737/+0,521; 0,658/+0,509) | sí |
| PM con viento corregido = 08.1 (0,463 / +0,128) | sí |
| IC de bloques de C2 = 03.5 (−0,069 [−0,093; −0,046]) | sí |
| MAE semanal (%) de abril a septiembre = E9 del 08.1 | sí |

Tests: `tests/test_estudio_08_2.py`.

## Decisiones de implementación (no fijadas en el JSON)

1. **E23:** «mismos días» = mismas claves estación-fecha **y** misma referencia y misma ET0 nativa (diferencia máxima 5·10⁻⁶ mm/día en la PM, por el redondeo del CSV; 0 en la ET0 nativa). Además del IC de cada fila (bloques estación-año, como pide la regla), se dan las diferencias pareadas entre filas, con los tres IC del 08.1.
2. **E24:** el motor del 08.1 da el MAE en % de la suma semanal media de PM con denominador fijo; es lineal, así que mm/semana = % × suma media / 100 (valor e IC). Abril–septiembre = semanas con el jueves en abril–septiembre (como el 08 y el 08.1). En 2026 se dan abril–septiembre y el año (enero–octubre). **Bloques:** estación-año en 2020–2025 (54), como pide la regla; en 2026 solo hay un año, así que estación-año son 9 bloques, que es justo el *bootstrap* por estación (columna «estación»); como IC de bloques de 2026 se da, además, el de estación-mes del 03.5 y el 08.1 (90 bloques).
3. **E21:** se comprueba con el manifiesto de descargas (`data/raw/manifest.csv`, URL de cada fichero) qué variables horarias hay de cada producto de Open-Meteo. El de los estudios es `archive`.

## E23. Tabla 1a pareada

**Comprobación:** el 01 y el 08.1 usan **los mismos 19.251 días** (mismas claves, SHA256 `7f24e7d9…` en los dos), la misma PM de SiAR y la misma ET0 nativa. **Regla aplicada literalmente:** «si coinciden, la tabla 1a se da pareada con IC (bootstrap de bloques estación-año, 2000 réplicas, semilla 20261126)» → **coinciden: se da pareada.**

`results/e23_tabla1a_pareada.csv` y `e23_tabla1a_diferencias.csv`. 2020–2025, n = 19.251, IC 95 % de bloques estación-año (54):

| Fuente | RMSE diario (mm/día) | Sesgo (mm/día) |
|---|---|---|
| ET0 nativa de Open-Meteo | 0,752 [0,704; 0,801] | +0,542 [+0,484; +0,600] |
| PM con todas las entradas de Open-Meteo (viento × 0,748) | 0,737 [0,688; 0,787] | +0,521 [+0,462; +0,579] |
| PM de SiAR con solo el viento de Open-Meteo | 0,658 [0,599; 0,714] | +0,509 [+0,455; +0,565] |
| PM con las entradas de Open-Meteo y el viento calibrado | 0,463 [0,426; 0,497] | +0,128 [+0,068; +0,188] |

Diferencias pareadas de RMSE (mm/día):

| A − B | Δ | IC bloques | IC *bootstrap* por estación | IC *jackknife* | A mejor en |
|---|---|---|---|---|---|
| PM todas las entradas − ET0 nativa | −0,015 | [−0,026; −0,004] | [−0,034; +0,002] | [−0,038; +0,008] | 6 de 9 |
| PM solo viento − ET0 nativa | −0,093 | [−0,122; −0,066] | [−0,143; −0,039] | [−0,159; −0,027] | 8 de 9 |
| Viento calibrado − ET0 nativa | −0,289 | [−0,313; −0,264] | [−0,332; −0,232] | [−0,351; −0,226] | 9 de 9 |
| Viento calibrado − PM todas las entradas | −0,274 | [−0,299; −0,249] | [−0,322; −0,218] | [−0,340; −0,208] | 9 de 9 |

Lectura: calcular la PM con las entradas de la rejilla cambia poco (−0,015, que con la estación como unidad incluye 0); calibrar el viento baja el RMSE 0,27–0,29 mm/día con los tres IC y en las 9 estaciones.

## E22. C2 con la estación como unidad

`results/e22_c2_ic_por_estacion.csv` y `e22_c2_por_estacion.csv`. 2026, F1, n = 2.664.

| Media − IDW (RMSE diario) | Δ | IC bloques (estación-mes) | IC *bootstrap* por estación | IC *jackknife* | Media gana en | p signos |
|---|---|---|---|---|---|---|
| C2 | −0,069 | [−0,093; −0,046] | **[−0,104; −0,035]** | **[−0,114; −0,024]** | 8 de 9 | 0,04 |

Por estación: la media gana en todas salvo IB02 (+0,005); las mayores ganancias, en IB08 (−0,15), IB10 (−0,13) e IB11 (−0,11), las más alejadas de la red.

**Regla aplicada literalmente:** «si los dos IC95 quedan por debajo de 0, C2 sigue como confirmación en el artículo» → **los dos quedan por debajo de 0: C2 sigue como confirmación, sin salvedad.**

## E24. Error semanal en mm/semana

`results/e24_mae_semanal_mm.csv`. MAE de la suma semanal (mm/semana), con IC de bloques / *bootstrap* por estación / *jackknife*:

| Fuente | Abr–sep 2020–2025 | Abr–sep 2026 | 2026 (ene–oct) |
|---|---|---|---|
| *Suma semanal media de PM* | *29,9* | *32,9* | *24,9* |
| Open-Meteo sin corregir | 3,7 [3,3; 4,1] / [2,9; 4,7] / [2,6; 4,8] | 2,6 [2,0; 3,1] / [1,7; 3,7] / [1,3; 3,9] | 3,0 [2,6; 3,4] / [2,2; 3,9] / [1,9; 4,1] |
| Estación más cercana | 2,5 [2,3; 2,7] / [2,2; 2,7] / [2,2; 2,8] | 2,4 [2,1; 2,8] / [2,1; 2,8] / [2,0; 2,9] | 2,1 [1,9; 2,4] / [1,9; 2,4] / [1,8; 2,5] |
| IDW de la red | 2,2 [1,9; 2,4] / [1,7; 2,7] / [1,6; 2,8] | 2,1 [1,8; 2,4] / [1,6; 2,6] / [1,4; 2,7] | 1,9 [1,6; 2,1] / [1,5; 2,3] / [1,4; 2,3] |
| Open-Meteo × coef. mensual | 2,3 [2,0; 2,7] / [1,6; 3,2] / [1,3; 3,4] | 2,6 [2,2; 2,9] / [2,1; 3,1] / [1,9; 3,2] | 2,1 [1,8; 2,4] / [1,7; 2,6] / [1,5; 2,7] |
| PM con viento corregido | 2,3 [2,0; 2,7] / [1,7; 3,2] / [1,4; 3,3] | 2,1 [1,8; 2,4] / [1,5; 2,7] / [1,3; 2,8] | 1,8 [1,6; 2,0] / [1,3; 2,3] / [1,1; 2,5] |
| Open-Meteo + Ridge | 2,4 [2,0; 2,9] / [1,6; 3,4] / [1,3; 3,5] | 2,4 [2,0; 2,7] / [1,7; 3,1] / [1,5; 3,2] | 2,1 [1,8; 2,3] / [1,5; 2,6] / [1,3; 2,8] |
| HGB-S0 | 2,1 [1,8; 2,4] / [1,6; 2,7] / [1,4; 2,8] | 2,0 [1,8; 2,3] / [1,6; 2,4] / [1,5; 2,5] | 1,7 [1,5; 1,9] / [1,5; 2,0] / [1,4; 2,1] |
| Media HGB + IDW | 1,9 [1,6; 2,2] / [1,4; 2,4] / [1,2; 2,5] | 1,7 [1,5; 2,0] / [1,3; 2,2] / [1,2; 2,3] | 1,5 [1,3; 1,7] / [1,2; 1,9] / [1,1; 2,0] |

1.348 semanas en abril–septiembre de 2020–2025, 212 en abril–septiembre de 2026 y 353 en 2026. Los bloques de 2026 son estación-mes (decisión 2). **Regla:** descriptivo, no decide nada.

Lectura práctica: en temporada de riego, con la media se falla de media unos 2 mm por semana sobre una ET0 de unos 30 mm (IC 95 % del MAE agregado por *jackknife* de estación, de 1,2 a 2,5 mm; no es el rango entre estaciones, que no se ha calculado. Corregido el 2026-12-17 a raíz de la revisión externa 4); con Open-Meteo sin corregir, casi 4.

## E21. Corte del día de Open-Meteo (±1 h)

`results/e21_inventario_horario.csv`.

| Producto de Open-Meteo guardado | Años | Variables horarias |
|---|---|---|
| `archive` (el de los estudios) | 2004–2026 | humedad y viento |
| `archive_era5s` | 2004–2026 | temperatura, punto de rocío, humedad y viento |
| `historical_forecast`, `forecast` | 2026 | humedad y viento |
| `previous_runs`, `previous_runs_ifs025` | 2024–2026 | ET0, temperatura, humedad, viento, radiación, lluvia |

**Regla aplicada literalmente:** «solo si los datos horarios de Open-Meteo de Baleares ya están en el repo o en una release, sin ninguna descarga nueva; si hace falta descargar, no se hace y queda como limitación declarada» → del producto `archive` faltan la temperatura, la radiación y la ET0 horarias (solo hay diarias), y ninguna release tiene horarios de Open-Meteo de Baleares (las de los estudios 06, 06.4 y 07 son de otras regiones). Haría falta descargar: **no se hace; queda como limitación declarada.** Los productos con todas las horarias (`previous_runs`) son previsiones y solo cubren 2024–2026: no sirven para mover el día del `archive` sin cambiar de producto.

Queda como está en la comunicación (limitaciones): Open-Meteo se agrega en UTC+1 fijo (comprobado en el 03.4.2) y se asume que el día de SiAR va de 0 a 24 h en hora oficial, así que en verano pueden desfasarse una hora. Su efecto no se ha medido.

## Qué cambia en el artículo

Aviso completo en el documento del proyecto `claude/AVISO_08_2_PARA_ARTICULO.md` y en el PR de cierre. Resumen: (1) la tabla 1a pasa a pareada con IC y desaparece la nota «no se presentan como diferencias pareadas»; (2) C2 se queda como confirmación, ahora también con la estación como unidad; (3) el error semanal de la tabla 1 se puede dar también en mm/semana; (4) el corte del día pasa a limitación declarada.

## Salvedades

- **Post hoc** de principio a fin: datos de Baleares ya vistos y análisis pedidos después de leer los resultados.
- 9 estaciones: el *bootstrap* de tan pocos conglomerados es poco fiable; la referencia es el *jackknife*.
- 2026 es enero–octubre y un solo año.
- E21 sin medir.
