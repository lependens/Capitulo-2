# Estudio 08: robustez para la comunicación (post hoc declarado)

Estado: **PLAN**. Criterios en [`config/thresholds_v8.json`](../../config/thresholds_v8.json), fijados antes de ejecutar estos análisis, aunque sobre datos de Baleares ya vistos. Responde a E2, E3 y E4 de [`articulo/REVISION_EXTERNA_1.md`](../../articulo/REVISION_EXTERNA_1.md). Prompt en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

**Por qué es un estudio aparte** y no un añadido a 03.2, 03.3, 05 y 05.1: esos estudios están cerrados con sus veredictos. Mezclar en ellos análisis posteriores difuminaría qué estaba prerregistrado y qué no. Aquí todo queda marcado como post hoc, con la lista de análisis fijada antes de calcularlos, y se publica todo, salga como salga.

| Id | Qué | Cómo se usa |
|---|---|---|
| E2 | IC por estación (bootstrap por conglomerados, *jackknife* y signo en 9 estaciones) para H1, H2, HGB − IDW y HGB − Ridge | Sensibilidad en la comunicación |
| E3 | HGB-S0 entrenado solo con 2017–2019 (modelo homogéneo de `best_match`) | Limitación o hallazgo; para la revista, el I2 del 06 con 127 estaciones |
| E4 | Ridge semanal; abril–septiembre y estación del año; sin altitud por estación; peor finca (p90); descomposición del error; IC de la tabla 3; comparador PM con viento corregido | Informe técnico; en la comunicación, los que pide el revisor |

Pequeño: se ejecuta en local. El único cálculo de modelos nuevo es E3 (9 ajustes de HGB) y la PM con viento corregido.
