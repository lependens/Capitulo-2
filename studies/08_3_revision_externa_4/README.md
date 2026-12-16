# Estudio 08.3: análisis pedidos por la revisión externa 4 (post hoc)

Estado: **PLAN**. Reglas de lectura en [`config/thresholds_v8_3.json`](../../config/thresholds_v8_3.json), fijadas antes de calcular (2026-12-16). Origen: [`articulo/REVISION_EXTERNA_4.md`](../../articulo/REVISION_EXTERNA_4.md), sección 5. Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

**Post hoc y declarado:** no cambia ninguna hipótesis ni ningún veredicto. Solo Baleares, con los datos y las predicciones ya existentes; todo local, sin descargas ni Kaggle.

| | Qué | Cómo se lee |
|---|---|---|
| **E25** | Mezclas sencillas: 0,5 × corrección física + 0,5 × IDW, y 0,5 × coeficiente mensual + 0,5 × IDW, frente a la media HGB + IDW | Si alguna mezcla vale lo mismo que la media (±0,05 mm/día), el artículo dirá que lo que funciona es **combinar una corrección del sesgo con la red**, no HGB en concreto. Si la media gana con solidez, HGB aporta algo. Si no, «sin diferencia concluyente» |
| **E26** | C1 y C2 con peso igual por estación, sin IB08 o IB10, y dejando fuera cada mes o cada año | Cuántas variantes mantienen el resultado; si alguna lo invierte, se dice |
| **E27** | Diferencias semanales pareadas en mm (abril a septiembre) | Descriptivo |
| **E28** | Sesgo de HGB en enero–octubre de cada año frente a 2026 | Si 2026 se sale del rango de los otros años, «el sesgo cambió en 2026»; si no, que no se distingue de la variación normal |
| **E29** | Matriz 2 × 2: ET0 (SiAR o corregida) × lluvia (SiAR u Open-Meteo) | Cuánto error es de la ET0 y cuánto de la lluvia |
| **E31** | Detalles del riego: unidades excluidas, imputación, semanas perdidas, tomate, viña en IB05, filas descartadas | Descriptivo |

E30 (cronología de 2026) y E32 (Zenodo, licencia SIGPAC, línea 101 del README del 08.2) no son cálculos: los resuelven el chat director y el del artículo.

Prioridad: **E25 → E26 → E27 → E31 → E28 → E29**. Plazo: antes de Navidad si se puede; en todo caso, antes del resumen del 12 de marzo.
