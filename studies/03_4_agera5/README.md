# Estudio 03.4: AgERA5 (Copernicus) como fuente con licencia comercial

Estado: **EJECUTADO** (PR #45, #49, #50, #52, #53, #54 y #55 descarga; #56 informativo; cierre en el PR que añade este informe). Criterios congelados en `config/thresholds_v3_4.json` (2026-12-01) antes de descargar nada. Prompt en `PROMPT_CHAT.md`.

**Resultado en una frase:** con AgERA5 el modelo del proyecto **empeora**: HGB-S0_AG da 0,516 frente a 0,433 con Open-Meteo (Δ **+0,083**, IC 95 % [+0,064; +0,103]) y lo confirma 2026 (+0,076). Por la regla, **AgERA5 no pasa a ser la fuente del servicio ni del estudio 06**. Open-Meteo queda para investigación, y el servicio necesita la suscripción comercial de Open-Meteo o un servidor propio. AgERA5 crudo sí es algo mejor que Open-Meteo crudo (−0,040), pero corregido no lo alcanza. Publica con **8 días de retraso**.

Fuente de todos los datos AgERA5: Copernicus Climate Change Service (C3S), *AgERA5 v2.0, Agrometeorological indicators time-series from 1979 to present derived from reanalysis*, Climate Data Store, CC-BY 4.0, DOI [10.24381/f9c1f09d](https://doi.org/10.24381/f9c1f09d). Las tablas y figuras derivadas transforman los datos originales (unidades, recorte de periodo, modelos).

## Por qué

La API gratuita de Open-Meteo no permite anuncios ni suscripciones. **AgERA5 v2.0** (Copernicus) es su equivalente con licencia **CC-BY**: datos diarios agregados en hora local, rejilla de 0,1°, de 1979 a hoy, con Tmax, Tmin, presión de vapor, viento, radiación, lluvia y **la ET0 FAO-56 ya calculada**, descargables como serie por punto en CSV ([CDS](https://cds.climate.copernicus.eu/datasets/sis-agrometeorological-indicators-timeseries)). Si el modelo del proyecto funciona igual con AgERA5, el servicio puede ser comercial.

## Diseño

Idéntico al 03.2 cambiando la fuente: mismas particiones, periodos, cohorte, HGB y bootstrap. Además confirmación en 2026 con los modelos de 2004–2019, como el 03.5.

| | Pregunta | Se cumple si |
|---|---|---|
| **A1** | ¿HGB con AgERA5 da lo mismo que con Open-Meteo? | equivalentes (± 0,05) o AgERA5 mejor |
| A2 | ¿Funciona también la media con la red? | media AgERA5 + IDW gana a HGB AgERA5 |
| A3 | ¿Se mantiene en 2026? | A1 con 2026 |

Informativo: sesgo de AgERA5 crudo y su causa por variable (como el estudio 01), con termohigrómetro, F2 y **retraso real de publicación de AgERA5**.

**Regla:** si A1 se cumple, AgERA5 pasa a ser la fuente del servicio y del estudio 06.

## Ejecución

1. **Cuenta del CDS (Josep):** crear cuenta en Copernicus, **aceptar la licencia del conjunto** en su página (sin eso la API rechaza la descarga) y guardar la clave como secreto de GitHub `CDSAPI_KEY` (y en el servidor, si se descarga allí). Nunca en el repo.
2. **Herramienta** `tools/fetch_agera5.py` (con `cdsapi`): serie por punto, crudo con manifiesto y SHA256 (Baleares en `data/raw/agera5/`; Andalucía y Extremadura fuera de git), y un workflow manual como el `backfill`.
3. HGB local (minutos), informe, regla, cierre. Sin Kaggle.

---

# Resultados

Todo sale de `results/` (`informativo.py`, `run.py fit` y `run.py report`; importan `loso_common` y `loso_models` del 03.2 y el panel de 2026 del 03.5 sin copiarlos). Primero lo **planificado** (A1–A3 con la regla tal cual) y después lo **informativo y post hoc**.

## Qué se hizo y cómo se comprobó

| Paso | Resultado | Control |
|---|---|---|
| Descarga | `tools/fetch_agera5.py` con `cdsapi`, dataset `sis-agrometeorological-indicators-timeseries`. Variables: `reference_evapotranspiration`, `2m_temperature_24_hour_maximum`/`_minimum`, `vapour_pressure_24_hour_mean`, `10m_wind_speed_24_hour_mean`, `solar_radiation_flux`, `precipitation_flux`. Una petición por punto (`location` con latitud y longitud), CSV, 2004-01-01 a 2026-10-31 | 9 × 8.340 días sin huecos; crudo en `data/raw/agera5/` con manifiesto y SHA256 (`verify` OK); tabla `data/processed/agera5.csv` (°C, MJ m⁻², mm, hPa, m/s) |
| Lanzamiento | Workflow `agera5_backfill` (manual, `repository_dispatch` o cambio en `config/agera5_request.json`); clave solo como secreto `CDSAPI_KEY`; cada ejecución publica un check-run `agera5-informe` con el log saneado | La sesión de Claude no llega a la API de Actions ni al CDS: por eso el lanzamiento por git y el informe por checks |
| Celdas | Cada estación cae en una celda de 0,1° distinta, a 0,4–6,2 km | `results/informativo/celdas_rejilla.csv` |
| Modelos | 48 celdas (12 particiones × S0_AG/S2_AG × HGB/Ridge), entrenadas solo con 2004–2019; el mismo ajuste predice 2020–2025 y 2026 (sin reentrenar) | Mismas filas de entrenamiento que el 03.2 (p. ej. F1_IB01: 42.958) y mismas filas TEST en el mismo orden (se comprueba al unir) |
| Comparadores Open-Meteo | HGB-S0/S2, IDW y OM crudo de `predictions_test.csv.gz` (03.2) y `predictions_2026.csv.gz` (03.5) | Sin reajustar nada; cohortes 19.251 (F1 2020–2025) y 2.664 (F1 2026, la de C1–C3 del 03.5; ninguna fila cae por AgERA5) |

## Hipótesis (F1, estación no vista)

| | Comparación | RMSE A | RMSE B | Δ (A − B) | IC 95 % | IC 90 % (TOST ±0,05) | ¿Se cumple? |
|---|---|---|---|---|---|---|---|
| **A1** | HGB-S0_AG frente a HGB-S0 (2020–2025) | 0,516 | 0,433 | **+0,083** | [+0,064; +0,103] | [+0,067; +0,099], no equivalente | **no**: AgERA5 peor |
| A2 | media HGB-S0_AG + IDW frente a HGB-S0_AG | 0,412 | 0,516 | −0,105 | [−0,122; −0,087] | | sí |
| A3 | A1 en 2026 (bloques estación-mes) | 0,516 | 0,439 | **+0,076** | [+0,048; +0,105] | [+0,051; +0,100] | **no**: AgERA5 peor |

## Regla aplicada (literal)

- **A1 no se cumple y AgERA5 es peor en más de 0,05** (+0,083; todo el IC 95 % por encima de +0,05). Caso de la regla: *«Open-Meteo queda para investigación y el servicio necesita la suscripción comercial de Open-Meteo o un servidor propio»*. **AgERA5 no pasa a ser la fuente del servicio ni del estudio 06.**
- A3 lo repite en 2026 (+0,076). Lectura de «A3 contradice A1», fijada en `report.py` antes de calcular: solo si en 2026 AgERA5 sale significativamente peor. Aquí A1 ya falla, así que no cambia nada.
- **Retraso de publicación: 8 días** (sonda del 2026-12-01: último día con dato el 23-11-2026, igual que el máximo del formulario del CDS). Son «varios días», así que si AgERA5 se usara, los días recientes vendrían de la previsión de ECMWF abierta (estudio 04).
- A2 no decide la fuente: con AgERA5 la media con la red sigue mejorando al modelo solo. `results/interpretation.json`.

![RMSE por estación](figures/01_rmse_por_estacion_F1.png)

## Informativo (como el estudio 01)

`results/informativo/summary.md`.
- **ET0 cruda:** en 2020–2025, AgERA5 0,711 (sesgo +0,43) frente a 0,752 (+0,54) de Open-Meteo, Δ −0,040 [−0,070; −0,010]. En 2004–2019, 0,614 frente a 0,770. En 2026 se invierte: 0,677 frente a 0,638 (Δ +0,039, IC que cruza 0). Peor estación con las dos fuentes: IB08 (Menorca, ~1,1).
- **Causa del sesgo, la misma que en Open-Meteo:** el viento. El viento medio a 2 m duplica al del sensor (2,58 frente a 1,25 m/s); solo con sustituir el viento la PM sube +0,49. La radiación suma +0,17 (+1,7 MJ m⁻²). Tmax (−2,4 °C) y Tmin (+2,8 °C) se compensan; el rango diurno queda 5,2 °C demasiado estrecho. La presión de vapor apenas pesa (+0,07 kPa).
- **Control:** la PM recalculada con todos los inputs del sensor reproduce PM_FAO56_V1 (4·10⁻⁷ mm/día). La PM con todos los inputs de AgERA5 queda a 0,05 de la ET0 que publica AgERA5.

## Post hoc (sin valor de confirmación)

- **Por qué empeora corregido si crudo es mejor.** La validación interna (que no mira TEST) ya lo anticipa: 0,466 de media con AgERA5 frente a 0,424 con Open-Meteo. Empeora en 8 de 9 estaciones, sobre todo IB05 (+0,19) e IB08 (+0,17). Una explicación plausible, no comprobada: el S0 de Open-Meteo tiene 9 variables (HR máxima, mínima y media y viento máximo incluidos) y el S0_AG congelado solo 6, sin humedad relativa. AgERA5 ofrece HR derivada máxima y mínima, punto de rocío y déficit de presión de vapor; probar un S0_AG ampliado sería **otro estudio con criterios nuevos**, no una corrección de este.
- **Con termohigrómetro la diferencia baja:** HGB-S2_AG 0,423 frente a 0,396 (+0,027 [+0,013; +0,043]; 2026, +0,045).
- **Media con la red:** 0,412, mejor que la IDW (−0,023) pero peor que la media con Open-Meteo (+0,035).
- **F2 (fuera de isla):** AgERA5 peor en todas (Ibiza +0,064, Mallorca +0,048, Menorca +0,173); en 2026 Ibiza empata (+0,012, IC que cruza 0).
- **Ridge**, secundario, queda por detrás de HGB (+0,056 en S0_AG).

## Salvedades

- Referencia calculada (PM_FAO56_V1), no ET0 medida.
- Una sola medición del retraso; el CDS anuncia actualización diaria, pero el formulario se ha movido a saltos (06-11 y 23-11 en dos consultas del mismo día).
- AgERA5 a 0,1° en costa e islas: las celdas de IB08, IB11 e IB06 pueden mezclar mar y tierra.
- El resultado vale para este conjunto de variables (S0_AG congelado); no dice que AgERA5 no pueda servir con otras variables.
