# Estudio 08.2: análisis pedidos por la revisión externa 3 (post hoc)

Estado: **PLAN**. Reglas de lectura en [`config/thresholds_v8_2.json`](../../config/thresholds_v8_2.json), fijadas antes de calcular (2026-12-12). Origen: [`articulo/REVISION_EXTERNA_3.md`](../../articulo/REVISION_EXTERNA_3.md), sección 2. Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

**Post hoc y declarado:** no cambia ninguna hipótesis ni ningún veredicto prerregistrado. Solo decide cómo se cuenta cada cosa en el artículo.

| | Qué | Cómo se lee |
|---|---|---|
| **E22** | C2 (media − IDW en 2026, −0,069) con la estación como unidad: bootstrap de estaciones y *jackknife* | Si los dos intervalos quedan por debajo de 0, C2 se cuenta como confirmación sin más. Si no, sigue siendo confirmación prerregistrada (03.5), pero el texto dice «sin confirmar con la estación como unidad», como con H1 y H2 |
| **E23** | ¿Usa la tabla 1a los mismos días en el 01 y en el 08.1 (cohorte común de 19.251)? | Si coinciden, se da pareada con intervalo; si no, se dice |
| **E24** | Error semanal en mm/semana de abril a septiembre y en 2026, por fuente | Descriptivo |
| **E21** | Mover ±1 h el corte del día de Open-Meteo | **Solo si los datos horarios ya están**, sin descargar nada. Si no, queda como limitación declarada |

Sin Kaggle: todo es local y con datos que ya existen. Plazo: antes del envío del resumen (12 de marzo de 2027); mejor, antes de Navidad.
