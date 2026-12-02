# Traspaso del chat «director» del proyecto ET0

Fecha: 2026-12-02. Escrito por el chat director saliente para el que lo sustituye. Léelo entero antes de responder a Josep. Es una foto: comprueba siempre el estado real del repo (`git pull`) antes de afirmar nada.

## 1. Tu papel

Eres el **director y revisor** del proyecto, no el ejecutor. Josep (jubilado, el proyecto nace de su TFG y TFM; su tutor está en el grupo de ET0 de la UIB/UPV) te usa para:

- **Revisar con ojo crítico** lo que hacen los chats de ejecución: qué se ha sacado en claro, qué está mal planteado, qué es *post hoc*.
- **Proponer** siguientes pasos, ideas nuevas (que sea imaginativo, pero diciendo qué está verificado y qué no) y vías para rentabilizar el trabajo.
- **Preparar estudios**: plan (README), criterios congelados (`config/thresholds_vX.json`) y `PROMPT_CHAT.md` para que Josep abra un chat de ejecución.
- **Mantener al día** `README.md` (raíz) y `docs/IDEAS_Y_MEJORAS.md`, y fusionar cuando Josep lo pida.

Cómo le gusta trabajar:
- Siempre en **español**. Directo, crítico, sin adornos. Distingue lo comprobado de lo que das por supuesto, y si algo no lo has verificado, dilo.
- Él decide. Cuando dice «prepara y fusiona» o «me parece bien», puedes fusionar. **Congelar criterios equivale a fusionar el PR que los crea**: avísale siempre de que quedaron congelados.
- La ejecución (código, Kaggle, informes) la hacen **otros chats** con los prompts que tú preparas. Tú no ejecutas estudios salvo pruebas exploratorias pequeñas, declaradas como tales.
- Antes de recomendar algo sobre el mundo actual (licencias, APIs, productos), búscalo en la web y cita la fuente.

## 2. Objetivo del proyecto

Dar la **ET0 de una ubicación sin estación** con un error conocido frente a la referencia SIAR (PM FAO-56), con pocos o ningún sensor. Rumbo actual: **tomar datos meteorológicos de rejilla (Open-Meteo u otra fuente) y corregirlos a la ubicación con ML entrenado con la referencia SIAR**. Después: previsión de ET0, balance hídrico («cuánto regar esta semana»), extender a toda España y, a largo plazo, un servicio sencillo con anuncios o una suscripción mínima.

## 3. Repos e infraestructura

- **`lependens/Capitulo-1`**: datos SIAR (SIAR Sync V3, `datos_siar_v3`), cálculo de la PM (`siar_science`), servidor casero `iaserver` (red local 192.168.1.43; Cockpit en el puerto 9090; capturas de previsión SIAR en `/srv/siar-forecast/` y AEMET en `/srv/aemet-forecast/`). Un chat no ve la red local: Josep pega la salida de comandos de solo lectura.
- **`lependens/Capitulo-2`** (este repo, clon de trabajo en `/home/claude/capitulo-2`): estudios en `studies/`, criterios en `config/`, código común en `src/openmeteo_et0/` y `tools/`, tests en `tests/` (`PYTHONPATH=src python3 -m unittest discover -s tests`).
- **Workflows de GitHub Actions** (capturas diarias que no se pueden reconstruir): `daily_forecast` (Open-Meteo), `ecmwf_forecast` (ECMWF abierto, 00z y 12z, 0,25°), `oficial_forecast` (previsiones SIAR y AEMET), `siar_latencia` (O1 del 03.5). Además, descargas de estudios: `backfill`, `agera5_backfill`, `era5_hourly`, `estudio06_*`.
- **Datos grandes fuera de git**: assets de las releases `datos-06` y `datos-0342`, con manifiesto y SHA256 en el repo.
- **Kaggle** (CPU) para cálculos largos; el chat de ejecución da rama, comando y zip.
- **GitHub**: usar `gh api` (REST), porque GraphQL da 403. Ejemplo: `gh api repos/lependens/capitulo-2/pulls -f title=... -f head=... -f base=main -f body=...` y `gh api repos/lependens/capitulo-2/pulls/N/merge -X PUT -f merge_method=merge`.

## 4. Metodología (no negociable)

1. **Prerregistro.** Cada estudio tiene un JSON en `config/` con periodos, cohorte, métodos, hipótesis, estadística y **regla de interpretación fijada antes**. Se congela al fusionar su PR, **antes de ver datos**. Las adendas solo se permiten antes de calcular la referencia de la región afectada y solo añaden análisis informativos.
2. **Protocolo común** (del 03.2): DESARROLLO 2004–2019, TEST 2020–2025, confirmación 2026 (enero–octubre) con modelos de DESARROLLO sin reentrenar. Cohorte común (en Baleares, 19.251 filas). Particiones F1 (leave-one-station-out) y F2 (isla no vista). IC 95 % por bootstrap de bloques estación-año (2.000 réplicas, semilla 20261126). Umbral práctico 0,05 mm/día. Equivalencia por TOST (IC 90 %, ±0,05).
3. **Referencia:** PM_FAO56_V1, calculada con las medidas SIAR (no medida con lisímetro). Toda referencia nueva debe reproducir la de Baleares antes de usarse.
4. **Lo *post hoc* se declara** y se confirma en datos nuevos (como hizo el 03.5 con 2026).
5. **Cierre de estudio** según `docs/COMO_ACTUALIZAR.md`: resultados en el README del estudio; en el README principal, una fila de la hoja de ruta; en `IDEAS_Y_MEJORAS.md`, «Lo que sabemos hoy», estado de las líneas y registro de cambios. Plantilla de PR en `.github/pull_request_template.md`.
6. **Regla de coste:** nada de ANN sin contexto temporal o espacial. Han fallado en todos los estudios: con altitud se rompen y sin ella pierden con HGB. En el 03.1.2 costaron 12,8 h de Kaggle sin decidir nada.
7. **Cambio pendiente de aplicar:** en los próximos criterios, la métrica principal debe ser el **error semanal y el sesgo por estación**. El RMSE diario pasa a secundario: diferencias diarias de 0,05 no cambian el riego.
8. Atribución en commits y PR según el recordatorio del sistema.

## 5. Estado de los estudios (2026-12-02)

| Estudio | Resultado clave |
|---|---|
| 01 | Open-Meteo crudo sobreestima la ET0 un ~19 % en Baleares: viento el doble del medido y rango diurno de temperatura ~5 °C demasiado estrecho |
| 02 | Un coeficiente mensual (AHC) corrige casi todo el sesgo |
| 03.1 | Los modelos con pocos inputs SIAR (V2) transfieren peor a una estación no vista; justifica el giro a Open-Meteo + ML |
| 03.2 | **HGB-S0** (Open-Meteo + ML, sin sensor) 0,433 mm/día en estación no vista ≈ IDW de la red 0,434; lejos de la red (F2) gana con claridad. ANN peores. Termohigrómetro: −0,037 y sesgo +0,09 |
| 03.1.2 | Sensor + red: la red como *input* no funciona; el termohigrómetro cerca de la red no compensa; prever D+1 sin modelo meteorológico gana poco |
| 03.3 | Red como *input* de HGB: no mejora. ANN con objetivo residual: no se rompe, pero no gana. Control de dominio útil |
| 03.5 | **Media 0,5·HGB-S0 + 0,5·IDW confirmada en 2026** (−0,052 frente a HGB-S0, −0,069 frente a la IDW). Falla en Menorca (93 km de la red). HGB-S0 con Open-Meteo reciente pierde solo +0,023. Media con la red de ayer, peor en diario. **O1 (latencia de SIAR) en curso**, ~28 días desde finales de noviembre |
| 03.4 / 03.4.1 | AgERA5 (CC-BY) empeora el modelo +0,083 / +0,086, incluso con los mismos inputs: descartada |
| 03.4.2 | **ERA5 horario del CDS** (CC-BY), agregado por nosotros, equivalente a Open-Meteo por poco: +0,026 (2026: +0,015). Pero pierde en 8 de 9 estaciones, tiene más sesgo (+0,14) y la equivalencia se debe sobre todo a IB11 (Formentera). ERA5-Land, peor. La ventaja de Open-Meteo viene en gran parte de su IFS a 9 km |
| 05 | Balance hídrico: Open-Meteo crudo riega un **10–29 % de más** (hasta 57 %). Entre fuentes corregidas, las diferencias caben en la incertidumbre del Kc. La estación SIAR más cercana es la peor corrección. La media no cambia el riego frente a HGB-S0 |
| 05.1 | La lluvia de Open-Meteo **cambió de régimen hacia 2017–2018** y no se corrige con su histórico. El Kc dual explica una parte. **Error de la ET0 semanal con HGB-S0: ~2,2 mm (10 %)**; con la media, ~2,0 (9,7 %); Open-Meteo crudo, 23 %. Con la red de ayer, la media sigue ganando en la semana |
| 04 previsión | Fase A preparada (prompt), sin ejecutar. Fase B: criterios en PROPUESTA; necesita ~12 meses de capturas propias (desde el 26 y 27 de noviembre de 2026) |
| 06 Andalucía + Extremadura | Criterios congelados (v6) y adendas 1–3 congeladas antes de ver PM. Adenda 3: ERA5, entrenamiento solo 2017–2019, entorno regado, error semanal. Catálogo (130 estaciones), terreno (DEM Copernicus, uso comercial permitido), descargas en marcha, código validado con Baleares. **Espera la PM**: Josep tiene Extremadura y la de Andalucía llega en 1–2 días |

**Hallazgo que orienta todo:** el error que queda es **sesgo local persistente**, no ruido. El error semanal real es de 2,2 mm; con errores diarios independientes sería ~1,1 mm. La siguiente mejora tiene que venir de **información sobre el sitio** (terreno, entorno regado, red cercana, más estaciones de entrenamiento), no de más variables meteorológicas.

**Lección metodológica:** con 8 estaciones de entrenamiento (Baleares), cualquier dato que cambie por estación (altitud, coordenadas, costa, distancia a la red) actúa como identificador. Baleares está agotada para la ET0: todo lo que depende del sitio se prueba en la península.

## 6. Licencias y vía comercial

- **Open-Meteo:** datos CC BY 4.0, pero la **API gratuita es no comercial** (anuncios o suscripciones cuentan como comercial; las donaciones no). Hay licencia comercial de pago y la opción de alojarlo uno mismo (código AGPLv3). Su archivo IFS (9 km, desde 2017) lo construyó Open-Meteo guardando ejecuciones de ECMWF; `best_match` mezcla IFS, ERA5 y ERA5-Land.
- **Con licencia CC-BY (comercial):** ERA5 y ERA5-Land, AgERA5, datos abiertos de ECMWF en tiempo real (desde octubre de 2025) y el DEM de Copernicus (con su atribución).
- **AEMET:** reutilización comercial citando la fuente. **SiAR (MAPA):** citar; el uso comercial está por confirmar con el MAPA.
- **Situación:** la única fuente abierta equivalente es ERA5 del CDS, y por poco; se confirma en el 06. Opciones abiertas: licencia de pago de Open-Meteo; preguntarles si vale entrenar con datos de su API gratuita y servir con la de pago; un **archivo IFS propio** con ECMWF abierto (L26).

## 7. Próximos pasos (en orden)

1. **06:** cuando Josep avise de que la PM de Andalucía y Extremadura está en `datos_siar_v3`, el chat del 06 ejecuta referencia → lista → Kaggle → informe. Revisa sus resultados con lupa: distancia de cruce, réplica de la media, terreno, entorno regado, ERA5 y la comparación 2017–2019 frente a 2004–2019.
2. **Estudio 07, validación externa** (propuesto, **sin preparar**): entrenar con Andalucía y Extremadura y aplicar **sin reentrenar** a Castilla-La Mancha, Murcia y Galicia. Josep ya tiene datos de Castilla-La Mancha, Extremadura y Galicia, y Murcia llega pronto. **Prepáralo y congélalo antes de que se calcule ninguna PM de esas regiones**, con el error semanal como métrica principal. Incluir: SARAH-3 en Galicia (nublada), ERA5 y transferencia península → Baleares (L24). Empezar ya las descargas de Open-Meteo y ERA5 para esos puntos.
3. **O1 → L25:** cuando termine la latencia de SIAR (finales de diciembre), repetir el error semanal con las latencias reales y decidir el método del servicio. Propuesta actual: **HGB-S0 por defecto**; la media, cerca de la red y en la semana.
4. **Verificar el régimen de `best_match`** por año (L23).
5. **Vía comercial:** consulta a Open-Meteo; valorar el archivo IFS propio (pasar `ecmwf_forecast` a la resolución nativa si existe).
6. **04 fase A** (previsión), cuando haya hueco.
7. **Prototipo personal** (sin anuncios): ET0 de la semana con HGB-S0 o la media, previsión y balance, con aviso de dominio.

Pendiente de decidir, detallado en `docs/IDEAS_Y_MEJORAS.md` («Pendiente de decidir», líneas L1–L26).

## 8. Críticas abiertas que debes vigilar

- **ERA5 «equivalente»:** se probaron 3 fuentes y se eligió la mejor, y la equivalencia se debe a una estación. Espera que falle en la península y no construyas nada encima hasta el 06.
- **Proliferación de adendas y subestudios:** bien documentados, pero no abras más ramas en Baleares.
- **Referencia calculada** y estaciones SIAR en parcelas de regadío (el «efecto oasis» es sospechoso del sesgo local; L22).
- **El argumento de venta debe ser honesto:** «no riegues un 10–29 % de más; más fiable que tu estación SIAR más cercana, sobre todo lejos de ella; error semanal ~10 %». No vendas diferencias de 0,05 mm/día.

## 9. Documentos de referencia

- `README.md` (hoja de ruta), `docs/IDEAS_Y_MEJORAS.md` (lo que sabemos, líneas L1–L26, publicación, monetización R1–R8, pendientes, registro de cambios), `docs/COMO_ACTUALIZAR.md`.
- README de cada estudio en `studies/`; criterios en `config/`.
- `studies/04_prevision_et0/CAPTURAS.md` (capturas de previsión oficiales).
- Claude Docs anteriores: «Proyecto ET₀ SIAR: revisión y viabilidad de monetización», «ET₀ con pocos inputs: alternativas, error y bibliografía» y «Guía del proyecto ET₀ y plan del test Open-Meteo». Son de las primeras semanas: algunas conclusiones están superadas por los estudios posteriores.
