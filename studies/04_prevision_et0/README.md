# Estudio 04: previsión de ET0 a 0–7 días (enfoque)

Estado: **FASE B EN CURSO (captura; sin veredicto hasta el 2027-11-30)**. Criterios congelados: `config/thresholds_v4.json` y su adenda `config/thresholds_v4_1.json` (congelada el 2026-12-08, PR #117) y `config/thresholds_v4_2.json` (2026-12-16: capturas repetidas y emisiones ECMWF recuperadas). Modelos entrenados (2026-12-08); seguimiento semanal descriptivo preparado. Sección «Fase B». La fase A (exploratoria, 2026-12-03) está más abajo.

## Dos fases

| Fase | Datos | Qué hace | Veredicto |
|---|---|---|---|
| **A, exploratoria** (hecha) | Previsiones históricas de Open-Meteo por horizonte (*previous runs*, 2024-01-20/2024-03-07 a 2025-12-31) contra la PM de SIAR; `historical_forecast` resultó no separar el horizonte | Construye la cadena: descarga por horizonte, agregación diaria, ET0 PM de la previsión de ECMWF, comparadores y HGB por horizonte. Afina el diseño | No. Todo es exploratorio y se declara así |
| **B, confirmatoria** (cuando haya ≥ 12 meses de capturas) | Capturas propias tal como se emitieron: Open-Meteo `daily_forecast` (desde 2026-11-26) y ECMWF abierto (desde 2026-11-27), más las previsiones de SIAR y AEMET de Capitulo-1 | Evaluación fuera de muestra en el año capturado, con criterios congelados antes | Sí, con `thresholds_v4.json` |

Por qué así: la fase A puede mirar todo lo que quiera porque no decide nada. La fase B usa datos que **aún no existen**, así que sus criterios se congelan antes de que existan: es el prerregistro más limpio de todo el proyecto.

**Ojo:** para la fase B hará falta la PM de SIAR de 2026–2027. Hoy `data/reference/` llega a 2025; habrá que ampliarla desde Capitulo-1 (SIAR Sync).

## Qué se quiere saber

¿Se puede dar la ET0 de los próximos días en una ubicación de Baleares con un error conocido por horizonte, mejor que las alternativas gratuitas? Es la parte con más valor de uso (programar el riego de la semana) y la menos cubierta por lo que ya existe.

## Diferencia clave con el estudio 03.2

El estudio 03.2 usa **reanálisis** (`archive`): datos del pasado, consistentes, que llegan con unos 5 días de retraso. Una previsión tiene otro error, que crece con el horizonte. Un modelo entrenado con reanálisis y aplicado a previsión hereda una corrección pensada para otro tipo de dato. Por eso:

- El modelo de previsión se entrena con **previsiones tal como se emitieron**, no con reanálisis.
- Aplicar el modelo del estudio 03.2 a la previsión es solo un comparador más, no el método.

## Diseño previsto (a concretar en el protocolo)

- **Objetivo:** PM_FAO56_V1 de SIAR del día D+L, con L = 0…7 días.
- **Entradas:** previsión de Open-Meteo emitida el día D para D+L (ET0, temperaturas, radiación, humedad, viento), día del año, altitud; opcionalmente las últimas observaciones de SIAR disponibles en D (corrección con el error reciente).
- **Evaluación:** RMSE, MAE y sesgo por horizonte L; leave-one-station-out como en el estudio 03.2.
- **Comparadores:**
  - Open-Meteo crudo (su ET0 prevista).
  - Open-Meteo prevista + AHC mensual.
  - Modelo del estudio 03.2 aplicado a la previsión (transferencia reanálisis → previsión).
  - Persistencia: la PM de hoy como valor de D+L.
  - Climatología: PM media de ese día del año en la estación.
  - La previsión de ET0 que publica SIAR, si se dispone de sus emisiones (captura de Capitulo-1).
- **Habilidad:** mejora respecto a persistencia y a climatología por horizonte. Un modelo que no gana a la persistencia en D+1 no aporta.

## Datos y calendario

| Fuente | Qué aporta | Desde |
|---|---|---|
| `historical_forecast` de Open-Meteo | costura de las primeras horas de cada pasada: horizonte ≈ 0, **no sirve para horizontes** | 2023 o antes |
| Previsiones anteriores de Open-Meteo (*previous runs*) | previsiones por horizonte L = 1..7 (horarias con sufijo `_previous_dayN`; agregadas a diario en `normalize.py`) | `best_match` 2024-01-20, `ecmwf_ifs025` 2024-03-07 (ver [inventario](inventario/README.md)) |
| Captura propia `daily_forecast` (Open-Meteo) | previsión de 16 días tal como se emitió, fuera de muestra; solo investigación (API no comercial) | 2026-11-26 |
| Captura propia `ecmwf-forecast` (ECMWF datos abiertos, CC-BY-4.0) | IFS 0,25°, 00z y 12z, 4 puntos de rejilla por estación, T, Td, viento, radiación y lluvia hasta D+10; **fuente con licencia para el servicio** | desde el primer disparo del workflow |
| Captura propia `oficial-forecast` (SIAR y AEMET) | previsión oficial para comparar: ET0 prevista de SIAR (la suministra AEMET) y previsión municipal de AEMET (Tmáx, Tmín, HR, viento, lluvia; sin ET0 ni radiación), 9 estaciones, 3 capturas al día. Ver [CAPTURAS.md](CAPTURAS.md) | AEMET 2026-11-27; SIAR sin previsión publicada desde el 24-11-2026 |

La captura propia es la única evaluación realmente fuera de muestra, pero necesita meses: al menos un año para cubrir todas las estaciones del año. Mientras tanto, los productos históricos de Open-Meteo permiten construir y probar la cadena.

## Preguntas abiertas (las responde la fase A)

1. ~~Qué producto histórico de Open-Meteo da el horizonte de forma fiable y con qué variables.~~ Resuelta por la fase A: *previous runs* (`best_match` o `ecmwf_ifs025`), con todas las variables de S0, desde 2024; ver [inventario](inventario/README.md).
2. ~~Si la previsión de SIAR guarda su ET0 prevista o solo variables meteorológicas.~~ Resuelta el 27-11-2026: guarda la ET0 prevista (y Kc, ETc, Pe), y SIAR indica que la previsión la suministra AEMET. Ver [CAPTURAS.md](CAPTURAS.md).
3. ~~Si conviene un modelo por horizonte o uno con L como entrada.~~ Fase A: uno por horizonte, por poco (ver informe).
4. Cómo comunicar la incertidumbre (intervalos por cuantiles) en el servicio.

## Captura ECMWF

Workflow `.github/workflows/ecmwf_forecast.yml` (cron 09:40 y 21:40 UTC) y `tools/capture_ecmwf.py`. Guarda en `data/raw/ecmwf_ifs/<estación>/` los 4 vecinos de rejilla de cada variable y paso (cada 3 h hasta 144 h, cada 6 h hasta 240 h), con el mismo manifiesto. Los campos globales no se guardan.

Comprobado (fase A): descarga los 6 parámetros y 65 pasos (0–144 h cada 3 h, 150–240 h cada 6 h). El paso a diario está en `src/openmeteo_et0/ecmwf_daily.py` y la tabla en `data/processed/ecmwf_ifs_daily.csv` (la regenera el workflow); en una pasada 00z de invierno el día local tiene 8 pasos hasta D+5 y 4 desde D+6. Tmax y Tmin del día se derivarán de los pasos de 3 h (aproximación: el máximo real puede caer entre pasos); si hace falta, añadir `mx2t3`/`mn2t3` si están en la emisión abierta. El conjunto de miembros (ENS) para intervalos se añade más adelante.

## Plan de previsión (resumen)

1. Entrenar con previsiones **tal como se emitieron**; objetivo PM SIAR de D+L.
2. Rivales: persistencia, climatología, ET0 prevista cruda, previsión de SIAR y de AEMET (capturas del Capitulo-1), modelo del 03.2 aplicado a la previsión.
3. Referencia de la literatura (EE. UU., Medina y Tian, HESS 2020): error relativo semanal 8–11 %, diario 13–20 %, persistencia semanal ~22 %. Mejor comunicar sumas semanales en verano.
4. Después: intervalos con el conjunto de ECMWF.

## Licencias

Open-Meteo: datos CC BY 4.0, API gratuita solo no comercial. ECMWF datos abiertos: CC-BY-4.0 (citar a ECMWF). SiAR (MAPA): citar la fuente; uso comercial por confirmar con el MAPA.

## Fase B: preparación (2026-12-08)

Criterios: `config/thresholds_v4.json` (congelado) + adenda `config/thresholds_v4_1.json`: entrenamiento hasta el 2026-10-31 (la PM de referencia acaba ahí), test desde la fecha objetivo **2026-12-09** hasta el 2027-11-30, emisión = hora real de captura, mitad de semana con L = 0, salvedad de entradas en P4_5.

**Antes de congelar**: *previous runs* `best_match` e `ecmwf_ifs025` de 2026-01-01 a 2026-11-30 descargadas con `backfill` (hash en el manifiesto). Entrenamiento disponible: `best_match` 2024-01-20 → 2026-10-31 sin huecos; `ecmwf_ifs025` 2024-03-07 → 2026-10-31 salvo el 17–23 de abril de 2026 (hueco de la API). La captura `forecast` pide la HR y el viento horarios desde el 2026-12-08 (PR #106): antes no se podía aplicar el HGB.

**Modelos** (`faseB/entrenar.py`, salida en `faseB/modelos/`, SHA256 y parámetros en `faseB/modelos/manifest.json`): un HGB por horizonte L = 0..7 y por producto (`previous_runs`, `previous_runs_ifs025`); entradas S0 del 03.2 sobre la variable prevista + sin/cos del día del año, Ra y altitud; rejilla y selección del 03.2 (LOSO interno). Por cada (producto, L): `final` (9 estaciones: servicio y seguimiento) y `pliegue_IBxx` (sin IBxx, con su propia selección: evaluación LOSO de la fase B). scikit-learn 1.9.1. En el repo van los 16 `final` (7,9 MB) y el manifiesto con el SHA256 de los 160; los 144 de los pliegues (~68 MB) no se suben: `entrenar.py` los regenera **bit a bit** en el mismo entorno (comprobado el 2026-12-08 con dos modelos) y se verifican contra el manifiesto antes de la evaluación.

**Seguimiento semanal descriptivo** (`faseB/seguimiento.py`, cada lunes): para cada semana lunes–domingo cerrada desde el 2026-12-14, el error de la suma con la emisión del lunes (L = 0..6), HGB final y Open-Meteo crudo, por estación. Verdad: PM_FAO56_V1 cuando esté en `data/reference`; mientras tanto, la EtPMon que publica SIAR (sonda O1 del servidor), marcada como tal. Salida en `results/seguimiento/`. No evalúa hipótesis: es la regla 6 de la v4.

**Para la web**: `src/openmeteo_et0/prevision04.py` (`cargar_modelos`, `filas_captura`, `predecir`, `acierto_semana`). `acierto_semana(lunes, modelos)` devuelve un dict listo para JSON con, por estación, la previsión diaria, la real, las sumas, el error y el aviso de que no es el veredicto.

**Captura ECMWF**: `ecmwf_daily.py` saca también el viento máximo (máximo de los pasos), input del HGB (adenda 4.1).

**Referencia del test** (2026-12-21): `data/reference/reference_2026_11.csv` (noviembre, Capitulo-1 `datos_siar_v3`) y `reference_2026_12.csv` (1–18 de diciembre, sonda O1 con `tools/siar_o1_a_crudo.py`: última captura completa por día, que recoge las revisiones), ambas con `tools/build_reference_from_raw.py`, manifiesto y SHA256. Comprobado antes: control 2025 superado, enero–octubre de 2026 reproducido byte a byte, y en el solape 28-10 a 01-12 (314 estación-día) las dos fuentes dan las 21 variables idénticas y la misma PM. IB08 no tiene datos de SIAR desde el 10-12 (salvo el 12). Diciembre se amplía por tramos ya barridos. **Pendiente**: el código de la evaluación final (se escribe antes del 2027-11-30 y no se ejecuta hasta entonces).

### Auditoría independiente (encargo 12, Capitulo-1 PR #116): arreglos de código (2026-12-31)

Sin tocar criterios ni mirar errores de la fase B.

- **A1** (`cli.run_daily_forecast`): la emisión de Open-Meteo se fechaba con el día UTC; ahora con el **día local de Madrid** del momento de cada petición, y cada estación guarda la hora de su propia petición. Las 288 capturas anteriores tenían las dos fechas iguales: ninguna emisión guardada cambia.
- **A3** (`ecmwf_daily.build_ecmwf_daily`): una captura que no da ningún día (o que no se puede leer) ya no se marca vista, así que no tapa una captura posterior completa de la misma pasada. Con las capturas actuales no cambia nada (612 pasadas antes y después).
- Confirmados y pendientes de decisión (protocolo o evaluador; no se han cambiado): A2 (día de UTC+1 fijo en *previous runs* frente a día civil con horario de verano en el servicio y en ECMWF), A4 (disponibilidad de la PM de D−1 para la persistencia a la hora de emisión), A5 (pliegues sin versionar y `entrenar.py` reescribe el manifiesto al regenerar), A6 (`weekly` de la fase A acepta siete filas con un horizonte repetido y suma NaN como 0: no reutilizar en el evaluador). Detalle en el PR de esta sección.

## Fase A: informe exploratorio (2026-12-03)

> Versión en lenguaje llano: [FASE_A_ANALISIS_SENCILLO.md](FASE_A_ANALISIS_SENCILLO.md).

> **Exploratorio. Sin veredicto.** Todo lo de esta sección es fase A: se miró todo lo que se quiso y no decide nada. No se ha usado ninguna fila desde 2026-12-01 ni ninguna captura propia (salvo para comprobar que la captura ECMWF se lee; tests en `tests/test_ecmwf_daily.py`).

### Qué se hizo

- **Inventario** ([inventario/README.md](inventario/README.md)): solo *previous runs* da horizonte; `historical_forecast` es horizonte ≈ 0; las variables diarias con sufijo no existen (se agregan las horarias); Single Runs dio HTTP 400 (no comprobado).
- **Descarga** con el workflow `backfill` (productos nuevos `previous_runs` y `previous_runs_ifs025`, 2024-01-01 a 2025-12-31, crudo con hash en el manifiesto; PR #89). Unas 4.500 llamadas ponderadas en total.
- **Cadena ECMWF** propia a diario y ET0 PM (`ecmwf_daily.py`, PR #89).
- **Comparación** (`run.py`): LOSO (9 particiones), objetivo PM_FAO56_V1 de D+L, fechas objetivo 2024-01-20 (o 2024-03-07 con IFS) a 2025-12-31; ~6.000 filas por horizonte. Fecha de emisión D = fecha objetivo − L. Métodos:
  - `PERS_Dm1`: PM IDW de la red del día D−1 (lo que se conoce de verdad al emitir); `PERS_D`: del día D (la definición de la propuesta v4, optimista).
  - `CLIMA`: media de PM de la red en DESARROLLO (2004–2019), día del año ±15.
  - `RAW`: ET0 prevista de Open-Meteo; `RAW_AHC`: × AHC mensual transferido (reanálisis, DESARROLLO, como el 03.2).
  - `HGB_S0_32`: HGB-S0 del 03.2 (reanálisis) aplicado a la previsión.
  - `HGB_L`: HGB entrenado con previsiones tal como se emitieron, un modelo con L como input; `HGB_PL`: un modelo por horizonte; `HGB_L_ERR`: `HGB_L` + error reciente de la red (IDW de PM − previsión L=0 en D−1). Rejilla y selección del 03.2 (LOSO interno); en todas las particiones salió `learning_rate` 0,1 y 31 hojas.

Resultados en `results/<producto>/` (`metrics_by_lead.csv`, `metrics_weekly.csv`, `metrics_by_station_lead.csv`, `bootstrap_blocks.csv`, `predictions.csv.gz`, `run_info.json`).

### RMSE por horizonte (mm/día), Open-Meteo `best_match`

| L | PERS_Dm1 | PERS_D | CLIMA | RAW | RAW_AHC | HGB_S0_32 | HGB_L | HGB_PL | HGB_L_ERR |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0,801 | 0,690 | 0,680 | 0,644 | 0,436 | 0,438 | 0,409 | **0,387** | 0,411 |
| 2 | 0,827 | 0,801 | 0,680 | 0,655 | 0,458 | 0,455 | 0,417 | **0,404** | 0,417 |
| 3 | 0,838 | 0,826 | 0,681 | 0,680 | 0,490 | 0,491 | 0,425 | **0,420** | 0,426 |
| 4 | 0,852 | 0,838 | 0,681 | 0,683 | 0,528 | 0,527 | 0,451 | **0,451** | 0,448 |
| 5 | 0,883 | 0,852 | 0,682 | 0,761 | 0,596 | 0,589 | 0,474 | **0,463** | 0,471 |
| 6 | 0,882 | 0,883 | 0,682 | 0,815 | 0,646 | 0,641 | 0,492 | **0,484** | 0,489 |
| 7 | 0,887 | 0,882 | 0,683 | 1,159 | 0,826 | 0,838 | 0,525 | 0,523 | **0,518** |

Error relativo (MAE / PM media): HGB_PL 10,2 % en D+1 y 13,5 % en D+7; persistencia 19,9–22,7 %; climatología 17 %.

### Con el modelo ECMWF IFS 0,25° (`ecmwf_ifs025`, desde 2024-03-07)

| L | PERS_Dm1 | CLIMA | RAW | RAW_AHC | HGB_S0_32 | HGB_L | HGB_PL |
|---|---|---|---|---|---|---|---|
| 1 | 0,821 | 0,696 | 0,750 | 0,500 | 0,480 | 0,461 | **0,437** |
| 3 | 0,853 | 0,695 | 0,792 | 0,551 | 0,539 | 0,480 | **0,454** |
| 5 | 0,899 | 0,695 | 0,835 | 0,603 | 0,600 | 0,509 | **0,481** |
| 6 | 0,898 | 0,696 | 1,085 | 0,857 | 0,938 | **0,513** | 0,521 |
| 7 | 0,905 | 0,696 | 1,196 | 0,823 | 0,923 | 0,523 | **0,514** |

### Suma semanal D+1..D+7 (por estación y emisión con los 7 días)

| Método | `best_match`: MAE (mm) | rel. | rel. JJA | `ecmwf_ifs025`: rel. | rel. JJA |
|---|---|---|---|---|---|
| PERS_Dm1 | 3,57 | 17,7 % | 13,4 % | 17,5 % | 13,4 % |
| CLIMA | 2,52 | 12,5 % | 9,7 % | 12,4 % | 9,7 % |
| RAW | 3,55 | 17,6 % | 10,7 % | 21,6 % | 13,3 % |
| RAW_AHC | 1,73 | 8,6 % | 6,6 % | 10,4 % | 9,6 % |
| HGB_S0_32 | 1,78 | 8,9 % | 7,5 % | 11,2 % | 10,4 % |
| HGB_L | 1,76 | 8,7 % | 7,0 % | 9,8 % | 8,3 % |
| **HGB_PL** | **1,64** | **8,1 %** | **6,5 %** | **9,0 %** | **7,6 %** |

Por estación del año (`best_match`, HGB_PL): invierno 12,2 %, primavera 7,0 %, verano 6,5 %, otoño 11,6 % (persistencia 27, 17, 13 y 24 %). Coincide con la referencia de la literatura (8–11 % semanal) y con la persistencia ~17 % que ya se había visto.

### Qué funciona (lectura exploratoria)

1. **La persistencia no es un rival en ningún horizonte.** En una ubicación sin estación, la PM de la red de ayer (IDW) ya es peor que la climatología en D+1 (0,80 frente a 0,68). La pregunta «a qué horizonte deja de ganar a la persistencia» tiene respuesta trivial: **el modelo gana en los 7** (−0,36 a −0,40 mm/día, IC95 lejos de 0). La persistencia queda como suelo, no como criterio exigente.
2. **El rival que importa es la ET0 prevista con un coeficiente mensual (`RAW_AHC`).** HGB_PL le saca −0,05 en D+1–2 (IC95 por bloques estación-mes [−0,067; −0,031]), −0,07 a −0,08 en D+3–4 y −0,13 a −0,30 en D+5–7. En D+1 la ventaja está en el límite del umbral práctico de 0,05.
3. **Entrenar con previsiones tal como se emitieron compensa frente a transferir el modelo del reanálisis**, y más cuanto mayor es el horizonte: HGB_S0_32 está a +0,05 de HGB_PL en D+1 y a +0,3 en D+7 (con IFS, +0,4 en D+6). El modelo del reanálisis no sabe que la previsión empeora.
4. **Salto en D+6/D+7 por cambio de resolución temporal.** Con IFS, desde D+6 Open-Meteo agrega pasos de 6 h (el rango diurno se estrecha); con `best_match`, en D+7 cambia el modelo que da la previsión (ICON no llega a D+7, según el inventario). La ET0 cruda salta de 0,8 a 1,1–1,2; el modelo entrenado por horizonte lo absorbe. Lo mismo pasará con la captura ECMWF propia (4 pasos al día desde D+6).
5. **Un modelo por horizonte es algo mejor que uno con L como input**: −0,022 en D+1 [−0,031; −0,013], −0,013 en D+2, y 0 a −0,011 de D+3 a D+7 con `best_match`; con IFS, −0,02 a −0,04 hasta D+5 y empate en D+6–7. Diferencias por debajo del umbral práctico: cualquiera de las dos vale; **propongo uno por horizonte** (más simple de auditar, captura el salto de D+6 sin depender de que L lo explique).
6. **El error reciente de la red no aporta** (HGB_L_ERR − HGB_L entre −0,007 y +0,003).
7. **`best_match` es algo mejor que IFS 0,25°** (0,39 frente a 0,44 en D+1, en periodos casi iguales), pero IFS es la fuente con licencia comercial y la de la captura propia. La distancia (≈ +0,05) es del orden de la del 03.4.2 entre ERA5 y Open-Meteo.

### Bloques del bootstrap

- Autocorrelación del error de HGB_L por estación: 0,30–0,34 a 1 día, 0,15 a 7 días, 0,10 a 30 días. Correlación del error de HGB_PL entre estaciones el mismo día: 0,03 (D+1) a 0,15 (D+7). La persistencia es otra cosa: todas las estaciones de prueba usan casi la misma red, así que su error sí va junto entre estaciones.
- Ancho del IC95 en D+1, HGB − PERS_Dm1: semana-estación 0,056 (880 bloques), **mes-estación 0,075 (210)**, año-estación 0,104 (18), semana de red 0,144 (103), mes de red 0,177 (24). HGB_PL − RAW_AHC: mes-estación 0,036, semana de red 0,029. Con un año de test (fase B), año-estación deja 9 bloques: inservible.
- Propuesta: **bloques estación-mes** (108 en un año), que cubren la autocorrelación de hasta ~1 mes; **sensibilidad con semana de red** (52 bloques), obligatoria en las comparaciones con la persistencia, donde el IC se duplica (sigue lejos de 0). Los IC de esta sección son exploratorios.

### Salvedades

- **Separación solo espacial**: HGB_L/PL se entrenan y evalúan en 2024–2025 (otras estaciones). La fase B añade la separación temporal.
- **`previous_dayN` es algo optimista**: cada hora sale de la pasada emitida al menos N×24 h antes, sin retraso de publicación; una previsión operativa a D+N lleva de media unas 12 h más de plazo. En la fase B el modelo entrenado así se aplica a capturas reales: parte del error extra será esto.
- ~22 meses, con dos inviernos y dos veranos a lo sumo; el invierno de 2024 empieza el 20 de enero (o en marzo con IFS).
- La PM IDW de D−1 supone que SIAR publica el día anterior a tiempo (L25 / O1 lo dirá).
- `best_match` cambia de modelos con el tiempo y con el horizonte sin avisar.

### Respuestas a las preguntas de la fase A

| Pregunta | Respuesta exploratoria |
|---|---|
| ¿Qué producto da el horizonte? | *previous runs* (`best_match`, `ecmwf_ifs025`), desde 2024 |
| ¿A qué horizonte deja de ganar a la persistencia? | A ninguno de 1–7: la persistencia es más débil que la climatología |
| ¿Un modelo por horizonte o L como input? | Por horizonte, por poco (≤ 0,02 mm/día) |
| ¿Qué bloques? | Estación-mes; sensibilidad semana de red |
| ¿Mantiene HGB su ventaja con previsión? | Sí, si se entrena con previsiones; transferido del reanálisis, solo hasta D+3–4 |
