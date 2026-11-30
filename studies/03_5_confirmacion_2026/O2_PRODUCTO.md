# O2: qué producto de Open-Meteo representa «el dato del día en tiempo casi real»

Decidido el 2026-11-30, **antes de calcular O2** y antes de mirar ningún resultado de 2026.

## Inventario

| Producto | Qué es | Desde | Disponibilidad para «ayer» | ¿Lo descarga el repo? |
|---|---|---|---|---|
| `archive` (Historical Weather API) | Reanálisis (ERA5 y derivados) | 1940 | Llega con unos 5 días de retraso | Sí (`backfill --product archive`) |
| `historical_forecast` (Historical Forecast API) | Las primeras horas de cada pasada de los modelos operativos (best match), cosidas en una serie continua. Es la misma serie que devuelve la API de previsión con `past_days` | 2021–2022 según el modelo | Inmediata: es lo que el servicio vería por la mañana pidiendo `past_days=1` | Sí (`backfill --product historical_forecast`) |
| Previous Runs API, `*_previous_day1` | Valor previsto con 24 h de antelación (previsión de ayer para hoy) | Enero de 2024 | Es una previsión con 1 día de plazo, no el dato del día | No (haría falta código nuevo en `client.py`) |
| Single Runs API | Una pasada concreta completa | 2024–2025 | Igual que la anterior, pero por pasada | No |

Fuentes: documentación de la Historical Forecast API y de la Previous Runs API de Open-Meteo, y el anuncio del Historical Forecast API (cada pasada aporta sus primeras 1–6 horas).

## Elección: `historical_forecast`, día 0

- O2 pregunta cuánto se pierde si, para la ET0 de **ayer**, se aplica HGB-S0 (entrenado con `archive`) a lo que Open-Meteo da esa mañana. Eso es la serie de la API de previsión con `past_days`, que es la misma que `historical_forecast`: análisis de los modelos operativos, sin esperar al reanálisis.
- `previous_day1` responde otra pregunta: cuánto se pierde con la **previsión** a un día, que corresponde a la ET0 de hoy o de mañana (estudio 04). Usarla aquí mediría otra cosa y empeoraría O2 artificialmente.
- `historical_forecast` existe para todo 2026, usa el mismo cliente, las mismas variables y la misma normalización que `archive` (`normalize.build_archive_like`), y se descarga con el `backfill` del repo. No hace falta código nuevo.

## Cómo se descargó

Workflow `backfill` de GitHub Actions (la API de Open-Meteo no es accesible desde el entorno de ejecución), 2026-11-30:

- `archive`, 2026-01-01 a 2026-10-31, 9 estaciones → `data/raw/archive/*/2026-01-01_2026-10-31__*.json.gz`. La tabla procesada `data/processed/openmeteo_archive.csv` gana 2.736 filas; las 72.324 filas de 2004–2025 quedan **idénticas byte a byte** (comprobado).
- `historical_forecast`, mismo periodo y estaciones → `data/processed/openmeteo_historical_forecast.csv` (2.736 filas, sin vacíos).

Salvedad: `historical_forecast` es la serie archivada. Lo que el servicio recibe por la mañana puede diferir algo si Open-Meteo rehízo después alguna pasada; no hay forma de reconstruirlo. La captura diaria (`daily_forecast`, `past_days=1`) permitirá comprobarlo más adelante.
