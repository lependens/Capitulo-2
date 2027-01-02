# Estudio 03.5: confirmación en 2026 de la media modelo + red, y comprobaciones para el servicio

Estado: **EJECUTADO** (PR #36 datos, #38 reajuste y cálculo, #39 sonda O1; cierre en el PR que añade este informe). Criterios congelados en `config/thresholds_v3_5.json` (2026-11-30) **antes de exportar ni mirar ningún dato de 2026**. **O1 cerrado el 2-1-2027** (29 días válidos; ver «O1») y aplicado en el [03.6](../03_6_semana_operativa/README.md).

**Resultado en una frase:** la media HGB-S0 + IDW queda **CONFIRMADA en 2026 con interés práctico** (C1 −0,052 y C2 −0,069 mm/día, los dos IC 95 % por debajo de 0); con termohigrómetro (C3) también se confirma, pero la mejora es pequeña (−0,026). Para el servicio: con la Open-Meteo del mismo día se pierde poco (O2 +0,023), pero con la red de ayer la media deja de servir (O3 +0,139).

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
| 5 | O1 con las capturas de SIAR Sync del servidor → **cambiado**: consulta propia cada hora (ver «O1») | chat + Josep |
| 6 | Cierre según `docs/COMO_ACTUALIZAR.md` | chat |

**No necesita Kaggle**: no hay ANN y todos los modelos son HGB.

## Riesgos y salvedades

- Diez meses y 9 estaciones: menos potencia que 2020–2025. Si la media no se confirma por falta de potencia (IC que cruza 0 con Δ negativo), se dice así; no se amplía el periodo después de ver resultados.
- Si la SIAR 2026 no se puede calcular igual que la de V1, el estudio se para: comparar contra otra referencia no confirmaría nada.
- 2026 puede ser un año atípico (C4 lo vigila).
- Referencia calculada; API de Open-Meteo no comercial.

---

# Resultados

Todo lo de esta parte sale de `results/` (`run.py` reajusta, `report.py` calcula; los dos importan el código de los estudios 03.1, 03.2 y 03.3 sin copiarlo). Primero lo **planificado** (lo que decide el veredicto, con la regla aplicada tal cual); después lo **post hoc** (mirado al ver los datos, sin valor de confirmación).

## Qué se hizo y cómo se comprobó

| Paso | Resultado | Control |
|---|---|---|
| Referencia SIAR 2026 | 2.736 filas (9 estaciones, 1-1 a 31-10), `data/reference/reference_2026.csv` con manifiesto y SHA256 | El mismo procedimiento reproduce la referencia de 2025 (diferencia máxima 1,8·10⁻¹⁵ mm/día, mismo `quality_status`) y la de 2020–2025 (2,7·10⁻¹⁵); umbral 0,005. `results/control_referencia_*.json` |
| Open-Meteo 2026 | `archive` y `historical_forecast` (producto de O2 elegido antes de calcular: `O2_PRODUCTO.md`) | Las 72.324 filas de 2004–2025 de `archive` quedan idénticas byte a byte |
| Reajuste de los HGB | 126 celdas (S0, S2, Valiantzas S y los anidados de la IDW de residuos; F1 y F2), entrenadas solo con 2004–2019 y los hiperparámetros guardados | Cada celda reproduce sus predicciones de 2020–2025: diferencia máxima **0,0** en 794.286 predicciones (umbral 10⁻⁶). `results/refit_check.csv` |
| Cohorte F1 2026 | **2.664 filas** de las 2.736: fuera las que no tienen PM o sensor válidos (IB10 43, IB11 12, IB03 11, IB04 4, IB05 1, IB06 1). Ningún día se queda sin red, sin `historical_forecast` ni sin red del día anterior | Misma definición que el `common_core` de 2020–2025 (reproduce sus 19.251 filas). `results/run_manifest.json` |
| IDW 2026 | Potencia 2, estaciones de entrenamiento con PM válida ese día | Coincide con `pm_nearest_and_idw` del 03.2 y nunca usa la estación evaluada (tests) |

Tests: `tests/test_estudio_03_5.py` y `tests/test_siar_latency_probe.py`, dentro de `PYTHONPATH=src python3 -m unittest discover -s tests`.

## Planificado

### Hipótesis (F1, bootstrap por bloques estación-mes, 90 bloques, 2.000 réplicas, semilla 20261126)

| | Comparación | RMSE A | RMSE B | Δ (A − B) | IC 95 % | ¿Se cumple? |
|---|---|---|---|---|---|---|
| **C1** | media HGB-S0 + IDW frente a HGB-S0 | 0,388 | 0,439 | **−0,052** | [−0,072; −0,032] | **sí** |
| **C2** | media HGB-S0 + IDW frente a la IDW del día | 0,388 | 0,457 | **−0,069** | [−0,093; −0,046] | **sí** |
| **C3** | media HGB-S2 + IDW frente a HGB-S2 | 0,362 | 0,388 | **−0,026** | [−0,046; −0,006] | **sí** (pequeña) |
| C4 | HGB-S0: 0,439 en 2026 frente a 0,433; IDW: 0,457 frente a 0,434 | | | +0,006 y +0,023 | | sin aviso (límite 0,10) |

![Hipótesis](figures/01_hipotesis_F1_2026.png)

### Regla aplicada (literal, `results/interpretation.json`)

- **Caso 1: C1 y C2 se cumplen** → la media HGB-S0 + IDW queda **CONFIRMADA** como método cerca de la red y pasa a brazo principal prerregistrado en Andalucía (L4). Los dos Δ son ≤ −0,05 → **«con interés práctico»**. Salvedad honesta: C1 pasa ese umbral por 0,002 y su IC llega a −0,032; el interés práctico se apoya sobre todo en C2.
- **C3 se cumple** → lo mismo para el usuario con termohigrómetro: la media HGB-S2 + IDW se confirma, pero la mejora sobre HGB-S2 solo (−0,026) está por debajo del umbral práctico de 0,05.
- **C4**: 2026 no es un año atípico para estos métodos; los RMSE quedan a menos de 0,03 de 2020–2025.

![2026 frente a 2020–2025](figures/03_2026_frente_a_2020_2025.png)

La media confirmada da 0,388 en 2026 frente a 0,377 en 2020–2025: la ganancia se mantiene casi entera (−0,052 frente a −0,056).

### F2 (informativo, prerregistrado)

| Partición | media S0 − HGB-S0 | media S0 − IDW | media S2 − HGB-S2 |
|---|---|---|---|
| Fuera Ibiza (596) | −0,045 [−0,075; −0,010] | −0,095 [−0,132; −0,061] | −0,023 [−0,064; +0,018] |
| Fuera Menorca (304) | **+0,054** [+0,023; +0,083] | −0,152 [−0,185; −0,117] | **+0,096** [+0,072; +0,115] |
| Fuera Mallorca, informativo (1.764) | −0,069 [−0,095; −0,043] | −0,017 [−0,048; +0,012] | −0,044 [−0,065; −0,024] |

Fuera de Menorca la media pierde frente al modelo: la única estación de Menorca (IB08) queda a 93 km de la red de entrenamiento y su IDW es mala (0,591). Es lo mismo que ya se vio en 2020–2025 (IB08: 0,474 frente a 0,458) y el motivo de L21 (peso de la red según la distancia). Media ponderada: en F2 Mallorca usa w = 0,6 (el elegido por la validación interna del 03.3) y da 0,511 frente a 0,504 de la media simple.

### Comprobaciones para el servicio (sin veredicto)

| | Pregunta | Resultado F1 | Lectura |
|---|---|---|---|
| **O2** | HGB-S0 con la Open-Meteo «del mismo día» (`historical_forecast`) en lugar de `archive` | 0,462 frente a 0,439: **+0,023** [+0,002; +0,042] | Regla fijada (Δ ≤ +0,05 → se puede usar el modelo de `archive` con datos recientes): **usable**. Se pierde algo (IC por encima de 0) pero menos de 0,05 incluso en el extremo del IC. En F2 está entre −0,048 (Menorca) y +0,048 (Ibiza) |
| **O3** | la media con la IDW de **ayer** | 0,526: **+0,139** frente a la media con la red del día y **+0,087** frente a HGB-S0 solo | Sin regla fijada. Lectura: **no sirve**; con la red de ayer la media es peor que el modelo solo. La media solo tiene sentido si el dato SIAR del día está disponible |
| **O1** | ¿a qué hora publica SIAR el dato del día d? | Un día normal, hacia la **01:40** de d+1 (mediana 1,75 h); pero solo el **72 %** de los estación-días está completo a las 08:00 de d+1 (retrasos de toda la red en 6 días) | Lectura fijada (≥ 90 % a las 08:00): **no se cumple**, ni a ninguna hora de d+1. Revisiones > 0,05 mm/día (IB10): **recalcular**. Ver abajo |

Consecuencia para el servicio: la «ET0 de ayer» se puede servir con la media siempre que SIAR haya publicado el día de ayer cuando el servicio calcula (O1); si no, se sirve HGB-S0 con la Open-Meteo del día (O2) y se sustituye por la media cuando llegue el dato SIAR.

### O1: latencia de SIAR

El plan preveía medirla con las capturas de SIAR Sync del servidor. Al revisarlas **no sirven**: SIAR Sync descarga hasta una fecha objetivo y no consulta cada día el dato más reciente (el último día de `datos_siar_v3`, el 31-10, se guardó el 24-11). Josep aprobó el 30-11 sustituirlas por una consulta propia, diseñada y fijada antes de capturar (`O1_DISENO.md`): cada hora, las 9 estaciones F1, hoy−2..hoy, más un barrido diario de revisiones hasta 35 días atrás (`.github/workflows/siar_latencia.yml`, `tools/siar_latency_probe.py`). Necesita 28 días válidos; el resultado se añadirá aquí (`results/o1/`) con la lectura fijada: si ≥ 90 % de los estación-días están completos a las 08:00 de d+1, la media puede servir la ET0 de ayer a primera hora.

Indicio de lo que había (no es medida): entre el 16 y el 30-11, ninguna fila de octubre de las 9 estaciones cambió en los 164 commits de SIAR Sync.

#### Resultado de O1 (cerrado el 2-1-2027)

`python3 tools/siar_latency_probe.py analyze` → [`results/o1/latencia_por_dia.csv`](results/o1/latencia_por_dia.csv) (261 estación-días) y [`results/o1/o1_resumen.json`](results/o1/o1_resumen.json). Análisis tal como se fijó en `O1_DISENO.md`; lo añadido al cerrar se marca como informativo. Se usaron las capturas hasta la de las 08:43 UTC del 2-1-2027 (commit `9c8e7fb`); la sonda sigue capturando, así que repetir `analyze` más tarde puede añadir días de enero y cambiar algo las cifras.

- **Días válidos: 29** (1 al 31 de diciembre de 2026, sin el 15 y el 16, perdidos por el cuelgue de la sonda del 14-12). Cumple los 28 exigidos.
- **Hora de publicación.** Un día normal SIAR publica el día d de madrugada: la primera captura completa es la de las 01:41 de d+1 en el 59 % de los estación-días (142 de 239 con dato completo). IB03 aparece hacia las 02:41 y **IB02 siempre hacia las 04:41** (a la 01:41 ya hay una fila, pero incompleta, con 6999 como «sin dato»). Latencia: mediana 1,75 h desde las 00:00 de d+1; P90 24,7 h.
- **Disponible a las 08:00 de d+1: 72 %** de los estación-días (78 % sin IB08). Igual a las 06, 08 y 10 h; a las 12 h no cambia, pero hay 17 días «sin determinar» (ver «Cambio del 01-12-2026»). **La lectura fijada (≥ 90 % a las 08:00) no se cumple, ni a ninguna hora de d+1.** Con 2 días de retraso se llega al 86 %, con 3 al 89,5 % (93 % a las 12 h) y con 4 al 93 %.
- **Por qué no llega.** No es un goteo por estaciones, sino **días en que toda la red se retrasa**: el 2-12 (publicado a las 12 h de d+1), el 23-12 (el 26 a la 01 h), el 24 y el 31-12 (la noche siguiente, ~24 h), el 27-12 (a las 15 h del lunes 28; esa noche SIAR estuvo caído, HTTP 503) y el 14-12 (corte de la sonda, no de SIAR: cuenta como «sin determinar»). Aparte, retrasos sueltos de IB01 (22 y 25-12) e IB04 (5 y 18-12) hasta las 13 h.
- **Por estación (a las 08 h de d+1):** IB02, IB03, IB05, IB06, IB10 e IB11, 79 %; IB01 e IB04, 72 %; **IB08, 31 %: sin datos desde el 10-12 salvo el 12** (avería o baja, no retraso; ya anotada en `ESTADO.md`, fila 7h). Mediana de la latencia entre 1,7 y 4,7 h en todas.
- **Por día de la semana (a las 08 h de d+1):** martes y sábado 92 %, viernes 86 %, lunes y domingo 69 %, jueves 56 %, miércoles 47 %. Con unos 4 días por día de la semana y los retrasos concentrados en Navidad, **no se ve un patrón semanal**: los días bajos son los de los retrasos generales (dos miércoles, dos jueves festivos o vísperas, un domingo con SIAR caído).
- **Revisiones.** 126 estación-días tienen algún cambio, pero en 101 solo cambia `extra_json` (un campo de formato, sin valores meteorológicos). **Revisiones de verdad: 25 estación-días**, 23 de IB10 y 2 de IB02. En IB10 la ET0 de la primera versión es casi siempre más baja (21 de 23; mediana +0,22 mm/día, máximo +0,85 mm/día) y cambian también radiación, temperaturas, humedad y viento: parece un reprocesado de la estación. En IB02, −0,046 y +0,015 mm/día.
  - **Cuándo llegan (informativo).** Las de IB10 llegan unas 3 horas después del primer valor, hacia las 04:45 de d+1. Solo 4 cambios fueron después de las 06:00 de d+1 (IB02 e IB10, los días 5 y 18, por la tarde de d+1). El barrido diario hasta 35 días atrás **no encontró ningún cambio después de d+1**.
  - **Efecto en la suma semanal (regla del 1 %):** primera versión frente a la última, 2 semanas de IB10 de 15 comparables cambian más de un 1 % (20,2 % la del 7-12 y 11,2 % la del 21-12). **Regla: recalcular la semana cuando SIAR revisa.** Informativo: con lo que se veía el lunes a las 08:00, la semana coincidía con la última versión en las 32 semanas-estación con datos (diferencia 0,0 %), porque todas las revisiones llegaron antes.
  - **Regla de los días servidos** (|ΔEtPMon| > 0,05 mm/día): se cumple en IB10 → **el servicio debe recalcular los días ya servidos**. La web ya lo hace: en cada ejecución usa la última captura.
- **Consecuencia para el servicio** (aplicada en el [03.6](../03_6_semana_operativa/README.md)): la «ET0 de ayer» no se puede dar siempre con la media a primera hora; se da con la media cuando hay al menos la mitad de las estaciones (4 de cada 5 días en diciembre) y, si no, con HGB-S0 hasta que llegue el dato. Para la semana pasada, lo publicado el lunes a las 06:00 basta: la media operativa gana a HGB-S0 y equivale a la media con toda la red.
- **Salvedad.** Un mes de invierno con Navidad. La sonda sigue en el servidor como captura diaria (es la fuente SIAR de la web de Baleares) y servirá para repetir la medida en verano.


## Post hoc (mirado con los datos; no confirma nada)

- **Por estación (F1).** La media gana a HGB-S0 en 8 de 9 estaciones (de −0,024 en IB05 a −0,116 en IB11); pierde solo en IB08 (+0,054), la de Menorca, como en 2020–2025. Frente a la IDW gana en 8 y pierde por 0,005 en IB02. Con termohigrómetro el patrón es más débil: la media S2 pierde en IB01, IB02 e IB08. `results/metrics_by_station.csv`, figura 2.
- **Por temporada (F1).** La media gana a HGB-S0 en las cuatro: invierno 0,318 frente a 0,356; primavera 0,299 frente a 0,388; verano 0,486 frente a 0,512; otoño 0,399 frente a 0,467. A diferencia de 2020–2025, la mayor ganancia no está en verano sino en primavera. `results/metrics_by_month.csv`.
- **Sesgo.** HGB-S0 subestima algo (−0,071) y la IDW sobreestima (+0,059); la media queda casi sin sesgo (−0,006). Parte de la ganancia de la media es esa compensación.
- **Otras variantes.** `media_ponderada` (0,388) y `residuo_IDW` (0,399) quedan por detrás o igual que la media simple, como en el 03.3; no hay motivo para cambiar de variante. La media S0 empata con HGB-S2 (Δ −0,0004, TOST ±0,05 equivalente): sin sensor y con red se llega a lo mismo que con termohigrómetro y sin red.

![RMSE por estación](figures/02_rmse_por_estacion_F1_2026.png)

## Desviaciones del plan (todas explicadas antes de aplicarse)

1. **Referencia 2026.** El pipeline de Capitulo-1 no calcula 2026 (la auditoría corta en 2025-12-31). Se construyó con `tools/build_reference_from_raw.py`, que importa `siar_science` de Capitulo-1 y lo aplica a `datos_siar_v3`, y se comprobó que reproduce 2025 y 2020–2025 (arriba). `quality_status` se arrastra del QA POST de cada estación (WARN en las 9, como en 2020–2025). Aprobado por Josep el 30-11.
2. **Descarga de Open-Meteo** con el workflow `backfill` de GitHub Actions, porque la API no es accesible desde el entorno de ejecución. Mismo código y misma normalización.
3. **O1** con una consulta propia en lugar de las capturas de SIAR Sync (arriba). Aprobado por Josep el 30-11.

Nada se reajustó para 2026: ni modelos, ni pesos (w del 03.3), ni periodo, ni cohorte.

## Salvedades

- Diez meses y 9 estaciones (90 bloques estación-mes). La confirmación es en Baleares y en 2026; Andalucía (L4) es la prueba de que vale con otra geometría de red.
- La referencia es PM calculada con SIAR, no medida (L10).
- `historical_forecast` es la serie archivada; lo que el servicio recibe por la mañana puede diferir algo (`O2_PRODUCTO.md`).
- API de Open-Meteo no comercial.
