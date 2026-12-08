# Estudio 03.6 (L25): la ET0 semanal operativa con las latencias reales de SIAR

Estado: **PLAN, criterios congelados** en [`config/thresholds_v3_6.json`](../../config/thresholds_v3_6.json) antes de analizar las capturas de O1. Prompt en [`PROMPT_CHAT.md`](PROMPT_CHAT.md). Se ejecuta cuando O1 cierre (~29 de diciembre de 2026).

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
