# Estudio 05: ¿cambia el riego según de dónde saques la ET0? (balance hídrico)

Estado: **EJECUTADO (2026-11-30)**. Criterios en `config/thresholds_v5.json`, **congelados** en el PR #35 antes de calcular nada; datos y código en el PR #37; resultados en este README (sección «Resultados»). No entrena modelos: usa las predicciones guardadas del 03.2 y del 03.3. El cálculo completo tarda menos de un minuto en local.

**En una frase:** Open-Meteo crudo riega un 10–29 % de más; cualquier corrección deja el sesgo entre −0,4 y +6,6 %, y la elección entre correcciones (incluidas las medias del 03.3) mueve el riego menos que la incertidumbre del Kc. Lo que más cambia el riego, después de corregir la ET0, es **de dónde sale la lluvia**.

## Por qué

Los estudios 02–03.2 deciden hipótesis por diferencias de 0,03–0,05 mm/día de RMSE diario. La ET0 media es ~2,9 mm/día, así que eso es un 1–2 %, menos que la incertidumbre de un Kc (10–20 %) o la eficiencia de un riego por goteo. La pregunta que le importa a quien riega no es el RMSE diario, sino **cuánta agua acaba aplicando** y si se equivoca de forma sistemática. En un balance, los errores diarios se compensan en parte y **el sesgo de cada sitio pesa más que el ruido**.

Pregunta: **en una ubicación sin estación SIAR, ¿cuánto se desvía el riego de una temporada según la fuente de ET0 que use el usuario, y compensa el esfuerzo de cada fuente?**

## Fuentes de ET0, por esfuerzo del usuario

| Esfuerzo | Fuente | Qué tiene que hacer |
|---|---|---|
| Nulo | Open-Meteo crudo | Leer la API o una app |
| Bajo | PM de la estación SIAR más cercana | Buscar su estación en SIAR |
| Medio | Open-Meteo + AHC mensual | Bajar Open-Meteo y aplicar 12 coeficientes |
| Medio-alto | IDW de las estaciones SIAR del día | Bajar varias estaciones y calcular pesos |
| Nulo (si se ofrece como servicio) | HGB-S0, HGB-S2 (este proyecto) | Consultar el servicio (S2: además un termohigrómetro) |

## Prueba exploratoria (2026-11-27, no es resultado)

`exploratorio/balance_rapido.py`, salida en `exploratorio/salida_2026-11-27.txt`. F1 del 03.2 (estación no vista), 2020–2025, lluvia SIAR común a todas las fuentes, Kc único y cubeta simple. Desviación del riego total de los 6 años frente a usar la PM SIAR de la propia estación:

| Fuente | Césped: sesgo / error medio por estación / peor | Almendro: sesgo / error medio / peor |
|---|---|---|
| Open-Meteo crudo | +26 % / 26 % / 58 % | +15 % / 16 % / 27 % |
| PM estación más cercana | +3 % / 14 % / 21 % | 0 % / 10 % / 17 % |
| OM + AHC mensual transferido | 0 % / 9 % / 23 % | 0 % / 8 % / 19 % |
| IDW mismo día | +2 % / 11 % / 22 % | +1 % / 9 % / 16 % |
| **HGB-S0 (sin sensor)** | **+2 % / 7 % / 16 %** | **0 % / 6 % / 13 %** |
| HGB-S2 (+T, HR) | +5 % / 9 % / 19 % | +3 % / 6 % / 16 % |
| HGB-L2 (solo sensor) | +8 % / 12 % / 24 % | +7 % / 11 % / 26 % |

Lectura provisional:
- **Open-Meteo crudo es el único error grande**: sobreestima el riego un 15–26 %, hasta un 58 % en la peor estación.
- Entre las fuentes corregidas, **HGB-S0 da el riego más cercano en cada estación** (6–7 % de error medio), aunque en RMSE diario empataba con la IDW. Es decir, su ventaja es de **sesgo local**, que es lo que se acumula.
- El sesgo positivo de S2 (+0,09 mm/día, Parte IV del 03.2) se nota en el balance (+3–5 %).
- Todas las fuentes corregidas quedan dentro de un ±10 % de media, del orden de la incertidumbre del Kc y de la eficiencia del riego.

Salvedades: cubeta y Kc simplificados, sin escorrentía, umbral de riego discreto (un evento más o menos mueve el total), 9 estaciones, reanálisis y no previsión, referencia calculada.

## Diseño (detalle en `config/thresholds_v5.json`, congelado)

- **Cultivos de Baleares:** césped (jardín y golf), almendro, olivo, viña, cítricos y una hortícola de verano. Kc por fases FAO-56 y TAW por tipo de suelo.
- **Lluvia:** la de la propia estación, igual para todas las fuentes (aísla el efecto de la ET0). Variante: lluvia de Open-Meteo, que es lo que tendría el usuario.
- **Balance:** FAO-56 cap. 8 (ec. 85–88), continuo desde el 1 de enero de 2020 con el suelo a capacidad de campo; riego al alcanzar RAW = p × TAW, que devuelve el déficit a 0; sin escorrentía; Ks = 1. Kc por fases (ec. 66) de las tablas 11 y 12, Zr y p de la tabla 22, agua disponible de la tabla 19 (decisiones justificadas en el JSON).
- **Métricas:** riego neto anual corregido por almacenamiento, R = riego + cambio del déficit en el año (= ETc − lluvia efectiva), por estación-año; error relativo e = R_fuente / R_PM − 1, número de riegos y percolación. Unidad válida si le faltan como mucho 36 días en la cohorte: 48 de 54. Bootstrap pareado de las unidades y umbral práctico de 5 puntos.
- **Hipótesis:** B5.1, Open-Meteo crudo riega más de un 10 % de más; B5.2, HGB-S0 es la fuente más fiel por finca; B5.3, entre las fuentes corregidas la diferencia es menor de 5 puntos.
- **Vara de medir:** comparar cada desviación con la incertidumbre del Kc (±10–20 %) y de la eficiencia del riego. Lo que caiga dentro no tiene importancia práctica.
- **Particiones:** F1 y F2 del 03.2; más adelante, previsión (estudio 04) y Andalucía.
- **Fuentes:** las de la tabla de arriba, incluido el combinado HGB-S0 + IDW si se estudia (ver `docs/IDEAS_Y_MEJORAS.md`).

---

# Resultados (ejecución del 2026-11-30)

## Cómo se ejecutó

```
python tools/export_siar_lluvia.py --input-dir <Capitulo-1>/datos_siar_baleares --output data/reference/siar_lluvia_2020_2025.csv   # PR #37
# lluvia de Open-Meteo: Actions → backfill → producto archive_lluvia, 2020-01-01 a 2025-12-31
python studies/05_balance_hidrico/balance.py run    # results/units.csv.gz, ~5 s
python studies/05_balance_hidrico/report.py         # tablas, IC, interpretation.json, figuras, ~20 s
```

- **Fuentes:** las 11 del JSON. Comprobado: `media_fija` del 03.3 = 0,5 × HGB-S0 + 0,5 × IDW del 03.2 (diferencia < 1e-5); HGB-S0 e IDW coinciden entre los dos ficheros; ninguna predicción negativa; dentro de la cohorte no falta ninguna fuente.
- **Lagunas:** los días sin cohorte son días en que la estación no registró (las mismas fechas no tienen lluvia SIAR). Se rellenan por la estación más cercana, con el mismo valor para todas las fuentes. Quedan fuera del principal 6 estación-años: IB02 2024 (45 días) y 2025 (130), IB04 2022 (67), IB05 2022 (38), IB08 2024 (91) e IB10 2025 (89). Con las 54 unidades se informa como sensibilidad.
- **Lluvia de Open-Meteo:** el backfill no la pedía; se añadió el producto `archive_lluvia` (misma API y ubicación, solo `precipitation_sum`). En 2020–2025 da un total anual parecido al de SIAR (362–675 frente a 371–633 mm/año según la estación), pero llueve más días (21 % de días con más de 1 mm frente a 14 %) y la correlación diaria es 0,65.
- **Salidas:** `results/units.csv.gz` (balance por estación-año, cultivo, suelo, lluvia y fuente), `errors_by_unit.csv.gz`, `metrics_summary.csv`, `paired_ci.csv`, `interpretation.json` y `run_manifest.json` (SHA256 de las entradas, semilla, versiones). Figuras en `figures/`.

## Riego de referencia (PM de la estación, lluvia SIAR, F1, 48 unidades, suelo franco-arenoso)

| | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| Riego neto R con la PM (mm/año) | 641 | 552 | 404 | 315 | 398 | 563 |
| Riegos al año | 19 | 10 | 4 | 5 | 5 | 14 |

Con suelo franco-arcilloso el riego anual baja entre 4 y 14 mm y hay menos riegos (más agua por riego).

## Error del riego por fuente (análisis principal)

Error absoluto medio de e (%), F1, lluvia SIAR, suelo franco-arenoso. La incertidumbre del Kc es de ±10–20 %.

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| Open-Meteo crudo | 23,4 | 16,7 | 23,4 | 20,6 | 29,9 | 12,6 |
| PM estación más cercana | 12,4 | 10,8 | 13,3 | 11,5 | 14,4 | 8,4 |
| OM + AHC mensual | 9,5 | 7,9 | 11,2 | 8,9 | 10,9 | 7,5 |
| IDW mismo día | 10,9 | 9,9 | 11,9 | 9,8 | 12,3 | 6,9 |
| **HGB-S0** | 7,8 | 6,9 | 9,1 | 8,4 | 9,1 | 6,3 |
| HGB-S2 | 8,8 | 8,5 | 9,6 | 7,4 | 9,9 | 6,9 |
| HGB-L2 (solo sensor) | 13,5 | 11,9 | 12,2 | 12,5 | 13,6 | 9,6 |
| media S0 (B5.4) | 8,2 | 7,6 | 9,4 | 7,8 | 8,9 | 5,7 |
| media S2 (B5.4) | 9,2 | 8,4 | 9,0 | 6,7 | 11,3 | 6,0 |
| residuo_IDW (B5.4) | 7,1 | 6,4 | 7,3 | 7,4 | 9,4 | 5,7 |

Sesgo medio de e (%), mismo caso:

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| Open-Meteo crudo | +23,3 | +15,8 | +22,8 | +18,2 | +29,2 | +10,2 |
| PM estación más cercana | +3,2 | +3,6 | +1,2 | +2,2 | +2,4 | +2,4 |
| OM + AHC mensual | +1,7 | +0,3 | +0,2 | -0,3 | +1,5 | +0,6 |
| IDW mismo día | +3,6 | +4,1 | +2,5 | -0,1 | +3,2 | +2,4 |
| **HGB-S0** | +2,2 | +2,2 | +1,2 | +1,6 | +2,5 | +1,5 |
| HGB-S2 | +4,2 | +5,0 | +5,2 | +3,3 | +5,3 | +3,7 |
| HGB-L2 (solo sensor) | +8,0 | +6,5 | +7,5 | +7,3 | +7,5 | +5,5 |
| media S0 (B5.4) | +3,4 | +3,0 | +2,3 | +1,5 | +1,2 | +1,5 |
| media S2 (B5.4) | +4,5 | +4,8 | +3,2 | +1,7 | +4,5 | +2,7 |
| residuo_IDW (B5.4) | +0,6 | +1,3 | -1,7 | +0,3 | +0,7 | +0,1 |

![Error absoluto medio por fuente y cultivo](figures/error_riego_por_fuente_y_cultivo.png)

![Sesgo por fuente y cultivo](figures/sesgo_riego_por_fuente_y_cultivo.png)

![Desviación por estación](figures/error_riego_por_estacion.png)

## Hipótesis

**B5.1, Open-Meteo crudo riega más de un 10 % de más: NO se cumple (11 de 12).** Se exigía sesgo > +10 % con IC95 > +5 % en todas las combinaciones de cultivo y suelo. Falla solo el tomate en suelo franco-arcilloso, con +9,996 %: se queda a 0,004 puntos del umbral.

| Suelo | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| franco-arenoso | +23,3 [19,6; 27,3] | +15,8 [12,0; 19,4] | +22,8 [18,4; 27,2] | +18,2 [12,2; 24,0] | +29,2 [23,0; 35,8] | +10,2 [6,8; 13,2] |
| franco-arcilloso | +23,4 [19,5; 27,0] | +15,3 [11,6; 19,0] | +23,4 [17,0; 29,7] | +17,7 [11,3; 24,0] | +28,7 [23,4; 34,2] | **+10,0 [7,1; 12,5]** |

**B5.2, HGB-S0 es la fuente más fiel por finca: NO se cumple (3 de 6; hacían falta 4).** HGB-S0 tiene menos error que la IDW y que la estación más cercana en los seis cultivos, pero con IC95 por debajo de 0 en las dos comparaciones solo en césped, almendro y cítricos. Ninguna diferencia llega a 5 puntos.

| Cultivo (franco-arenoso) | HGB-S0 − IDW | HGB-S0 − vecina | Cumple |
|---|---|---|---|
| Césped | -3,0 [-5,0; -0,9] | -4,5 [-6,6; -2,5] | sí |
| Almendro | -2,9 [-5,4; -0,4] | -3,9 [-6,8; -1,0] | sí |
| Olivo | -2,8 [-5,8; +0,3] | -4,2 [-7,5; -0,9] | no |
| Viña | -1,4 [-5,0; +2,3] | -3,1 [-7,1; +0,9] | no |
| Cítricos | -3,2 [-5,8; -0,6] | -5,3 [-8,2; -2,0] | sí |
| Tomate | -0,6 [-2,5; +1,4] | -2,1 [-4,3; +0,1] | no |

**B5.3, entre las fuentes corregidas la diferencia es menor de 5 puntos: NO se cumple (9 de 12).** La fuente que se aleja es siempre la **PM de la estación más cercana**. Supera los 5 puntos en el olivo arcilloso (10,4), en la viña arcillosa (5,3) y en los cítricos arenosos (5,3). Entre OM + AHC, IDW, HGB-S0 y HGB-S2 la distancia es menor de 5 puntos en todos los casos.

| Cultivo | franco-arenoso: mejor / distancia del peor | franco-arcilloso: mejor / distancia del peor |
|---|---|---|
| Césped | HGB-S0 7,8 % / 4,5 (PM estación más cercana) | HGB-S0 7,5 % / 4,0 (PM estación más cercana) |
| Almendro | HGB-S0 7,0 % / 3,9 (PM estación más cercana) | HGB-S0 6,9 % / 2,6 (PM estación más cercana) |
| Olivo | HGB-S0 9,1 % / 4,2 (PM estación más cercana) | HGB-S0 10,2 % / **10,4** (PM estación más cercana) |
| Viña | HGB-S2 7,4 % / 4,0 (PM estación más cercana) | HGB-S0 8,1 % / **5,3** (PM estación más cercana) |
| Cítricos | HGB-S0 9,1 % / **5,3** (PM estación más cercana) | HGB-S0 8,7 % / 4,6 (PM estación más cercana) |
| Tomate | HGB-S0 6,3 % / 2,1 (PM estación más cercana) | HGB-S0 5,8 % / 1,9 (PM estación más cercana) |

**B5.4 (informativo): las medias del 03.3 no cambian el riego.** La media S0 y `residuo_IDW` quedan a menos de 2,1 puntos de HGB-S0 en todos los cultivos y suelos, y todos los IC95 incluyen el 0. Respuesta a la pregunta clave: **la mejora de RMSE de la media (−0,056 mm/día) no se nota en litros; queda muy por dentro de la incertidumbre del Kc.** `residuo_IDW`, casi sin sesgo global, tiene el sesgo de riego más bajo (−1,7 a +1,3 %), pero su error por finca es igual al de HGB-S0.

| Cultivo | media S0 − HGB-S0 (arenoso) | residuo_IDW − HGB-S0 (arenoso) | media S0 − HGB-S0 (arcilloso) | residuo_IDW − HGB-S0 (arcilloso) |
|---|---|---|---|---|
| Césped | +0,3 [-1,0; +1,6] | -0,7 [-2,5; +0,9] | -0,0 [-1,5; +1,5] | -0,8 [-2,4; +0,8] |
| Almendro | +0,6 [-1,2; +2,5] | -0,6 [-2,5; +1,1] | -0,2 [-2,3; +1,6] | +0,5 [-1,2; +2,2] |
| Olivo | +0,3 [-2,2; +2,9] | -1,9 [-4,9; +1,5] | +2,1 [-0,3; +5,2] | -0,2 [-4,4; +4,0] |
| Viña | -0,5 [-3,0; +1,8] | -1,0 [-4,1; +2,0] | +0,8 [-1,7; +3,4] | -0,3 [-3,9; +3,0] |
| Cítricos | -0,2 [-2,1; +1,8] | +0,3 [-2,7; +3,3] | +0,3 [-1,8; +2,3] | +1,4 [-1,9; +4,5] |
| Tomate | -0,7 [-1,9; +0,5] | -0,6 [-2,0; +0,6] | -0,2 [-1,3; +1,0] | -0,8 [-1,9; +0,5] |

## Regla de interpretación (literal)

`interpretation.json` → B5.1 = no, B5.2 = no, B5.3 = no. La regla dice: **«Si B5.1 no se cumple, el argumento del riego de más no se sostiene y se dice así».**

Lectura de los números (no cambia el veredicto): el argumento cae por una combinación de 12 y por 0,004 puntos. En las otras 11, Open-Meteo crudo riega un 15–29 % de más, salvo el tomate arenoso (+10,2 %), y todos los IC95 están por encima de +5 %. El tomate es el cultivo con menos margen porque se riega en verano, cuando el sesgo relativo de Open-Meteo es menor (su error viene del viento y del rango diurno). El umbral de «todas las combinaciones» lo fijé yo al congelar, antes de calcular. Con la redacción original («por cultivo y suelo», sin regla de agregación), el resultado sería 11 de 12.

## Variantes informativas

**F2 (fuera Ibiza y fuera Menorca, 17 unidades), error absoluto medio (%), franco-arenoso:**

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| Open-Meteo crudo | 24,7 | 14,9 | 24,6 | 23,9 | 31,1 | 14,2 |
| PM estación más cercana | 16,6 | 13,1 | 15,0 | 20,4 | 19,5 | 12,2 |
| OM + AHC mensual | 13,6 | 10,9 | 15,8 | 14,7 | 15,9 | 12,0 |
| IDW mismo día | 13,1 | 9,8 | 8,9 | 11,5 | 13,8 | 8,6 |
| **HGB-S0** | 9,9 | 7,6 | 7,6 | 14,6 | 11,5 | 8,6 |
| HGB-S2 | 8,6 | 5,8 | 6,2 | 10,7 | 10,5 | 6,8 |
| media S0 (B5.4) | 11,0 | 8,9 | 9,4 | 11,9 | 12,2 | 8,8 |
| residuo_IDW (B5.4) | 10,0 | 7,9 | 8,9 | 13,2 | 13,4 | 9,4 |

Lejos de la red, la estación más cercana y el AHC transferido empeoran, como en el RMSE del 03.2. Los modelos aguantan mejor, sobre todo HGB-S2. En la viña, HGB-S0 sube a 14,6 %. «Fuera Mallorca» (solo 3 estaciones de entrenamiento) se informa aparte en `metrics_summary.csv`.

**Lluvia de Open-Meteo en todas las fuentes, también en la referencia (48 unidades):** las conclusiones no cambian. Open-Meteo crudo da +10,5 a +37,9 % y cumple B5.1 en las 12 combinaciones. Las fuentes corregidas quedan en 6–22 % de error absoluto medio; el máximo es el de la estación más cercana en el olivo arcilloso. El riego de referencia baja 28–50 mm/año porque llueve más días.

**Lo que le pasaría al usuario: su ET0 con la lluvia de Open-Meteo, frente a la PM con la lluvia SIAR.** Sesgo medio de e (%), franco-arenoso:

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| Open-Meteo crudo | +16,0 | +5,2 | +11,9 | +5,1 | +16,6 | +4,9 |
| PM estación más cercana | -5,1 | -6,3 | -10,2 | -6,3 | -9,3 | -3,4 |
| OM + AHC mensual | -7,0 | -7,5 | -12,2 | -7,1 | -9,7 | -4,5 |
| IDW mismo día | -5,1 | -5,9 | -10,6 | -7,4 | -10,2 | -2,9 |
| **HGB-S0** | -6,1 | -7,5 | -9,5 | -6,6 | -7,7 | -3,5 |
| HGB-S2 | -3,6 | -6,0 | -8,1 | -6,5 | -7,7 | -2,2 |
| media S0 (B5.4) | -6,0 | -6,4 | -11,6 | -7,1 | -10,1 | -3,2 |
| residuo_IDW (B5.4) | -7,5 | -8,0 | -13,2 | -9,0 | -11,2 | -5,0 |

Este es el resultado más útil para el servicio. **Con la lluvia de Open-Meteo, todas las fuentes corregidas riegan un 2–12 % de menos** (las medias y `residuo_IDW`, hasta un 13 %). La lluvia de Open-Meteo cae repartida en más días con poca cantidad, y en el balance casi toda cuenta como útil. Open-Meteo crudo queda en +5 a +17 % porque sus dos errores se compensan en parte: ET0 de más y lluvia útil de más. Con la lluvia de Open-Meteo, HGB-S0 sigue teniendo menos error por finca que la IDW (7–15 % frente a 9–19 %), pero el error de la lluvia ya pesa tanto como el de la ET0.

**Riego sin corregir por almacenamiento (I) en lugar de R:** cifras casi iguales (diferencias menores de 2,5 puntos) y B5.1 se cumple (12 de 12). **Las 54 unidades:** B5.2 se cumple (4 de 6) y B5.1 falla en el tomate con los dos suelos (+9,9 %). Las hipótesis en cada variante están en `interpretation.json`, solo como información.

## Lectura

1. **Corregir Open-Meteo es lo que importa.** Sin corregir se riega un 10–29 % de más de media y hasta un 57 % en la peor estación (IB08, cítricos), por encima de la incertidumbre del Kc. Cualquier corrección deja el sesgo entre −0,4 y +4,8 %. La excepción es HGB-S2, que llega a +6,6 % por el sesgo positivo del sensor ya visto en el 03.2.
2. **Entre correcciones, las diferencias en riego caben en la incertidumbre del Kc.** El error absoluto medio es de 6–14 % en suelo franco-arenoso y de 6–21 % en el arcilloso. HGB-S0 es la fuente corregida con menos error en 11 de 12 casos, pero su ventaja sobre la IDW (0,6–3,2 puntos en el franco-arenoso) solo es significativa en tres cultivos y nunca llega a 5 puntos. La excepción es la **PM de la estación más cercana**, la más usada (app SiAR): es la peor corrección en todos los casos y en el olivo arcilloso se aleja 10 puntos de la mejor.
3. **Las medias del 03.3 no cambian el riego** (B5.4). Para el servicio, la media o HGB-S0 dan el mismo riego. Lo que decida el 03.5 sobre la media afecta al RMSE diario, no al agua.
4. **Lo que hay que mejorar ahora es la lluvia, no la ET0.** Con la lluvia de Open-Meteo, las fuentes corregidas pasan de regar un poco de más a regar de menos (−2 a −12 %), y su error por finca crece (HGB-S0: 7–15 % frente a 6–9 %). Un servicio de riego necesita lluvia observada: la de SIAR cerca de la red o la de radar de AEMET (L18).
5. **El error por finca es mayor que el medio.** En IB08 (Menorca) y en IB11 (sur de Ibiza), las fuentes corregidas se desvían entre −21 y +27 % en el total de 2020–2025 (figura por estación). Ahí la red está lejos y el sesgo local no se corrige: es el argumento para Andalucía (L4).

## Salvedades de la ejecución

- **Necesidades netas, no riego real.** Plena dotación (Ks = 1) y eficiencia 1. En olivo, almendro y viña, el riego real en Baleares suele ser deficitario o de apoyo.
- **Kc tabulados de FAO-56**, sin ajuste climático ni local; Zr y p fijos. El riego por umbral es discreto: con 4–5 riegos al año (olivo, viña, cítricos), un riego más o menos mueve mucho e. R corrige el efecto del cambio de año, pero no el reparto de la percolación dentro del año. Por eso la variabilidad es mayor en esos cultivos y en el suelo arcilloso (RAW mayor).
- **Referencia calculada** (PM_FAO56_V1), 9 estaciones, 6 años, F1 optimista. Reanálisis, no previsión.
- **Decisiones propias al congelar**, antes de calcular: agregación de B5.1 (todas las combinaciones), métrica R, unidad válida y balance continuo. Todas están en el JSON con su motivo.
- La lluvia de Open-Meteo se descargó para este estudio. Licencia: CC BY 4.0, uso no comercial de la API.
