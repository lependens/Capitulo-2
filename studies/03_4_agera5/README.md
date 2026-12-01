# Estudio 03.4: AgERA5 (Copernicus) como fuente con licencia comercial

Estado: **PLAN**, criterios congelados en `config/thresholds_v3_4.json` (2026-12-01) antes de descargar nada. Prompt en `PROMPT_CHAT.md`.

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
