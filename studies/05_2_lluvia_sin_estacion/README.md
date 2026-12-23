# Estudio 05.2: la lluvia de una finca sin pluviómetro (Baleares)

Estado: **EJECUTADO (2026-12-23), con la adenda 2 (post hoc)** (ver «Resultados» y «Adenda 2»). Criterios congelados en [`config/thresholds_v5_2.json`](../../config/thresholds_v5_2.json) y sus adendas [1](../../config/thresholds_v5_2_1.json) y [2](../../config/thresholds_v5_2_2.json). Prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

**En una frase:** sumar los pluviómetros de AEMET a los de SIAR baja el error semanal de la lluvia de 4,5 a 3,6 mm (Open-Meteo: 5,8), pero no llega al umbral de 1 mm (H52.1 no); el radar ajustado no mejora de forma demostrable a esos pluviómetros (H52.2 no), y el efecto en el riego de la fuente elegida, el radar ajustado, no se puede evaluar porque le faltan demasiados días. Combinado con los pluviómetros (adenda 2, post hoc) cumple el criterio de riego por la mínima, pero los pluviómetros solos dan un riego igual o mejor.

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

---

# Resultados (ejecución del 2026-12-23)

```
python studies/05_2_lluvia_sin_estacion/run.py   # ~1 min en local; todo en results/
```

**Datos.** Todas las descargas tienen manifiesto con SHA256 y ningún error de lectura: OPERA 59.290 ficheros, EURADCLIM 48 (2020–2023), IMERG 2.496 (2020-01-01 a 2026-10-31), AEMET 44 estaciones. La primera comparación con la lluvia SIAR se hizo con todas ya en `main`. OPERA empieza a servir el producto nuevo (`ACRR`) el 2024-07-05 y el antiguo (`ACRR_QIND`) termina el 2024-12-09.

**Control.** Una segunda cuenta desde los crudos, sin usar este código, da R4 − R2 = −0,861 mm/semana, frente a −0,857.

## Error de la lluvia semanal, 2020–2025

| Fuente | Semanas | MAE (mm) | RMSE (mm) | Sesgo | Diferencia de MAE con R2 [IC 95 %], semanas comunes |
|---|---|---|---|---|---|
| R0 Open-Meteo | 2.727 | 5,85 | 11,58 | +3 % | +1,37 [+0,99; +1,73] |
| R1 SIAR vecina | 2.727 | 4,91 | 11,62 | +1 % | +0,43 [+0,19; +0,68] |
| R2 IDW SIAR | 2.727 | 4,48 | 10,12 | −1 % | — |
| R3 IDW AEMET | 2.727 | 3,70 | 8,41 | +1 % | −0,78 [−1,15; −0,40] |
| **R4 IDW SIAR + AEMET** | 2.727 | **3,62** | 8,13 | +1 % | **−0,86 [−1,20; −0,51]** |
| R5 EURADCLIM (2020–2023, no operativo) | 1.735 | 3,21 | 7,06 | +3 % | −1,12 [−1,45; −0,77] |
| R6 OPERA crudo | 1.586 | 4,57 | 9,85 | −37 % | +0,61 [+0,24; +1,02] |
| R6a OPERA ajustado | 1.586 | 3,12 | 7,09 | −8 % | −0,84 [−1,20; −0,47] |
| R7 IMERG Late | 2.727 | 12,97 | 21,46 | +102 % | +8,50 [+6,65; +10,54] |

**Los MAE de R5, R6 y R6a no se comparan directamente con los demás:** salen de otras semanas (R6a solo tiene el 58 %). La última columna sí es pareada.

En 2026 (353 semanas, descriptivo) R4 da 3,31 mm frente a 4,46 de R2 (−1,15 [−1,79; −0,58]) y 5,96 de Open-Meteo.

## Hipótesis

| Hipótesis | Resultado | Veredicto |
|---|---|---|
| **H52.1** red densa: R4 − R2 < 0, IC < 0 y mejora ≥ 1 mm | −0,86 [−1,20; −0,51] mm/semana | **No se cumple.** La mejora es clara, pero queda 0,14 mm por debajo del umbral práctico |
| **H52.2** el radar aporta: R6a − R4 < 0, IC < 0 | −0,16 [−0,38; +0,07], 1.586 semanas comunes. En 2026, +0,60 [−0,35; +1,62] | **No se cumple** |
| **H52.3** riego: R8 mejora a R0 ≥ 2 puntos en ≥ 4 de 6 cultivos | R8 = R6a, con 0 unidades válidas en 2023–2025 | **No evaluable** (ni sí ni no) |

**R8.** Con 2020–2022 (867 semanas comunes) gana R6a: 3,50 mm, frente a 3,65 de R4, 3,74 de R3, 5,02 de R6 y 12,27 de IMERG. En 2023–2025 mejora a Open-Meteo en 1,88 mm/semana [1,47; 2,31] (719 semanas).

**Por qué H52.3 no es evaluable.** La regla escrita antes de los resultados descarta el año-estación con más de 18 días sin dato de la fuente. OPERA, con la exigencia de 24 de 24 horas, tiene entre 26 y 199 días sin dato en todos los de 2023–2025. Es un fallo de diseño del cálculo: se vio la cobertura de OPERA el 8 de diciembre y no se advirtió esta consecuencia. No se ha cambiado la regla.

## Lo que se sabe del riego (informativo, no decide H52.3)

Error absoluto medio del riego anual en 2023–2025, suelo franco arenoso, 23 año-estaciones:

| Cultivo | R0 Open-Meteo | R4 SIAR + AEMET | Mejora en puntos [IC 95 %] |
|---|---|---|---|
| Almendro | 12,8 % | 9,5 % | 3,3 [−0,5; 7,0] |
| Césped | 9,7 % | 7,8 % | 1,9 [−1,2; 5,1] |
| Cítricos | 18,1 % | 12,9 % | 5,3 [−0,1; 10,8] |
| Olivo | 17,2 % | 12,3 % | 4,8 [−1,2; 10,5] |
| Tomate de verano | 7,7 % | 5,7 % | 2,0 [−0,4; 4,6] |
| Viña | 16,2 % | 8,4 % | 7,7 [3,6; 11,8] |

R4 mejora ≥ 2 puntos en 5 de 6 cultivos (el tomate, justo en el límite), pero solo en la viña el IC excluye el 0. En 2020–2025 (48 año-estaciones) la mejora baja a 0,9–3,6 puntos, con ≥ 2 en 3 de 6. En 2026 (8 unidades) mejora en 4 y empeora en olivo y viña.

## Regla aplicada

1. **H52.3 no evaluable:** la regla no se puede aplicar. **Mientras tanto el servicio sigue con la lluvia de Open-Meteo con aviso.**
2. **H52.1 no:** según la regla, basta la red SIAR; no se justifica incorporar AEMET solo por el error de lluvia.
3. **H52.2 no:** el radar no entra en el servicio.
4. «Ninguna fuente supera a la IDW de SIAR en más de 1 mm/semana»: es cierto para todas las que el servicio puede usar (la mejor, R4, 0,86). Solo lo supera EURADCLIM (1,12), que acaba en 2023.

**Dos tensiones de la propia regla, para decidir:** el punto 3 deja fuera el radar, pero R8, la fuente que tendría que entrar por el punto 1, es radar. Y el punto 1 mantiene Open-Meteo aunque la IDW de SIAR sola ya la mejora en 1,37 mm/semana.

## Otras lecturas (informativas)

- **Dónde gana la red densa.** Sobre todo donde SIAR tiene una sola estación: Formentera (4,32 → 2,39 mm), Menorca (6,87 → 4,39) e Ibiza (4,49 → 3,36). En Mallorca apenas (4,11 → 3,75). Son 1, 1, 1 y 6 estaciones.
- **Semanas de más de 30 mm:** todas las fuentes se quedan cortas; R4 en 7 mm y Open-Meteo en 16.
- **Días de lluvia (≥ 1 mm):** de cada 100 que anuncia Open-Meteo, 46 no lo son; con la IDW de SIAR, 30; con el radar ajustado, 21.
- **IMERG** da el doble de lluvia que SIAR. El exceso va de 1,1 veces en IB06 a 3,4 en Menorca, así que no es un error de unidades. La causa no se ha estudiado; no sirve aquí tal cual.
- **OPERA crudo** se queda un 37 % corto.

## Salvedades

- Nueve estaciones: el IC es por bloques estación-año, no por estación.
- La red AEMET son 44 estaciones automáticas, sin colaboradores, y su día va de 07 a 07 h.
- R6a solo se evalúa en semanas con el radar completo; no se sabe cómo le iría en las demás. Los huecos de Ibiza y Formentera en 2026 lo hacen poco fiable como fuente única.
- EURADCLIM puede incluir pluviómetros de AEMET cercanos a las estaciones evaluadas.
- **Retraso de AEMET (una sola comprobación, 2026-12-23 por la tarde):** el último día publicado era el 20, unos 3 días de retraso, con 41–42 estaciones de Baleares. R4 completa de una semana lunes–domingo estaría hacia el miércoles; hasta entonces, los últimos días solo tendrían SIAR (R2).

## Adenda 2 (2026-12-23, congelada antes de calcular la combinación)

Josep elige la opción A. [`config/thresholds_v5_2_2.json`](../../config/thresholds_v5_2_2.json) define **R8b: radar ajustado (R6a) los días que lo hay y SIAR + AEMET (R4) los demás**, sin límite de días rellenos y con el criterio de H52.3 (≥ 2 puntos en ≥ 4 de 6 cultivos, 2023–2025, franco arenoso). **Es una prueba posterior a los resultados:** el riego con R4 ya se conocía; el de R8b, no. H52.3 original queda como no evaluable.

### Resultado de la adenda 2

`python studies/05_2_lluvia_sin_estacion/adenda2.py` (`results/adenda2*`). El 84 % de los días de 2023–2025 vienen del radar y el resto de R4. Error absoluto medio del riego anual, 23 año-estaciones, franco arenoso, 2023–2025:

| Cultivo | R0 Open-Meteo | R8b combinada | R4 SIAR + AEMET | Mejora de R8b sobre R0, puntos [IC 95 %] | Mejora de R8b sobre R4 |
|---|---|---|---|---|---|
| Almendro | 12,8 % | 10,8 % | 9,5 % | **2,1** [−2,8; 6,6] | −1,3 |
| Césped | 9,7 % | 9,2 % | 7,8 % | 0,4 [−4,2; 5,1] | −1,4 |
| Cítricos | 18,1 % | 13,7 % | 12,9 % | **4,4** [−2,7; 11,0] | −0,9 |
| Olivo | 17,2 % | 14,7 % | 12,3 % | **2,5** [−7,1; 10,9] | −2,4 |
| Tomate de verano | 7,7 % | 7,0 % | 5,7 % | 0,6 [−2,4; 3,5] | −1,4 |
| Viña | 16,2 % | 13,4 % | 8,4 % | **2,7** [−6,2; 10,1] | −5,0 |

- **H52.3b se cumple por la mínima:** ≥ 2 puntos en 4 de 6 cultivos, justo los exigidos, y el almendro queda en 2,06. El criterio usa la estimación puntual; los seis IC incluyen el 0.
- **El radar no añade nada a los pluviómetros.** R8b riega peor que R4 en los 6 cultivos en 2023–2025 (todos los IC incluyen el 0) y su error semanal es el mismo: 3,56 frente a 3,55 mm (+0,02 [−0,33; +0,34]). Es coherente con H52.2.
- **2026 (8 unidades) no lo confirma con claridad:** R8b mejora a Open-Meteo en 4 cultivos, pero empeora en olivo (−7,0) y viña (−2,2).
- **Error semanal de R8b frente a Open-Meteo:** 3,60 frente a 5,85 mm en 2020–2025 (−2,24 [−2,58; −1,91]).

**Regla 1, aplicada a la letra:** H52.3b se cumple, luego el servicio usaría R8b y publicaría su error semanal, 3,6 mm.

**Recomendación del estudio, que se aparta de la letra y decide Josep:** usar **R4 (SIAR + AEMET)**. Da el mismo error semanal y un riego igual o mejor, y evita depender de OPERA, que en 2026 no cubre Ibiza ni Formentera dos de cada tres días. Tiene en contra que se elige con los resultados a la vista y que H52.1 no llegó a su umbral.

**Control y corrección.** El primer cálculo leía la tabla diaria redondeada a 3 decimales y no reproducía el balance publicado (hasta 5,8 mm de riego de diferencia, porque el balance riega por umbral). Con las series completas la diferencia es de 0,00005 mm. Las mejoras son iguales hasta la centésima y el veredicto no cambia.
