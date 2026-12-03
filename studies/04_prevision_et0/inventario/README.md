# Inventario de previsiones históricas de Open-Meteo (estudio 04, fase A, tarea 1)

Sonda: `probe_openmeteo.py`, ejecutada el 2026-12-03 por el workflow `estudio04-probe`; informe completo en `inventario.json`. Ventanas de 3 días en julio de 2023, enero y julio de 2024 y julio de 2025; los 9 puntos con `best_match` y `ecmwf_ifs025` en julio de 2025. Fracción de horas con valor por variable y horizonte.

## Lo comprobado

| Producto | Modelo | Horizonte | Desde | ET0 y variables de S0 | Notas |
|---|---|---|---|---|---|
| Previous Runs (`previous_dayN`, horaria) | `best_match` | L = 1..7 completos | entre 2024-01 y 2024-07 (en ene-2024 todo vacío; en jul-2023 solo T) | sí: ET0, T, HR, Td, viento 10 m, radiación, lluvia | rejilla del modelo de alta resolución (p. ej. IB01 en 39,04 N 1,40 E): mezcla modelos según el horizonte |
| Previous Runs | `ecmwf_ifs025` | L = 1..7 completos | entre 2024-01 y 2024-07 | sí | rejilla 0,25°, la misma que la captura ECMWF propia |
| Previous Runs | `ecmwf_ifs` (HRES 9 km) | solo L = 0 | — | — | sin horizonte |
| Previous Runs | `icon_seamless` | L = 1..~6 (L = 7 vacío) | 2024-07 | sí | |
| Previous Runs | `meteofrance_seamless` | L ≤ 1 | — | parcial | modelo de corto alcance |
| Previous Runs, **variables diarias** con sufijo | — | — | — | — | HTTP 400: no existen; hay que agregar las horarias |
| `historical_forecast` | `best_match`, ICON, Météo-France | **≈ 0** (costura de las primeras horas de cada pasada) | 2023 o antes | sí | no separa horizonte: solo vale como L = 0 |
| `historical_forecast` | `ecmwf_ifs025` | ≈ 0 | 2024-07 | T vacía en jul-2024 | |
| Single Runs API | `ecmwf_ifs025`, `ecmwf_ifs` | pasada completa | — | — | HTTP 400 con nuestros parámetros (`run=AAAA-MM-DDT00:00`, `forecast_days=8`): **no comprobado**, queda pendiente |

## Lo no comprobado

- La fecha exacta de inicio de *previous runs* (la da la propia descarga: los días incompletos se descartan en `normalize.parse_previous_runs`).
- Qué modelo usa `best_match` en cada horizonte en Baleares (Open-Meteo no lo devuelve).
- La Single Runs API (formato de `run`).
- El plazo efectivo de `previous_dayN`: según la documentación, cada hora sale de la pasada emitida al menos N×24 h antes; no se ha verificado contra pasadas concretas.

## Consecuencia para la fase A

Se descargan `previous_runs` (best_match) y `previous_runs_ifs025` del 2024-01-01 al 2025-12-31 con el workflow `backfill`; el periodo útil real empieza cuando la API tiene datos (verano de 2024). `historical_forecast` no se usa para entrenar horizontes.
