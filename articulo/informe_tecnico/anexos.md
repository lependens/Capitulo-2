# Anexos

## A. Ficheros de criterios congelados

De `tablas/criterios.csv` (generada por `scripts/inventario.py`). «Primera versión en `main`» es la fecha del primer *commit* del fichero en la rama principal, según la API de GitHub. Algunos entraron como PROPUESTA y se congelaron al fusionar su PR, antes de ejecutar (por ejemplo, `thresholds_v5.json` en el PR #35, el 2026-11-30).

| Fichero | Estudio | Primera versión en `main` | Hipótesis con veredicto | Estado del estudio |
|---|---|---|---|---|
| `thresholds.json` | 01 | 2026-11-25 | criterio global | ejecutado |
| `thresholds_v2.json` | 02 | 2026-11-26 | comparaciones A y B | ejecutado |
| `thresholds_v3_1.json` | 03.1 | 2026-11-26 | 3 | ejecutado |
| `thresholds_v3.json` | 03.2 | 2026-11-26 | 4 | ejecutado |
| `thresholds_v3_1_2.json` | 03.1.2 | 2026-11-27 | 5 | ejecutado |
| `thresholds_v3_3.json` | 03.3 | 2026-11-27 | 5 | ejecutado |
| `thresholds_v4.json` | 04, fase B | 2026-11-27 | 5 | en curso (veredicto 2027-11-30) |
| `thresholds_v5.json` | 05 | 2026-11-27 | 4 | ejecutado |
| `thresholds_v3_5.json` | 03.5 | 2026-11-30 | 4 | ejecutado (O1 en curso) |
| `thresholds_v3_4.json` | 03.4 | 2026-12-01 | 3 | ejecutado |
| `thresholds_v3_4_1.json` | 03.4.1 | 2026-12-01 | 3 | ejecutado |
| `thresholds_v3_4_2.json` | 03.4.2 | 2026-12-01 | 6 | ejecutado |
| `thresholds_v5_1.json` | 05.1 | 2026-12-01 | 2 | ejecutado |
| `thresholds_v5_2.json` | 05.2 | 2026-12-03 | 3 | plan |
| `thresholds_v8.json` | 08 (post hoc) | 2026-12-08 | reglas de lectura, sin hipótesis | ejecutado |
| `thresholds_v8_1.json` | 08.1 (post hoc) | 2026-12-09 | reglas de lectura (3), sin hipótesis | ejecutado |
| `thresholds_v9.json` | 09 | 2026-12-09 | 2 (H9.1, H9.2) y reglas | ejecutado |
| `thresholds_v5_2_1.json` | 05.2, adenda | 2026-12-07 | — | plan |
| `thresholds_v3_6.json` | 03.6 | 2026-12-08 | 2 | plan (espera a O1) |
| `thresholds_v4_1.json` | 04 fase B, adenda | 2026-12-08 | — | en curso |
| `thresholds_v6.json` y 4 adendas | 06 (península) | 2026-12-01 a 2026-12-07 | 5 | plan |
| `thresholds_v7.json` | 07 (península) | 2026-12-02 | 4 | plan |

## B. Hipótesis con veredicto de los estudios de Baleares ejecutados

Δ = A − B en mm/día de RMSE (riego: puntos de e), IC 95 %. Veredicto según el criterio de cada fichero, aplicado tal cual. «Pequeña» = significativa pero menor que el umbral práctico.

| Estudio | Hipótesis | Comparación | Δ [IC 95 %] | Veredicto |
|---|---|---|---|---|
| 01 | Criterio global | ET0 de Open-Meteo frente a PM | RMSE 0,752; sesgo +0,542 | Utilizable, no diferencial |
| 02 | A | OM + AHC frente a las fórmulas y AHC de V2 | — | Mejora a las fórmulas; no al AHC de HG-Rs ni, en anual, al de Valiantzas |
| 02 | B | ML y ANN de V2 frente a OM + AHC | p. ej. ANN HG-Rs mensual −0,099 [−0,119; −0,080] | HG-Rs gana siempre; Valiantzas empata en mensual; HS-Ra no gana |
| 03.1 | H1 | HGB conjunto − mejor local V2 | +0,100 / +0,098 / +0,053 (HS-Ra / Valiantzas / HG-Rs) | Se cumple (degradación) en las tres |
| 03.1 | H2 | HGB conjunto − estación más cercana | +0,149 / +0,035 / −0,063 | Pierde, pierde (pequeña), gana |
| 03.1 | H3 | HGB conjunto − OM + AHC transferido | +0,150 / +0,036 / −0,062 | Pierde, pierde (pequeña), gana |
| 03.1 | Regla | — | — | **Cambio de rumbo justificado** |
| 03.2 | H1 | HGB-S0 − OM + AHC transferido | −0,050 [−0,069; −0,029] | Se cumple (pequeña) |
| 03.2 | H2 | HGB-S0 − estación más cercana | −0,051 [−0,084; −0,018] | Se cumple |
| 03.2 | H3 | HGB-S2 − HGB-S0 | −0,037 [−0,062; −0,012] | Se cumple (pequeña) |
| 03.2 | H4 | L1 − S0; L2 − S0 | +0,235 [+0,199; +0,274]; +0,120 [+0,079; +0,162] | Se cumple |
| 03.1.2 | G1 | S+R1 − IDW | +0,020 / +0,001 / −0,072 | Solo con piranómetro |
| 03.1.2 | G2 | S+R1 − S | −0,178 / −0,083 / −0,058 | Se cumple en las tres |
| 03.1.2 | G3 | R − IDW | −0,006 [−0,023; +0,011] | No (equivalentes) |
| 03.1.2 | P1 | C S+R1 − persistencia IDW | −0,037 / −0,044 / −0,057 | Se cumple en las tres |
| 03.1.2 | P2 | C S+R1 − C R | +0,014 / +0,007 / −0,006 | No |
| 03.1.2 | Regla | — | — | **Termohigrómetro: basta la red; piranómetro: sensor + red** |
| 03.3 | H33.1 | S0+R1 − HGB-S0 | +0,011 [−0,012; +0,033] | No |
| 03.3 | H33.2 | S0+R1 − IDW | +0,009 [−0,016; +0,034] | No |
| 03.3 | H33.3 | S0+R1 − HGB-S0 en F2 | Ibiza +0,166; Menorca +0,118 | Empeora más de 0,05 |
| 03.3 | H5.1 | ANN-M residual − ANN-M | −0,025 [−0,039; −0,006] | Se cumple (pequeña) |
| 03.3 | H5.2 | HGB residual − HGB-S0 | −0,002, IC 90 % [−0,004; +0,000] | Equivalentes |
| 03.3 | Regla | — | — | **La red no aporta como *input*; ANN aparcadas** |
| 03.5 | C1 | media − HGB-S0 (2026) | −0,052 [−0,072; −0,032] | Se cumple |
| 03.5 | C2 | media − IDW (2026) | −0,069 [−0,093; −0,046] | Se cumple |
| 03.5 | C3 | media S2 − HGB-S2 (2026) | −0,026 [−0,046; −0,006] | Se cumple (pequeña) |
| 03.5 | C4 | Estabilidad 2026 | +0,006 y +0,023 | Sin aviso |
| 03.5 | Regla | — | — | **Media confirmada, con interés práctico** |
| 03.4 | A1 | HGB-S0_AG − HGB-S0 | +0,083 [+0,064; +0,103] | No |
| 03.4 | A2 | media AgERA5 + IDW − HGB-S0_AG | −0,105 [−0,122; −0,087] | Se cumple |
| 03.4 | A3 | A1 en 2026 | +0,076 [+0,048; +0,105] | No |
| 03.4.1 | P1 | HGB-S0P_AG − HGB-S0P_OM | +0,086 [+0,065; +0,108] | No |
| 03.4.1 | P2 | HGB-S0P_AG − HGB-S0 | +0,087 [+0,065; +0,108] | No |
| 03.4.1 | P3 | P2 en 2026 | +0,082 [+0,054; +0,109] | No |
| 03.4.2 | Q1 | ERA5 del CDS − HGB-S0 | +0,026 [−0,000; +0,050]; IC 90 % [+0,005; +0,046] | Se cumple (equivalente) |
| 03.4.2 | Q2 | Q1 en 2026 | +0,015 [−0,012; +0,043] | Se cumple |
| 03.4.2 | Q3 | S0H − S0 por fuente | −0,002 a +0,001 | Apenas aportan |
| 03.4.2 | Q4 | Open-Meteo con ERA5 − HGB-S0 | +0,048 [+0,021; +0,074] | Por debajo del umbral de la regla |
| 03.4.2 | Q5 | Nuestro ERA5-Land − el de Open-Meteo | +0,000 [−0,003; +0,004] | Procesado validado |
| 03.4.2 | Q6 | Media con ERA5 − media con Open-Meteo | +0,017 [+0,005; +0,029] | Equivalente |
| 03.4.2 | Regla | — | — | **ERA5 del CDS, candidata** |
| 05 | B5.1 | Sesgo de Open-Meteo crudo > +10 % en todas las combinaciones | tomate arcilloso +9,996 % | No (11 de 12) |
| 05 | B5.2 | HGB-S0 la más fiel por finca | 3 de 6 cultivos | No (hacían falta 4) |
| 05 | B5.3 | Correcciones a menos de 5 puntos | 9 de 12 | No (falla la estación más cercana) |
| 05 | B5.4 | Medias del 03.3 frente a HGB-S0 | < 2,1 puntos, IC con 0 | No cambian el riego |
| 05.1 | L1 | Mapeo de cuantiles de la lluvia | 0 de 6 | No: la lluvia de Open-Meteo se usa con aviso |
| 05.1 | L2 | Kc dual reduce a la mitad el efecto de la lluvia | 1 de 6 | No: la conclusión del 05 se mantiene |

## C. Glosario

| Término | Significado |
|---|---|
| ET0 | Evapotranspiración de referencia (mm/día) |
| PM, PM_FAO56_V1 | ET0 Penman-Monteith FAO-56 calculada con los datos SIAR en Capitulo-1; la referencia de todo el informe |
| EtPMon | ET0 que publica SIAR; no es la referencia de este informe |
| V2 | Versión 2 de los modelos de Capitulo-1: fórmulas, AHC, ML y ANN por estación |
| HS-Ra, Valiantzas, HG-Rs | Familias de pocos *inputs*: temperatura; temperatura y humedad; temperatura y radiación medida |
| AHC | Coeficiente de ajuste por estación: ET0 corregida = coeficiente × ET0 (anual, estacional o mensual) |
| IDW | Interpolación de la PM de las estaciones de la red del mismo día, ponderada por el inverso de la distancia al cuadrado |
| HGB | *HistGradientBoosting* de scikit-learn, el modelo principal |
| S0, S1, S2 | *Inputs* de Open-Meteo sin sensor, con termómetro y con termohigrómetro |
| L1, L2 | Modelos conjuntos solo con *inputs* de sensor |
| R1, R3 | *Inputs* de red: IDW y distancia a la más cercana; PM de las 3 más cercanas y sus distancias |
| Media | 0,5 × HGB-S0 + 0,5 × IDW del mismo día |
| `residuo_IDW` | HGB-S0 más la IDW de sus residuos en las estaciones de la red ese día |
| F1 | Validación dejando fuera una estación (*leave-one-station-out*) |
| F2 | Validación dejando fuera una isla |
| DESARROLLO, TEST | 2004–2019 (entrenamiento) y 2020–2025 (evaluación) |
| Celda | Un modelo ajustado: partición × escenario × modelo |
| TOST | Prueba de equivalencia: IC 90 % de la diferencia dentro de ±0,05 mm/día |
| Umbral práctico | 0,05 mm/día (5 puntos de e en el 05; 3 en el 05.1) |
| *Post hoc* | Calculado después de ver los resultados; no confirma nada |
| e | Error relativo del riego anual: R_fuente / R_PM − 1 |
| Kc, Kcb, Ke | Coeficiente de cultivo único; basal y de evaporación del suelo (Kc dual) |
| `archive`, `historical_forecast`, *previous runs* | Productos de Open-Meteo: reanálisis, previsiones archivadas sin horizonte, previsiones por horizonte |
| `best_match` | Opción de Open-Meteo que elige el modelo por zona y periodo |

## D. Cómo reproducir

Todo se ejecuta desde la raíz del repositorio. Los comandos detallados, los tiempos y dónde se ejecutó cada parte (local, GitHub Actions o Kaggle) están en el README de cada estudio.

```
# datos (GitHub Actions o local; idempotente)
PYTHONPATH=src python -m openmeteo_et0 backfill --product archive --start 2020-01-01 --end 2025-12-31
PYTHONPATH=src python -m openmeteo_et0 build-processed --product archive
PYTHONPATH=src python -m openmeteo_et0 verify
PYTHONPATH=src python -m unittest discover -s tests

# estudios (ejemplos; ver cada README)
PYTHONPATH=src python studies/01_et0_vs_pm/compare.py --reference data/reference/reference_2020_2025.csv --openmeteo data/processed/openmeteo_archive.csv
python studies/02_openmeteo_ahc/run.py
python studies/03_1_loso_inputs_siar/run.py fit --models Ridge,HGB --workers 2   # RF y ANN: kaggle_session.sh
python studies/03_1_loso_inputs_siar/run.py report
python studies/03_2_loso_openmeteo_ml/run.py fit --models Ridge,HGB --workers 2
python studies/03_2_loso_openmeteo_ml/run.py report
python studies/03_1_2_loso_sensor_red/run.py report
PYTHONPATH=src python3 studies/03_4_1_agera5_paridad/run.py fit --workers 2
PYTHONPATH=src python3 studies/03_4_2_fuentes_abiertas/run.py fit --workers 4
python studies/05_balance_hidrico/balance.py run
python studies/05_balance_hidrico/report.py
python studies/05_1_lluvia_kc_dual/run.py
python studies/05_1_lluvia_kc_dual/semanal.py
python studies/05_1_lluvia_kc_dual/semanal_mae.py     # añadido post hoc
python studies/05_1_lluvia_kc_dual/report.py

# tablas y figuras del informe
python articulo/informe_tecnico/scripts/inventario.py
```

Cada estudio guarda `results/run_manifest.json` con el SHA256 de sus entradas y criterios, y las versiones de las librerías (Python 3.13.18, NumPy 2.5.3, pandas 3.0.5 y, donde se usa, scikit-learn 1.9.1).
