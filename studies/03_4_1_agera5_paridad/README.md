# Estudio 03.4.1: AgERA5 frente a Open-Meteo con los mismos inputs

Estado: **EJECUTADO (2026-12-01)**. Criterios congelados en `config/thresholds_v3_4_1.json` (aprobados por Josep el 2026-12-01, antes de descargar las variables nuevas de AgERA5 o de ajustar ningún modelo). Resultado: **caso 3 de la regla; la conclusión del 03.4 se mantiene** (ver «Resultados»).

**Decisiones de Josep (2026-12-01), registradas en el bloque `decisions` del JSON:**
1. La HR media de AgERA5 se calcula con la presión de vapor media y la temperatura media: HR = 100 × e_a / e0(T media), con e0 de la ecuación 11 de FAO-56. Se descarta promediar las 5 HR a horas fijas (06–18 h) porque solo cubren el día.
2. P2 decide: AgERA5 con 8 variables frente al HGB-S0 de Open-Meteo con 9. Es lo que hay, porque AgERA5 no publica viento máximo.
3. Se acepta la advertencia post hoc: los conjuntos quedan fijados por la regla de paridad y no se prueba ninguno más.

Fuente: AgERA5 v2.0, Copernicus Climate Change Service (C3S), CC-BY 4.0, DOI [10.24381/f9c1f09d](https://doi.org/10.24381/f9c1f09d).

## Por qué

En el 03.4, HGB con AgERA5 salió peor que con Open-Meteo (+0,083 mm/día), aunque AgERA5 crudo fuera algo mejor. Pero **la comparación no era en igualdad de inputs**:

| | Open-Meteo (S0 del 03.2) | AgERA5 (S0_AG del 03.4) |
|---|---|---|
| ET0, Tmax, Tmin, radiación, viento medio | sí | sí |
| Viento máximo | sí | no (AgERA5 no lo publica) |
| HR máxima, mínima y media | sí | **no** (sí la presión de vapor) |
| Total de variables meteorológicas | 9 | 6 |

AgERA5 sí publica la HR máxima y mínima derivadas, la temperatura media, el punto de rocío y el déficit de presión de vapor. Este estudio repite la comparación **con los mismos inputs en las dos fuentes**.

## Diseño

Idéntico al 03.4 (protocolo del 03.2, confirmación en 2026 con los modelos de 2004–2019), con conjuntos de variables por **paridad**: cada variable de Open-Meteo con su equivalente de AgERA5; la que no tiene equivalente (viento máximo) sale de los dos lados.

| Conjunto | Variables (+ sin/cos del día del año, Ra y altitud) |
|---|---|
| S0P_OM | ET0, Tmax, Tmin, radiación, viento medio, HR máx., HR mín., HR media de Open-Meteo |
| S0P_AG | las mismas de AgERA5 (HR media = 100·ea/e°(T media), porque AgERA5 no la publica) |
| S2P_OM, S2P_AG | + Tmax, Tmin y HR media del sensor |
| S0X_AG (informativo) | S0P_AG + presión de vapor, punto de rocío y déficit de presión de vapor |

| | Pregunta | Se cumple si |
|---|---|---|
| **P1** | Con los mismos inputs, ¿da AgERA5 lo mismo que Open-Meteo? | HGB-S0P_AG equivalente (±0,05) a HGB-S0P_OM, o mejor |
| **P2** | ¿Puede AgERA5 sustituir al modelo actual (HGB-S0, 9 variables)? | HGB-S0P_AG equivalente (±0,05) a HGB-S0, o mejor |
| P3 | ¿Se mantiene en 2026? | P2 sin que AgERA5 salga significativamente peor |

**Regla (fijada antes):**
1. **P2 se cumple y P3 no la contradice:** AgERA5 pasa a ser la fuente del servicio y del 06 (sustituye la conclusión del 03.4).
2. **Solo P1:** las fuentes son equivalentes con los mismos inputs; la ventaja de Open-Meteo es el viento máximo. AgERA5 no se adopta y se cuantifica el coste de pasar a una fuente con licencia.
3. **Ni P1:** AgERA5 es peor incluso en igualdad; el 03.4 se mantiene.

## Resultados (2026-12-01)

**Respuesta corta:** con los mismos inputs AgERA5 sigue igual de lejos. Open-Meteo no jugaba con ventaja por las variables: quitarle el viento máximo no cambia nada y darle a AgERA5 la humedad relativa tampoco. La diferencia es de la fuente.

Cohorte común 2020–2025 (19.251 filas, F1, estación no vista) y 2026 (2.664 filas, mismos modelos de 2004–2019). RMSE frente a PM en mm/día; Δ = RMSE(A) − RMSE(B) con IC 95 % por bootstrap de bloques.

| | A | B | RMSE A | RMSE B | Δ [IC 95 %] | ¿Cumple? |
|---|---|---|---|---|---|---|
| **P1** paridad | HGB-S0P_AG | HGB-S0P_OM | 0,520 | 0,433 | **+0,086** [+0,065; +0,108] | no |
| **P2** operativa | HGB-S0P_AG | HGB-S0 (9 var.) | 0,520 | 0,433 | **+0,087** [+0,065; +0,108] | no |
| **P3** 2026 | HGB-S0P_AG | HGB-S0 | 0,521 | 0,439 | **+0,082** [+0,054; +0,109] | no (la contradice) |

**Regla literal: caso 3.** AgERA5 es peor incluso con los mismos inputs; la conclusión del 03.4 se mantiene. Open-Meteo sigue como fuente del servicio y del 06; para un uso comercial hace falta su suscripción o un servidor propio.

**Lo que explica el resultado (informativo):**

| Comparación | Δ [IC 95 %] | Lectura |
|---|---|---|
| Quitar el viento máximo a Open-Meteo (HGB-S0P_OM − HGB-S0) | +0,000 [−0,002; +0,002] | El viento máximo no aporta nada: la ventaja de Open-Meteo no venía de ahí |
| Añadir la HR a AgERA5 (HGB-S0P_AG − HGB-S0_AG del 03.4) | +0,003 [−0,007; +0,015] | La HR de AgERA5 no aporta nada al modelo |
| S0X_AG (todo lo de AgERA5) frente a S0P_AG | −0,014 [−0,025; −0,004] | Algo mejor, pero sigue a +0,073 de HGB-S0 |
| S2P_AG frente a S2P_OM (con termohigrómetro) | +0,022 [+0,003; +0,042] | Con sensor la distancia baja, como en el 03.4 |
| Ridge-S0P_AG frente a Ridge-S0P_OM | +0,091 [+0,069; +0,116] | El modelo lineal dice lo mismo |
| F2 (isla no vista), P1 | Ibiza +0,084, Mallorca +0,035, Menorca +0,145 | AgERA5 peor en las tres islas |

- **La validación interna ya lo anticipaba:** HGB-S0P_AG 0,474 frente a HGB-S0P_OM 0,437 (media de las celdas).
- **Por estación** (figura `figures/01_rmse_por_estacion_F1.png`): AgERA5 solo gana en IB04 (y en IB01 en 2026); pierde mucho en IB05, IB08 e IB11.
- **HR cruda frente al sensor SIAR** (`results/hr_cruda_frente_sensor.csv`, 2020–2025): la de AgERA5 es peor que la de Open-Meteo en las tres. HR media: RMSE 8,9 % frente a 7,3 %, r 0,74 frente a 0,80. Máxima: 11,2 % frente a 8,5 %. Mínima: 11,7 % frente a 10,1 %. La HR media derivada (presión de vapor y T media, decisión de Josep) se queda corta de humedad: sesgo −4,8 % frente a −3,1 %.

**Qué significa para el proyecto:** la duda del 03.4 queda resuelta. La comparación con 6 frente a 9 variables no estaba sesgada en la práctica: con paridad el resultado es el mismo (+0,086 frente a +0,083). AgERA5, con su malla de 0,1° y su agregación diaria, describe peor el clima de cada estación de Baleares que Open-Meteo, y el modelo no lo compensa. No quedan variantes de AgERA5 por probar dentro de los criterios (no se prueba ninguna más, salvedad post hoc).

Ficheros: `results/interpretation.json`, `paired_ci.csv`, `metrics_global.csv`, `metrics_by_station.csv`, `model_selection.csv`, `hr_cruda_frente_sensor.csv`, `predictions_test.csv.gz`, `predictions_2026.csv.gz`, `run_manifest.json`; celdas en `results/cells/`. Reproducir: `PYTHONPATH=src python3 studies/03_4_1_agera5_paridad/run.py fit --workers 2` y `... report`.

## Ejecución

1. Ampliar `tools/fetch_agera5.py` con un producto `agera5_hr` (las 5 variables nuevas) sin tocar el crudo del 03.4; descarga con `agera5_backfill` (PR #64; 9 estaciones, 75.060 filas sin huecos, `data/processed/agera5_hr.csv`). Columnas reales del CDS: `Derived_Relative_Humidity_2m_Max_24h`, `Derived_Relative_Humidity_2m_Min_24h`, `Temperature_Air_2m_Mean_24h`, `Dew_Point_Temperature_2m_Mean_24h`, `Vapour_Pressure_Deficit_at_Maximum_Temperature`.
2. Ajustar S0P_OM, S0P_AG, S2P_OM, S2P_AG y S0X_AG (HGB y Ridge, F1 y F2): 120 celdas, unos 22 minutos con 2 procesos.
3. Informe, `interpretation.json` y cierre según `docs/COMO_ACTUALIZAR.md`.

## Salvedades

- **Es post hoc respecto al 03.4:** 2020–2025 y 2026 ya se miraron con S0_AG. Para que no sea una búsqueda hasta que salga, los conjuntos se fijan por la regla de paridad y no se prueba ninguno más.
- La HR media no es idéntica en las dos fuentes (derivada en AgERA5; media horaria en Open-Meteo).
- Referencia calculada.
