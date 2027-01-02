# Estudio 03.6 (L25): la ET0 semanal operativa con las latencias reales de SIAR

Estado: **EJECUTADO (2-1-2027)**. Criterios congelados en [`config/thresholds_v3_6.json`](../../config/thresholds_v3_6.json) antes de analizar las capturas de O1; código escrito el 10-12-2026 sin mirar ninguna latencia y auditado el 27-12 ([`AUDITORIA_PREVIA.md`](AUDITORIA_PREVIA.md)). Ni los criterios ni `run.py` se han tocado al ejecutar. Resultados en [`results/`](results/); resultado de O1 en el [README del 03.5](../03_5_confirmacion_2026/README.md#o1-latencia-de-siar).

## En pocas palabras

- **La semana pasada se da con la media** (0,5 × HGB-S0 + 0,5 × IDW de las estaciones que SIAR ya ha publicado). Con los retrasos reales de SIAR, el lunes por la mañana la media sigue ganando a HGB-S0 solo: **error semanal 7,3 % frente a 7,9 %** (2020–2025; 2026: 6,1 % frente a 6,9 %). En el día a día, el «ayer» tiene un error de unos **0,28 mm/día (≈ 10 %)**.
- **Se calcula el lunes a partir de las 06:00** (hora peninsular). A esa hora ya se llega a lo mismo que con toda la red; esperar a las 08, 10 o 12 no mejora nada.
- **Ayer:** si a esa hora hay menos de la mitad de las estaciones con el dato de ayer, la web usa HGB-S0 para ayer y lo sustituye cuando llegue el dato. En diciembre pasó 1 de cada 5 días.
- **Revisiones:** SIAR corrige algunos datos (sobre todo IB10) unas horas después de publicarlos. Se aplica la regla: la web recalcula la semana cuando SIAR revisa y lo indica. En O1 todas las correcciones llegaron antes de las 06:00 del lunes.

## Resultados

Cifra principal: **MAE de la suma semanal en %** (error absoluto medio de la ET0 de la semana, dividido por la ET0 semanal media de la PM). La ET0 semanal media de la PM es de 20,2 mm en 2020–2025 (2.719 semanas-estación) y de 24,9 mm en 2026 (353). `results/metodos.csv`, `results/pares.csv`.

| Método | 2020–2025 | 2026 (descriptivo) |
|---|---|---|
| HGB-S0 solo (no depende de SIAR) | 7,91 % (1,60 mm/semana) | 6,92 % |
| Media ideal (toda la red, lo de los estudios) | 7,44 % (1,51 mm) | 6,12 % |
| **Media operativa, lunes 06, 08 o 10 h** | **7,28 % (1,47 mm)** | **6,06 %** |
| Media operativa, lunes 12 h | 7,32 % | 6,07 % |
| Monte Carlo (1.000 sorteos), lunes 08 h | 7,42 % (7,40–7,44) | 6,12 % (6,08–6,15) |

### Cómo leer las cifras (para quien no es estadístico)

- **Intervalo de confianza (IC) del 95 %.** Es el margen de duda de una diferencia. Se obtiene repitiendo el cálculo 2.000 veces con las estaciones y los años remezclados al azar (*bootstrap*). Si todo el intervalo queda por debajo de cero, la ventaja no es casualidad.
- **Equivalencia (TOST).** No basta con «no hay diferencia clara»: hay que demostrar que la diferencia es pequeña. Se fija antes un margen (aquí ±5 % de la ET0 semanal, ±1,0 mm) y se comprueba que el intervalo del 90 % cabe entero dentro.
- **Monte Carlo.** En vez de decidir «esta estación llega a tiempo sí o no», se sortea, para cada día simulado, un día real de diciembre de esa estación y se usa lo que pasó ese día. Se repite 1.000 veces. Es la versión más realista.

### H36.1: ¿la media con lo publicado el lunes a las 08 h gana a HGB-S0? **Sí**

Diferencia de MAE semanal, media operativa 08 h − HGB-S0: **−0,63 puntos [IC 95 %: −1,01; −0,24]** (−0,13 mm/semana [−0,21; −0,05]). Todo el intervalo está por debajo de cero: se cumple. En 2026 (descriptivo): −0,86 puntos [−1,34; −0,40]. Con *jackknife* de estación (quitando cada vez una estación evaluada) la diferencia es negativa en los 9 casos (de −0,38 a −0,83 puntos; `results/informativo.json`). En el Monte Carlo, la media operativa gana a HGB-S0 en los 1.000 sorteos, en los dos periodos.

### H36.2: ¿es equivalente a la media con toda la red? **Sí, a todas las horas**

Media operativa 08 h − media ideal: **−0,16 puntos [IC 90 %: −0,24; −0,09]**, muy dentro del margen de ±5 puntos. Lo mismo a las 06, 10 y 12 h. Como la primera hora con H36.2 cumplida son las 06, **la regla fija el cálculo del lunes a las 06:00**. En 2026: −0,06 [−0,18; +0,05].

**Ojo: la media operativa sale algo mejor que la ideal, y eso no es un hallazgo.** Con la regla del 90 % quedan fuera el domingo (ninguna estación llega al 90 % al día siguiente) e IB08 (averiada desde el 10-12). Quitar el domingo cambia el peso de la media en la semana (más HGB-S0, menos IDW), y eso por sí solo da 7,36 %; quitar solo IB08 da 7,45 % (`results/informativo.json`, descomposición post hoc). El Monte Carlo, que usa los días reales en lugar de «sí o no», da 7,42 %: prácticamente la media ideal (7,44 %). La lectura correcta es **«la latencia no estropea la media»**, no «la latencia la mejora».

### Monte Carlo

Con 1.000 sorteos de los días reales de O1, el error semanal a las 08 h va de 7,39 a 7,45 % (2020–2025) y de 6,05 a 6,18 % (2026). Gana a HGB-S0 en todos los sorteos y queda a la altura de la media ideal (mejor que ella en el 92 % de los sorteos en 2020–2025 y en el 57 % en 2026: empate en la práctica). La conclusión no depende de la regla del 90 %.

### 2026 (descriptivo)

Mismo orden que en 2020–2025: HGB-S0 6,92 %, media ideal 6,12 %, media operativa 6,06 %. No es una confirmación independiente de la latencia (la latencia es la misma de diciembre en los dos periodos); confirma que la ventaja de la media sobre HGB-S0 sigue en un año que no se usó para ajustar nada.

### El «ayer» de la actualización diaria (error diario)

- **Regla en vivo (la que aplica la web):** si a las 08 h hay menos del 50 % de las estaciones con el dato de ayer, ayer se da con HGB-S0 y se sustituye cuando llegue el dato. En O1 pasó **6 de 29 días (21 %)**: el 2, el 14 (corte de la sonda, no de SIAR), el 23, el 24, el 27 y el 31 de diciembre. Un día normal hay 8 de 9 estaciones (mediana 89 %; IB08 está averiada).
- **Error diario (Monte Carlo, días reales de O1):** 0,283 mm/día (≈ 9,8 % de la ET0 diaria media) en 2020–2025 y 0,299 mm/día (≈ 8,5 %) en 2026. Como referencia: HGB-S0 solo, 0,315 mm/día (10,9 %) y 0,332 (9,4 %); media ideal, 0,278 (9,7 %) y 0,294 (8,3 %). `results/ayer.csv`, `results/montecarlo_resumen.csv`.
- Con la regla fija del 90 % (la de la simulación semanal), ninguna estación llega al 90 % al día siguiente (máximo 79 %), así que el «ayer» sería siempre HGB-S0 (10,9 %). Por eso la web usa la regla en vivo del 50 %, que es la fijada para el «ayer».

### IB08 (Menorca), informativo

En 2020–2025, IB08 tiene el mayor error con cualquier método: HGB-S0 11,6 %, media ideal 13,4 %, media operativa 12,8 % (2026: 7,2 %, 9,8 % y 8,9 %). En Menorca la media pierde frente a HGB-S0, como ya vieron el 03.5 y el 05.1. IB08 está sin datos en SIAR desde el 10-12 (salvo el 12): es una avería, no un retraso, y la regla la deja fuera de la IDW de las demás. Su efecto en la media de todas es pequeño (7,45 frente a 7,44 %). `results/estaciones.csv`.

### Variante por día de la semana (informativa)

Calculando la disponibilidad solo con los días de O1 del mismo día de la semana (unos 4 por día), el error semanal es 7,28 % (2020–2025) y 6,07 % (2026): igual que la regla principal. Con 4 días por día de la semana no se puede decir más.

## Regla aplicada (`interpretation_rule` del JSON)

1. **H36.1 se cumple → la semana pasada se da con la media operativa**: 0,5 × HGB-S0 + 0,5 × IDW de las estaciones que SIAR ya ha publicado a la hora del cálculo; el día que no haya ninguna, HGB-S0 solo. **Se calcula el lunes a partir de las 06:00** (primera hora con H36.2 cumplida).
2. **Ayer:** si a las 08 h hay menos del 50 % de las estaciones con el dato de ayer, la web usa HGB-S0 para ayer y lo sustituye cuando llegue el dato.
3. **Revisiones:** O1 tiene semanas en las que la primera versión y la última difieren más de un 1 % (IB10: 20 % y 11 %). **Se aplica la regla: el servicio recalcula la semana pasada cuando SIAR revisa y lo indica.** Comprobado además (informativo): todas las revisiones reales de O1 llegaron antes de las 06:00 del lunes (las de IB10, unas 3 horas después del primer valor, hacia las 04:45), así que lo que se ve el lunes a las 06–08 h ya era el valor final en las 32 semanas-estación medidas. Recalcular no cuesta nada (la web rehace la semana en cada ejecución con la última captura) y cubre el caso de que en verano no sea así.
4. Nada de esto cambia los resultados de los estudios anteriores.

**Aplicación en la web:** PR #385 (fase 1b, abierto para que Josep lo revise). La web ya daba la media desde el 11-12; añade el umbral del 50 % para ayer y el aviso de recálculo.

**Qué debe hacer la web, en una línea cada cosa:** semana pasada → media con lo publicado, calculada el lunes desde las 06:00; ayer → media si hay al menos la mitad de las estaciones, si no HGB-S0 hasta que llegue el dato; revisiones → recalcular con la última captura de SIAR y avisar del cambio.

## Comprobado y supuesto

**Comprobado:**
- O1 tiene 29 fechas válidas (del 1 al 31 de diciembre, sin el 15 y el 16, perdidos por el cuelgue de la sonda): cumple los 28 exigidos.
- `run.py` reproduce las cifras de los estudios anteriores con toda la red (media ideal 7,44 % y 6,12 %; HGB-S0 7,91 %), y comprueba que su IDW y su media coinciden con las del 03.2/03.5 (aserciones en el código).
- Los valores 6999 que SIAR manda como «sin dato» en IB02 nunca aparecen en filas completas: no contaminan ni la latencia ni la ET0.
- Tests del repo en verde (638, 18 omitidos).

**Supuesto (no comprobado):**
- Que la latencia de diciembre vale para todo el año. Diciembre tiene Navidad: 3 de los 6 días con retraso general (23, 24 y 31) son festivos o vísperas. En verano puede ser distinta; la captura diaria del servidor (la misma sonda) la repetirá.
- Que los errores de 2020–2025 y 2026 combinados con la latencia de diciembre representan lo que pasará. La simulación aplica las latencias de un mes a seis años de errores.
- Que IB08 vuelva: si sigue averiada, la web de Menorca se apoya en HGB-S0 y en las estaciones de Mallorca, que están lejos.

## Salvedades

- O1 mide un mes de invierno con fiestas; el 14 y el 27 de diciembre también cuentan como «no disponible» por la mañana (corte de la sonda y caída de SIAR).
- Sin los «sin determinar» (auditoría, punto 1), IB02 pasaría a estar disponible con 3 días de retraso; el error semanal cambia de 7,28 a 7,32 %. No cambia la decisión.
- Baleares: 9 estaciones.
- Comprobaciones informativas añadidas al ejecutar (no estaban en el JSON, no deciden nada): [`informativo.py`](informativo.py) → `results/informativo.json` y `results/disponibilidad_o1.csv`.

## Cómo se reproduce

```bash
python3 tools/siar_latency_probe.py analyze          # O1 -> studies/03_5_confirmacion_2026/results/o1/
python3 studies/03_6_semana_operativa/run.py         # 03.6 -> results/ (1.000 sorteos, ~5 s)
python3 studies/03_6_semana_operativa/informativo.py # comprobaciones informativas
```

## Plan (tal como se fijó)


**Código listo (10-12-2026), sin mirar ninguna latencia real.** El 9 de diciembre O1 tenía unos 8 días válidos de los 28 exigidos, así que Josep decidió preparar y esperar:

- [`tools/siar_latency_probe.py`](../../tools/siar_latency_probe.py) `analyze` añade, sin cambiar lo anterior: disponibilidad a las 6, 8, 10 y 12 h de d+k (k = 1…7, columnas `disp_d{k}_{HH}h`), día de la semana, hora de la primera captura completa, primer frente a último valor y el efecto de las revisiones en la suma semanal (regla del 1 %).
- [`run.py`](run.py): regla del 90 % y Monte Carlo (1.000 sorteos), HGB_S0, MEDIA_IDEAL y MEDIA_OPER_T, IC por bootstrap (2020–2025) y 2026 descriptivo, el «ayer» diario y la lectura de H36.1/H36.2 en `results/interpretation.json`. Se niega a correr con menos de 28 días de O1.
- Decisiones de implementación que el JSON no fija (anotadas en `run.py`): los días censurados al final de O1 (`fuera_de_ventana`) no cuentan en la proporción de ese retraso; un día sorteado en el Monte Carlo sirve para las cuatro horas; variante informativa con la disponibilidad del mismo día de la semana.
- Comprobado con O1 sintético: con todo publicado se reproducen las cifras del 05.1 (HGB-S0 7,91 %, media 7,44 % en 2020–2025; media 6,12 % en 2026) y la IDW coincide con la del 03.2/03.5; sin nada publicado, MEDIA_OPER = HGB-S0.

## Por qué

La media HGB-S0 + IDW gana a HGB-S0 en la semana (05.1, 03.5), pero con **toda** la red disponible. El servicio calcula el lunes por la mañana con lo que SIAR **ya ha publicado**. Si a esa hora faltan días o estaciones, la ventaja puede desaparecer. O1 mide a qué hora publica SIAR cada día; este estudio aplica esas latencias a los errores ya conocidos.

## Qué decide

| | Pregunta | Regla |
|---|---|---|
| H36.1 | ¿La media con los datos disponibles el lunes a las 08 h gana a HGB-S0 en la semana? | sí → la semana pasada se da con la media; no → HGB-S0 solo, sin depender de SIAR |
| H36.2 | ¿Y es equivalente a la media con toda la red? | fija la hora del cálculo del lunes |
| «Ayer» | ¿Hay datos de ayer a las 08 h? | si hay menos del 50 % de estaciones, la web usa HGB-S0 para ayer y lo sustituye después |
| Revisiones | ¿SIAR corrige sus datos días después? | si cambian la semana más de un 1 %, el servicio recalcula y lo indica |

## Lo conocido y lo nuevo

- **Conocidos:** los errores de los métodos (03.2, 03.5, 05.1).
- **Nuevo:** la latencia y las revisiones (O1).

Este estudio solo fija **cómo se monta el servicio**. No es un hallazgo sobre qué método es mejor.

## Salvedad (del plan)

O1 mide un mes de invierno. La captura diaria que lo sustituya (servidor) repetirá la medida en verano.
