# 2. Datos e inventario

Todas las tablas de este capítulo salen de [`scripts/inventario.py`](scripts/inventario.py), que **cuenta** filas, fechas y ficheros del repositorio y no calcula ninguna métrica. Sus salidas están en [`tablas/`](tablas/).

## 2.1 Estaciones

Las 9 estaciones SIAR activas de Baleares (`config/stations.csv`; coordenadas del catálogo SIAR, con la longitud decimal derivada de su formato nativo).

| Código | Estación | Isla | Altitud (m) | Primer día | Filas 2004–2019 | 2020–2025 | 2026 (ene-oct) |
|---|---|---|---|---|---|---|---|
| IB01 | Santa Eulalia | Ibiza | 120 | 2004-03-30 | 5.524 | 2.192 | 304 |
| IB02 | Inca | Mallorca | 78 | 2004-03-31 | 5.679 | 2.018 | 304 |
| IB03 | Manacor | Mallorca | 79 | 2004-04-01 | 5.681 | 2.192 | 304 |
| IB04 | Son Ferriol | Mallorca | 8 | 2004-04-01 | 5.603 | 2.126 | 304 |
| IB05 | Felanitx | Mallorca | 82 | 2004-04-05 | 5.678 | 2.156 | 304 |
| IB06 | Sa Pobla | Mallorca | 4 | 2004-04-05 | 5.670 | 2.192 | 304 |
| IB08 | Es Mercadal | Menorca | 40 | 2005-10-05 | 5.022 | 2.101 | 304 |
| IB10 | Calviá | Mallorca | 30 | 2005-10-08 | 4.904 | 2.103 | 304 |
| IB11 | S'Estany des Peix | Formentera | 7 | 2005-10-10 | 4.845 | 2.192 | 304 |

Todas están en zonas de regadío y a menos de 120 m de altitud. **IB11 está en Formentera**; en el repositorio se agrupa con IB01 como «Ibiza» en la partición por islas (F2), es decir, Pitiusas.

![Las 9 estaciones SIAR activas de Baleares](figuras/fig_2_1_estaciones.png)

*Figura 2.1. Situación de las estaciones (sin línea de costa). Distancias: IB08 (Menorca) queda a 93 km de la red de entrenamiento (estudio 03.5).*

## 2.2 Referencia: PM_FAO56_V1

La referencia de todos los estudios es la ET0 Penman-Monteith FAO-56 diaria **calculada** con los datos SIAR de cada estación en Capitulo-1 (`ET0_PM_FAO56_V1` de `classical-baselines.csv`, SHA256 `f55e4ed1…af44`), exportada a `data/reference/` con su manifiesto y SHA256. No es ET0 medida (lisímetro) y no es tampoco la `EtPMon` que publica SIAR (README del repositorio, «Reglas del repo»). Como control, la PM reimplementada en Capitulo-2 (`src/openmeteo_et0/pm.py`) reproduce `PM_FAO56_V1` con un error máximo de 3·10⁻⁶ mm/día en 19.251 filas y da 3,88 mm/día en el ejemplo 18 de FAO-56 (estudio 01). Frente a la `EtPMon` de SIAR, `PM_FAO56_V1` difiere muy poco: RMSE 0,028 mm/día y sesgo −0,002 mm/día en 70.861 pares PM–EtPMon de 2004–2025, que incluyen IB07 e IB101, ya no activas; en las nueve estaciones del estudio son 67.690 pares, con el mismo RMSE y sesgo, más 31 días con PM y sin EtPMon comparable (67.721 días con PM válida; estudio 08.3, E31) (Capitulo-1, `scientific_pipeline/results/four-classical-20261024T042250Z/README.md`). El viento se toma como medido a 2 m. Las fichas de las estaciones en la web SiAR (IB01, IB05, IB08 e IB11, consultadas el 2026-12-08) indican la anemoveleta (R. M. Young 05103), pero no su altura. El *Manual de uso de la web SiAR* (MAPA, septiembre de 2025, apartado 4.2.2.1, p. 70) dice que la medida real de viento se hace a 2 m, y el MAPA describe la estructura de la estación como un trípode de 2 m. La altura está, por tanto, documentada para la red, pero no verificada en cada estación. **Día de SiAR:** se asume que el registro diario cubre las 00–24 h en hora oficial; es un supuesto, porque el manual de la API de SiAR no lo especifica. Open-Meteo se agrega en UTC+1 fijo. **Qué representa la referencia:** el estudio 09 muestra que las estaciones SiAR registran 0,61 veces el viento de las AEMET cercanas, así que la referencia es la ET0 agraria de SiAR, con el abrigo de sus emplazamientos, no la de un emplazamiento estándar FAO-56 (4.14).

| Fichero | Filas | Códigos | Desde | Hasta | Filas de las 9 activas | Con PM válida (9 activas) |
|---|---|---|---|---|---|---|
| `reference_2004_2019.csv` | 56.224 | 12 | 2004-03-30 | 2019-12-31 | 48.606 | 48.470 |
| `reference_2020_2025.csv` | 19.272 | 9 | 2020-01-01 | 2025-12-31 | 19.272 | 19.251 |
| `reference_2026.csv` | 2.736 | 9 | 2026-01-01 | 2026-10-31 | 2.736 | 2.664 |
| **Total** | **78.232** | | | | **70.614** | **70.385** |

- **78.232 filas** es el total de los tres ficheros. Incluye 7.618 filas de 2004–2019 de tres estaciones que ya no están activas (IB07, IB09 e IB101), que no entran en ningún entrenamiento (estudio 03.1, decisión 8). Las 9 activas suman 70.614 filas y 70.385 con PM válida.
- **Cohorte común de TEST:** 19.251 pares estación-día de 2020–2025, los mismos que usa V2 (`common_core == 1`). Todos los métodos de los estudios 01 a 05.1 se evalúan sobre estas mismas filas.
- **Cohorte de 2026:** 2.664 filas (ene-oct), con la misma definición (estudio 03.5).
- **DESARROLLO:** 2004–2019. Cada estudio entrena con las filas que tienen el objetivo y todos sus *inputs* válidos: por ejemplo, 48.445 pares con Open-Meteo en el estudio 02 y 42.958 en la partición que deja fuera IB01 en el 03.2.

La lluvia SIAR de las mismas estaciones (`siar_lluvia_*.csv`, 70.433 filas) se exporta con el mismo procedimiento para el balance hídrico (estudios 05 y 05.1).

## 2.3 Fuentes de rejilla y de previsión

| Fuente | Qué es | Malla | Producto en el repo | Periodo descargado | Licencia | Estudios |
|---|---|---|---|---|---|---|
| Open-Meteo `archive` (`best_match`) | Reanálisis servido por Open-Meteo; probablemente IFS a 9 km desde 2017 y ERA5 o ERA5-Land antes (no verificado, 03.4.2) | ~9 km | `openmeteo_archive.csv` | 2004-01 a 2026-10 | Datos CC BY 4.0; API gratuita solo no comercial | 01–05.1 |
| Open-Meteo `archive` (ERA5-Seamless) | ERA5 y ERA5-Land servidos por Open-Meteo | 0,1° / 0,25° | `openmeteo_archive_era5s.csv` | 2004-01 a 2026-10 | Igual | 03.4.2 (diagnóstico) |
| Open-Meteo `archive`, lluvia | `precipitation_sum` del reanálisis | ~9 km | `openmeteo_archive_lluvia.csv` | 2004-01 a 2025-12 | Igual | 05, 05.1 |
| Open-Meteo `historical_forecast` | Salidas operativas tal como se emitieron (horizonte ≈ 0) | ~9 km | `openmeteo_historical_forecast.csv` | 2026-01 a 2026-10 | Igual | 03.5 (O2) |
| Open-Meteo *previous runs* | Previsiones emitidas N días antes (`best_match` e IFS 0,25°) | ~9 km / 0,25° | `openmeteo_previous_runs*.csv` | 2024-01 (IFS: 2024-03) a 2026-11 | Igual | 04 |
| Open-Meteo `forecast` | Captura diaria propia de la previsión a 16 días | ~9 km | `openmeteo_forecast.csv` | desde 2026-11-26 | Igual | 04 fase B |
| ERA5 horario (CDS) | Reanálisis atmosférico, agregado al día local con `tools/agg_hourly.py` | 0,25° | `era5_h_d.csv.gz` | 2004-01 a 2026-10 | CC BY 4.0, uso comercial con atribución | 03.4.2 |
| ERA5-Land horario (CDS) | Reanálisis de superficie, solo tierra (la tabla no tiene IB11) | 0,1° | `era5land_h_d.csv.gz` | 2004-01 a 2026-10 (8 estaciones) | CC BY 4.0 | 03.4.2 |
| AgERA5 v2.0 (CDS) | ERA5 diario corregido a topografía, con ET0 | 0,1° | `agera5*.csv` | 2004-01 a 2026-10 | CC BY 4.0 | 03.4, 03.4.1, 03.4.2, 05.1 |
| ECMWF datos abiertos | Previsión IFS, emisiones 00z y 12z, hasta D+10; captura propia | 0,25° (0,1° desde 2026-12-04) | `ecmwf_ifs_daily.csv` | desde 2026-11-27 | CC BY 4.0 | 04 fase B |
| Previsiones oficiales SIAR y AEMET | Previsión de ET0 de SIAR y municipal de AEMET; captura propia | — | `data/forecast_oficial/` | desde 2026-11-27 | SiAR (MAPA); AEMET OpenData | 04 fase B (comparador) |

**Variables de Open-Meteo usadas como *inputs*** (estudio 03.2, escenario S0): ET0 FAO, Tmax, Tmin, radiación solar diaria, viento medio y máximo a 10 m, y humedad relativa media, máxima y mínima. La humedad y el viento medio se bajan por horas y se agregan al día local (`Europe/Madrid`). El viento se guarda a 10 m; donde hace falta a 2 m se multiplica por 0,748 (FAO-56).

![Cobertura temporal](figuras/fig_2_2_cobertura.png)

*Figura 2.2. Cobertura de la referencia y de las tablas procesadas de cada fuente (en las capturas propias, fechas objetivo de la previsión).*

**Trazabilidad.** Cada respuesta de una API se guarda sin tocar en `data/raw/` (`.json.gz`), con la URL, la fecha de consulta y el SHA256 en `data/raw/manifest.csv`. Lo crudo no se edita ni se sobrescribe; lo procesado se reconstruye desde lo crudo. A 2026-12-08 hay 1.617 respuestas registradas (298,6 MB sin comprimir; `tablas/crudos_por_producto.csv`). Las descargas de ERA5 y ERA5-Land del CDS tienen su propio manifiesto (`data/raw_0342/manifest.csv`, 18 ficheros).

## 2.4 Envergadura del trabajo

| Estudio | Modelos ajustados («celdas»; README de cada estudio) | Hipótesis con veredicto (criterios) | Filas de diferencias pareadas con IC |
|---|---|---|---|
| 01 | — (comparación directa) | criterio global de `thresholds.json` | — |
| 02 | coeficientes AHC por estación y granularidad | comparaciones A y B de `thresholds_v2.json` | 18 |
| 03.1 | 432 | 3 | 968 |
| 03.1.2 | 780 | 5 | 780 |
| 03.2 | 360 | 4 | 904 |
| 03.3 | 234 | 5 | 460 |
| 03.4 | 48 | 3 | 80 |
| 03.4.1 | 120 | 3 | 96 |
| 03.4.2 | 384 | 6 | 224 |
| 03.5 | 126 (reajuste) | 4 | 228 |
| 04, fase A | HGB por horizonte y partición (exploratorio) | ninguna (exploratorio) | IC exploratorios |
| 05 | balance FAO-56: 6 cultivos × 2 suelos × 54 estación-año por fuente | 4 | 2.789 |
| 05.1 | balance con Kc dual y 7 lluvias | 2 | 216 (+48 del añadido *post hoc*) |
| **Total** | **2.484 celdas** de ML en los estudios 03.x | **39** en 10 estudios con hipótesis | **6.763** (+48) |

- **Criterios congelados:** 23 ficheros en `config/` (17 de Baleares y 6 de la península), cada uno escrito y fusionado antes de ejecutar su estudio (`tablas/criterios.csv`, con la fecha de su primera versión en `main`). Las adendas (04, 05.2 y 06) corrigen o amplían el plan, también antes de ver los resultados que afectan.
- **Revisión:** 132 *pull requests* entre el 25 de noviembre y el 8 de diciembre de 2026, todos fusionados. Josep revisa los resultados de cada estudio en GitHub.
- **Cómputo:** las celdas ligeras (Ridge, HGB) en el entorno de trabajo o en GitHub Actions; las pesadas (RF y redes neuronales) en Kaggle, en hasta 4 sesiones de CPU en paralelo. Por ejemplo, las 204 celdas de la red neuronal mediana del 03.1.2 costaron unas 12,8 horas de Kaggle con 4 procesos.
- Las filas de IC cuentan todas las comparaciones guardadas en `paired_ci*.csv`, también las secundarias y por estación; no son el número de hipótesis. Ver la multiplicidad en el capítulo 3.5.
