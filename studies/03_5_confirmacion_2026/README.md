# Estudio 03.5: confirmación en 2026 de la media modelo + red, y comprobaciones para el servicio

Estado: **PLAN**, criterios congelados en `config/thresholds_v3_5.json` al fusionar el PR que los crea (2026-11-30), **antes de exportar ni mirar ningún dato de 2026**. La ejecución se hará en un chat aparte con `PROMPT_CHAT.md`.

## Por qué

Los estudios 03.2, 03.3 y 03.1.2 coinciden: meter la red SIAR como *input* de un modelo no funciona, pero **promediar** el modelo con la IDW de la red del mismo día sí. Las cifras de F1 (estación no vista):

| Media simple con la IDW del día | RMSE | Frente al modelo solo | Origen |
|---|---|---|---|
| HGB-S0 + IDW (sin sensor) | 0,377 | −0,056 | 03.2, recalculada en el 03.3 |
| HGB-S2 + IDW (termohigrómetro) | 0,358 | −0,038 | 03.2 |
| Valiantzas + IDW (termohigrómetro sin Open-Meteo) | 0,410 | −0,108 | 03.1.2 |

Todas son ***post hoc***: se vieron sobre el mismo TEST 2020–2025 con el que se eligieron. El único indicio independiente es que la validación interna del 03.3 eligió w = 0,5 sin ver TEST. Antes de llevarlas al servicio o a un artículo hay que confirmarlas en datos que nadie haya mirado. **2026 cumple esa condición**: ningún estudio ha usado la SIAR ni Open-Meteo de 2026.

Además hay tres preguntas operativas que deciden si el servicio puede funcionar, y que salen baratas en el mismo estudio:
- **O1.** ¿A qué hora publica SIAR el dato del día? El riego no necesita la ET0 de hoy, sino la acumulada hasta ayer más la previsión. Si el dato de ayer está a primera hora, la media sirve.
- **O2.** `archive` llega con ~5 días de retraso. Para «ayer», el servicio tendría que aplicar HGB-S0, entrenado con reanálisis, a datos recientes de Open-Meteo. ¿Cuánto se pierde?
- **O3.** ¿Y si solo hay la red del día anterior?

## Diseño (detalle en el JSON)

- **Periodo de confirmación:** 2026-01-01 a 2026-10-31, fijado de antemano.
- **Modelos:** los mismos de los estudios previos, **entrenados solo con 2004–2019** y con sus hiperparámetros guardados. No se reentrena ni se ajusta nada para 2026. Como las celdas guardan parámetros y no el modelo, se reajustan y **se comprueba antes que reproducen exactamente las predicciones de 2020–2025**.
- **Referencia 2026:** PM_FAO56_V1 exportada de Capitulo-1 con el mismo código. Control previo: el procedimiento debe reproducir la referencia de 2025 que ya está en el repo.
- **Particiones:** F1 (principal) y F2 (informativo), las mismas del 03.2.
- **Bootstrap:** bloques estación-mes (90), 2.000 réplicas, semilla 20261126. Umbral práctico 0,05.

### Hipótesis

| | Comparación (F1) | Se cumple si |
|---|---|---|
| **C1** | media HGB-S0 + IDW frente a HGB-S0 | IC 95 % < 0 |
| **C2** | media HGB-S0 + IDW frente a la IDW | IC 95 % < 0 |
| **C3** | media HGB-S2 + IDW frente a HGB-S2 | IC 95 % < 0 |
| C4 | estabilidad: RMSE 2026 de HGB-S0 e IDW frente a 2020–2025 | informativo (aviso si cambian más de 0,10) |

### Regla de interpretación (fijada antes)

1. **C1 y C2 se cumplen:** la media queda **confirmada** como método cerca de la red y pasa a brazo principal en Andalucía. Si además los dos Δ ≤ −0,05, «con interés práctico».
2. **Solo una:** confirmación parcial; no se adopta sin Andalucía.
3. **Ninguna:** el 0,377 fue un efecto del periodo; el servicio sigue con HGB-S0 lejos de la red y la IDW cerca.

C3 decide lo mismo para el usuario con termohigrómetro. O1–O3 no dan veredicto: fijan cómo se monta el servicio.

## Ejecución

| Paso | Qué | Quién |
|---|---|---|
| 1 | Exportar la SIAR 2026 (PM_FAO56_V1 e inputs) de Capitulo-1, con el control de 2025 | chat + Josep (servidor) |
| 2 | Descargar Open-Meteo `archive` 2026 y el producto «reciente» de O2 (`historical_forecast` o *previous runs*) | chat, con el `backfill` del repo |
| 3 | Reajustar los modelos y comprobar que reproducen 2020–2025 | chat, local (HGB: minutos) |
| 4 | Predecir 2026, informe, `interpretation.json` | chat |
| 5 | O1 con las capturas de SIAR Sync del servidor | chat + Josep |
| 6 | Cierre según `docs/COMO_ACTUALIZAR.md` | chat |

**No necesita Kaggle**: no hay ANN y todos los modelos son HGB.

## Riesgos y salvedades

- Diez meses y 9 estaciones: menos potencia que 2020–2025. Si la media no se confirma por falta de potencia (IC que cruza 0 con Δ negativo), se dice así; no se amplía el periodo después de ver resultados.
- Si la SIAR 2026 no se puede calcular igual que la de V1, el estudio se para: comparar contra otra referencia no confirmaría nada.
- 2026 puede ser un año atípico (C4 lo vigila).
- Referencia calculada; API de Open-Meteo no comercial.
