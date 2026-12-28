# Estudio 06.4: previsión de la ET0 de la semana que viene (Andalucía y Extremadura)

Estado: **FASE A CALCULADA (2026-12-28); FASE B EN CURSO** (captura ECMWF desde el 2026-12-12 y Open-Meteo desde el 2026-12-22; veredicto el 2027-11-30). Criterios en [`config/thresholds_estudio_06_4.json`](../../config/thresholds_estudio_06_4.json), congelados al fusionar el PR que los crea (2026-12-11). Prompt en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Resultado de la fase A (2026-12-28)

**Ninguno gana a la climatología con solidez: la previsión sigue «experimental» y la web enseña la climatología como referencia** (adenda 1, punto 4; con la regla original sale lo mismo). Error de la suma semanal: modelo 9,7 %, corrección sencilla 10,5 %, climatología de la propia estación 10,4 %.

- **H64.1:** se cumple con el IC principal (−0,7 puntos), no es sólida. **H64.2:** no. **H64.3:** equivalentes con ±5 puntos; el modelo falla 0,8 puntos menos, por debajo de los 1,5 de la adenda.
- **Post hoc, exploratorio:** frente a la climatología interpolada de otras estaciones (lo que habría en una finca sin estación, 12,4 %), el modelo gana por 2,7 puntos y la corrección sencilla por 1,9.
- Falta el informativo HGB_PL_IFS (segunda mitad de enero), que no cambia nada.

**Informe completo, con las 126 estaciones: [INFORME_FASE_A.md](INFORME_FASE_A.md).**

## Por qué

Para decidir el riego hay que saber la ET0 de **la semana que viene**. En Baleares, el 04 (fase A, exploratoria) dio un error semanal del 8,1 % con un HGB por horizonte y del 8,6 % con Open-Meteo × AHC, frente al 12,5 % de la climatología y el 17,7 % de la persistencia. En la península no hay nada validado: la web la mostrará como «experimental, sin error conocido» hasta que este estudio lo mida.

## Diseño en pocas palabras

- **126 estaciones** de la lista limpia del 06.1.
- **Previsiones tal como se emitieron:** *previous runs* de Open-Meteo, disponibles desde 2024, la misma fuente que el 04.
- **Entrenamiento** con fechas hasta 2024; **test** de enero de 2025 a octubre de 2026.
- **Estaciones no vistas:** 10 grupos de estaciones; cada una se evalúa con modelos entrenados sin su grupo. Es la misma partición que el marcador de la web.
- Aquí no hay fase exploratoria: los métodos ya se conocen por Baleares y se fijan antes.

## Métodos

| | Método | En sencillo |
|---|---|---|
| CLIMA | climatología de la estación | «lo normal para estas fechas» |
| PERS | persistencia | «como la semana pasada» |
| RAW | Open-Meteo tal cual | la previsión cruda |
| **RAW_AHC** | Open-Meteo × coeficiente mensual | la corrección sencilla |
| **HGB_PL** | un HGB por horizonte, sin altitud | el modelo |
| M\*_PREV | M\* del 06.1 sobre la previsión | comparador |

**Métrica:** error de la suma de la semana D+1..D+7, en %, como el 04.

## Hipótesis y regla

| | Pregunta | Se cumple si |
|---|---|---|
| H64.1 | ¿El modelo gana a la climatología? | HGB_PL mejor que CLIMA |
| H64.2 | ¿La corrección sencilla gana a la climatología? | RAW_AHC mejor que CLIMA |
| H64.3 | ¿Valen lo mismo? | equivalentes (margen del 5 %) |

1. Si alguno gana a la climatología **con solidez**, la web quita el «sin error conocido» y da su error medido.
2. Si son equivalentes, se sirve el más sencillo (RAW_AHC).
3. Si ninguno gana con solidez, la previsión sigue «experimental» y la web enseña la climatología como referencia.
4. El veredicto operativo lo da la **fase B**: captura propia desde ya y veredicto el 2027-11-30, como en Baleares.

## Fase B: empezar a capturar ya

Las previsiones que no se guardan el día que salen ya no se pueden recuperar. Por eso, desde ya:
- Captura de **ECMWF** abierto en las 126 estaciones: no gasta cupo de Open-Meteo.
- Captura de **Open-Meteo** cuando acabe la descarga del 07, o desde el registro de la web si ya cubre esos puntos.

### Modelos congelados y seguimiento (2026-12-28, antes del 4 de enero)

Criterios: el JSON original y la [adenda 2](../../config/thresholds_estudio_06_4_adenda2.json). Código: [`fase_b.py`](fase_b.py).

**Congelado** en [`modelos_fase_b/`](modelos_fase_b/), con SHA256, entorno y datos de origen en `manifest.json`: los 70 HGB_PL de la fase A (10 grupos × 7 horizontes; reproducen sus predicciones hasta el redondeo), los coeficientes mensuales, y las climatologías diarias propia e interpolada. Cargar solo con scikit-learn 1.9.1.

| | Decisión (antes de usar ninguna emisión del periodo) |
|---|---|
| B1 | Cuentan las emisiones desde el **2027-01-04** en todas las hipótesis: para H64.4–H64.6 lo fija la adenda; para H64.1–H64.3 es la primera semana completa con captura hasta D+7 |
| B2 | Emisión = primera descarga de la web de cada día, hecha ese mismo día (hora de Madrid). L = fecha prevista − fecha de emisión, de 1 a 7 |
| B3 | H64.4 y H64.6 usan RAW_AHC sin la estación evaluada (adenda 2). H64.1–H64.3 usan el de la fase A, sin su grupo. Se informan los dos |
| B4 | CLIMA_IDW: IDW (potencia 2) de las climatologías de las otras 125, ±7 días como CLIMA |
| B5 | Verdad: PM_FAO56_V1 (`data/referencia_fase_b/pm.csv`). En los días que ese fichero aún no cubre, la EtPMon de SIAR, marcada; en los que sí cubre, un día sin PM válida queda sin verdad, como en la fase A. El 2027-11-30 solo es veredicto si toda la verdad es PM; si no, sale «provisional» |
| B6 | Seguimiento semanal descriptivo: semana de lunes a domingo con la emisión del domingo anterior (D+1..D+7), solo HGB_PL, RAW_AHC y Open-Meteo crudo, sin intervalos ni comparación con la climatología |
| B7 | Lecturas con corte en 31-3, 30-6, 30-9 y 30-11 de 2027; el código se niega a calcular hipótesis antes. Solo entran semanas acabadas dentro del corte |

- **Seguimiento:** workflow [`estudio064_seguimiento.yml`](../../.github/workflows/estudio064_seguimiento.yml), los jueves a las 10:37 UTC. Salida en `results/fase_b/`. Primera semana: 4–10 de enero.
- **Lecturas:** `fase_b.py lectura --corte 2027-03-31`, a mano, pasado el corte.
- **ET0 de referencia (2026-12-29):** [`referencia_b.py`](referencia_b.py) calcula la PM_FAO56_V1 de las 126 desde el 2027-01-01 con las capturas diarias de SIAR (`data/raw/siar_peninsula/capturas/`) y el mismo código del 06. No hay que esperar a SIAR Sync. El workflow del jueves la rehace entera, porque el barrido recoge las revisiones de SIAR.
  - **Control superado** ([`control_pm.json`](results/fase_b/control_pm.json)): reproduce la PM del 06 en octubre de 2026 (3.865 días, diferencia 0). En noviembre las capturas dan lo mismo que Capitulo-1 en 2.474 de 2.475 días salvo el redondeo (Capitulo-1 guarda 2 decimales; la captura, 3); la PM difiere 0,001 mm de media y 0,007 como mucho. Frente a la EtPMon de SIAR (5.401 días, 8-11 a 26-12): error medio 0,009 mm, sesgo −0,002, correlación 0,999; en las mismas fechas de 2020–2025 el error medio era 0,018.
  - El criterio de noviembre pedía al principio entradas idénticas y no se cumplía por el redondeo; se corrigió después de verlo a «iguales salvo redondeo».
  - CC106 y CC13 están de baja y no tienen capturas: la fase B se evalúa como mucho en 124 estaciones.
- **Pendiente:** la vía con la captura propia de ECMWF, que se está guardando y es informativa.
- **Tests:** `tests/test_estudio_06_4_fase_b.py`, con emisiones inventadas (en Actions se saltan: no instala numpy).

### Captura ECMWF de las 126 (2026-12-12)

- Workflow [`estudio064_ecmwf.yml`](../../.github/workflows/estudio064_ecmwf.yml), un intento cada 4 h (minuto 50; antes, 10:10 y 22:10 UTC) para las emisiones 00z y 12z, con el mismo `tools/capture_ecmwf.py` que Baleares (opciones nuevas `--stations-csv` y `--raw-dir`): 4 vecinos de rejilla IFS 0,25° de 2t, 2d, 10u, 10v, ssrd y tp, pasos 0–240 h.
- Estaciones: [`data/estaciones_064.csv`](data/estaciones_064.csv), las 126 de la lista limpia del 06.1 (90 de Andalucía, 36 de Extremadura), regenerable con `datos064.py estaciones`. CC106 (baja 2025-01-23) y CC13 (baja 2026-10-22) se capturan igual: son puntos, no cuestan nada.
- Crudos fuera de git (~1,2 MB por emisión): un `.tar` por ejecución en la release `datos-06-4`; en git, `data/raw_ecmwf/manifest.csv` (SHA256 de cada respuesta) y `data/assets.csv` (SHA256 de cada `.tar`).
- **Primera captura comprobada:** emisión 2026-12-12 00z, 126 estaciones, asset `ecmwf_20261212T092600Z.tar` (1,3 MB, SHA256 coincide), hashes de las 126 respuestas correctos y tabla diaria con `ecmwf_daily.py` (D+1..D+9, 8 pasos al día hasta D+5 y 4 desde D+6). Tarda ~27 min por emisión.
- **Intentos (2026-12-16, acordado con el chat de capturas):** cada intento pide solo lo que falta en el manifiesto y salió hace 24 h o menos (`--max-edad-h 24`), y repite la descarga si se corta (`--reintentos 3`). No duplica emisiones. `fetched_at_utc` guarda la hora real de cada captura. Las de más de 24 h no se piden: serían recuperadas y siguen el criterio de abajo.
- Fuente: ECMWF, datos abiertos en tiempo real, CC BY 4.0.

### Estado de la captura (2026-12-16)

8 de las 10 emisiones del 12 al 16 de diciembre capturadas en las 126 estaciones. Faltan las dos del 14: la de 00z falló en el servidor (`StopIteration` al leer el GRIB) y la de 12z se canceló. Ya no se pueden recuperar (los datos abiertos solo se publican unos días).

### Subidas perdidas del 18 y 19-12 (corregido el 2026-12-21)

Dos ejecuciones subieron su `.tar` a la release pero no su manifiesto, por un conflicto en `assets.csv` con el otro workflow del 06.4. Desde entonces los CSV se unen (`merge=union`) y, si no se consigue subir, el workflow acaba en rojo (`subir_manifiesto.sh`). No se perdió ningún dato; estos dos assets **no están en `assets.csv` y no se usan**:

- `ecmwf_20261218T213042Z.tar`: emisión 2026-12-18 12z. Se volvió a capturar el 19-12 a las 06 UTC, dentro de la ventana de 24 h, con las 126 respuestas idénticas (mismo SHA256).
- `openmeteo_20261219T210915Z.tar`: 41 trozos de `previous_runs`, descargados de nuevo el 20-12.

### Código de la fase A (2026-12-28, antes de cruzar ninguna previsión real con la PM)

[`fase_a.py`](fase_a.py) (datos, métodos e informe) y [`estadistica064.py`](estadistica064.py) (suma semanal, bootstrap, hipótesis y regla). Importa sin copiar las piezas del 04, 03.1.2, 03.2, 06 y 06.1. Probado solo con **datos inventados**. Con datos reales se ha hecho únicamente lo que no enseña ningún error de la previsión: cobertura de `best_match` (126 estaciones, ningún día vacío) y control con 2017–2019 (la PM es la del 06, los 10 grupos son los de la web y el AHC da sus mismos valores).

`calcular` se niega a usar datos reales mientras quede algún trozo de `best_match` por descargar o haya código sin confirmar en git. **Cambio del 2026-12-28, antes de calcular (Josep, PR #324):** ya no espera a `ecmwf_ifs025`, que solo alimenta el informativo HGB_PL_IFS; ese queda «pendiente» y lo añade después `anadir-ifs`, que copia tal cual hipótesis, reglas y demás informativos (con test).

Decisiones de implementación (lo que el JSON no concreta):

| | Decisión |
|---|---|
| A1 | CLIMA: media de la PM de **la propia estación** en 2004–2019 en los 15 días centrados en la fecha (±7; `climatology` del 04). Es un rival exigente: los demás métodos no ven la estación |
| A2 | PERS_Dm1: IDW (potencia 2) de las otras 125 en D−1, repetida los 7 días |
| A3 | RAW_AHC: coeficiente mensual medio de 2017–2019 de las estaciones **de los otros nueve grupos** (la web quita solo la propia estación) |
| A4 | HGB_PL: las 12 columnas de M\* (S0 sin altitud), hiperparámetros del 06 sin selección, un modelo por grupo y horizonte, fechas objetivo hasta 2024-12-31. MSTAR_PREV: las versiones de M\* sin el grupo de la estación (las del marcador de la web); M\* completo se da aparte, informativo |
| A5 | Cohorte: filas del test con PM válida (PASS/WARN) y todos los métodos de `best_match`. IFS se compara en su cohorte común, para no recortar la principal. Semana = emisión con los 7 días en la cohorte; hay una por día, así que se solapan |
| A6 | Deltas en puntos de % de la suma real media. Bloques estación-mes y semana ISO de red según el primer día (D+1) |
| A7 | Bootstrap jerárquico: estaciones y, dentro, meses (solo hay dos años). 2.000 réplicas, semilla 20261126 en los tres |
| A8 | **Sólida** = IC95 por debajo de 0 en los tres esquemas. H64.3: IC90 dentro de ±5 puntos con bloques estación-mes |
| A9 | La regla original se aplica literal y, tras la adenda 1, solo se informa. Si sirve un método que no gana a la climatología con solidez y el otro sí, no elige: avisa y decide el director |

**Tests** (`tests/test_estudio_06_4_fase_a.py`): tres mundos inventados en los que se sabe qué debe salir (gana la corrección sencilla, gana el modelo, no gana nadie); triplicar la PM del test o la del grupo de la estación no cambia las predicciones que no deben verla; deltas a mano y todas las ramas de la regla. En Actions se saltan (no instala numpy): se pasan en local.

**Margen (resuelto por la adenda 1, antes de calcular):** H64.3 se informa con sus ±5 puntos, pero qué se sirve lo decide `regla_servicio`: HGB_PL solo si gana a RAW_AHC por 1,5 puntos o más y con los tres IC95 por debajo de 0. El informe da también los puntos ganados o perdidos y qué habría salido con la regla original.

**Adenda 1 (2026-12-28, antes de calcular):** [`thresholds_estudio_06_4_adenda1.json`](../../config/thresholds_estudio_06_4_adenda1.json). Las hipótesis se informan con sus criterios originales. Para elegir qué se sirve, el modelo tiene que ganar a la corrección sencilla por **al menos 1,5 puntos** (unos 0,05 mm/día) y con solidez; si no, se sirve la sencilla.

### Criterio para emisiones recuperadas (fijado el 2026-12-16, antes de ver resultados de la fase B)

- **Análisis principal:** solo emisiones capturadas en su ventana normal (lo que la web habría podido mostrar ese día). **Ventana normal** (precisado el 2026-12-17, PR #237 de capturas): `fetched_at_utc` ≤ hora base de la emisión + 24 h, sea cual sea el intento que la capturó; con eso la D+1 sigue siendo previsión de futuro. Más tarde de 24 h = recuperada. Las recuperadas después de una réplica de ECMWF no cuentan; las dos del 14-12 quedan como huecos.
- **Archivo:** como en el 04, las recuperadas van al mismo manifiesto (`data/raw_ecmwf/manifest.csv`), sin cambiar su formato, con `source=<réplica>` en el campo `url`, su `fetched_at_utc` y su SHA256. Se separan al analizar por `source` y por la regla de 24 h. Solo valen si son IFS 0,25° con los mismos campos.
- **Sensibilidad:** se repite el análisis incluyéndolas y se informa de la diferencia (debería ser nula: la emisión es la misma).
- Vale igual para el seguimiento semanal del 04.

### Captura de Open-Meteo de las 126 (desde la emisión del 2026-12-22)

Sale de la descarga diaria de la web (`fase_B.captura` del JSON: «la toma del registro de la web si ya la cubre»). El registro solo guarda la ET0, y HGB_PL necesita también temperatura, humedad, viento y radiación, así que `tools/guardar_prevision_126.py` conserva la respuesta cruda de los lotes de estaciones en `data/raw_om_diario/`, con manifiesto y SHA-256. No gasta cupo adicional. Las emisiones del 22 al 27-12 se rescatan de los artefactos de la web (detectado por el director el 28-12). Cambio de archivo, no de criterios.

**D+7 (2026-12-28, antes del inicio del periodo de la adenda 2):** la descarga de la web pedía de hoy a D+6, así que ninguna emisión anterior permite la suma D+1..D+7. Desde este cambio los lotes de las 126 estaciones piden un día más (`forecast_days=8`, ~9 llamadas ponderadas al día); la web lo descarta y su registro no cambia. Las emisiones guardadas antes no dan ninguna semana evaluable.

### Idea (no congelada): previsión oficial de AEMET y SiAR

Capturar también la previsión de AEMET (OpenData, predicción por municipio) y la que publique SiAR (MAPA), si la hay, en los puntos de las 126 estaciones, para comparar la ET0 del método congelado con la previsión oficial. Antes hay que ver: qué variables dan (AEMET por municipio no da radiación ni ET0), horizonte, licencia y clave de API, y cómo pasar de municipio a estación. Si sale adelante será un estudio o anexo aparte, con sus propios criterios fijados antes de mirar resultados; no cambia nada de lo congelado del 06.4.

## Cupo de Open-Meteo (orden)

**Cambio de orden (Josep, 2026-12-28, antes de calcular ningún error):** `best_match` está completo y es lo único que necesitan H64.1–H64.3 y la regla de servicio. `ecmwf_ifs025` (202 trozos, ~22.400 llamadas) solo alimenta el informativo HGB_PL_IFS, así que pasa detrás de la lluvia del 05.3 y de todo el estudio 10. **La fase A se puede calcular ya con `best_match`; HGB_PL_IFS se añade después** y no cambia ningún veredicto. No se toca ningún criterio congelado.

Orden original:

1. Descarga del 07 (en marcha, ~1 día).
2. *Previous runs* de este estudio: unas 60.000 llamadas ponderadas (~14 veces lo del 04), repartidas en varios días para dejar sitio a la web.
3. Web de la península, al día.

El chat propone el reparto antes de lanzar.
