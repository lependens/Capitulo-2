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

---

## Decisiones de implementación (no fijadas en el JSON; escritas el 2026-12-16, antes de calcular)

1. **E25, TOST.** IC 90 % del *bootstrap* de bloques (el principal de «comun», como el TOST del 03.5), sobre el RMSE diario (el margen está en mm/día). Como solidez, el mismo IC 90 % con la estación como unidad (*bootstrap* y *jackknife*). Diferencia = mezcla − media HGB + IDW: negativa si gana la mezcla.
2. **E25, regla.** Se aplica en cada periodo y en el orden en que está escrita. Si una mezcla es equivalente (primera rama) y a la vez la media gana con IC 95 %, manda la primera rama, pero se dicen las dos cosas. Si los dos periodos no dan la misma rama, se informa cada uno y no se elige.
3. **E26.** C1 y C2 son hipótesis de 2026; en 2020–2025 se calculan las mismas diferencias como descriptivas. «Peso igual» = media de los 9 RMSE por estación. El IC 95 % que cuenta es el de bloques (el prerregistrado); los de estación van al lado. Con k estaciones, *jackknife* con t de k − 1 g. l.
4. **E27.** Diferencia de MAE de la suma semanal sobre las mismas semanas; abril–septiembre = semanas con el jueves en esos meses (como el 08).
5. **E28.** 1 de enero a 31 de octubre de cada año, días de la cohorte. La regla se aplica al conjunto de las 9 estaciones; por estación, descriptivo.
6. **E29, cultivo.** «El de más estación-años» no decide: los seis cultivos tienen los mismos 48 válidos. Se usa el **césped** (único activo los 365 días con Kc constante y el de más riegos al año, así que el que menos depende de un riego suelto), suelo franco-arenoso; los otros cinco y el otro suelo van al CSV.
7. **E29, «ET0 corregida».** HGB-S0, la corrección que tendría la misma finca sin red del día; la media HGB + IDW, al lado. Referencia: ET0 y lluvia de SiAR. El reparto se da como los dos efectos por separado y su interacción.
