# Estado del proyecto: dónde está cada cosa y quién la mueve

**Léelo primero si vuelves tras unos días.** Es la única página que dice qué está en marcha, quién lo lleva y a qué espera. Los resultados no están aquí: están en el README de cada estudio y, resumidos, en [`docs/IDEAS_Y_MEJORAS.md`](docs/IDEAS_Y_MEJORAS.md).

Última actualización: 2026-12-06 (chat director).

## En marcha y pendiente (por prioridad)

**Espera a:**
- **Josep:** datos, una decisión o abrir un chat.
- **Tiempo:** una descarga o una captura que tiene que acumular días.
- **Ejecución:** el chat ya tiene lo necesario.
- **Director:** hay que preparar el plan o los criterios.

| # | Qué | Para qué sirve | Chat a cargo | Espera a | Siguiente acción | Actualizado |
|---|---|---|---|---|---|---|
| 1 | [06 Andalucía y Extremadura](studies/06_andalucia_extremadura/README.md) | Saber si funciona fuera de Baleares y a qué distancia de una estación compensa el modelo | chat del 06 | **Josep** (avisar al chat del 06 de que SIAR Sync ya tiene Andalucía y Extremadura completas) y **tiempo** (Open-Meteo: 1.640 de 2.856 trozos el 6 dic, ~57 %) | PM fuera del repo, lista + SHA256 en PR y Kaggle (3–5 h). El informe de envergadura por estación (chat aparte) solo cuenta registros y huecos: nada de ET0 frente a modelos | 2026-12-06 |
| 2 | [07 Validación externa](studies/07_validacion_externa/README.md) | Saber si sirve en toda España sin reentrenar y si el error anunciado es fiable | chat del 07 | **tiempo** (ERA5 del CDS en marcha; Open-Meteo del 06: 1.873 trozos pendientes) y **Josep** (SARAH-3: cuenta CM SAF o se omite; crudos SIAR de CLM, MU y Galicia) | Fase 0 hecha: catálogo 41/38/4. Fase 0b (Open-Meteo) al acabar la del 06. **No calcular la PM de CLM, Murcia ni Galicia** | 2026-12-03 |
| 3 | Fuente con licencia: ERA5 (en el 06 y el 07) y archivo ECMWF propio (L26) | Poder poner anuncios o cobrar | director | **director** | Captura ECMWF a 0,1° funcionando (5 de 5 ejecuciones bien desde el 4 dic). Siguiente: correo a Open-Meteo sobre licencia (borrador para Josep) | 2026-12-06 |
| 4 | O1 latencia de SIAR → L25 error semanal operativo | Decidir qué se ofrece cada lunes (modelo o media) | servidor (automático); después, director | **tiempo** (sonda horaria desde el 1 dic; ~29 dic) | Al acabar, preparar L25 | 2026-12-02 |
| 5 | [04 Previsión](studies/04_prevision_et0/README.md) | Decir cuánto regar la semana que viene | chat del 04 | **director** (revisar el PR #93 antes de congelar: métrica semanal principal y regla fijada) y después **Josep** (aprobar) | Fase A hecha: semana prevista ~8–9 % (MAE) con HGB por horizonte, ~9 % con ET0 prevista × AHC, ~18 % la persistencia | 2026-12-06 |
| 6 | [Prototipo web Baleares](prototipo_web/README.md) (gratis, sin anuncios ni datos personales) | Probarlo de verdad: ET0 de la semana pasada y prevista, lluvia y riego por cultivo; boletín en fase 2 | chat del prototipo | **tiempo** (primer lunes automático, 7 dic) y **Josep** (opcional: respaldo en `iaserver`, `prototipo_web/servidor/README.md`) | Primer lunes automático el 7 dic: revisar. La previsión de la página usa el HGB del reanálisis; cambiar a la opción que salga del 04 (de momento, ET0 prevista × AHC o HGB por horizonte) | 2026-12-06 |
| 3b | [05.2 Lluvia de una finca sin pluviómetro (Baleares)](studies/05_2_lluvia_sin_estacion/README.md) | Decir «cuánto ha llovido en tu finca» y completar el balance de riego | chat del 05.2 | **Josep**: crear la clave de KNMI y la cuenta de Earthdata (gratis) y guardarlas como secretos; aprobar la adenda 1 (5 correcciones de la fase 0) | Fase 0 hecha; AEMET descargado (44 automáticas). Después: OPERA, EURADCLIM, IMERG | 2026-12-06 |
| — | Capturas diarias: `daily_forecast`, `ecmwf_forecast`, `oficial_forecast` | Datos que no se pueden reconstruir (04 fase B, L26) | Actions (automático) | — | Revisar si un workflow falla | 2026-12-02 |

## Cerrado (detalle en cada estudio)

01, 02, 03.1, 03.1.2, 03.2, 03.3, 03.4, 03.4.1, 03.4.2, 03.5, 05 y 05.1: ver la hoja de ruta del [README](README.md).

## Cómo se mantiene esta página

- **Cada chat actualiza su fila** al acabar una fase, en el mismo PR que la cierra: columnas «Espera a», «Siguiente acción» y «Actualizado». Si un estudio se cierra, su fila pasa a «Cerrado».
- **El chat director** añade filas para lo nuevo, reordena prioridades y comprueba en cada revisión que ninguna fila tiene más de 7 días sin tocar sin una explicación.
- Una fila es una línea. Lo que no quepa va al README del estudio.
