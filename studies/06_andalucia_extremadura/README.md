# Estudio 06: Andalucía y Extremadura — distancia de cruce, media modelo + red, terreno y fuente con licencia

Estado: **EJECUTADO (2026-12-11)**; resultados en «Resultados» (PR #172, #184, #186, #191 y el cierre). Criterios congelados en `config/thresholds_v6.json` al fusionar el PR que los crea (2026-12-01), **antes de que exista en el repo ningún dato de PM de estas regiones**. Prompt de ejecución en `PROMPT_CHAT.md`. **Adenda 1** (`config/thresholds_v6_1.json`, antes de ver ninguna PM): QA de estación automático y estructural (la auditoría forense de Capitulo-1 solo existe para Baleares), prefijos de provincia del catálogo SIAR y prefiltro de descarga por fechas de alta y baja. **Adenda 2** (`config/thresholds_v6_2.json`): informativo de cantidad de datos, HGB-S0 entrenado con 2000–2019 frente al principal (2004–2019), sin cambiar nada más. **Adenda 3** (`config/thresholds_v6_3.json`, aprobada el 2026-12-02): informativos I1 ERA5 del CDS (confirmar la candidata del 03.4.2), I2 HGB-S0 entrenado solo con 2017–2019, I3 entorno regado (NDVI de verano de Sentinel-2) en ablación con el terreno, I4 error semanal y sesgo por estación.

## Por qué

Baleares ha dado todo lo que podía: con 8 estaciones de entrenamiento, cualquier dato que cambie por estación (altitud, coordenadas, costa, distancia a la red) actúa como identificador, y las distancias a la red solo son de 10–30 km o de más de 90 km. Andalucía y Extremadura tienen muchas más estaciones, relieve, interior y distancias intermedias. Aquí se responde lo que el servicio necesita:

1. **¿A partir de qué distancia a la red compensa el modelo?** (curva con exclusión por radio, L4)
2. **¿Se replica la media modelo + red** confirmada en Baleares en 2026 (03.5)?
3. **¿Debe bajar el peso de la red con la distancia?** (L21; Menorca lo sugiere)
4. **¿Ayuda el terreno?** (L17, por fin con estaciones suficientes)
5. **¿Da lo mismo AgERA5 (licencia CC-BY) que Open-Meteo?** (L14, en paralelo con el 03.4)

## Diseño (detalle en el JSON)

- **Estaciones:** todas las SIAR de Andalucía y Extremadura con al menos 8 años buenos en 2004–2019 y 3 en 2020–2025. La lista se publica con SHA256 **antes** de entrenar.
- **Referencia:** PM_FAO56_V1 con el mismo código que Baleares; control: debe reproducir Baleares.
- **Validación:** leave-one-station-out con todas (r = 0) y, en 40 estaciones elegidas al azar (semilla fija), exclusión por radio de 25, 50, 75 y 100 km: se quitan del modelo, de la IDW, de la vecina y del AHC todas las estaciones a menos de r km.
- **Modelos:** solo HGB, con hiperparámetros elegidos una vez en DESARROLLO. Sin ANN.
- **Fuentes:** Open-Meteo (investigación) y AgERA5 (con licencia) en paralelo.
  > **Aviso del 03.4 (2026-12-01):** AgERA5 **no** queda como fuente principal. En Baleares, HGB-S0 con AgERA5 empeora frente a Open-Meteo (0,516 frente a 0,433; Δ +0,083, IC 95 % [+0,064; +0,103]; 2026 +0,076), aunque crudo sea algo mejor. Por la regla del 03.4, la fuente principal del 06 sigue siendo **Open-Meteo**; AgERA5 se mantiene como brazo en paralelo para H6.5 (criterios del 06 sin cambios). La herramienta `tools/fetch_agera5.py` reconoce ya la columna real de la ET0 (`ReferenceET_PenmanMonteith_FAO56`, PR #55); conviene rehacer la tabla del 06 con esa versión. Ver [`studies/03_4_agera5/README.md`](../03_4_agera5/README.md).
  > **Aviso del 03.4.1 (2026-12-01):** con los mismos inputs que Open-Meteo (HR máxima, mínima y media; sin viento máximo en ninguno) AgERA5 sigue peor (+0,086, 2026 +0,082). **Se confirma: AgERA5 no pasa a fuente principal del 06.** Si el 06 quiere comparar AgERA5 en paridad, `tools/fetch_agera5.py` tiene ya el producto `agera5_hr` (`--product agera5_hr`); es opcional y no cambia sus criterios. Ver [`studies/03_4_1_agera5_paridad/README.md`](../03_4_1_agera5_paridad/README.md).
  > **Aviso del 03.4.2 (2026-12-02):** en Baleares, **ERA5 horario del CDS** (CC-BY), agregado al día como Open-Meteo, es equivalente a Open-Meteo por poco (+0,026 mm/día, 2026 +0,015); ERA5-Land y AgERA5 no. Es candidata a fuente de un servicio comercial y **conviene confirmarla aquí**: los criterios del 06 no cambian (Open-Meteo sigue siendo la fuente principal), pero se puede añadir como brazo informativo con `tools/fetch_era5_hourly.py --product era5_h` y `tools/agg_hourly.py` (crudo fuera de git, como en la release `datos-0342`). La cota de celda para la corrección de altitud sale de `tools/probe_0342_cotas.py`. Ver [`studies/03_4_2_fuentes_abiertas/README.md`](../03_4_2_fuentes_abiertas/README.md).

### Métodos

| Método | Qué es |
|---|---|
| OM crudo, AgERA5 crudo | lo que da cualquiera gratis |
| OM + AHC | coeficiente mensual transferido |
| PM vecina, IDW | la red |
| HGB-S0, HGB-S0 con AgERA5 | el modelo del proyecto |
| **media** | 0,5 × HGB-S0 + 0,5 × IDW (confirmada en Baleares) |
| **media según distancia** | el peso del modelo sube de 0,5 a 1 al alejarse de la red; los dos cortes se eligen en DESARROLLO |
| HGB-S0 + terreno | altitud relativa a la celda, pendiente, orientación, posición en el relieve (TPI 1/5/20 km), distancia a la costa |
| HGB-S2, media S2 | con termohigrómetro (informativo) |

### Hipótesis

| | Pregunta | Se cumple si |
|---|---|---|
| H6.1 | ¿Se replica la media? | r = 0: gana a HGB-S0 y a la IDW (IC < 0) |
| H6.2 | ¿Gana el modelo lejos de la red? | r ≥ 50 km: HGB-S0 gana a la IDW; se publica la **distancia de cruce** |
| H6.3 | ¿Peso según distancia? | r ≥ 50 km: mejora a la media fija |
| H6.4 | ¿Ayuda el terreno? | mejora en el conjunto y en estaciones de más de 400 m |
| H6.5 | ¿AgERA5 sirve? | equivalente a Open-Meteo (± 0,05) o mejor |

La regla de interpretación convierte cada resultado en una fila de la tabla de decisión del servicio (JSON).

## Ejecución prevista

| Paso | Qué | Dónde |
|---|---|---|
| 0 | **Ya, sin esperar a la PM:** catálogo de estaciones (coordenadas, altitud) y descarga de Open-Meteo y AgERA5 para esos puntos. No rompe el prerregistro | servidor o Actions |
| 1 | PM de las estaciones con el código de Capitulo-1 y control con Baleares | servidor (Josep) + chat |
| 2 | Lista de estaciones incluidas (publicada con SHA256) y descriptores de terreno | chat |
| 3 | Hiperparámetros, LOSO r = 0, exclusión por radio | Kaggle (HGB con ~1 M de filas: varias horas) |
| 4 | Informe, regla, cierre | chat |

**Almacenamiento:** los crudos de cientos de estaciones no caben bien en git. Se guardan en el servidor (o como assets de una release) con su manifiesto y SHA256 en el repo; en el repo, solo tablas procesadas comprimidas.

## Estado de la ejecución (2026-12-01)

| Fase | Estado | Dónde |
|---|---|---|
| 0. Catálogo | Hecho: Info/ESTACIONES (635 estaciones, SHA256 `031467e7…115d`); 181 en Andalucía y Extremadura, **130 con prefiltro** de fechas (94 + 36). `HU` es Huesca | `catalogo.py`, `data/catalogo_*.csv` |
| 0. Open-Meteo | En marcha: workflow diario `estudio06-openmeteo` (8.500 llamadas ponderadas/día, cota conservadora de 26 por estación-año): 2.856 trozos, unos 9 días | crudos en la release `datos-06`; `data/raw_om/manifest.csv`, `data/assets.csv` |
| 0. AgERA5 | En marcha: workflow diario `estudio06-agera5` (`tools/fetch_agera5.py` del 03.4 con un envoltorio paralelo en `descarga.py`, celda de 0,1° más cercana, 2004-01-01..2026-10-31, 4 peticiones en paralelo) | release `datos-06`; `data/raw_ag/manifest.csv` |
| 2. Referencia | Código listo (`referencia.py`, reutiliza `tools/build_reference_from_raw.py`). **Control de Baleares superado:** 19.272 filas de 2020–2025 iguales, diferencia máxima 3·10⁻⁸ mm/día, metadatos del catálogo iguales a los de Capitulo-1 | `results/control_baleares.json` |
| 3. Lista | **Publicada (2026-12-07):** PM calculada fuera del repo (QA automático: 128 PASS); **127 incluidas** (91 + 36; fuera CA10 por la regla); subconjunto de radio 29 + 11 (semilla 20261201) | `data/estaciones_incluidas.csv`, `data/subconjunto_radio.csv`, `data/lista.manifest.json` (SHA256, también de la PM) |
| 5. Cálculo | Código listo y validado con Baleares (ver abajo) | `run.py`, `kaggle_session.sh` |
| 4. Terreno | Hecho para las 130: Copernicus DEM GLO-30 (25 tiles con SHA256) y costa de Natural Earth | `terreno.py`, `data/terreno.csv`, `data/terreno.manifest.json` |

**Licencia del DEM:** *Licence for the use of the Copernicus WorldDEM-30*: gratuita, mundial, permite uso comercial; obliga a atribuir («produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved») y a incluir la exención de responsabilidad de los organismos de Copernicus. La costa de Natural Earth es de dominio público.

**Decisiones de método del terreno (antes de ver la PM):** altitud relativa = altitud del catálogo − media del DEM en la caja de 0,1° × 0,1° centrada en la estación (Open-Meteo no devuelve su celda porque se le pasa la altitud); pendiente y orientación por Horn 3 × 3 en el píxel de la estación (orientación 0/0 si la pendiente < 0,5°); TPI = DEM en la estación − media del DEM en el círculo de 1, 5 y 20 km.

**Siguiente paso de Josep:** cuando SIAR Sync tenga las estaciones de Andalucía y Extremadura en `datos_siar_v3` de Capitulo-1 (en GitHub), avisar: `referencia.py calcular` se ejecuta en el chat (salida fuera del repo) y solo se publican los recuentos de días válidos, el QA y la lista.

## Fase 5: código del cálculo (2026-12-01, antes de ver ninguna PM)

`run.py` (`select`, `fit`, `report`) importa sin copiar `loso_common` y `loso_models` (03.2), `network.py` (03.1.2), los conjuntos de variables del 03.2 y el 03.4 y el `paired_ci` del 03.4. Sesión de Kaggle: `kaggle_session.sh`.

**Decisiones de implementación** (el JSON no las fija; se fijan aquí antes de calcular):

| | Decisión |
|---|---|
| D1 | 5 grupos espaciales: KMeans(5, `n_init`=10, semilla 20261201) sobre las coordenadas de las incluidas |
| D2 | Selección de HGB en la rejilla del 03.2 por la media simple del RMSE por estación retenida; empate, orden de la rejilla. Hiperparámetros fijos después en **todos** los ajustes |
| D3 | Cortes de `media_wd`: HGB-S0 fuera de muestra por los 5 grupos; IDW y d1 con la red de r = 0; misma métrica |
| D4 | Cohorte r = 0: PM válida, entradas SIAR de V2 finitas (para S2), S0, S0_AG y terreno finitos, red no vacía y todas las predicciones presentes. Cohorte de radio: las filas de las 40 con red no vacía a r = 100 km (las mismas en todos los r) |
| D5 | En los pliegues de radio solo se ajusta HGB-S0 (H6.2 y H6.3 no necesitan más) |
| D6 | `S0_IDW_sin_d1`: S0 + IDW del día (red de entrenamiento sin la propia estación) |
| D7 | «Para r ≥ 50 km» (H6.2, H6.3) = se cumple en 50, 75 **y** 100 km |

**Validación con Baleares** (`validacion_baleares.py`, `results/validacion_baleares.json`): el mismo `run.py` sobre las 9 estaciones de Baleares reproduce lo conocido en la misma cohorte (19.251 filas): HGB-S0 0,428 (03.2: 0,433, aquí con hiperparámetros fijos), IDW 0,435 (0,434), media 0,376 (0,377), AgERA5 crudo 0,711 (0,711) y HGB-S0_AG − HGB-S0 +0,085 (03.4: +0,083).

**Adenda 3 en el código (2026-12-02, antes de ver ninguna PM):** brazos `HGB_S0_E5` (S0H de ERA5 del CDS, la versión del 03.4.2), `HGB_S0_2017` (entrenado con 2017–2019), `HGB_S0_RIEGO` y `HGB_TERRENO_RIEGO`; `media_E5`; error semanal (`results/error_semanal.csv`) y sesgo por estación en `interpretation.json`. ERA5: `era5.py` y workflow `estudio06-era5` (herramientas del 03.4.2 sin cambios; cotas de celda del geopotencial invariante en la caja de Andalucía y Extremadura). Entorno regado: `riego.py` y workflow `estudio06-riego` (Sentinel-2 L2A de Planetary Computer; detalles de implementación en el docstring). Con Baleares, el brazo de ERA5 reproduce el 03.4.2: 0,456 (03.4.2: 0,459), Δ frente a HGB-S0 +0,029 (+0,026), ET0 cruda 0,839 (0,839).

**Adenda 4 en el código (2026-12-07, antes de calcular la PM):** `catalogo.py` saca del universo toda estación con «bajo plástico» en el nombre (sin mayúsculas ni tildes): H102–H107; `catalogo_descarga.csv` pasa de 130 a 128 (salen H102 y H103) y el manifiesto lista las excluidas. `lista.py` y `run.py` fallan si alguna aparece en la lista. Informativo «sin J01» (métricas, H6.1, terreno y AgERA5) y, en el error semanal, el **MAE de la suma semanal en %** (métrica de referencia del proyecto; Baleares, semana pasada con HGB-S0: 7,9 %). La confirmación 2026 (informativa) sí tiene datos: la PM llega hasta octubre de 2026.

**Post hoc declarado (2026-12-08, petición de Josep, antes de ver ningún resultado del 06; informativo, no decide nada):** el modelo de servicio de Baleares (`prototipo_web/modelo/hgb_s0.joblib`, SHA256 de su ficha) aplicado **sin reentrenar** a la cohorte r = 0 de TEST 2020–2025: error diario, error semanal (MAE de la suma semanal en %) y por clase de altitud (0–200, 200–400, 400–800, > 800 m), junto al HGB-S0 reentrenado en Andalucía y Extremadura sobre las mismas filas. Se omite (y se dice) si el SHA256 o la versión de scikit-learn no coinciden con la ficha. Salida: `results/post_hoc_servicio_baleares.csv`.

**Post hoc declarado (2026-12-08, petición de Josep, antes de ver ningún resultado del 06; informativo, no decide nada):** `HGB_S0_SIN_ALT`, el HGB-S0 sin la variable `altitude_m` (mismos hiperparámetros, LOSO r = 0), frente a HGB-S0 en TEST 2020–2025: global y por clase de altitud (0–200, 200–400, 400–800, > 800 m), con el bootstrap pareado y el MAE de la suma semanal en %. Añade 127 celdas (~10 min en Kaggle).

**Post hoc declarado (2026-12-09, petición de Josep, sin ninguna métrica del 06 vista; informativo, no cambia la regla):**
- **Comparador físico `PM_VIENTO`:** PM FAO-56 con las entradas de Open-Meteo y el viento multiplicado por el cociente medio mensual SIAR/Open-Meteo de las **otras** estaciones incluidas (2004–2019, LOSO), con la implementación del E4.7 del 08 sin cambios (`wind_ratios`, `pm_viento` importadas). Frente a HGB-S0 en TEST 2020–2025: RMSE diario con IC de bloques estación-año y jackknife por estación, y MAE de la suma semanal en % con IC de bloques.
- **Sensibilidad de H6.1–H6.5:** bootstrap jerárquico (estaciones con reemplazo y, dentro, años; 2.000 réplicas, semilla 20261126) sobre el delta de RMSE diario, y modelo lineal mixto (como el 07: error semanal absoluto por estación-semana, método como efecto fijo, intercepto aleatorio por estación; `statsmodels.MixedLM`, REML). Se dice si el veredicto cambiaría; la regla usa la inferencia principal.

**Prueba en seco (`prueba_seco.sh`, Kaggle):** 5 estaciones (las 5 primeras con Open-Meteo de 2019 y 2020), DESARROLLO 2019 y TEST 2020; solo tiempos, sin métricas. Ensayo en este entorno (2 núcleos): 61 celdas en 20 s y un ajuste de tamaño real en 7,7 s → sesión completa estimada en ~2 h con 2 núcleos (~1 h con 4).

**Coste:** unas 1.200 celdas (10 modelos × estaciones incluidas en r = 0 y 160 de radio). El ajuste de HGB con ~650.000 filas tarda unos 7 s; se espera una sesión de Kaggle de 2–4 h (4 procesos de 1 hilo).

**Nota sobre H6.5:** el 03.4 ya ha concluido en Baleares que AgERA5 empeora el modelo (+0,083). H6.5 se calcula igual, porque está en los criterios congelados; si sale lo mismo, Open-Meteo sigue siendo solo de investigación.

## Resultados (2026-12-10; informe de `run.py report`, workflow `estudio06-informe`)

Kaggle: 1.430 celdas (127 estaciones × 10 modelos en r = 0 y 160 de radio), sesión de 431 min (`celdas_06.zip` en la release `datos-06`). Cohorte r = 0 en TEST 2020–2025: **275.529 días en 127 estaciones**; cohorte de radio: 86.817 días en las 40 del subconjunto, iguales en todos los r. Hiperparámetros elegidos una vez: `learning_rate` 0,03 y `max_leaf_nodes` 15; cortes de `media_wd`: d0 = 50 km y dmax = 100 km. Ficheros: `results/interpretation.json`, `metrics.csv`, `metrics_by_station.csv`, `curva_radio.csv`, `error_semanal.csv`, `post_hoc_servicio_baleares.csv`; predicciones en la release.

**Errores (r = 0, TEST 2020–2025).** RMSE diario y MAE de la suma semanal en % (la métrica de referencia; Baleares, HGB-S0: 7,9 %):

| Método | RMSE (mm/día) | Sesgo | MAE semanal |
|---|---|---|---|
| media (0,5 HGB-S0 + 0,5 IDW) | 0,544 | +0,06 | 9,2 % |
| IDW de la red | 0,568 | −0,01 | 9,4 % |
| HGB-S0 | 0,627 | +0,12 | 10,6 % |
| Open-Meteo con AHC | 0,609 | +0,10 | 10,1 % |
| PM de la estación vecina | 0,713 | −0,04 | 12,0 % |
| Open-Meteo crudo | 0,746 | +0,40 | 14,1 % |

**Hipótesis** (Δ = A − B en RMSE diario, IC95 de bloques estación-año):

| | Resultado | ¿Se cumple? |
|---|---|---|
| H6.1 media replica | media − HGB-S0 −0,083 [−0,100; −0,069]; media − IDW −0,024 [−0,034; −0,012] | **Sí** |
| H6.2 cruce | HGB-S0 − IDW: +0,051 (r 0), +0,032 (25), −0,022 [−0,054; +0,012] (50), −0,049 [−0,083; −0,013] (75), −0,066 [−0,102; −0,027] (100). Distancia de cruce (primer r con IDW − HGB-S0 ≥ +0,05): **100 km** | **No** (falla en 50 km) |
| H6.3 peso por distancia | media_wd − media: 0,000 (0), −0,000 (25), −0,002 [−0,003; 0,000] (50), +0,006 (75), +0,038 [+0,016; +0,061] (100) | **No** |
| H6.4 terreno | conjunto −0,035 [−0,056; −0,016]; estaciones de más de 400 m (40) −0,101 [−0,155; −0,051] | **Sí** |
| H6.5 AgERA5 | HGB-S0_AG − HGB-S0 −0,008 [−0,023; +0,005]; TOST ±0,05 equivalente | **Sí** |

**Regla aplicada (literal, fijada antes):** (1) H6.2 no se cumple → «el modelo no gana a la red ni lejos: el servicio solo aporta donde no hay red». (2) H6.1 → la media se confirma fuera de Baleares. (3) H6.3 no → el servicio mantiene la media fija. (4) H6.4 con Δ = −0,101 en las estaciones altas → el terreno entra en el modelo del servicio. (5) H6.5 → AgERA5 es la fuente del servicio (CC-BY).

**Lectura (no cambia la regla).** La frase de la regla 1 es más dura que los datos: el modelo solo gana a la IDW con IC < 0 a partir de 75 km y la regla exigía también 50 km, donde el IC toca el 0. La media gana a los dos componentes en r = 0 y, a 100 km, la media sigue siendo mejor que el modelo solo (por eso H6.3 falla: `media_wd` pasa a ser el modelo solo lejos de la red). La sensibilidad con la estación como unidad (abajo) hace más frágiles H6.1 (frente a la IDW), el cruce y el terreno: la regla usa la inferencia principal, pero estas tres conclusiones se apoyan en pocas estaciones independientes.

**Sensibilidad post hoc de H6.1–H6.5** (bootstrap jerárquico de estaciones y años; modelo mixto del error semanal absoluto con la estación como efecto aleatorio; declarada el 2026-12-09):

| Comparación | Principal | Jerárquico (IC95) | Mixto (mm/semana) | ¿Cambia el veredicto? |
|---|---|---|---|---|
| H6.1 media − HGB-S0 | −0,083 | [−0,125; −0,050] | −0,35 [−0,38; −0,32] | No |
| H6.1 media − IDW | −0,024 | [−0,047; +0,005] | −0,07 [−0,10; −0,04] | Con el jerárquico, sí |
| H6.2 HGB-S0 − IDW, 75 km | −0,049 | [−0,126; +0,032] | +0,08 [+0,02; +0,14] | Sí, con los dos |
| H6.2 HGB-S0 − IDW, 100 km | −0,066 | [−0,144; +0,023] | +0,05 [−0,01; +0,11] | Sí, con los dos |
| H6.4 terreno, conjunto | −0,035 | [−0,090; +0,010] | −0,06 [−0,09; −0,03] | Con el jerárquico, sí |
| H6.4 terreno, > 400 m | −0,101 | [−0,233; +0,011] | −0,33 [−0,39; −0,26] | Con el jerárquico, sí |
| H6.5 AgERA5 | −0,008 | [−0,045; +0,024] | −0,05 [−0,08; −0,01] | No |

En el error semanal, el modelo pierde frente a la IDW incluso a 75 km: su sesgo (+0,12 mm/día) se acumula en la semana.

**Informativos** (Δ RMSE con IC95 de bloques):
- **S2** (sensor de temperatura, humedad y radiación): HGB-S2 − HGB-S0 −0,074; media_S2 − media −0,041 → media_S2 0,503 mm/día y 8,4 % semanal, el mejor método.
- **S0 + IDW sin d1:** −0,034 frente a HGB-S0, pero +0,049 frente a la media.
- **AgERA5 crudo frente a Open-Meteo crudo:** −0,092.
- **Confirmación 2026** (enero–octubre, 37.805 días): media − HGB-S0 −0,108 [−0,129; −0,088]; media − IDW −0,014 [−0,027; −0,001]; HGB-S0_AG − HGB-S0 −0,011 [−0,029; +0,005].
- **I1 ERA5 del CDS:** HGB-S0_E5 − HGB-S0 +0,019 [+0,011; +0,026], peor en 87 de 127 estaciones; TOST equivalente (±0,05). media_E5 − media +0,014. Repite lo de Baleares: equivalente por poco y algo peor.
- **I2 entrenamiento 2017–2019:** −0,024 [−0,033; −0,015] frente a 2004–2019, con 138.009 filas frente a 685.730: los datos homogéneos (régimen IFS) pesan más que la cantidad.
- **I3 entorno regado:** HGB-S0_RIEGO − HGB-S0 −0,028 [−0,045; −0,012]; sobre el terreno −0,006 [−0,013; +0,003]. Spearman entre sesgo por estación y fracción verde a 1 km: 0,04 (sin relación).
- **Sin J01:** media − HGB-S0 −0,088; media − IDW −0,023; terreno −0,028; AgERA5 −0,003 (sin cambios de veredicto).
- **HGB_S0_2000** (adenda 2; Kaggle `solo2000`, 127 celdas, misma selección): RMSE 0,631 (sesgo +0,14) frente a 0,627 de HGB-S0; Δ +0,004 [+0,002; +0,006], equivalente por TOST; MAE semanal 10,7 % frente a 10,6 %. Tabla de los tres tramos de entrenamiento: 2017–2019 (138.009 filas) 0,603; 2004–2019 (685.730) 0,627; 2000–2019 (798.809) 0,631. **Más años antiguos no ayudan; los homogéneos recientes, sí.**
- **Balance hídrico del 05** (`balance_06.py`, modelo y métrica del 05 sin cambios; suelo franco-arenoso, lluvia SIAR de la propia estación, riego corregido por almacenamiento; 756 unidades estación-año válidas de 127 estaciones). Error absoluto medio del riego anual frente a usar la PM de la estación (sesgo entre paréntesis):

  | Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
  |---|---|---|---|---|---|---|
  | Open-Meteo crudo | 16,0 (+14,4) | 13,6 (+11,8) | 16,5 (+14,7) | 14,8 (+12,8) | 17,3 (+15,6) | 11,8 (+9,9) |
  | PM estación vecina | 12,3 (−0,3) | 11,8 (+0,1) | 13,7 (+0,2) | 12,6 (+0,2) | 13,4 (+0,2) | 11,0 (−0,1) |
  | OM + AHC | 10,3 (+5,2) | 9,5 (+4,5) | 10,9 (+5,5) | 10,2 (+5,0) | 11,7 (+6,4) | 8,7 (+4,1) |
  | IDW | 9,4 (+0,4) | 9,0 (+0,7) | 10,1 (+1,5) | 9,8 (+0,6) | 10,3 (+0,9) | 8,4 (+0,7) |
  | HGB-S0 | 11,1 (+4,8) | 10,6 (+4,4) | 11,3 (+5,5) | 11,1 (+4,6) | 12,5 (+5,8) | 9,4 (+3,8) |
  | HGB-S0 sin altitud (post hoc) | 9,8 (+4,3) | 9,0 (+3,9) | 10,3 (+4,8) | 9,5 (+4,0) | 11,2 (+5,1) | 8,1 (+3,3) |
  | HGB-S2 | 10,0 (+4,7) | 9,4 (+4,3) | 10,7 (+5,2) | 9,8 (+4,6) | 11,1 (+5,2) | 8,4 (+3,6) |
  | media | 9,4 (+2,6) | 9,1 (+2,7) | 9,8 (+3,5) | 9,3 (+2,6) | 10,7 (+3,2) | 8,1 (+2,2) |
  | media S2 | 8,9 (+2,5) | 8,7 (+2,5) | 9,3 (+3,3) | 9,0 (+2,6) | 10,0 (+3,1) | 7,7 (+2,1) |

  Lectura: como en Baleares, Open-Meteo crudo riega de más (+10 a +16 %) y cualquier corrección deja el error en el 8–13 %, dentro de la incertidumbre del Kc (±10–20 %). A diferencia de Baleares, HGB-S0 no es la mejor fuente para el riego: sobreriega un 4–6 % y la IDW y la media le ganan. La peor estación es AL12 en todos los cultivos (+55 a +68 % con HGB-S0).

**Post hoc (informativos, no deciden nada):**
- **HGB-S0 sin altitud** (2026-12-08): −0,058 [−0,081; −0,038] frente a HGB-S0; por altitud: 0–200 m −0,019, 200–400 m −0,005 (IC con 0), **400–800 m −0,152 [−0,217; −0,092]** (MAE semanal 13,4 % → 10,3 %), más de 800 m −0,041 (IC con 0). La altitud como variable empeora el modelo, sobre todo entre 400 y 800 m.
- **Modelo de servicio de Baleares sin reentrenar** (2026-12-08): RMSE 0,761 (sesgo −0,44) frente a 0,627 del HGB-S0 reentrenado (+0,134 [+0,102; +0,163]); MAE semanal 14,1 %, y 19,0 % por encima de 800 m. El modelo de Baleares no se traslada tal cual.
- **PM_VIENTO** (comparador físico, E4.7 del 08; 2026-12-09): RMSE 0,616 frente a 0,627 de HGB-S0; HGB-S0 − PM_VIENTO +0,012 [−0,011; +0,036] (jackknife por estación [−0,044; +0,067]); semanal 10,6 % frente a 10,4 %. La corrección física del viento iguala al modelo.

### Revisión del director (2026-12-10)

Las cifras del informe coinciden con `results/interpretation.json` y `results/metrics.csv`. Lo que sigue **no cambia la regla ni ningún veredicto**: es lectura. Las cuentas marcadas con (*) son exploratorias del director, hechas sobre `results/metrics_by_station.csv`: el RMSE conjunto se recompone de forma exacta a partir del RMSE y la n de cada estación, pero no llevan IC.

1. **HGB-S0 falla mucho en unas pocas estaciones de 740–800 m.** AL12 da 2,04 mm/día (sesgo +1,67) cuando Open-Meteo crudo da 0,84 y HGB-S0 sin altitud, 0,59. GR10 da 1,14 frente a 0,42 de la IDW, y J04, 1,22 frente a 0,79 del crudo. En **38 de 127 estaciones HGB-S0 es peor que Open-Meteo crudo** (*). **Hipótesis (sin comprobar):** J01 (Huesa, 779 m, la de los 70 días con `EtPMon` > 12) tiene una PM muy por encima de Open-Meteo (sesgo del crudo −1,08). Como sigue en el entrenamiento (el informativo «sin J01» solo la quita de la evaluación), HGB aprende con la altitud que «a ~780 m la ET0 real es mucho mayor que la de Open-Meteo» y lo aplica a sus vecinas en altitud. Es el mismo mecanismo que IB01 en Baleares: un dato estático que actúa de identificador.
2. **La regla 4 (terreno) depende de AL12.** En las estaciones de más de 400 m el terreno da −0,101. Sin AL12, −0,043, por debajo del −0,05 que exige la regla; sin AL12 ni GR10, −0,027 (*). Por estación, el terreno mejora en 64 de 127 (*). Quitar la altitud (−0,058) ayuda más que añadir el terreno (−0,035), y el brazo de terreno lleva la altitud dentro: el terreno arregla parte del daño que hace la altitud absoluta. No hubo brazo de terreno sin altitud.
3. **H6.5 (AgERA5): equivalente en el conjunto, pero peor en 81 de 127 estaciones** (*). La ventaja viene de AL12 y GR10, donde corrige el fallo de HGB-S0; sin AL12, +0,006 (*). La regla 5 no se puede aplicar tal cual: AgERA5 publica con unos 8 días de retraso (03.4), así que no sirve para «la semana pasada» de cada lunes, y en Baleares queda +0,083 peor. Lectura: fuente con licencia válida para entrenar y para históricos en la península; no es la fuente operativa del servicio.
4. **En Andalucía y Extremadura HGB-S0 no es el mejor método sin red.** El coeficiente mensual (OM + AHC, 0,609) y PM_VIENTO (0,616) le ganan en el conjunto (0,627). Sin altitud da 0,569, igual que la IDW (0,568). Su sesgo es de +0,12 (+0,19 en 2026), y entrenado con 2017–2019 baja a +0,03. En la curva de radio, el AHC da 0,595 en todos los radios, mejor que HGB-S0 en todos. Matiz: por estación, el AHC gana solo en 55 de 127 (*); el conjunto lo deciden unas pocas estaciones donde HGB-S0 falla.
5. **La distancia de cruce (100 km) cuelga de un hilo.** A 75 km, IDW − HGB-S0 = +0,0493, y el umbral era +0,05. La diferencia cambia de signo entre 25 y 50 km. Con la estación como unidad (bootstrap jerárquico), no hay cruce claro.
6. **H6.1 frente a la IDW:** la media gana (−0,024), pero el TOST la da equivalente (dentro de ±0,05), y en la semana queda 9,2 % frente a 9,4 %; gana en 83 de 127 (*). Con una red densa, la IDW hace casi todo. Frente a HGB-S0 la ventaja es clara (100 de 127) (*).
7. **H6.3 tenía un fallo de diseño (del director):** los cortes de `media_wd` se eligieron en r = 0, donde casi ninguna estación está a más de 50 km. La rejilla es plana (0,51956 frente a 0,51955) y los cortes 50/100 km son casi arbitrarios. Lo que sí enseña: a 100 km, la IDW todavía aporta a la media.
8. **El modelo mixto de la sensibilidad no trata la estación como unidad.** Con solo un intercepto aleatorio por estación, supone que la diferencia entre métodos es la misma en todas, y sus IC salen demasiado estrechos. Además mide otra métrica (el error semanal absoluto, donde el sesgo se acumula): por eso H6.2 cambia de signo con él. La sensibilidad fiable con la estación como unidad es el **bootstrap jerárquico**. Vale también para leer el 07 (v7.2, donde el mixto es informativo).
9. **Pendiente para el cierre:** diagnóstico de AL12, GR10 y J04 (¿todo el periodo o un tramo?, ¿desaparece el fallo sin J01 en el entrenamiento?), con las predicciones de la release; la fila del 06 del README principal; y «Lo que sabemos hoy».

**Salvedades:** QA de estación automático y estructural (no la auditoría forense de Baleares); el subconjunto de radio son 40 estaciones; varias conclusiones dependen de la unidad de inferencia (ver la sensibilidad); la sesión de Kaggle tardó 431 min frente a ~1,5 h estimados en la prueba en seco (la estimación con datos sintéticos no recogía la carga real).

### Diagnóstico post hoc (declarado el 2026-12-10; motivo: revisión del director; no cambia ninguna regla)

Script: `diagnostico_post_hoc.py` (predicciones de la release y PM de `datos-06`); salida: `results/diagnostico_post_hoc.json` y `results/diagnostico_mensual.csv`.

**1. ¿El fallo de HGB-S0 es de todo el periodo o de un tramo? De todo el periodo.** En TEST 2020–2025, por año:

| Estación (altitud) | Sesgo de HGB-S0 por año (mm/día) | RMSE HGB-S0 | RMSE Open-Meteo crudo | HGB-S0 peor que el crudo |
|---|---|---|---|---|
| AL12 (Tíjola, 776 m) | +1,49 a +1,82 | 1,87–2,21 | 0,71–0,95 | 6 de 6 años; 71 de 72 meses |
| GR10 (Padul, 747 m) | +0,73 a +1,03 | 0,99–1,28 | 0,93–1,30 | 5 de 6 años; 37 de 72 meses |
| J04 (Sabiote, 791 m) | +0,60 a +1,10 | 1,11–1,43 | 0,54–1,05 | 6 de 6 años; 56 de 71 meses |
| J01 (Huesa, 779 m) | −1,18 a −1,57 | 1,53–1,94 | 1,22–1,57 | 6 de 6 años; 70 de 71 meses |

En AL12, GR10 y J04 el error es una sobreestimación estable, todos los años y en casi todos los meses: no es un tramo de datos malos. HGB-S0 sin altitud lo quita casi entero en AL12 (RMSE 0,48–0,65) y en J04 en parte; en GR10 la IDW sigue siendo mucho mejor (0,36–0,45). J01 va al revés: todos los métodos la infravaloran (sesgo de Open-Meteo crudo −0,9 a −1,2; IDW −1,4 a −1,7).

**3. J01: la PM es correcta para sus entradas, y la dispara el viento.**
- PM de la referencia frente a `EtPMon` de SIAR: 8.214 días, sesgo +0,025, RMSE 0,08, correlación 0,9997. Días con ET0 > 12: 63 en la PM y 64 en `EtPMon`, todos de mayo a agosto, repartidos en 19 años (2004–2026, sin un tramo concentrado).
- **Viento:** J01 mide 3,9 m/s de media frente a 1,45 m/s de J02 (Pozo Alcón, 881 m), la vecina más cercana (14 km), **todos los años de 2004 a 2026** (3,6–4,3 frente a 1,3–1,6). Su PM media es 4,89 mm/día frente a 3,45 de J02.
- Días con ET0 > 12 frente a la climatología del mismo mes en J01: viento +2,6 m/s (6,3 frente a 3,8), humedad media −11 puntos, humedad máxima −19, temperatura máxima +3,1 °C; radiación igual. Frente a J02 el mismo día: viento +3,9 m/s, humedad media −5, temperaturas +1,4 a +2,4 °C. La PM de J01 esos días es 12,5 de mediana frente a 8,1 de J02.
**2. HGB-S0 sin J01 en el entrenamiento** (LOSO r = 0, mismos hiperparámetros; Kaggle `sinj01`, 127 celdas, `celdas_06_sinj01.zip`; Δ = sin J01 − HGB-S0 con IC95 de bloques):

| Ámbito | RMSE HGB-S0 (sesgo) | RMSE sin J01 (sesgo) | Δ [IC95] |
|---|---|---|---|
| Conjunto (127) | 0,627 (+0,12) | 0,602 (+0,11) | −0,025 [−0,042; −0,010] |
| Más de 400 m (40) | 0,758 (+0,18) | 0,689 (+0,12) | −0,069 [−0,114; −0,029] |
| AL12 | 2,043 (+1,67) | 0,998 (+0,72) | −1,044 [−1,072; −1,012] |
| GR10 | 1,143 (+0,86) | 1,140 (+0,84) | −0,003 [−0,007; +0,003] |
| J04 | 1,224 (+0,81) | 0,940 (−0,50) | −0,284 [−0,556; −0,037] |

**Lectura:** la hipótesis del director se cumple **en parte**. Quitar J01 del entrenamiento reduce a la mitad el error de AL12 y da la vuelta al sesgo de J04: en las dos, buena parte del fallo era J01. Pero AL12 sigue en 1,0 (sin la variable altitud queda en 0,59), y **GR10 no cambia**: su fallo no viene de J01. Quitar la altitud (−0,058 en el conjunto) ayuda más que quitar J01 (−0,025). En J01 las predicciones son idénticas, como debe ser: su propio pliegue ya la dejaba fuera del entrenamiento.

- **Lectura:** J01 es un emplazamiento con mucho más viento que su entorno, de forma constante en 23 años, no un sensor que falla en un tramo. La PM sigue a sus entradas. Si ese viento es representativo del sitio o un efecto de la exposición del sensor no se puede saber con estos datos; para el entrenamiento, J01 enseña a HGB-S0 una ET0 muy alta a ~780 m.

## Riesgos

- Referencia calculada y estaciones en parcelas de regadío (como en Baleares).
- Hiperparámetros fijos para todos los ajustes: por coste; declarado.
- La curva de radio usa 40 estaciones; sus IC lo reflejan.
- Descargar Open-Meteo para cientos de puntos y 22 años lleva días con la API gratuita: hay que empezar ya.

## Adenda 4 (2026-12-07, congelada antes de calcular la PM)

[`config/thresholds_v6_4.json`](../../config/thresholds_v6_4.json): se excluyen del universo las estaciones **bajo plástico** (H102 y H103 pasaban el prefiltro y podían entrar, porque aquí la PM se calcula con las variables). Regla sobre el nombre del catálogo; vale también para el 07. Las sustituciones en el mismo sitio no filtran información (solo una de cada pareja pasa el prefiltro). Los valores extremos de J01 no se tocan; informativo sin J01.
