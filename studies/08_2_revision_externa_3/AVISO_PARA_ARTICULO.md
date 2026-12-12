# Aviso del estudio 08.2 al chat del artículo (2026-12-12)

El estudio 08.2 (E21–E24 de la revisión externa 3, **post hoc**, criterios `config/thresholds_v8_2.json`) está en `main`. Informe: `studies/08_2_revision_externa_3/README.md`; cifras: `studies/08_2_revision_externa_3/results/`. **No cambia ninguna hipótesis ni ningún veredicto**, ni ninguna cifra que ya esté en el borrador 0.7: se añaden IC y una unidad.

## Qué cambia en la comunicación (borrador 0.7)

1. **Tabla 1a (E23): pasa a pareada.** El 01 y el 08.1 usan los mismos 19.251 días (mismas claves, SHA256 `7f24e7d9…`), la misma PM de SiAR y la misma ET0 nativa. Cifras con IC 95 % de bloques estación-año (54 bloques, 2.000 réplicas):

   | Fuente | RMSE diario | Sesgo |
   |---|---|---|
   | ET0 nativa de Open-Meteo | 0,752 [0,704; 0,801] | +0,542 [+0,484; +0,600] |
   | PM con todas las entradas de Open-Meteo | 0,737 [0,688; 0,787] | +0,521 [+0,462; +0,579] |
   | PM de SiAR con solo el viento de Open-Meteo | 0,658 [0,599; 0,714] | +0,509 [+0,455; +0,565] |
   | PM con viento calibrado | 0,463 [0,426; 0,497] | +0,128 [+0,068; +0,188] |

   **Frase que cambia:** la nota *«Las tres primeras filas son del estudio 01 y la cuarta del 08.1; no se presentan como diferencias pareadas.»* pasa a algo como: *«Las cuatro filas usan los mismos 19.251 días (estudios 01 y 08.1), así que las diferencias son pareadas; IC 95 % por bootstrap de bloques estación-año.»*

   Diferencias pareadas de RMSE que se pueden citar (bloques / *jackknife* por estación): PM con todas las entradas − nativa −0,015 [−0,026; −0,004] / [−0,038; +0,008]; solo viento − nativa −0,093 [−0,122; −0,066] / [−0,159; −0,027]; viento calibrado − PM con todas las entradas **−0,274** [−0,299; −0,249] / [−0,340; −0,208], 9 de 9 estaciones. La frase «de esta comparación no se deduce qué variable explica la mejora de HGB» se mantiene.

2. **C2 (E22): se queda como confirmación, sin salvedad.** Media − IDW en 2026: −0,069; bloques [−0,093; −0,046]; *bootstrap* por estación **[−0,104; −0,035]**; *jackknife* **[−0,114; −0,024]**; la media gana en 8 de 9 (p = 0,04; solo pierde IB02, +0,005). Regla: los dos IC por estación quedan por debajo de 0 → **no hay que añadir «sin confirmar con la estación como unidad»**. Si el texto o la tabla 2 dan IC por estación de C1, se puede añadir la fila de C2 con estas cifras.

3. **Error semanal en mm/semana (E24, descriptivo).** Para la tabla 1 o el texto, MAE de la suma semanal, abril–septiembre 2020–2025 → abril–septiembre 2026 (IC *jackknife* por estación entre corchetes):
   - Media HGB + IDW: **1,9** [1,2; 2,5] → **1,7** [1,2; 2,3]
   - HGB-S0: **2,1** [1,4; 2,8] → **2,0** [1,5; 2,5]
   - IDW: 2,2 [1,6; 2,8] → 2,1 [1,4; 2,7]
   - PM con viento corregido: 2,3 [1,4; 3,3] → 2,1 [1,3; 2,8]
   - Open-Meteo × coef. mensual: 2,3 [1,3; 3,4] → 2,6 [1,9; 3,2]
   - Open-Meteo + Ridge: 2,4 [1,3; 3,5] → 2,4 [1,5; 3,2]
   - Estación más cercana: 2,5 [2,2; 2,8] → 2,4 [2,0; 2,9]
   - Open-Meteo sin corregir: **3,7** [2,6; 4,8] → 2,6 [1,3; 3,9]

   ET0 semanal media de PM: 29,9 mm (abr–sep 2020–2025) y 32,9 mm (abr–sep 2026). Son las mismas cifras que los % de la tabla 1 (mm = % × ET0 semanal media). Frase posible: *«En temporada de riego, la media falla unos 2 mm por semana sobre una ET0 de unos 30 mm.»* IC de bloques y de *bootstrap* por estación, en `results/e24_mae_semanal_mm.csv`.

4. **Corte del día (E21): no se hace, queda como limitación.** El `archive` de Open-Meteo guardado solo tiene horarias la humedad y el viento; faltan temperatura, radiación y ET0 horarias, y la regla prohíbe descargar. **La limitación «Definición del día» se queda como está**; se puede cambiar su última frase («No se ha hecho una sensibilidad de ±1 h») por: *«No se ha medido una sensibilidad de ±1 h: el archivo de Open-Meteo usado no tiene horarias todas las variables.»*

## Qué no cambia

H1, H2, C1, C2 y sus veredictos; las cifras de las tablas 1, 2, S2 y 4; la regla 2 del 08.1 (el físico empata con HGB por estación).

Fuentes: SiAR (MAPA) y Open-Meteo.
