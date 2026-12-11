# Capitulo-2

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25024994.svg)](https://doi.org/10.5281/zenodo.25024994)

> **Web (prototipo):** https://lependens.github.io/Capitulo-2/ · **Estado del proyecto:** [`ESTADO.md`](ESTADO.md) · **Cítalo:** Iglesias Franco, J. M. (2026). *Capitulo-2* [software]. Zenodo. https://doi.org/10.5281/zenodo.25024994 (DOI de todas las versiones; ver [`CITATION.cff`](CITATION.cff))

Tras conseguir en Capitulo 1 el estado de ET0 v2, se propone revisar si se han obtenido resultados competitivos tomando como referencia OPEN-METEO, para revisar si se podria establecer un modelo o modelos competitivos para uso agronomico mejor a la competencia o a lo que se ofrece actualmente.

Origen de los modelos y la referencia: [Capitulo-1](https://github.com/lependens/Capitulo-1). Este repo solo contiene lo necesario para comparar con Open-Meteo y para los estudios que salgan de ahi; no duplica la documentacion de Capitulo-1.

## Que hay aqui

| Ruta | Contenido |
|---|---|
| `config/stations.csv` | Las 9 estaciones SIAR activas de Baleares (coordenadas del catalogo; longitud decimal **derivada** del formato nativo, solo para consultar a Open-Meteo) |
| `config/thresholds.json` | Criterio de exito del estudio 01, **fijado antes de ver resultados** |
| `src/openmeteo_et0/` | Descarga, almacenamiento con hash, normalizacion y metricas (solo libreria estandar de Python) |
| `data/raw/` | Respuestas originales de la API (`.json.gz`), nunca se sobrescriben; `manifest.csv` con fecha de consulta, URL y SHA256 |
| `data/processed/` | Tablas diarias derivadas de lo crudo (reconstruibles) |
| `config/thresholds_v2.json` | Criterios del estudio 02, **fijados antes de ejecutarlo** |
| `data/v2/` | Predicciones ET0 V2 2020-2025 exportadas de Capitulo-1 (con manifiesto y SHA256) |
| `data/reference/` | Referencia PM_FAO56_V1 congelada (subconjunto de Capitulo-1) con su manifiesto y SHA256 |
| `studies/02_openmeteo_ahc/` | Estudio 02: Open-Meteo + AHC (ajuste ≤2019, test 2020-2025) frente a V2 |
| `config/thresholds_v3.json` | Criterios del estudio **03.2** (congelados con el PR #8; conserva su nombre original porque su SHA256 consta en los manifiestos del 03.1 y 03.2 y lo lee el código del 03.1) |
| `config/thresholds_v3_1.json` | Criterios del estudio 03.1 (congelados antes de ejecutar) |
| `studies/03_1_loso_inputs_siar/` | Estudio 03.1 (ejecutado): modelos de pocos inputs SIAR de V2 en estaciones no vistas; justifica el cambio de rumbo |
| `config/thresholds_v3_1_2.json` | Criterios del estudio 03.1.2 (congelados antes de ejecutar) |
| `studies/03_1_2_loso_sensor_red/` | Estudio 03.1.2 (ejecutado): sensor local + red SIAR del día y previsión a D+1; conclusiones y propuestas en las Partes X y XI de su README |
| `studies/03_2_loso_openmeteo_ml/` | Estudio 03.2 (ejecutado): Open-Meteo corregido con ML, evaluado en estaciones no vistas (leave-one-station-out). Criterios en `config/thresholds_v3.json` |
| `config/thresholds_v3_3.json` | Criterios del estudio 03.3 (congelados al crearlo) |
| `studies/03_3_om_red_residual/` | Estudio 03.3 (ejecutado): Open-Meteo + ML + red SIAR del día, y objetivo residual. Criterios en `config/thresholds_v3_3.json` |
| `config/thresholds_v3_5.json` | Criterios del estudio 03.5 (congelados al crearlo, antes de mirar 2026) |
| `studies/03_5_confirmacion_2026/` | Estudio 03.5 (ejecutado; O1 en curso): confirmacion en 2026 de las medias modelo + red y comprobaciones operativas |
| `config/thresholds_v3_4.json`, `studies/03_4_agera5/`, `tools/fetch_agera5.py` | Estudio 03.4 (ejecutado): AgERA5 como fuente con licencia comercial; descarga por punto desde el CDS (workflow `agera5_backfill`) |
| `config/thresholds_v3_4_1.json`, `studies/03_4_1_agera5_paridad/` | Estudio 03.4.1 (ejecutado): AgERA5 frente a Open-Meteo con los mismos inputs; producto `agera5_hr` de `tools/fetch_agera5.py` |
| `config/thresholds_v5_1.json`, `studies/05_1_lluvia_kc_dual/` | Estudio 05.1 (ejecutado): lluvia corregida, Kc dual y error semanal |
| `config/thresholds_v5_2.json`, `studies/05_2_lluvia_sin_estacion/` | Estudio 05.2 (plan): la lluvia de una finca sin pluviometro en Baleares (AEMET, radar, satelite) |
| `config/thresholds_v6.json`, `studies/06_andalucia_extremadura/` | Estudio 06 (plan): Andalucia y Extremadura |
| `config/thresholds_estudio_06_1.json`, `studies/06_1_limpieza_hgb/` | Estudio 06.1: limpieza de la referencia y HGB renovado (Andalucia y Extremadura); modelo M\* en `modelo/` |
| `config/thresholds_estudio_06_2.json`, `studies/06_2_sesgo_sitio/` | Estudio 06.2: el sesgo del sitio (mapa de correccion, sensor en la finca, calibracion con pocas semanas, margen de error) |
| `config/thresholds_v7.json`, `studies/07_validacion_externa/` | Estudio 07 (plan, criterios congelados): validacion externa en Castilla-La Mancha, Murcia y Galicia |
| `config/thresholds_v8.json`, `studies/08_robustez_comunicacion/` | Estudio 08 (ejecutado, post hoc): robustez para la comunicacion (IC por estacion, HGB-S0 con 2017-2019, descriptivos E4) |
| `config/thresholds_v8_1.json`, `studies/08_1_robustez_2/` | Estudio 08.1 (ejecutado, post hoc): robustez 2 (2026 por estacion, comparadores sin red, sesgo por anio y ciclos del IFS, comparador fisico completo, skill, distancias) |
| `config/thresholds_v9.json`, `studies/09_viento_entorno_baleares/`, `tools/download_09.py`, `data/raw_09/` | Estudio 09 (ejecutado): viento SiAR frente a AEMET y entorno regado SIGPAC en Baleares; AEMET 2004-2019 y fichas en `data/raw_09/`, paginas SIGPAC en la release `datos-09` |
| `prototipo_web/` | Prototipo web Baleares (plan): «cuánto regar esta semana», gratis y sin anuncios |
| `config/thresholds_v4.json` | Criterios de la fase B del estudio 04 (PROPUESTA; se congelan antes de evaluar con las capturas) |
| `config/thresholds_v5.json` | Criterios del estudio 05 (congelados en el PR #35, con la tabla de cultivos y suelos de FAO-56) |
| `studies/05_balance_hidrico/` | Estudio 05 (ejecutado): cuánto cambia el riego según la fuente de ET0 (balance FAO-56, 6 cultivos, 2 suelos) |
| `tools/export_siar_lluvia.py` | Exporta la lluvia diaria SIAR de Capitulo-1 a `data/reference/` con SHA256 (estudio 05) |
| `docs/TRASPASO_DIRECTOR.md` | Resumen para el chat director o revisor: papel, metodología, estado y próximos pasos |
| `docs/COMO_ACTUALIZAR.md` | Qué se actualiza (README de estudio, README principal, ideas) en cada avance |
| `docs/IDEAS_Y_MEJORAS.md` | Documento vivo: lo aprendido, líneas de investigación, publicación y cómo rentabilizar |
| `studies/04_prevision_et0/` | Estudio 04: previsión de ET0 a 1–7 días; fase A (exploratoria) hecha, fase B con capturas propias |
| `tools/capture_ecmwf.py` | Captura de la previsión abierta de ECMWF (CC-BY-4.0) en los puntos de las estaciones |
| `studies/01_et0_vs_pm/` | Estudio 01: ET0 de Open-Meteo frente a PM_FAO56_V1 y frente a las formulas V2 |
| `tools/export_reference.py` | Extrae de `classical-baselines.csv` (Capitulo-1, 56 MB) solo 2020-2025 y las columnas necesarias |
| `.github/workflows/` | `daily_forecast` (Open-Meteo, diaria), `ecmwf_forecast` (ECMWF, 00z y 12z), `backfill` (descarga historica manual), `tests` |

## Hoja de ruta (seguir en orden)

Cada paso nace de lo que dejo el anterior. Los criterios de exito se congelaron **antes** de ejecutar (carpeta `config/`).

| # | Estudio | Pregunta | Resultado clave | Estado |
|---|---|---|---|---|
| 1 | [01 - Open-Meteo frente a PM](studies/01_et0_vs_pm/README.md) | La ET0 de Open-Meteo, se parece a la PM calculada de SIAR? Que variable de rejilla falla? | Cohorte de 19.251 pares estacion-dia (2020-2025); el error viene sobre todo del viento y del rango diurno de temperatura de la rejilla. Criterio: [`thresholds.json`](config/thresholds.json) | Ejecutado |
| 2 | [02 - Open-Meteo + AHC](studies/02_openmeteo_ahc/README.md) | Corrigiendo Open-Meteo con un coeficiente por estacion (AHC), compite con las ANN de V2? | RMSE 0,752 (crudo) -> 0,534 / 0,454 / 0,427 (AHC anual / estacional / mensual). Las ANN con radiacion medida ganan; las de solo temperaturas pierden; Valiantzas empata en mensual. Criterio: [`thresholds_v2.json`](config/thresholds_v2.json) | Ejecutado |
| 3 | [03.1 - Pocos inputs SIAR en estacion no vista](studies/03_1_loso_inputs_siar/README.md) | Los modelos de pocos inputs de V2, funcionan en una estacion que no han visto (LOSO)? | No: degradan fuera de su estacion, HS-Ra no compensa y las ANN con altitud se rompen. Justifica el cambio de rumbo. Criterio: [`thresholds_v3_1.json`](config/thresholds_v3_1.json) | Ejecutado |
| 4 | [03.2 - Open-Meteo + ML en estacion no vista](studies/03_2_loso_openmeteo_ml/README.md) | Open-Meteo como entrada de un modelo entrenado con otras estaciones, supera a Open-Meteo + AHC? | HGB con las mismas variables de Open-Meteo (S0): RMSE 0,433 frente a 0,483 (AHC transferido) y 0,752 (crudo); con Tmax/Tmin (S1) 0,411 y con HR (S2) 0,396. Techo local 0,427. Las ANN fallan por extrapolar altitud (IB01). Criterio: [`thresholds_v3.json`](config/thresholds_v3.json) | Ejecutado (PR #11) |
| 5 | [03.1.2 - Sensor local + red SIAR](studies/03_1_2_loso_sensor_red/README.md) | Con sensor propio y estaciones vecinas, cuanto mejora la estimacion en una estacion no vista? | Solo con piranometro, sensor + red gana a la IDW (0,362 frente a 0,434; con 3 vecinas 0,343); con termohigrometro empata (0,435) y con termometro pierde (0,455). La red mejora siempre al sensor solo, pero como input falla fuera de la isla. Post hoc, la media termohigrometro + IDW da 0,410 (0,489 frente a 0,612 en Ibiza). A d+1 gana a la persistencia, pero el sensor no aporta. Criterio: [`thresholds_v3_1_2.json`](config/thresholds_v3_1_2.json) | Ejecutado (PR #27) |
| 6 | [03.3 - Open-Meteo + ML + red, y objetivo residual](studies/03_3_om_red_residual/README.md) | Anadir la red SIAR del dia a Open-Meteo + ML mejora a ambos? Deja de romperse la ANN si predice la correccion? | No: la red como input (S0+R1) no mejora a HGB-S0 (0,444 frente a 0,433) y empeora fuera de isla (+0,12 a +0,17); el objetivo residual no arregla la ANN (falla por la altitud). Post hoc, la media HGB-S0 + IDW da 0,377 y aguanta en F2. Criterio: [`thresholds_v3_3.json`](config/thresholds_v3_3.json) | Ejecutado (PR #28) |
| 7 | [03.5 - Confirmacion 2026](studies/03_5_confirmacion_2026/README.md) | La media modelo + IDW de la red del dia (0,377 sin sensor, 0,358 con termohigrometro, post hoc) se confirma en 2026, que ningun estudio ha usado? Y como se monta el servicio (latencia de SIAR, Open-Meteo reciente, red de ayer)? | Si: la media HGB-S0 + IDW se confirma con interes practico (0,388 frente a 0,439 de HGB-S0 y 0,457 de la IDW; C1 -0,052, C2 -0,069); con termohigrometro tambien, pero por poco (-0,026). Con la Open-Meteo del mismo dia HGB-S0 pierde solo +0,023; con la red de ayer la media deja de servir (+0,139). Latencia de SIAR (O1) en medicion. Criterio: [`thresholds_v3_5.json`](config/thresholds_v3_5.json) | Ejecutado (PR #38; O1 en curso, PR #39) |
| 7b | [03.4 - AgERA5, fuente con licencia comercial](studies/03_4_agera5/README.md) | HGB-S0 con AgERA5 (Copernicus, CC-BY, diario, con ET0 FAO-56) da lo mismo que con Open-Meteo? | No: con AgERA5 HGB-S0 empeora (0,516 frente a 0,433; Δ +0,083 [+0,064; +0,103]; 2026 +0,076), aunque AgERA5 crudo sea algo mejor que Open-Meteo crudo (−0,040). AgERA5 no pasa a fuente del servicio ni del 06; publica con 8 días de retraso. Criterio: [`thresholds_v3_4.json`](config/thresholds_v3_4.json) | Ejecutado (PR #45–#56; cierre en el PR del informe) |
| 8 | [04 - Prevision de ET0 a 1-7 dias](studies/04_prevision_et0/README.md) | Se puede predecir ET0 a 1-7 dias corrigiendo la prevision (Open-Meteo, ECMWF) mejor que la persistencia y que la prevision oficial? | Fase A (exploratoria, sin veredicto): solo *previous runs* da horizonte (desde 2024); un HGB por horizonte entrenado con previsiones da 0,39-0,52 mm/dia de D+1 a D+7 y ~8 % en la suma semanal (persistencia ~17 %, que pierde incluso con la climatologia); el rival real es la ET0 prevista x AHC (8,6 %). Fase B: criterio [`thresholds_v4.json`](config/thresholds_v4.json) en PROPUESTA revisada | Fase A ejecutada (PR #89 codigo, informe en el PR del informe); fase B espera capturas |
| 9 | [05 - Balance hidrico por fuente de ET0](studies/05_balance_hidrico/README.md) | Cuanto cambia el riego de una temporada segun la fuente de ET0? | Open-Meteo crudo riega un 10-29 % de mas (B5.1 falla solo en el tomate arcilloso, +9,996 %); las correcciones dejan el sesgo en -0,4 a +6,6 % y un error por finca del 6-14 %, dentro de la incertidumbre del Kc; HGB-S0 es la mas fiel, pero por 1-3 puntos; la PM de la estacion mas cercana es la peor correccion; las medias del 03.3 no cambian el riego. Con la lluvia de Open-Meteo las fuentes corregidas riegan un 2-12 % de menos: ahora pesa mas la lluvia que la ET0. Criterio [`thresholds_v5.json`](config/thresholds_v5.json) | Ejecutado (PR #40) |
| 10 | [05.1 - Lluvia corregida, Kc dual y error semanal](studies/05_1_lluvia_kc_dual/README.md) | Corregir la lluvia de Open-Meteo reduce el error de riego? Cambia la conclusion del 05 con Kc dual? Cual es el error de la ET0 semanal? | Corregir la lluvia de Open-Meteo con su historico no mejora el riego (L1, 0 de 6): su lluvia cambio de regimen hacia 2017-2018 (del 74 % al ~104 % de la de SIAR, con mas dias de lluvia). El Kc dual reduce a la mitad el efecto de esa lluvia solo donde hay suelo desnudo (L2, 1 de 6). Regla: la lluvia de Open-Meteo se usa con aviso. Error de la ET0 semanal con HGB-S0: ~2,2 mm (10,6 %; 8,7 % en 2026); mensual ~9 %. Criterio: [`thresholds_v5_1.json`](config/thresholds_v5_1.json) | Ejecutado (PR #46 tabla de Kc, #59 datos y codigo) |
| 10b | [05.2 - Lluvia de una finca sin pluviometro](studies/05_2_lluvia_sin_estacion/README.md) | Con pluviometros AEMET, radar (OPERA, EURADCLIM) o satelite (IMERG), se estima la lluvia de una finca de Baleares mejor que con Open-Meteo o la red SIAR? Cambia el riego? | Punto de partida (exploratorio): error semanal (MAE) 5,8 mm Open-Meteo, 4,9 SIAR vecina, 4,5 IDW SIAR, con 9,4 mm/semana de media. Criterio: [`thresholds_v5_2.json`](config/thresholds_v5_2.json) | Plan, criterios congelados al fusionar |
| 7c | [03.4.1 - AgERA5 con los mismos inputs](studies/03_4_1_agera5_paridad/README.md) | Con los mismos inputs que Open-Meteo (HR maxima, minima y media; sin viento maximo en ninguno), iguala AgERA5 a Open-Meteo? Puede sustituir a HGB-S0? | No: con los mismos inputs AgERA5 sigue peor (0,520 frente a 0,433; Δ +0,086 [+0,065; +0,108]; 2026 +0,082). Quitar el viento máximo a Open-Meteo no cambia nada (+0,000) y la HR no mejora AgERA5 (+0,003): la diferencia es de la fuente. Caso 3: se mantiene el 03.4. Criterio: [`thresholds_v3_4_1.json`](config/thresholds_v3_4_1.json) | Ejecutado (PR #63–#64 y cierre) |
| 7d | [03.4.2 - Fuente abierta que iguale a Open-Meteo](studies/03_4_2_fuentes_abiertas/README.md) | Hay una fuente con licencia comercial (ERA5-Land o ERA5 horario del CDS, AgERA5) con la que HGB iguale a Open-Meteo, con los inputs que ofrezca, incluidas las HR horarias? Viene la ventaja de Open-Meteo del modelo IFS? | Sí, por poco: ERA5 horario del CDS (CC-BY), agregado como Open-Meteo, queda a +0,026 [−0,000; +0,050] (2026 +0,015), equivalente por TOST; ERA5-Land +0,050 y AgERA5 +0,087 no. Las HR horarias no aportan. La ventaja de Open-Meteo es sobre todo el IFS (su ERA5: +0,048). Caso 1: ERA5 candidata. Criterio: [`thresholds_v3_4_2.json`](config/thresholds_v3_4_2.json) | Ejecutado (PR #67–#77) |
| 11 | [06 - Andalucia y Extremadura](studies/06_andalucia_extremadura/README.md) | A partir de que distancia a la red compensa el modelo? Se replica la media? Ayuda el terreno? Sirve AgERA5? | En 127 estaciones, la media HGB-S0 + IDW se replica (0,544 frente a 0,627 y 0,568; 9,2 % semanal); el modelo solo gana a la red desde 75-100 km y H6.2 falla en 50 km; el terreno ayuda en las estaciones altas y AgERA5 es equivalente (regla: el servicio solo aporta sin red, media fija, terreno y AgERA5). Varias conclusiones son fragiles con la estacion como unidad; la altitud como variable y J01 explican buena parte del fallo en altura. Criterio: [`thresholds_v6.json`](config/thresholds_v6.json) y adendas 6.1-6.4 | Ejecutado (PR #48-#191 y cierre) |
| 11b | [06.1 - Limpieza de la referencia y HGB renovado](studies/06_1_limpieza_hgb/README.md) | Quitando las estaciones con referencia rara y la altitud, hay un metodo sin red del dia que gane al coeficiente mensual? Y una media mejor? | Sale solo J01. M\* (HGB-S0 sin altitud, entrenado con 2017-2019, elegido solo con 2004-2019) da 8,8 % de error semanal frente a 9,8 % de Open-Meteo x AHC (H61.1 solida), empata o gana a la IDW (9,1 %) y no empeora lejos de la red; la media\* (8,6 %) no gana con solidez a la del 06. Segunda lectura: la prueba es el 07. Criterio: [`thresholds_estudio_06_1.json`](config/thresholds_estudio_06_1.json) | Ejecutado (PR #183, #185 y cierre) |
| 11c | [06.2 - El sesgo del sitio](studies/06_2_sesgo_sitio/README.md) | Se puede mapear el sesgo de cada sitio? Cuanto ayudan un sensor sencillo o unas semanas de datos propios? Que margen honesto se puede dar? | El sesgo del sitio no se mapea: el mejor mapa (K4, M\* con su sesgo interpolado) queda en 8,9 % frente a 8,8 % de M\*, y los mapas del coeficiente de Open-Meteo, en 9,4-9,9 %. Un sensor de T + HR baja al 8,2 % (con radiacion, 7,5 %); 4 semanas de calibracion en abril bajan el error de junio-septiembre del 8,2 al 6,5 %; el margen del 90 % cubre el 89,8 % (21 de 126 estaciones por debajo del 80 %). H62.1-H62.5 se cumplen; segunda lectura del TEST. Criterio: [`thresholds_estudio_06_2.json`](config/thresholds_estudio_06_2.json) | Ejecutado (PR #205 y cierre) |
| 12 | [07 - Validacion externa](studies/07_validacion_externa/README.md) | El modelo entrenado en Andalucia y Extremadura sirve sin reentrenar en Castilla-La Mancha y Murcia (Galicia, descriptiva)? Es correcto el error que anunciariamos? | Metrica principal: error de la ET0 semanal y sesgo por estacion; margen de equivalencia del 5 % de la ET0 semanal. Criterio: [`thresholds_v7.json`](config/thresholds_v7.json), congelado antes de calcular ninguna PM de esas regiones y antes de los resultados del 06 | Plan, criterios congelados; espera al 06 |
| 12b | [08 - Robustez para la comunicacion (post hoc)](studies/08_robustez_comunicacion/README.md) | Se sostienen H1 y H2 con un IC por estacion? Afecta el cambio de `best_match` hacia 2017? Cuanto es el error en abril-septiembre y en la peor finca? | Con el IC por estacion, H1 y H2 se sostienen con el bootstrap de conglomerados pero no con el jackknife (hasta +0,002 y +0,013); HGB gana en 7 de 9 estaciones. Entrenar solo con 2017-2019 empeora +0,017 (equivalente por TOST). MAE semanal de HGB-S0 en abril-septiembre 7,0 % (6,1 % en 2026); p90 del error de riego por finca 15-26 %. Ningun veredicto cambia. Criterio: [`thresholds_v8.json`](config/thresholds_v8.json) | Ejecutado, post hoc (PR #147, 2026-12-08) |
| 12c | [08.1 - Robustez 2 (post hoc)](studies/08_1_robustez_2/README.md) | Aguantan H1 y H2 por estacion en 2026? Consigue lo mismo una correccion sencilla? Es estable el sesgo? | En 2026, H1 y H2 se sostienen con los tres IC por estacion (HGB gana en 8 de 9). La PM con el viento corregido empata con HGB-S0 por estacion (HGB gana en 4 de 9): regla 2, una correccion sencilla consigue casi lo mismo. IDW de coeficientes y regresion mensual no mejoran el coeficiente mensual. Media − HGB se sostiene con todo (8 de 9). El sesgo de HGB-S0 cambia de signo en 2026 (−0,12): limitacion, recalibrar. Skill frente a la climatologia 0,32–0,44. Criterio: [`thresholds_v8_1.json`](config/thresholds_v8_1.json) | Ejecutado, post hoc (2026-12-09) |
| 12d | [09 - Viento SiAR frente a AEMET y entorno regado](studies/09_viento_entorno_baleares/README.md) | El viento doble de Open-Meteo es error del producto o estaciones SiAR abrigadas? Explica el entorno regado el sesgo? Que parte del regadio queda cerca de una SiAR? | Regla 3, las dos cosas: frente a AEMET (9 pares a <= 15 km), SiAR mide 0,61 y Open-Meteo 1,31 (en verano 1,05); dos tercios de la diferencia estan en SiAR. Deriva del viento SiAR > 2 %/ano en IB04, IB08 e IB10. La fraccion regada SIGPAC no explica ni el viento bajo ni el sesgo. El 71 % del regadio esta a < 10 km de una SiAR (Menorca, 27 %). Criterio: [`thresholds_v9.json`](config/thresholds_v9.json) | Ejecutado (PR #173, 2026-12-10) |

**Lectura rapida de la secuencia:** 01 y 02 muestran que Open-Meteo corregido compite con V2 donde V2 no era realista; 03.1 comprueba que los modelos locales no se generalizan; 03.2 demuestra que un modelo entrenado con el resto de estaciones sobre las variables de Open-Meteo iguala o supera la correccion local, y mejora si se anade un termometro o higrometro; 03.1.2 y 03.3 muestran que la red mejora al sensor pero no funciona bien como input del modelo, y que promediar si; 03.5 lo confirma en 2026, datos que nadie habia mirado; 03.4 descarta AgERA5 (Copernicus, CC-BY) como sustituto con licencia de Open-Meteo en el modelo (+0,083; con los mismos inputs, 03.4.1, +0,086), y el 03.4.2 encuentra la primera via abierta: ERA5 horario del CDS (CC-BY) agregado como Open-Meteo, equivalente por poco (+0,026), candidata a fuente de un servicio de pago; 05 traduce todo a riego: corregir Open-Meteo importa (10-29 % de agua), elegir entre correcciones no (cabe en la incertidumbre del Kc), y la lluvia pasa a ser la fuente de error que manda; 05.1 muestra que esa lluvia no se corrige con el historico de Open-Meteo (cambio hacia 2017-2018) y fija la cifra de precision del servicio (ET0 semanal ~10 %); 04 madura con las capturas, y Andalucia (L4) espera los datos.

**Siguientes propuestas (aun sin estudio):** ver [`docs/IDEAS_Y_MEJORAS.md`](docs/IDEAS_Y_MEJORAS.md). Nota de numeracion: lo que la Parte V del 03.1 llamaba 03.3 (estaciones a 50-100 km) y 03.4 (subdiaria) pasa a las lineas L4 (Andalucia) y L16; 03.3 y 03.4 son ahora los de la hoja de ruta. **Como se actualiza el repo:** [`docs/COMO_ACTUALIZAR.md`](docs/COMO_ACTUALIZAR.md).

## Rumbo actual (2026-11-26)

Los estudios 01 y 02 muestran que las ANN de V2 ganan a Open-Meteo sobre todo en su propia estacion y con radiacion medida, el caso de menos valor practico, y que el error de Open-Meteo viene del viento y del rango diurno de temperatura de la rejilla, no de su radiacion ni de su humedad. Se propone reorientar el producto de "ANN con pocos inputs locales" a **"datos de Open-Meteo corregidos para tu ubicacion con la referencia SIAR"**, con sensor del usuario opcional. El estudio 03.1 comprueba primero si los modelos de pocos inputs SIAR funcionan en estaciones no vistas; el 03.2 evalua Open-Meteo corregido en esas mismas condiciones; el 04 lo extiende a prevision. Justificacion en `studies/03_1_loso_inputs_siar/README.md` y `studies/03_2_loso_openmeteo_ml/README.md`.

## Como se obtienen los datos

Todo se ejecuta en GitHub Actions y se guarda en este repo; no ocupa espacio en el servidor.

1. **Captura diaria de prevision** (`daily_forecast`, 04:17 UTC): guarda la prevision de 16 dias de Open-Meteo de las 9 estaciones. Esa serie no se puede reconstruir despues. El commit diario mantiene vivo el cron.
2. **Captura de ECMWF abierto** (`ecmwf_forecast`, 09:40 y 21:40 UTC, emisiones 00z y 12z): previsión IFS a 0,25° hasta D+10 en los 4 puntos de rejilla mas cercanos a cada estacion (`tools/capture_ecmwf.py`). Licencia CC-BY-4.0: es la fuente valida para un servicio comercial.
3. **Descarga historica** (`backfill`, manual desde la pestana Actions): elige producto y fechas. Es idempotente: lo ya descargado se omite.

Productos de Open-Meteo:

| Producto | Uso | Cobertura (segun su documentacion) |
|---|---|---|
| `archive` | Reanalisis; serie homogenea para el test retrospectivo 2020-2025 | 1940 hasta ~5 dias antes de hoy |
| `historical_forecast` | Salidas de modelos operativos tal como se emitieron | Desde 2022 (varia por modelo): **no cubre 2020-2021** |
| `forecast` | Captura diaria propia de la prevision | Desde que se activa el workflow |
| `archive_lluvia` | Solo `precipitation_sum` del reanalisis (estudio 05), en carpeta propia | Como `archive`; descargado 2020-2025 |

Variables diarias: ET0 FAO, Tmax, Tmin, radiacion solar (suma), viento 10 m maximo. Humedad y viento medio se bajan horarios y se agregan por dia local (`Europe/Madrid`). Viento en m/s a 10 m; **no** se convierte a 2 m en los datos crudos ni procesados.

Ejecucion local (sin dependencias):

```
PYTHONPATH=src python -m openmeteo_et0 backfill --product archive --start 2020-01-01 --end 2025-12-31
PYTHONPATH=src python -m openmeteo_et0 build-processed --product archive
PYTHONPATH=src python -m openmeteo_et0 verify
PYTHONPATH=src python -m unittest discover -s tests
```

## Reglas del repo

- Lo crudo no se edita ni se sobrescribe; lo procesado se reconstruye desde lo crudo.
- Metricas con las mismas definiciones que ET0 V2: error = prediccion - referencia; n, MAE, RMSE, sesgo, R2 = 1 - SSE/SST; DJF asigna diciembre al anio siguiente.
- PM_FAO56_V1 es referencia **calculada** (FAO-56), no ET0 medida. No confundir con `EtPMon` (ET0 calculada por SIAR).
- La comparacion no es de iguales: Open-Meteo usa todos los inputs en rejilla; los modelos V2 usan pocos inputs de sensor.
- Se compara con una referencia calculada de forma retrospectiva; no valida frente a ET0 medida ni demuestra transferencia a estaciones nuevas.

## Licencias y creditos

- **Open-Meteo**: datos CC BY 4.0, uso de la API gratuita solo **no comercial** (menos de 10.000 llamadas/dia). Uso aqui: cientifico y divulgativo. Atribucion: [Open-Meteo.com](https://open-meteo.com/) (Zippenfenig, P., Open-Meteo.com Weather API, doi:10.5281/zenodo.7970649). Antes de cualquier servicio de pago hay que pasar a suscripcion comercial o a un servidor propio.
- **SiAR (MAPA)**: datos meteorologicos de las estaciones; uso permitido citando al SiAR del Ministerio de Agricultura, Pesca y Alimentacion. El uso comercial no se menciona de forma explicita; confirmar con el MAPA antes de cobrar.
- **ECMWF (datos abiertos en tiempo real)**: CC-BY-4.0; citar "Fuente: ECMWF". Permite uso comercial con atribucion.
- **Copernicus ERA5 / ERA5-Land / AgERA5**: CC-BY; citar la fuente (AgERA5: Copernicus C3S, AgERA5 v2.0, DOI 10.24381/f9c1f09d). El estudio 03.4 muestra que, con las variables congeladas, AgERA5 no sustituye a Open-Meteo en el modelo (+0,083 mm/día), y el 03.4.1 que tampoco con los mismos inputs (+0,086). El 03.4.2 muestra que **ERA5 horario del CDS** (CC-BY, uso comercial con atribución), agregado al día como Open-Meteo, sí es equivalente, aunque por poco (+0,026 mm/día): es la candidata para un servicio comercial. La alternativa sigue siendo la suscripción de Open-Meteo o un servidor propio. Atribución de ERA5: «ECMWF Reanalysis data (ERA5), © ECMWF, retrieved via the Copernicus Climate Data Store. Licensed under CC-BY-4.0».
- Los resultados derivados deben indicar las modificaciones respecto a los datos originales (CC BY 4.0).
