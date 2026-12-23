# Estudio 05.2: la lluvia de una finca sin pluviómetro (Baleares)

Estado: **FASE 0 HECHA (2026-12-03); en espera de decisiones de Josep antes de las descargas de radar y satélite** (ver «Fase 0»). Los criterios se congelan al fusionar el PR que crea [`config/thresholds_v5_2.json`](../../config/thresholds_v5_2.json). Prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

Con la ET0 ya corregida, **lo que más desvía el riego es la lluvia** (05, 05.1). Una prueba exploratoria del 2026-12-03 en Baleares (2020–2025; de media llueven 9,4 mm/semana) dio estos errores de la lluvia semanal:

| Lluvia tomada de | RMSE | MAE |
|---|---|---|
| Open-Meteo | 11,6 mm | 5,8 mm |
| Pluviómetro SIAR más cercano (11–32 km) | 11,6 mm | 4,9 mm |
| IDW de los pluviómetros SIAR | 10,1 mm | 4,5 mm |

La lluvia es tan local que la estación de al lado apenas mejora a Open-Meteo. Si el servicio pudiera decir **«cuánto ha llovido en tu finca»** mejor que eso, el balance de riego daría un salto, y sería un diferencial frente a lo que hay.

## Qué se prueba

- **Red densa:** AEMET tiene muchos más pluviómetros que SIAR, incluidos los de colaboradores, con valores diarios en OpenData. ¿Mejora la IDW si se suman a los SIAR?
- **Radar:**
  - OPERA (composición europea, archivo abierto desde 2011), corregido cada semana con los pluviómetros cercanos;
  - EURADCLIM (radar ya ajustado con pluviómetros, CC-BY, solo hasta 2023), como techo de lo que da el radar.
- **Satélite:** IMERG Late, como informativo. La bibliografía en España lo da como mediocre en zonas costeras.
- **Efecto en el riego:** el mismo balance del 05, con la ET0 de HGB-S0, cambiando solo la lluvia.

Verdad: el pluviómetro SIAR de la estación evaluada, que nunca entra en ninguna fuente. También se excluyen los pluviómetros AEMET a menos de 2 km, para simular una finca sin pluviómetro.

## Hipótesis y regla (detalle en el JSON)

| | Pregunta | Se cumple si |
|---|---|---|
| H52.1 | ¿La red AEMET mejora a la SIAR sola? | SIAR + AEMET gana a SIAR sola en ≥ 1 mm/semana (IC 95 %) |
| H52.2 | ¿El radar aporta sobre los pluviómetros? | radar ajustado gana a SIAR + AEMET (IC 95 %) |
| H52.3 | ¿Cambia el riego? | la mejor fuente operativa mejora el error de riego en ≥ 2 puntos frente a Open-Meteo en 4 de 6 cultivos |

**Regla:**
- H52.3 sí: el servicio usa esa lluvia y publica su error.
- H52.1 sí: se incorpora la red AEMET y se extiende la prueba a la península.
- H52.2 sí: el radar entra en el servicio.
- Si nada supera a la IDW SIAR en más de 1 mm/semana: no se puede mejorar con datos abiertos, y se dice.

## Lo que ya se sabe y lo que no

- **Conocido** (no es hallazgo): la lluvia SIAR, la de Open-Meteo y la IDW SIAR de Baleares.
- **Nuevo** (se congela antes de compararlo): AEMET, radar y satélite.
- **Por verificar en la fase 0:** el acceso histórico y la licencia de cada fuente nueva. Si una no se puede usar, se omite y se dice.

## Ejecución prevista

| Paso | Qué |
|---|---|
| 0 | Inventario y licencias: pluviómetros AEMET de Baleares (cuántos, desde cuándo, huecos), acceso al archivo OPERA, EURADCLIM e IMERG |
| 1 | Descargas, solo en los puntos y los pluviómetros, con manifiesto y SHA256 |
| 2 | Cálculo (pequeño: 9 estaciones; local) e informe; cierre según `docs/COMO_ACTUALIZAR.md` y fila de `ESTADO.md` |

## Fase 0: inventario y licencias (2026-12-03)

Sondas en Actions (`tools/probe_052.py`, workflow `estudio052_probe`; logs en `data/raw_052/probe_*.log`). **Nada se ha comparado con la lluvia SIAR.**

| Fuente | Acceso histórico | Licencia | Comprobado | No comprobado / problema |
|---|---|---|---|---|
| **AEMET OpenData**, valores climatológicos diarios | Sí, con la clave del secreto `AEMET_API_KEY` | Uso libre citando a AEMET como autora | **44 estaciones** de Baleares en el inventario (926 en España). Descargadas ya 2020-01-01 a 2026-10-31 (crudos en `data/raw_052/aemet/`, manifiesto con SHA256). 37 cubren todo el periodo; huecos: B051A y B870C desde mediados de 2020, B275E desde 2021-07, B640X desde 2021-02, B398A desde 2020-05, B346X hasta 2022-07 y su sustituta B341X desde 2022-07, B691 hasta 2026-07. Valores «Ip» (inapreciable) en ~1 % de días | **Son solo estaciones automáticas y principales**: los pluviómetros manuales de colaboradores **no están en OpenData** (el README suponía que sí). El día pluviométrico 07–07 está documentado por AEMET pero no se puede verificar en los datos |
| Pluviómetros AEMET a < 2 km (excluidos en LOSO) | — | — | 3: B278 (0,9 km de IB04), B825B (1,8 km de IB08), B158X (0,2 km de IB10). Con 50 km de radio (R6a): 5 en Ibiza, Formentera y Menorca; 18–32 en Mallorca | — |
| **OPERA** (Open Radar Data, EUMETNET) | Sí: bucket S3 anónimo `openradar-archive` (CloudFerro), 2012–, ruta `AAAA/MM/DD/OPERA/COMP/` | CC BY 4.0 | Acumulado de 1 h (ACRR) en rejilla LAEA de 2 km, ficheros cada 15 min. Hasta 2024–2025: producto ODYSSEY (`ACRR_QIND.h5`, ventana hh−1:05–hh:05). En 2026: NIMBUS (`ACRR.h5`, ventana hh−1:00–hh:00, Z-R a=200 b=1,6). Lectura de píxeles de las 9 estaciones correcta | **Ibiza (IB01, IB11) sin dato en NIMBUS** (24 de 24 h sin dato el 2026-10-20 y el 31-10); con ODYSSEY (2020, 2022) sí hay dato. Menorca (IB08) con 7–12 h sin dato por día en ODYSSEY. Fecha exacta del cambio de producto: por ver en la descarga. Volumen: ~59.000 horas × 1,5 MB; se leerán solo los bloques de los píxeles |
| **EURADCLIM v3** (KNMI) | Sí, KNMI Data Platform, 24 h 00–24 UTC, **2013–2023** (no 2024+) | CC BY 4.0 | Existencia, periodo y formato (zip mensual de HDF5) | La clave anónima de KNMI está saturada (HTTP 429 en 7 intentos): **hace falta una clave registrada** (gratis, con correo) |
| **IMERG V07 Late** diario (GES DISC) | Metadatos sí; **datos no sin credenciales** (HTTP 401) | Datos públicos de NASA, sin restricciones | Que existe GPM_3IMERGDL V07 por OPeNDAP | **Hace falta una cuenta Earthdata** y su token en un secreto (`EARTHDATA_TOKEN`) |

### Errores del plan detectados en la fase 0

1. **«Suelo franco» (H52.3) no existe en el balance del 05**: los suelos son `franco_arenoso` y `franco_arcilloso`. Propuesta: `franco_arenoso`, el principal del 05.1.
2. **2026 no tiene verdad ni R0 en Capitulo-2:** la lluvia SIAR de 2026 está en Capitulo-1 (`datos_siar_v3/IBxx_datos_completos.csv`, hasta 2026-10-31) y hay que exportarla con `tools/export_siar_lluvia.py`; la lluvia de Open-Meteo solo llega a 2025-12-31, así que R0 en 2026 necesita 9 peticiones pequeñas a Open-Meteo (o quitar R0 de 2026).
3. **OPERA no cubre Ibiza desde el cambio a NIMBUS:** R6/R6a no tendrán valor en IB01 e IB11 en parte del periodo. Propuesta: cada fuente se evalúa en las semanas en que tiene dato, las comparaciones pareadas solo en semanas comunes, y se informa la cobertura.
4. **La red «densa» de AEMET es de 44 automáticas**, no incluye colaboradores. H52.1 se prueba igual, pero con esa red.
5. **EURADCLIM e IMERG necesitan credenciales** que solo puede crear Josep; si no, se omiten y se dice (lo permite el JSON).

## Cálculo: reglas fijadas antes de ver resultados (2026-12-08)

Código: `run.py` (importa el balance y el bootstrap del 05 y la IDW del 05.1); descargas: `tools/download_052.py`.

- **Extracción.** OPERA: día 00–24 UTC = suma de los 24 ACRR horarios que acaban entre D 01:00 y D+1 00:00 (ACRR.h5 si existe; si no, ACRR_QIND.h5); `undetect` = 0; el día solo vale con 24/24 horas. EURADCLIM: v3 trae acumulados de 24 h móviles cada hora; el día D es la ventana que empieza en D 00:05 UTC (desfase de ODYSSEY), celda que contiene el punto. IMERG: celda que contiene el punto. AEMET: «Ip» = 0, «Acum» = sin dato, día 07–07 asignado al día en que empieza. Open-Meteo 2026: la misma petición que el producto `archive_lluvia` del 05.
- **LOSO.** Ninguna fuente de pluviómetros usa la estación evaluada ni los AEMET a menos de 2 km (B278 para IB04, B825B para IB08, B158X para IB10).
- **R1** = SIAR más cercano con dato ese día; **R2/R3/R4** = IDW potencia 2 de los que tienen dato ese día.
- **R6a**: factor semanal = suma de los pluviómetros permitidos a ≤ 50 km ÷ suma de R6 en sus celdas, en los pares pluviómetro-día con ambos datos; factor 1 si esa suma de R6 < 1 mm o no hay pares.
- **Semanas** lunes–domingo con los 7 días en la cohorte (05.1 en 2020–2025; 03.5 en 2026) y la fuente con los 7 días. Cada fuente, en sus semanas; las comparaciones pareadas, solo en las semanas comunes.
- **R8** = la de menor MAE semanal en 2020–2022 entre R3, R4, R6, R6a y R7, en las semanas comunes a todas.
- **Periodos.** H52.1 y H52.2: 2020–2025. H52.3: 2023–2025 (años no usados para elegir R8). 2026: confirmación descriptiva.
- **Balance.** El del 05 (Kc simple, 6 cultivos, 2 suelos) con la ET0 de HGB-S0 (F1) y cada lluvia, frente a PM y la lluvia SIAR (relleno del 05). 2020–2025 seguido; 2026 desde Dr = 0 hasta el 31 de octubre. Los huecos de una fuente se rellenan con R2 y se cuentan: el año-estación con más de 18 días rellenos queda fuera para esa fuente. Unidades válidas como en el 05 (≤ 36 días fuera de la cohorte). H52.3, con `franco_arenoso` y en las unidades comunes a R8 y R0.
- **Corrección del 2026-12-23, antes de ver resultados.** El código exigía a cada unidad de riego tener todas las fuentes, lo que dejaba H52.3 solo en 2023 (fin de EURADCLIM), en contra de la regla anterior. Ahora compara cada fuente con R0 en las unidades comunes a las dos (`riego_pairs`). También se corrige el lector de IMERG, que no reconocía el formato de OPeNDAP y dejaba la serie vacía sin avisar. Desde 2026 los ficheros de IMERG son V07C; hasta entonces, V07B.

## Riesgos

- **Solo 9 estaciones de verdad:** intervalos anchos.
- **Distinto día pluviométrico:** AEMET mide de 07 h a 07 h. Por eso la comparación principal es semanal.
- **El pluviómetro SIAR no es perfecto** (infraestima en lluvias intensas).
- **Lo que vale aquí puede no valer en la península:** Baleares tiene el radar de Palma cerca.

## Adenda 1 (2026-12-07, congelada antes de comparar fuentes)

[`config/thresholds_v5_2_1.json`](../../config/thresholds_v5_2_1.json) corrige los 5 errores de la fase 0: suelo `franco_arenoso`; verdad y R0 de 2026; cada fuente en sus semanas y comparaciones pareadas solo en semanas comunes; red AEMET de 44 automáticas; EURADCLIM e IMERG solo si hay credenciales.
