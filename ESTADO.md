# Estado del proyecto: dónde está cada cosa y quién la mueve

**Léelo primero si vuelves tras unos días.** Es la única página que dice qué está en marcha, quién lo lleva y a qué espera. Los resultados no están aquí: están en el README de cada estudio y, resumidos, en [`docs/IDEAS_Y_MEJORAS.md`](docs/IDEAS_Y_MEJORAS.md).

Última actualización: 2026-12-04 (chat del 04).

## En marcha y pendiente (por prioridad)

**Espera a:**
- **Josep:** datos, una decisión o abrir un chat.
- **Tiempo:** una descarga o una captura que tiene que acumular días.
- **Ejecución:** el chat ya tiene lo necesario.
- **Director:** hay que preparar el plan o los criterios.

| # | Qué | Para qué sirve | Chat a cargo | Espera a | Siguiente acción | Actualizado |
|---|---|---|---|---|---|---|
| 1 | [06 Andalucía y Extremadura](studies/06_andalucia_extremadura/README.md) | Saber si funciona fuera de Baleares y a qué distancia de una estación compensa el modelo | chat del 06 | **Josep** (que SIAR Sync repase los días faltantes y vacíos: ~35–40 mil registros, ~4 días) y **tiempo** (Open-Meteo: 983 de 2.856 trozos; ~9 dic, 2000–2003 el 10). AgERA5, ERA5, terreno y riego: hechos; código de la fase 5 validado con Baleares | Avisar al chat del 06 cuando SIAR Sync acabe; entonces PM fuera del repo, lista + SHA256 en PR y Kaggle (3–5 h) | 2026-12-03 |
| 2 | [07 Validación externa](studies/07_validacion_externa/README.md) | Saber si sirve en toda España sin reentrenar y si el error anunciado es fiable | chat del 07 | **tiempo** (ERA5 del CDS en marcha; Open-Meteo del 06: 1.873 trozos pendientes) y **Josep** (SARAH-3: cuenta CM SAF o se omite; crudos SIAR de CLM, MU y Galicia) | Fase 0 hecha: catálogo 41/38/4. Fase 0b (Open-Meteo) al acabar la del 06. **No calcular la PM de CLM, Murcia ni Galicia** | 2026-12-03 |
| 3 | Fuente con licencia: ERA5 (en el 06 y el 07) y archivo ECMWF propio (L26) | Poder poner anuncios o cobrar | director | **Josep**: fusionar el PR #88 (captura a 0,1°) y lanzarlo una vez a mano (Actions → ecmwf-forecast-0p1 → Run workflow) | Si falla, pasar el error al director; después, consulta a Open-Meteo | 2026-12-04 |
| 4 | O1 latencia de SIAR → L25 error semanal operativo | Decidir qué se ofrece cada lunes (modelo o media) | servidor (automático); después, director | **tiempo** (sonda horaria desde el 1 dic; ~29 dic) | Al acabar, preparar L25 | 2026-12-02 |
| 5 | [04 Previsión, fase A](studies/04_prevision_et0/README.md) | Decir cuánto regar la semana que viene | chat del 04 | **Josep** (revisar y congelar el PR de criterios `thresholds_v4.json`) | Fase A hecha (exploratoria): HGB por horizonte entrenado con previsiones, semana ~8 % (`best_match`) y ~9 % (IFS) frente a ~17 % de la persistencia; rival real: ET0 prevista × AHC. Tras congelar: descargar *previous runs* 2026-01..11 para entrenar y esperar 12 meses de captura | 2026-12-03 |
| 6 | [Prototipo web Baleares](prototipo_web/README.md) (gratis, sin anuncios ni datos personales) | Probarlo de verdad: ET0 de la semana pasada y prevista, lluvia y riego por cultivo; boletín en fase 2 | chat del prototipo | **tiempo** (primer lunes automático, 7 dic) y **Josep** (opcional: respaldo en `iaserver`, `prototipo_web/servidor/README.md`) | Fase 1 publicada en https://lependens.github.io/Capitulo-2/ (PR #96): 186 puntos, 104 dentro de dominio. Fase 1b (datos SIAR en las estaciones) tras O1/L25 | 2026-12-04 |
| 3b | [05.2 Lluvia de una finca sin pluviómetro (Baleares)](studies/05_2_lluvia_sin_estacion/README.md) | Decir «cuánto ha llovido en tu finca» y completar el balance de riego | chat del 05.2 | **Josep**: claves de KNMI y Earthdata, y decidir los 5 puntos de la fase 0 (suelo, 2026, Ibiza sin radar) | Fase 0 hecha y AEMET descargado (44 estaciones). Después: descargas de OPERA, EURADCLIM e IMERG | 2026-12-03 |
| — | Capturas diarias: `daily_forecast`, `ecmwf_forecast`, `oficial_forecast` | Datos que no se pueden reconstruir (04 fase B, L26) | Actions (automático) | — | Revisar si un workflow falla | 2026-12-02 |

## Cerrado (detalle en cada estudio)

01, 02, 03.1, 03.1.2, 03.2, 03.3, 03.4, 03.4.1, 03.4.2, 03.5, 05 y 05.1: ver la hoja de ruta del [README](README.md).

## Cómo se mantiene esta página

- **Cada chat actualiza su fila** al acabar una fase, en el mismo PR que la cierra: columnas «Espera a», «Siguiente acción» y «Actualizado». Si un estudio se cierra, su fila pasa a «Cerrado».
- **El chat director** añade filas para lo nuevo, reordena prioridades y comprueba en cada revisión que ninguna fila tiene más de 7 días sin tocar sin una explicación.
- Una fila es una línea. Lo que no quepa va al README del estudio.
