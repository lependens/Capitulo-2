# Estudio 06: Andalucía y Extremadura — distancia de cruce, media modelo + red, terreno y fuente con licencia

Estado: **PLAN**, criterios congelados en `config/thresholds_v6.json` al fusionar el PR que los crea (2026-12-01), **antes de que exista en el repo ningún dato de PM de estas regiones**. Prompt de ejecución en `PROMPT_CHAT.md`. **Adenda 1** (`config/thresholds_v6_1.json`, antes de ver ninguna PM): QA de estación automático y estructural (la auditoría forense de Capitulo-1 solo existe para Baleares), prefijos de provincia del catálogo SIAR y prefiltro de descarga por fechas de alta y baja. **Adenda 2** (`config/thresholds_v6_2.json`): informativo de cantidad de datos, HGB-S0 entrenado con 2000–2019 frente al principal (2004–2019), sin cambiar nada más. **Adenda 3** (`config/thresholds_v6_3.json`, aprobada el 2026-12-02): informativos I1 ERA5 del CDS (confirmar la candidata del 03.4.2), I2 HGB-S0 entrenado solo con 2017–2019, I3 entorno regado (NDVI de verano de Sentinel-2) en ablación con el terreno, I4 error semanal y sesgo por estación.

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

**Adenda 4 en el código (2026-12-07, antes de calcular la PM):** `catalogo.py` saca del universo toda estación con «bajo plástico» en el nombre (sin mayúsculas ni tildes): H102–H107; `catalogo_descarga.csv` pasa de 130 a 128 (salen H102 y H103) y el manifiesto lista las excluidas. `lista.py` y `run.py` fallan si alguna aparece en la lista. Informativo «sin J01» (métricas, H6.1, terreno y AgERA5) y, en el error semanal, el **MAE de la suma semanal en %** (métrica de referencia del proyecto; Baleares, semana pasada con HGB-S0: 7,9 %). Los SIAR de Capitulo-1 llegan hasta el 2025-12-31: la confirmación 2026 (informativa) queda sin datos y se dice así.

**Post hoc declarado (2026-12-08, petición de Josep, antes de ver ningún resultado del 06; informativo, no decide nada):** el modelo de servicio de Baleares (`prototipo_web/modelo/hgb_s0.joblib`, SHA256 de su ficha) aplicado **sin reentrenar** a la cohorte r = 0 de TEST 2020–2025: error diario, error semanal (MAE de la suma semanal en %) y por clase de altitud (0–200, 200–400, 400–800, > 800 m), junto al HGB-S0 reentrenado en Andalucía y Extremadura sobre las mismas filas. Se omite (y se dice) si el SHA256 o la versión de scikit-learn no coinciden con la ficha. Salida: `results/post_hoc_servicio_baleares.csv`.

**Post hoc declarado (2026-12-08, petición de Josep, antes de ver ningún resultado del 06; informativo, no decide nada):** `HGB_S0_SIN_ALT`, el HGB-S0 sin la variable `altitude_m` (mismos hiperparámetros, LOSO r = 0), frente a HGB-S0 en TEST 2020–2025: global y por clase de altitud (0–200, 200–400, 400–800, > 800 m), con el bootstrap pareado y el MAE de la suma semanal en %. Añade 127 celdas (~10 min en Kaggle).

**Post hoc declarado (2026-12-09, petición de Josep, sin ninguna métrica del 06 vista; informativo, no cambia la regla):**
- **Comparador físico `PM_VIENTO`:** PM FAO-56 con las entradas de Open-Meteo y el viento multiplicado por el cociente medio mensual SIAR/Open-Meteo de las **otras** estaciones incluidas (2004–2019, LOSO), con la implementación del E4.7 del 08 sin cambios (`wind_ratios`, `pm_viento` importadas). Frente a HGB-S0 en TEST 2020–2025: RMSE diario con IC de bloques estación-año y jackknife por estación, y MAE de la suma semanal en % con IC de bloques.
- **Sensibilidad de H6.1–H6.5:** bootstrap jerárquico (estaciones con reemplazo y, dentro, años; 2.000 réplicas, semilla 20261126) sobre el delta de RMSE diario, y modelo lineal mixto (como el 07: error semanal absoluto por estación-semana, método como efecto fijo, intercepto aleatorio por estación; `statsmodels.MixedLM`, REML). Se dice si el veredicto cambiaría; la regla usa la inferencia principal.

**Prueba en seco (`prueba_seco.sh`, Kaggle):** 5 estaciones (las 5 primeras con Open-Meteo de 2019 y 2020), DESARROLLO 2019 y TEST 2020; solo tiempos, sin métricas. Ensayo en este entorno (2 núcleos): 61 celdas en 20 s y un ajuste de tamaño real en 7,7 s → sesión completa estimada en ~2 h con 2 núcleos (~1 h con 4).

**Coste:** unas 1.200 celdas (10 modelos × estaciones incluidas en r = 0 y 160 de radio). El ajuste de HGB con ~650.000 filas tarda unos 7 s; se espera una sesión de Kaggle de 2–4 h (4 procesos de 1 hilo).

**Nota sobre H6.5:** el 03.4 ya ha concluido en Baleares que AgERA5 empeora el modelo (+0,083). H6.5 se calcula igual, porque está en los criterios congelados; si sale lo mismo, Open-Meteo sigue siendo solo de investigación.

## Riesgos

- Referencia calculada y estaciones en parcelas de regadío (como en Baleares).
- Hiperparámetros fijos para todos los ajustes: por coste; declarado.
- La curva de radio usa 40 estaciones; sus IC lo reflejan.
- Descargar Open-Meteo para cientos de puntos y 22 años lleva días con la API gratuita: hay que empezar ya.

## Adenda 4 (2026-12-07, congelada antes de calcular la PM)

[`config/thresholds_v6_4.json`](../../config/thresholds_v6_4.json): se excluyen del universo las estaciones **bajo plástico** (H102 y H103 pasaban el prefiltro y podían entrar, porque aquí la PM se calcula con las variables). Regla sobre el nombre del catálogo; vale también para el 07. Las sustituciones en el mismo sitio no filtran información (solo una de cada pareja pasa el prefiltro). Los valores extremos de J01 no se tocan; informativo sin J01.
