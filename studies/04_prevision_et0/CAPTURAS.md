# Capturas de la previsión oficial (SIAR y AEMET)

Rival oficial del estudio 04. La serie «tal como se emitió» no se puede reconstruir: cada día sin captura se pierde.

## Qué se captura

| Fuente | Qué trae | Dónde | Horizonte |
|---|---|---|---|
| **SIAR**, página pública de pronóstico de necesidades netas, una por estación | CSV con `Fecha, Kc, ET0, ETc, Pe, ETc - Pe`. **La ET0 prevista la suministra AEMET** (lo dice SIAR en su documentación y al pie de la página). La ET0 no depende del cultivo (se usa Aguacate, `idCultivo=6`) | 9 estaciones IB01…IB11 | unos 6–7 días |
| **AEMET OpenData**, predicción municipal diaria | Tmáx, Tmín, HR máx y mín, viento (km/h), probabilidad de lluvia y UV. **Sin ET0 ni radiación**: para usarla como rival hay que calcular la ET0 (p. ej. Hargreaves) en el estudio, no en la captura | municipio más cercano a cada estación (`config/forecast_oficial.csv`; IB02 Inca → Costitx, a 3,1 km) | 7 días |

Hora de emisión: AEMET da `elaborado` (la de la prueba, 19:59) y la actualiza varias veces al día. SIAR no da hora de emisión, así que se usa la de captura.

## Cómo funciona

- Workflow `.github/workflows/oficial_forecast.yml`: **una captura por franja** en hora peninsular (06–12, 12–18 y 18–24 h). GitHub retrasa horas o se salta los horarios (visto del 28 al 30-11: 1–2 ejecuciones al día de las 3 previstas), así que se lanza cada hora y el script termina sin llamar a nadie si la franja ya tiene captura AEMET completa. Script `tools/capture_oficial.py`, solo con la biblioteca estándar.
- **Crudos**: byte a byte, comprimidos, en `data/raw/siar_prevision/`, `data/raw/aemet_respuesta/` (respuesta inicial con la URL de datos) y `data/raw/aemet_municipio/`, con su SHA-256 en `data/raw/manifest.csv`. Comprimidos pesan unos 2 KB por estación y captura: unos 20 MB al año, caben en el repo.
- **Extracto normalizado**: `data/forecast_oficial/<fecha>.csv` con emisión, captura, fuente, estación, municipio, día previsto, horizonte, variable, valor, fichero crudo y hash.
- **Estado**: `data/forecast_oficial/estado.csv`, una línea por fuente, estación y captura: `ok`, `sin_prevision` (la fuente respondió sin datos), `pendiente_config` o `error`. Cada ejecución deja un resumen en su página de GitHub Actions.
- **Alerta**: el workflow falla solo con `error` (AEMET no responde, clave caducada, respuesta ilegible), y GitHub avisa por correo.
- **Clave de AEMET**: secret `AEMET_API_KEY` del repo, nunca en un fichero. Caduca; cuando pase, la captura falla con aviso de «clave caducada».

## Captura buena (criterios)

- Hasta 3 capturas al día por fuente y estación, una por franja (27 por fuente y día). Se considera **buen día** el que tiene al menos una captura `ok` por estación y fuente.
- Cada crudo coincide con su hash (`store.verify`).
- AEMET: al menos 6 días previstos por captura.
- Objetivo inmediato: 15 días buenos seguidos de AEMET. SIAR cuenta aparte mientras no publique previsión.

## Incidencias

- **SIAR sin previsión del 24-11 al 14-12-2026 (por la mañana); ya funciona.** La última captura con datos del servidor `iaserver` es del 23-11-2026 a las 20:00. Desde entonces SIAR responde, pero sin filas, también en su web. Se registra como `sin_prevision`; cuando SIAR vuelva, se guardará sola.
- Comarcas SIAR: Mallorca 702 e Ibiza 701 (IB01 e IB11, tomada de la captura del servidor). **IB08 (Menorca, comarca 703) no está disponible en SIAR**: su catálogo de cultivos (`necesidadesHidricasRest/obtenerCultivosXComarca?idComarca=703`) da error, y el cálculo devuelve HTTP 500 (visto del 28 al 30-11). Se marca `no_disponible` y no hace fallar la captura. Seguramente por eso el servidor no la capturaba. AEMET sí la captura.

## Relación con el servidor (Capitulo-1)

La captura SIAR del servidor sigue funcionando en paralelo como respaldo (08:00, 14:00 y 20:00; 8 estaciones, **no captura IB08**) y no se toca. Sus crudos del 24-11 al 27-11 también están vacíos.

Comparación con el servidor (2026-12-16): SIAR idéntico byte a byte el 14 y el 15-12 en las 8 estaciones; AEMET, 469 de 469 previsiones comunes iguales (temperatura y humedad). La de AEMET del servidor falla desde el 9-12. GitHub es la serie principal y el servidor, el respaldo.

## Open-Meteo y ECMWF: intentos y emisiones recuperadas (2026-12-17)

- **Varios intentos al día** en `daily_forecast` (6), `ecmwf_forecast` (6) y `ecmwf_forecast_0p1` (6), porque GitHub retrasa el cron horas o se lo salta. Cada intento pide solo lo que falta. El 04 usa la primera captura válida (`config/thresholds_v4_2.json`).
- **Emisiones recuperadas:** `ecmwf_recuperar` (a mano) descarga de una réplica las pasadas 00z perdidas. Antes compara la réplica, valor a valor, con pasadas que ya teníamos del servidor de ECMWF; si algo difiere, no guarda nada. El resultado queda en `replica_ecmwf.json`. Van al manifiesto común con `source=<réplica>`. **Comprobado el 2026-12-17 con la réplica de Google:** las pasadas 00z del 1 y del 14-12 coinciden en las 9 estaciones (28.080 valores, 0 diferencias). La de AWS limita las peticiones (HTTP 503) y no acabó una pasada en 2 h.
- Las capturas de Open-Meteo perdidas (2 y 15-12) no se recuperan.

## Andalucía y Extremadura: captura oficial informativa (desde el 2026-12-28)

**No entra en los criterios del 04 ni del 06.4.** Sirve para saber cómo se comportan las previsiones oficiales (ET0 de SIAR, suministrada por AEMET, y previsión municipal de AEMET) fuera de Baleares.

- **Muestra fija de 20 de las 126 del 06.4**, elegida el 28-12-2026 solo con geografía, antes de mirar ningún error. Dos por provincia (las 10), repartidas en costa (6), valle (8) e interior (6). Regla, semilla y reservas en `tools/muestra_oficial_peninsula.py`; resultado en `config/forecast_oficial_peninsula_muestra.csv`. Una estación solo se sustituye si SIAR o AEMET no dan previsión para ella, nunca por su error.
- **Una captura al día** (workflow `oficial_forecast_peninsula`, minuto 47, dos intentos), con 5 s entre estaciones en SIAR y 6 s en AEMET.
- **Aparte de Baleares:** configuración `config/forecast_oficial_peninsula.csv`, crudos y manifiesto propios en `data/raw_oficial_peninsula/`, extracto y estados en `data/forecast_oficial_peninsula/`. Baleares no cambia.
- **Comarca y cultivo SIAR (fijados el 28-12-2026):** la comarca de cada estación es la que da la propia página de SIAR (`necesidadesHidricasRest/obtenerDatosEstacion`, campos `idComarca` y `comarca`). El cultivo es el 6 si existe en esa comarca y, si no, el primero de su lista (columna `siar_id_cultivo`). Ninguno de los dos cambia la ET0: comprobado con IB04 en las comarcas 701 y 702 y con AL01 en los cultivos 6 y 7, con valores idénticos. Solo cambia la Kc, que aquí no se usa. Detalle en `data/raw_oficial_peninsula/exploracion/`.
- **Municipio AEMET:** el del término municipal de la estación (catálogo del 06.4); si el nombre no casa, el más cercano a 15 km o menos.
- Zonas: «costa» es estar a 20 km o menos del agua según la máscara GLOBE, que cuenta los estuarios (por eso Niebla e Isla Mayor salen como costa).
- **Primera captura completa:** 28-12-2026, 20/20 en SIAR (5 días) y 20/20 en AEMET (7 días).
