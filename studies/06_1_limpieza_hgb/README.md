# Estudio 06.1: limpieza de la referencia y HGB renovado (Andalucía y Extremadura)

Estado: **EJECUTADO** (2026-12-11). Sale J01; M\* = B6 (HGB-S0 sin altitud, entrenado con 2017–2019); H61.1 sí y sólida, H61.2 sí, H61.3 no sólida. Ver [Resultados](#resultados-2026-12-11-run061py-fit-y-report-en-local). Criterios en [`config/thresholds_estudio_06_1.json`](../../config/thresholds_estudio_06_1.json), congelados al fusionar el PR que los crea (2026-12-10). El nombre del fichero es distinto de `thresholds_v6_1.json`, que es la adenda 1 del 06. Prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

La [revisión del director del 06](../06_andalucia_extremadura/README.md#revisión-del-director-2026-12-10) dejó tres cosas:

- **HGB-S0 falla mucho en AL12, GR10 y J04** (740–800 m). Sospecha: J01 (Huesa, 779 m), con una PM muy por encima de Open-Meteo, entra en el entrenamiento y, a través de la altitud, el modelo copia su error a las estaciones de altura parecida.
- **Sin la altitud, HGB-S0 mejora** de 0,627 a 0,569 mm/día y empata con la IDW. Con 2017–2019, su sesgo baja de +0,12 a +0,03.
- **El coeficiente mensual (Open-Meteo × AHC) gana a HGB-S0** en el conjunto.

El objetivo es un **método sin red del día que gane a Open-Meteo × AHC** y, si se puede, una media mejor.

## Lo importante del diseño

- **Los datos de 2020–2025 de estas regiones ya se han mirado en el 06.** Si se probaran 7 modelos y se eligiera el que mejor sale en ese mismo test, la cifra saldría optimista. Por eso **el modelo se elige solo con 2004–2019**; 2020–2025 es una segunda lectura, y **la prueba de verdad es el 07** (regiones sin mirar; adenda 7.3).
- **Primero se limpia, después se entrena.** La lista de estaciones excluidas se publica antes de ajustar ningún modelo.
- **Lección del 06:** un resultado cuenta como **sólido** solo si también aguanta con la estación como unidad (bootstrap jerárquico). El modelo mixto no se usa.

## Fase 1: limpieza

Con los datos de 2004–2019, cada estación se compara con las demás en cuatro detectores. Se marca la que se sale mucho («z robusto» > 4: muy por encima de lo normal en la red).

| | Detector | Qué detecta |
|---|---|---|
| Q1 | PM frente a la IDW de sus vecinas | una referencia que no cuadra con su entorno |
| Q2 | PM frente a Open-Meteo | un sesgo raro respecto a la rejilla |
| Q3 | PM frente a `EtPMon` de SIAR | un cálculo que no cuadra con el de SIAR |
| Q4 | días con PM > 12 mm/día (> 0,2 %) | valores imposibles |
| Q5 | deriva de PM / IDW > 2 % al año | sensor que se degrada (solo informativo) |

**Regla:** fuera del entrenamiento y de la red (IDW, vecina y AHC) si la marcan **dos o más** de Q1–Q4. J01 sale en todo caso, y se dice si la regla la habría marcado. Si salen más de 15, se para y se consulta.

## Fase 2: modelos

Siete candidatos, todos HGB con los hiperparámetros del 06:

| | Candidato | Qué prueba |
|---|---|---|
| B0 | S0 con altitud, datos limpios | ¿basta con limpiar? |
| B1 | S0 sin altitud | quitar la etiqueta |
| B2 | B1 + terreno relativo (pendiente, TPI, costa…; sin altitud absoluta) | ¿el terreno ayuda sin hacer de etiqueta? |
| B3 | B1 + ventana (medias de 3 y 7 días de Open-Meteo, solo días pasados) | contexto temporal |
| B4 | B1 + terreno relativo + ventana | todo junto |
| B5 | B4 entrenado con 2017–2019 | datos homogéneos (IFS) |
| B6 | B1 entrenado con 2017–2019 | ídem, sin extras |

**Selección:** 5 grupos de estaciones por zona. Cada candidato se entrena con 4 grupos y predice el quinto en 2017–2019. Gana el de menor error semanal (MAE de la suma semanal en %); si uno más sencillo queda a menos de 0,2 puntos, gana el sencillo. El ganador es **M\***.

**Evaluación:** dejando fuera una estación cada vez (LOSO), en 2020–2025, para M\*, B0, B1 y B2. Rivales: Open-Meteo × AHC, IDW, la media del 06 y PM_VIENTO.

## Hipótesis

| | Pregunta | Se cumple si |
|---|---|---|
| H61.1 | ¿Sin red, gana al coeficiente mensual? | error semanal de M\* < el de Open-Meteo × AHC (IC < 0) |
| H61.2 | ¿Es alternativa a la red? | M\* equivalente a la IDW (margen del 5 % de la ET0 semanal) o mejor |
| H61.3 | ¿Mejora la media? | 0,5 M\* + 0,5 IDW gana a la media del 06 |

**Regla, fijada antes:**
1. **H61.1 sólida:** M\* es el método sin red candidato del servicio peninsular, pendiente del 07. Solo con el IC principal: indicio. **No:** sin red se queda Open-Meteo × AHC (o el mapa del 06.2).
2. **H61.2 sí:** M\* sirve donde no hay estación; si no, cerca de la red mandan la IDW o la media.
3. **H61.3 sólida:** la media del servicio pasa a usar M\*.
4. **Siempre:** M\* y su media van al 07 como prueba ciega (adenda 7.3) y se aplican, sin reentrenar, a Baleares (informativo).

**Informativos:** todos los candidatos entre sí (terreno sin altitud, ventana, periodo); por banda de altitud y por región; AL12, GR10, J04 y J01 por separado; curva de radio de M\* a 50 y 100 km; B7 con Open-Meteo + AgERA5 (no es candidato: AgERA5 llega con ~8 días de retraso); 2026.

## Ejecución prevista

| Paso | Qué | Dónde |
|---|---|---|
| 0 | PM de las 127 con `referencia.py` del 06 (fuera del repo), como en el 06 | chat |
| 1 | Detectores y lista de excluidas, en un PR **antes** de entrenar | local |
| 2 | Selección (35 ajustes) | local o Kaggle |
| 3 | LOSO de M\*, B0, B1 y B2 + radio (~600 ajustes) | Kaggle CPU, 2–4 h |
| 4 | Informe, regla y cierre | chat |

## Ejecución

### Paso 0: PM (2026-12-10)

No se recalcula desde los crudos: se usa **la misma PM del 06** (assets `reference_ae.csv.gz` y `siar_inputs_ae.csv.gz` de la release `datos-06`), comprobada contra los SHA256 de [`lista.manifest.json`](../06_andalucia_extremadura/data/lista.manifest.json) (iguales). Es lo que pide el universo de los criterios («la misma PM_FAO56_V1 … y la misma cohorte que el 06»); recalcularla con SIAR Sync de hoy podría cambiarla. Fuera del repo, como en el 06. Para la fase 1 y la selección se trabaja con una copia **recortada a 2004–2019** (referencia, entradas SIAR y Open-Meteo): ningún dato de 2020 en adelante entra en memoria hasta que M\* esté escrito aquí.

### Fase 1: limpieza (2026-12-10, antes de ajustar ningún modelo)

Código: [`limpieza.py`](limpieza.py) (importa `run.py` del 06 y la red del 03.1.2 sin copiarlos). Decisiones de implementación (el JSON no las fija), fijadas antes de mirar ningún detector: L1 pool de la IDW = las 127 sin la propia estación; L2 filas con PM válida y la entrada de cada detector finita; L3 z robusto entre las 127; L4 Q5 = suma anual de PM / suma de IDW en días comunes, años con ≥ 300 días, pendiente en puntos porcentuales por año; L5 Q4 sobre los días con PM válida.

Datos: 685.730 días con PM válida en 127 estaciones (2004–2019; las mismas filas que el entrenamiento del 06).

**Resultado: sale 1 estación, J01** (Huesa). **La regla la habría marcado sola**: la marcan los cuatro detectores (Q1 z = 4,1; Q2 z = 4,7; Q3 z = 4,3; Q4 39 días > 12 mm/día, 0,68 %). Ninguna otra llega a dos marcas.

| Detector | Estaciones marcadas |
|---|---|
| Q1 vecinas | J01 |
| Q2 rejilla | J01 |
| Q3 `EtPMon` de SIAR | 18: J01 y 17 más (AL05, AL12, CC103, CO101, GR01, GR02, GR05, GR06, GR07, GR08, GR10, GR101, J02, J04, J06, J102, J14) |
| Q4 extremos | J01, MA06 (12 días, 0,21 %) |
| Q5 deriva (informativo) | ninguna (máximo 1,2 pp/año, GR101) |

Lectura: Q3 marca mucho porque casi todas las estaciones reproducen `EtPMon` de SIAR con mucha precisión (la dispersión entre estaciones es muy pequeña y el z robusto se dispara con poco); casi la mitad de las marcas (8 de 18) son de Granada, que puede calcular `EtPMon` de otra forma. Con una sola marca no excluyen. AL12, GR10 y J04, las de los fallos del 06, solo tienen la marca de Q3.

Ficheros: [`data/limpieza.csv`](data/limpieza.csv) (tabla de detectores), [`data/excluidas.csv`](data/excluidas.csv) (la lista, que usa también el 06.2) y [`data/limpieza.manifest.json`](data/limpieza.manifest.json) (SHA256: `limpieza.csv` `0c0831fa…2699`, `excluidas.csv` `8e5dd9d2…af5`).

### Fase 2a: selección de M\* (2026-12-11, solo 2004–2019)

Código: [`run061.py select`](run061.py), con los datos recortados a 2004–2019 (el script se para si ve una fecha posterior). Pool limpio: 126 estaciones (las 127 sin J01); 5 grupos por KMeans del 06 (31, 30, 14, 27 y 24 estaciones). Cada candidato se entrena con 4 grupos y predice el quinto en 2017–2019: 136.933 días en 126 estaciones, los mismos para los 7. Hiperparámetros del 06 (`learning_rate` 0,03, `max_leaf_nodes` 15).

Decisiones de implementación (fijadas antes de ajustar ningún modelo; detalle en el docstring de `run061.py`): **W1** ventana de 3 y 7 días sobre el calendario completo de Open-Meteo (solo días pasados y el propio); si falta un día, NaN, y HGB lo trata de forma nativa; **W2** semanas lunes–domingo con los 7 días en la cohorte; **W3** entre los que quedan a menos de 0,2 puntos del mejor gana el de menos columnas.

| Candidato | Columnas | **MAE semanal (%)**, media por estación | RMSE diario (mm/día) |
|---|---|---|---|
| B0 S0 limpio (con altitud) | 13 | 10,72 | 0,600 |
| B1 sin altitud | 12 | 9,16 | 0,531 |
| B2 + terreno relativo | 20 | 9,85 | 0,556 |
| B3 + ventana | 24 | 9,10 | 0,528 |
| B4 + terreno + ventana | 32 | 9,79 | 0,553 |
| B5 = B4 con 2017–2019 | 32 | 9,27 | 0,541 |
| **B6 = B1 con 2017–2019** | **12** | **8,69** | **0,520** |

**M\* = B6_SIN_ALT_2017**: HGB con las 9 variables diarias de Open-Meteo, seno y coseno del día del año y Ra; **sin altitud ni terreno**, entrenado con 2017–2019. Ningún otro queda a menos de 0,2 puntos (el segundo, B3, a 0,41). Columnas: `et0_om_mm, tmax_c, tmin_c, shortwave_sum_mj_m2, wind10_mean_ms, wind10_max_ms, rh_mean_pct, rh_max_pct, rh_min_pct, doy_sin, doy_cos, Ra`.

Lectura (no cambia nada): quitar la altitud es lo que más ayuda (−1,6 puntos); el terreno relativo empeora (+0,7) y la ventana apenas cambia nada (−0,06). Entrenar con 2017–2019 vuelve a ganar, como en el informativo I2 del 06. **Salvedad del diseño:** la ventana de selección (2017–2019) coincide con el periodo de entrenamiento de B5 y B6 (otras estaciones, mismos días), lo que les puede favorecer; la prueba que lo aclara es el TEST 2020–2025 y, sobre todo, el 07.

Ficheros: [`results/seleccion_061.json`](results/seleccion_061.json) (puntuaciones, grupos, ajustes) y [`results/seleccion_061_por_estacion.csv`](results/seleccion_061_por_estacion.csv).

**Decisiones de la evaluación (fijadas aquí, antes de mirar ningún dato de 2020 en adelante):**

| | Decisión |
|---|---|
| E1 | Cohorte: la cohorte r = 0 del 06 (TEST y 2026), recompuesta con `cohorts` del 06 sobre `predictions.csv.gz` de la release, en las filas donde todas las predicciones nuevas son finitas y el pool limpio no está vacío. Radio: la cohorte de radio del 06 en 50 y 100 km |
| E2 | IC principal: bootstrap de bloques estación-año de `weekly_mae_delta_ci` del 06 (mismos remuestreos para el IC95 y el IC90) |
| E3 | Solidez: el JSON cita `hier_boot` del 06, que está escrito para el RMSE diario. Se aplica el **mismo esquema** (estaciones con reemplazo y, dentro, años; 2.000 réplicas, semilla 20261126) a la **métrica principal** (MAE semanal), y se informa además `hier_boot` tal cual (RMSE diario). Sólido = IC95 principal y jerárquico semanal del mismo lado de 0 |
| E4 | H61.2: el delta semanal está en puntos de % de la ET0 semanal media del ámbito, así que el margen del 5 % es ±5 puntos; equivalente si el IC90 queda dentro; «mejor» si el IC95 < 0 |
| E5 | Ámbito principal: las 126 no excluidas; secundario: las 127 (J01 evaluada con el pool limpio) |

## Resultados (2026-12-11; `run061.py fit` y `report`, en local)

LOSO r = 0 de M\*, B0, B1 y B2 en las 127 y radio de M\* (50 y 100 km) en las 40 del 06: 588 ajustes en local (2 núcleos, ~2 h). Cohorte (E1): **la misma del 06, sin perder ninguna fila**: 273.376 días de TEST 2020–2025 en las 126 no excluidas (ámbito principal), 275.529 en las 127, y 37.508 de 2026 (enero–octubre). Ficheros: [`results/interpretation.json`](results/interpretation.json), [`metrics.csv`](results/metrics.csv), [`metrics_by_station.csv`](results/metrics_by_station.csv) y las celdas en [`results/celdas_061.zip`](results/celdas_061.zip) (SHA256 `4e68821f…d0a1`; con los datos del 06, `report` rehace todo).

**Errores (ámbito principal, TEST 2020–2025).** MAE de la suma semanal en % (la métrica principal) y RMSE diario:

| Método | MAE semanal | RMSE (mm/día) | Sesgo |
|---|---|---|---|
| media\* (0,5 M\* + 0,5 IDW) | **8,6 %** | 0,510 | +0,01 |
| **M\*** (B6, sin red del día) | **8,8 %** | 0,538 | +0,02 |
| media del 06 | 8,9 % | 0,522 | +0,07 |
| IDW (pool limpio) | 9,1 % | 0,545 | −0,01 |
| B1 sin altitud (2004–2019) | 9,2 % | 0,545 | +0,10 |
| Open-Meteo × AHC | 9,8 % | 0,589 | +0,10 |
| PM_VIENTO | 10,0 % | 0,591 | +0,16 |
| B0 S0 limpio | 10,0 % | 0,584 | +0,12 |
| B2 terreno relativo | 10,1 % | 0,578 | +0,10 |
| HGB-S0 del 06 | 10,4 % | 0,609 | +0,14 |
| PM de la estación vecina | 11,5 % | 0,679 | −0,04 |
| Open-Meteo crudo | 14,1 % | 0,737 | +0,41 |

**Hipótesis** (Δ = A − B en puntos de MAE semanal; IC95 de bloques estación-año y, para la solidez, jerárquico de estaciones y años):

| | Δ semanal | IC95 principal | IC95 jerárquico | RMSE diario Δ [IC95] | Veredicto |
|---|---|---|---|---|---|
| H61.1 M\* − OM × AHC | −0,96 | [−1,13; −0,80] | [−1,33; −0,59] | −0,050 [−0,059; −0,042] | **Sí, sólida** |
| H61.2 M\* − IDW | −0,34 | [−0,57; −0,10] (IC90 [−0,53; −0,14], margen ±5) | [−0,88; +0,14] | −0,007 [−0,017; +0,004] | **Sí**: equivalente y mejor; con la estación como unidad, solo equivalente |
| H61.3 media\* − media del 06 | −0,37 | [−0,59; −0,16] | [−0,88; +0,14] | −0,012 [−0,023; −0,001] | Cumple con el IC principal, **no sólida** |

Con las 127 (J01 incluida) los tres veredictos no cambian (−0,93, −0,34 y −0,36). El `hier_boot` del 06 sobre el RMSE diario da lo mismo: H61.1 [−0,071; −0,029]; H61.2 y H61.3 cruzan el 0.

**Regla aplicada (literal, fijada antes):** (1) H61.1 sólida → **M\* es el método sin red candidato del servicio peninsular, pendiente del 07**. (2) H61.2 se cumple → **M\* sirve como alternativa a la red donde no hay estación**. (3) H61.3 no sólida → **se mantiene la media del 06**. (4) En todo caso, M\* y media\* entran en el 07 como brazos informativos (adenda 7.3) y se aplican sin reentrenar a las 9 de Baleares (informativo).

**Informativos** (Δ semanal con IC95 de bloques; no deciden nada):
- **Qué aporta cada cambio:** frente al HGB-S0 del 06, limpiar solo (B0) −0,32 [−0,50; −0,15]; quitar la altitud (B1 − B0) −0,84 [−1,12; −0,55]; entrenar con 2017–2019 (M\* − B1) −0,40 [−0,52; −0,27]; todo junto (M\*) −1,55 [−1,94; −1,19] (RMSE −0,071). El **terreno relativo empeora** (B2 − B1 +0,90 [+0,69; +1,12]). El cambio grande es el sesgo: de +0,14 a +0,02 mm/día.
- **M\* frente a PM_VIENTO:** −1,16 [−1,40; −0,92]. **media\* frente a la IDW:** −0,59 [−0,71; −0,46].
- **Confirmación 2026** (ya mirada en el 06): H61.1 −1,42 [−1,84; −1,01]; H61.2 −0,22 [−0,80; +0,42]; H61.3 −0,58 [−1,08; −0,12]. MAE semanal de M\* 8,4 % y de media\* 8,0 %.
- **Por altitud** (MAE semanal de M\* / IDW / OM × AHC / HGB-S0 del 06): 0–200 m (55 estaciones) 8,5 / 8,5 / 9,5 / 9,5 %; 200–400 m (32) 8,8 / 8,8 / 10,4 / 9,6 %; **400–800 m (32) 9,3 / 10,4 / 9,7 / 12,8 %**; > 800 m (7) 9,2 / 10,1 / 9,0 / 9,6 %. M\* ya no falla en altura.
- **Por región:** Andalucía 9,1 % (IDW 9,6, AHC 10,1); Extremadura 8,1 % (IDW 8,0, AHC 8,9).
- **Estaciones de la revisión:** AL12 9,5 % (06: 48,8 %), GR10 13,2 % (06: 27,0 %; IDW 7,3 %), J04 16,2 % (06: 22,0 %; aquí el terreno, 8,9 %, y Open-Meteo crudo, 9,4 %, son mejores) y J01 29,5 % (excluida; su referencia es la sospechosa).
- **Curva de radio** (40 estaciones, 86.817 días por radio): M\* 8,8 % en r = 0, 50 y 100 km; IDW 9,0 → 9,9 → 10,8 %; AHC 9,9 %. M\* − IDW: r 0 −0,16 [−0,52; +0,20]; **50 km −1,13 [−1,51; −0,77]; 100 km −2,02 [−2,45; −1,62]**.
- **Estaciones donde el método es peor que Open-Meteo crudo** (semanal, de 126): M\* 26, B1 21, AHC 25, IDW 30, HGB-S0 del 06 32, PM_VIENTO 20, vecina 50. **Sesgo por estación:** M\* tiene 66 de 126 estaciones con |sesgo| > 0,2 mm/día (AHC 69, IDW 65): el sesgo del sitio sigue (06.2).
- **No hechos:** LOSO de B3, B4 y B5 (opcionales) y B7 multifuente (opcional; AgERA5 no es candidata).

**Lectura (no cambia la regla).** Con la referencia limpia, sin la altitud y con el régimen actual de Open-Meteo (2017–2019), el modelo deja de copiar el error de J01 y pierde casi todo su sesgo: **M\* es el mejor método sin red del día** (8,8 % frente a 9,8 % del coeficiente mensual), con la estación como unidad, y ya no se hunde entre 400 y 800 m. **Frente a la red empata en el día y gana algo en la semana** (−0,34 puntos), pero con la estación como unidad no se puede decir que gane; lejos de la red (≥ 50 km) gana con claridad, porque su error no cambia con la distancia. La media\* es el mejor método (8,6 %), pero su ventaja sobre la media del 06 (−0,37) depende de pocas estaciones: la regla la deja como está. Tres cautelas: (a) **segunda lectura**: el TEST ya se miró en el 06, aunque M\* se eligió sin él; (b) entrenar con 2017–2019 ata el modelo al régimen de Open-Meteo de esos años: si cambia (ciclos del IFS, 08.1), hay que vigilar el sesgo y reentrenar; (c) el margen del 5 % de H61.2 es ancho frente a las diferencias (todo el error ronda el 9 %): la equivalencia era fácil, lo informativo es el «mejor». **La prueba de verdad es el 07.**

### Informativo: candidatos con ventana en el LOSO (post hoc declarado el 2026-12-11)

Petición de Josep tras el cierre, **antes de ver ningún resultado de estos brazos en 2020–2025**; informativo, **no cambia M\* ni la regla**. LOSO r = 0 (127 estaciones, pool limpio) de los opcionales del plan **B3** (B1 + ventana), **B4** (B1 + terreno + ventana) y **B5** (B4 con 2017–2019), y de un brazo nuevo, **B8_VENTANA_2017** (B1 + ventana con 2017–2019: la combinación que faltaba entre B3 y M\*; en la selección no participa). Se comparan con M\* y con el HGB-S0 del 06 con el mismo IC semanal. Sesión de Kaggle desde Actions (`estudio061-kaggle`, `kaggle_session.sh`); celdas en `results/celdas_061_opc.zip`.

Resultado (Kaggle, 4 h; 508 ajustes; misma cohorte de 273.376 días; MAE semanal y Δ frente a M\* con IC95 de bloques):

| Brazo | MAE semanal | Δ frente a M\* | Δ en 2026 | RMSE | Sesgo |
|---|---|---|---|---|---|
| M\* (B1 con 2017–2019) | 8,8 % | — | — | 0,538 | +0,02 |
| **B8** = M\* + ventana | 8,8 % | +0,03 [+0,01; +0,06] | +0,02 [−0,04; +0,08] | 0,540 | +0,02 |
| B3 = B1 + ventana (2004–2019) | 9,2 % | +0,35 [+0,23; +0,46] | +0,50 | 0,543 | +0,10 |
| B5 = B4 con 2017–2019 | 9,6 % | +0,74 [+0,53; +0,96] | +0,77 | 0,564 | +0,02 |
| B4 = B1 + terreno + ventana | 10,2 % | +1,37 [+1,13; +1,62] | +1,55 | 0,581 | +0,11 |

Lectura: **la ventana de 3 y 7 días no aporta nada** (B8 empata con M\* con 12 columnas más, y B3 queda igual que B1); **el terreno empeora también con ventana**. Solo en J04 ayudan el terreno o la ventana (B4 9,1 %, B5 10,2 %, B3 13,9 % frente a 16,2 % de M\*), y en GR10 B5 (11,1 % frente a 13,2 %). M\* se queda como está. Celdas: `results/celdas_061_opc.zip` (SHA256 `0aa8cd3a…8cd86`).

### M\* guardado para el 07 y Baleares

[`modelo/m_estrella.joblib`](modelo/m_estrella.joblib), con su ficha [`modelo/ficha.json`](modelo/ficha.json): HGB (`max_iter` 500, sin parada temprana, `random_state` 0, `learning_rate` 0,03, `max_leaf_nodes` 15) entrenado con las 126 estaciones del pool limpio en 2017–2019 (136.933 días). Entradas, en este orden: `et0_om_mm, tmax_c, tmin_c, shortwave_sum_mj_m2, wind10_mean_ms, wind10_max_ms, rh_mean_pct, rh_max_pct, rh_min_pct, doy_sin, doy_cos, Ra` (Open-Meteo `archive` diario; día del año con periodo 365,25; Ra FAO-56 con la latitud). Salida recortada a ≥ 0. **SHA256 `16f464226f446cf5052281b0f372f8eea3e41ac09e020c81922b593ef4568154`**; scikit-learn 1.9.1. Se aplica sin reentrenar; la media\* usa la IDW de la red de cada región.

**Fuentes:** PM de referencia calculada con datos de **SiAR (Ministerio de Agricultura, Pesca y Alimentación)**; entradas de **Open-Meteo** (Zippenfenig, P., Open-Meteo.com Weather API, doi:10.5281/zenodo.7970649; CC BY 4.0, uso no comercial); terreno relativo de B2 con el **Copernicus DEM GLO-30** («produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved»).

## Post hoc: M\* en Baleares (punto 4 de la regla; pedido por el director el 2026-12-17)

**Post hoc**: los datos de Baleares ya se habían visto (03.2, 03.5, 08); solo propuesta, decide el director. Código: [`baleares.py`](baleares.py) (importa el 08 y, a través de él, el 03.2, el 03.5 y el 05.1). Resultados en [`results/baleares/`](results/baleares/).

- **M\*** sin reentrenar: `modelo/m_estrella.joblib`, SHA256 comprobado (`16f46422…8154`), con las entradas de Open-Meteo del 03.2.
- **M\*-B** (declarado aquí): la misma receta (S0 sin altitud, 2017–2019, hiperparámetros del 06) reentrenada en Baleares en LOSO (9 celdas; las filas de DESARROLLO de la celda HGB-S0 del 03.2 recortadas a 2017–2019, unos 8.450 días por celda).
- **Filas:** las del 08 (19.251 días de 2020–2025; 2.719 semanas) y las del 03.5 (2.664 días de enero–octubre de 2026; 353 semanas). Control: HGB-S0 del 03.2 da 0,433 mm/día.
- **IC:** bloques estación-año (estación-mes en 2026) y bootstrap jerárquico (estaciones con reemplazo y, dentro, sus bloques; 2.000 réplicas).

**Errores, 2020–2025** (entre paréntesis, 2026):

| Método | RMSE diario | Sesgo | MAE semanal |
|---|---|---|---|
| **Media HGB-S0 + IDW (lo que sirve la web)** | **0,377** (0,388) | +0,04 | **7,4 %** (6,1 %) |
| Media M\*-B + IDW | 0,407 (0,420) | +0,02 | 8,6 % (7,1 %) |
| HGB-S0 del 03.2 | 0,433 (0,439) | +0,04 | 7,9 % (6,9 %) |
| IDW | 0,434 (0,457) | +0,05 | 9,1 % (7,5 %) |
| Media M\* + IDW | 0,437 (0,419) | +0,18 | 9,7 % (7,0 %) |
| PM con viento corregido | 0,463 (0,455) | +0,13 | 9,2 % (7,2 %) |
| M\*-B | 0,472 (0,492) | −0,01 | 9,2 % (8,4 %) |
| OM × AHC | 0,483 (0,503) | 0,00 | 9,0 % (8,5 %) |
| **M\* sin reentrenar** | **0,581** (0,507) | **+0,32** | **13,6 %** (8,8 %) |

**Pregunta de la web** (A − B frente a la media HGB-S0 + IDW; IC95 de bloques y jerárquico):

| A | RMSE diario Δ | MAE semanal Δ (puntos) | Lectura |
|---|---|---|---|
| M\*-B | +0,095 [+0,075; +0,113]; jer. [+0,053; +0,133] | +1,8 [+1,0; +2,5]; jer. [+0,1; +3,3] | **peor** |
| Media M\*-B + IDW | +0,031 [+0,019; +0,041]; jer. [+0,003; +0,054] | +1,2 [+0,6; +1,7]; jer. [−0,1; +2,4] | **peor** |
| En 2026 | M\*-B +0,105; media M\*-B + IDW +0,032 (los dos IC > 0) | +2,3 y +1,0 (IC > 0) | peor |

**Respuesta: no.** Ni M\*-B ni su media con la IDW mejoran a lo que sirve hoy; los dos son peores en las dos métricas y en los dos periodos. **Propuesta: la web de Baleares sigue con HGB-S0 + IDW.**

Otras lecturas (informativo):
- **M\* no se traslada a Baleares**: sobreestima +0,32 mm/día y solo gana a Open-Meteo crudo. Es peor que todos los demás métodos, también que OM × AHC (+0,099 [+0,061; +0,135]). En 2026 su sesgo baja a +0,14. Lo aprendido en la península (interior, más continental) no sirve en estaciones costeras e insulares sin recalibrar.
- **M\*-B es peor que HGB-S0** (+0,039 [+0,018; +0,057]; jerárquico cruza 0) y empata con la IDW, OM × AHC y el PM con viento corregido. En Baleares, quitar la altitud y acortar a 2017–2019 no ayuda: con 9 estaciones, la altitud sirve de identificador (IB08 e IB10, como en E4.3 del 08) y 2004–2019 da más datos. Por estación (RMSE), M\*-B gana a HGB-S0 en 3 de 9 (IB04, IB05 e IB06) y pierde en 6 (IB01, IB02, IB03, IB08, IB10 e IB11).
- **M\*-B frente a M\*:** −0,110 [−0,149; −0,068]. Reentrenar en la región es imprescindible.

**Salvedades:** post hoc; 9 estaciones (poca potencia para el jerárquico); M\*-B usa los hiperparámetros del 06, no los elegidos en el 03.2 para HGB-S0.

**Fuentes:** PM de referencia de **SiAR (MAPA)**; entradas de **Open-Meteo** (CC BY 4.0).

## Riesgos

- El test ya se ha mirado: la conclusión fuerte la da el 07.
- La regla de limpieza se fija sabiendo que J01 era rara: por eso J01 sale explícitamente y se declara.
- Con hiperparámetros fijos, B3–B5 (más columnas) pueden estar algo en desventaja.
