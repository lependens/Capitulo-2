# Estudio 05.1: lluvia corregida, Kc dual y error semanal

Estado: **PLAN**. Hipótesis, métodos y regla congelados en `config/thresholds_v5_1.json` (2026-12-01). La tabla de Kc dual la completa el chat de ejecución desde FAO-56 y se aprueba antes de calcular. Prompt en `PROMPT_CHAT.md`. Sin Kaggle: minutos en local.

## Por qué

El estudio 05 dejó dos cosas:
1. Corregida la ET0, **lo que más mueve el riego es la lluvia**: con la de Open-Meteo, todas las fuentes corregidas riegan un 2–12 % de menos, porque Open-Meteo reparte la lluvia en más días con poca cantidad.
2. Pero el 05 usa un **Kc único**, que cuenta casi toda la lluvia pequeña como útil. En la realidad gran parte se evapora del suelo. Con **Kc dual** (FAO-56 cap. 7) ese efecto podría ser menor.

Y falta la cifra de precisión que importa para regar: **el error de la ET0 semanal**, no la diaria.

## Qué se hace

| Bloque | Qué | Hipótesis |
|---|---|---|
| **Lluvia** | Corregir la lluvia de Open-Meteo con la de SIAR en estación no vista: umbral de días de lluvia y **mapeo de cuantiles mensual** (principal), más la IDW de la lluvia SIAR | L1: el mapeo reduce el error de riego en ≥ 3 puntos en 4 de 6 cultivos |
| **Kc dual** | Repetir el 05 con Kcb + Ke (evaporación del suelo) | L2: la diferencia entre lluvia de Open-Meteo y de SIAR se reduce a la mitad |
| **Error semanal** | Sumas de 7 días y mensuales de todas las fuentes de ET0, 2020–2025 y 2026 | descriptivo: es la cifra de precisión del servicio |

La regla (JSON) dice qué adopta el servicio en cada caso.
