# Estudio 03.6 (L25): la ET0 semanal operativa con las latencias reales de SIAR

Estado: **PLAN, criterios congelados** en [`config/thresholds_v3_6.json`](../../config/thresholds_v3_6.json) antes de analizar las capturas de O1. Prompt en [`PROMPT_CHAT.md`](PROMPT_CHAT.md). Se ejecuta cuando O1 cierre (~29 de diciembre de 2026).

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

## Salvedad

O1 mide un mes de invierno. La captura diaria que lo sustituya (servidor) repetirá la medida en verano.
