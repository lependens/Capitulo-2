# Estudio 08.1: robustez 2 para la comunicación (post hoc declarado)

Estado: **PLAN**. Criterios en [`config/thresholds_v8_1.json`](../../config/thresholds_v8_1.json), con la lista cerrada antes de ejecutar. Responde a la revisión externa 2 (E9, E11, E12, E16–E20). Prompt en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

| Id | Qué |
|---|---|
| E9 | *Jackknife* de 2026 (H1, H2, HGB − IDW) e IC del MAE semanal de abril–septiembre por fuente |
| E11 | Comparadores sin red del día: IDW de los coeficientes mensuales y regresión mensual con término independiente |
| E12 | Sesgo por año y estación, con los cambios de ciclo del IFS marcados (solo descriptivo) |
| E16 | Comparador físico (PM con el viento corregido) completo: por estación, 2026, abril–septiembre y riego |
| E17 | IC por estación de Media − HGB |
| E18 | Ridge en 2026 y en abril–septiembre |
| E19 | *Skill* semanal frente a la climatología |
| E20 | Distancias a la estación de entrenamiento más cercana |

Todo en local y con resultados ya guardados (03.2, 03.3, 03.5, 05, 05.1, 08), salvo E11 (dos comparadores lineales) y E16 en el riego. Se publican todos.
