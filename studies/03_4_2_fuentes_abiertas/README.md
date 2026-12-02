# Estudio 03.4.2: ¿hay una fuente abierta con la que HGB iguale a Open-Meteo?

Estado: **EJECUTADO (2026-12-01/02)**. Criterios congelados en `config/thresholds_v3_4_2.json` (aprobados por Josep el 2026-12-01, antes de descargar nada nuevo o de ajustar ningún modelo; aclaraciones de validación A–C aprobadas antes del ajuste). **Resultado: caso 1 de la regla. ERA5 horario del CDS (CC-BY) es candidata: queda a +0,026 mm/día de la referencia, equivalente por TOST pero por muy poco.**

**Decisiones de Josep (2026-12-01):**
1. No se exige repetir en el 06: Baleares da la comparativa; una fuente que iguale o supere a la referencia es candidata y la adopción la decide Josep con los resultados (repetir en el 06 es recomendable).
2. La referencia es **HGB-S0**: Open-Meteo en una estación no vista, con el modelo entrenado con las demás. La **media HGB-S0 + IDW** de la red SIAR del día se compara por fuente como informativa (Q6), porque depende de que SIAR haya publicado.

Fuentes de datos citadas: AgERA5 v2.0 (Copernicus C3S, CC-BY 4.0, DOI [10.24381/f9c1f09d](https://doi.org/10.24381/f9c1f09d)); ERA5 y ERA5-Land (Copernicus C3S / ECMWF, CC-BY); Open-Meteo (datos CC BY 4.0).

## Objetivo

Encontrar una fuente **con licencia que permita el uso comercial** con la que HGB sea **equivalente (±0,05 mm/día) al HGB-S0 actual** (Open-Meteo, 9 variables), **con los inputs que ofrezca esa fuente**: más, menos o distintos. Redes neuronales fuera por ahora (coste-beneficio); se revisarán en Andalucía (06).

## Qué hemos hablado y qué hemos comprobado (2026-12-01)

1. **El 03.4 y el 03.4.1 no resolvieron la pregunta de la licencia.** AgERA5 queda a +0,083 (6 variables) y +0,086 (8 variables en paridad). El viento máximo no aporta (+0,000) y la HR de AgERA5 tampoco (+0,003). La diferencia es de la fuente.
2. **¿AgERA5 no tiene viento máximo, o lo obviamos nosotros?** No lo tiene. De sus 27 variables, la única de viento es la media diaria de 10 m (ficha del CDS). Tampoco hay HR horaria: solo 5 valores a horas fijas locales (06, 09, 12, 15, 18 h).
3. **«ERA5 agregado al día» ya es, en gran parte, AgERA5**: ERA5 horario agregado al día local y corregido a topografía de 0,1°. Para una prueba distinta hay que partir del ERA5 horario y agregarlo nosotros.
4. **Lo que usamos de Open-Meteo probablemente no es ERA5.** Nuestras descargas no fijan modelo (`best_match`), que según su documentación combina IFS HRES (9 km, desde 2017), ERA5 y ERA5-Land. Si es así, el TEST 2020–2025 y 2026 son IFS a 9 km, y el entrenamiento mezcla ERA5 (2004–2016) e IFS (2017–2019). Las coordenadas de celda que devuelve (p. ej. IB01: 38,9807; 1,4795) no son múltiplos de 0,1° ni de 0,25°, coherente con la malla de IFS. **No está verificado**: es la fase 0.
5. **Tu intuición sobre la humedad es correcta.** La HR media de AgERA5 la calculábamos con presión de vapor y temperatura media, que el modelo ya recibía: de ahí el +0,003. Las HR hora a hora sí aportan información nueva (la forma del día). Se prueban en una versión «H».
6. **Licencias** (fichas oficiales; hay que confirmarlas por escrito antes de cobrar): AgERA5, ERA5 y ERA5-Land son CC-BY (uso comercial con atribución). Los datos de Open-Meteo son CC BY 4.0, pero su API gratuita es solo no comercial; existe licencia comercial y la opción de alojarlo uno mismo (código AGPLv3). Desde el 1-oct-2025 todo el catálogo de tiempo real de ECMWF está bajo CC-BY 4.0; no consta que su archivo histórico de análisis IFS a 9 km tenga el mismo acceso.

## Resumen de fuentes

| Fuente | Qué es | Malla | Licencia | HR horaria | Viento máx. | Papel |
|---|---|---|---|---|---|---|
| **OM_BM** Open-Meteo `best_match` | IFS 9 km (¿desde 2017?) + ERA5/ERA5-Land antes | ~9 km | datos CC BY; API gratis solo no comercial | sí | sí | **Referencia** (HGB-S0 actual) |
| **OM_ERA5** Open-Meteo con ERA5-Seamless | ERA5-Land/ERA5 servidos por Open-Meteo | 0,1° / 0,25° | igual | sí | sí | **Diagnóstico**: ¿la ventaja es el modelo IFS? |
| **ERA5L_CDS** ERA5-Land horario del CDS | Reanálisis de superficie, solo tierra | 0,1° (~9 km) | CC-BY, comercial sí | sí (de T y Td) | sí (máx. de la hora) | **Candidata** |
| **ERA5_CDS** ERA5 horario del CDS | Reanálisis atmosférico | 0,25° (~25 km) | CC-BY, comercial sí | sí (de T y Td) | sí (máx. de la hora) | **Candidata** (se espera la peor: celdas que mezclan mar y tierra) |
| **AGERA5** | ERA5 diario corregido a topografía | 0,1° | CC-BY, comercial sí | 5 horas fijas | **no existe** | Ya probada; se añade la versión con las 5 HR |
| IFS histórico de ECMWF | Origen probable de la ventaja de Open-Meteo | 9 km | acceso por comprobar | — | — | **No se prueba aquí**; estudio aparte si ninguna pasa |
| Open-Meteo autoalojado | La misma fuente, servida por nosotros | 9 km | datos CC BY, código AGPLv3 | sí | sí | **No es fuente nueva**; se valora aparte |

## Diseño

Protocolo idéntico al 03.2, 03.4 y 03.4.1 (DESARROLLO 2004–2019, TEST 2020–2025, cohorte común de 19.251 filas, F1 y F2, 2026 con los modelos de DESARROLLO). HGB primario, Ridge secundario.

**Conjuntos de variables** (fijados ahora; no se prueba ninguno más):

| Conjunto | Contenido | Decide |
|---|---|---|
| **S0** | Las variables diarias de la fuente: las 9 del S0 del 03.2 donde existan (AgERA5: 8) + calendario, Ra y altitud | sí |
| **S0H** | S0 + HR a las 06, 09, 12, 15 y 18 h locales (las 5 horas que tiene AgERA5; las mismas en todas las fuentes) | sí |
| S2, S2H | lo anterior + Tmax, Tmin y HR media del sensor SIAR | informativo |

Por fuente, la versión que se compara (S0 o S0H) se elige por **validación interna** (solo DESARROLLO), nunca por el TEST.

**Agregación de ERA5 y ERA5-Land:** un único código (`tools/agg_hourly.py`) con la convención de Open-Meteo: día civil local, valores diarios como agregados de los horarios. La ET0 no existe en ERA5: se calcula con FAO-56 horaria. **Se valida antes de usarlo** contra OM_ERA5 (que trae sus propias ET0 y agregados): si no reproduce sus Tmax, Tmin, viento y radiación con RMSE ≤ 0,1 y su ET0 con RMSE ≤ 0,10 mm/día, se para y se propone.

## Hipótesis y regla (fijadas antes)

| | Pregunta | Se cumple si |
|---|---|---|
| **Q1** | ¿Iguala una fuente abierta (ERA5L_CDS, ERA5_CDS, AGERA5) a HGB-S0 de Open-Meteo? | HGB con su mejor versión equivalente (±0,05) o mejor |
| **Q2** | ¿Se mantiene en 2026? | Q1 sin que sea significativamente peor |
| Q3 | ¿Aportan las HR horarias? (informativa) | HGB-S0H frente a HGB-S0 por fuente |
| Q4 | ¿La ventaja de Open-Meteo es el modelo IFS? (diagnóstico) | HGB-S0(OM_ERA5) peor que HGB-S0(OM_BM) en más de 0,05 con IC95 > 0 |
| Q6 | ¿Y la media con la red SIAR del día? (informativa) | 0,5·HGB-S0(fuente) + 0,5·IDW frente a la misma media con Open-Meteo |
| Q5 | ¿Está validado nuestro procesado? | HGB-S0(ERA5L_CDS) frente a HGB-S0(OM_ERA5): \|Δ\| ≤ 0,05; si no, las fuentes del CDS no pueden decidir |

**Regla:**
1. **Alguna fuente abierta cumple Q1 y Q2** (y Q5 no la invalida): pasa a **candidata**. Si hay varias, la de menor RMSE (si difieren menos de 0,01, la de menor latencia, y después la de malla más fina). **La adopción la decide Josep con los resultados**; repetirla en el 06 sin reajustar es recomendable (los datos de Baleares ya se han mirado muchas veces), pero no obligatorio.
2. **Ninguna cumple y Q4 dice que la ventaja es el IFS:** con reanálisis abiertos no se iguala a Open-Meteo. Se informa del coste en mm/día de la mejor fuente abierta y se propone estudiar el IFS histórico y el Open-Meteo autoalojado.
3. **Ninguna cumple y Q4 no ve ventaja del IFS:** la causa es el procesado o la malla, no el modelo; se para y se propone.
4. Q3 no cambia ninguna decisión.

## Resultados (2026-12-02)

**Respuesta corta:** sí hay una fuente abierta que, según la regla, iguala a Open-Meteo: **ERA5 horario del CDS** (0,25°, CC-BY), agregado al día por nosotros. Pero **iguala por muy poco**: el IC 90 % acaba en +0,046, a 0,004 del margen. ERA5-Land, con malla más fina, queda peor. AgERA5, igual que en el 03.4. Las humedades horarias casi no aportan.

Cohorte común 2020–2025 (19.251 filas, F1, estación no vista) y 2026 (2.664 filas, mismos modelos de 2004–2019). Referencia: **HGB-S0 de Open-Meteo**, 0,433 (2026: 0,439). Δ = RMSE(fuente) − RMSE(referencia), IC por bootstrap de bloques.

| Fuente (versión elegida por validación interna) | RMSE 2020–25 | Δ [IC 95 %] | IC 90 % (TOST ±0,05) | 2026: Δ [IC 95 %] | ¿Cumple? |
|---|---|---|---|---|---|
| **ERA5 del CDS (S0H)** | 0,459 | **+0,026** [−0,000; +0,050] | [+0,005; +0,046] → equivalente | +0,015 [−0,012; +0,043] | **sí (Q1 y Q2)** |
| ERA5-Land del CDS (S0H) | 0,483 | +0,050 [+0,022; +0,076] | [+0,027; +0,072] | +0,036 [+0,007; +0,065] | no |
| AgERA5 (S0) | 0,520 | +0,087 [+0,065; +0,108] | [+0,069; +0,105] | +0,082 [+0,054; +0,109] | no |
| *Open-Meteo ERA5-Seamless (S0), diagnóstico Q4* | 0,481 | +0,048 [+0,021; +0,074] | — | +0,027 [−0,003; +0,058] | — |

**Regla literal: caso 1.** ERA5 (CDS) pasa a **candidata** a fuente del servicio. Según la decisión de Josep, la adopción la decide él con estos resultados; repetirla en el 06 es recomendable.

**Las demás preguntas:**
- **Q3, humedades horarias:** apenas aportan. S0H frente a S0: Open-Meteo −0,002, ERA5 −0,001, ERA5-Land +0,001, Open-Meteo-ERA5 +0,000; AgERA5 −0,010, pero su validación interna eligió S0. Tenías razón en que la HR calculada no aportaba, pero la horaria tampoco añade casi nada: el modelo ya saca lo que necesita de los resúmenes diarios.
- **Q4, ¿la ventaja de Open-Meteo es el IFS?:** en parte. El mismo Open-Meteo con ERA5-Seamless empeora +0,048 [+0,021; +0,074]. Queda justo por debajo del umbral de la regla (0,05), así que formalmente no es «ventaja del IFS», pero explica la mayor parte de la distancia.
- **Q5, ¿está validado nuestro procesado?:** sí. Nuestro ERA5-Land y el ERA5-Seamless de Open-Meteo (que toma la temperatura y la HR de ERA5-Land) dan lo mismo: Δ +0,000 [−0,003; +0,004].
- **Q6, media con la red SIAR del día:** con ERA5, 0,394 frente a 0,377 con Open-Meteo (+0,017 [+0,005; +0,029], equivalente). La media sigue funcionando con cualquier fuente.
- **Con termohigrómetro (S2):** ERA5 0,435 frente a 0,396 (+0,039, equivalente); ERA5-Land +0,039; AgERA5 +0,023.
- **Ridge:** ERA5 frente a Open-Meteo +0,005 [−0,029; +0,039]; el modelo lineal también los iguala.
- **Por isla no vista (F2):** ERA5 es **mejor** en Ibiza (−0,058) y en Mallorca (−0,039, informativo), y algo peor en Menorca (+0,011).

**Por estación (F1, 2020–2025):** ERA5 pierde en 8 de 9 estaciones, entre 0,01 en IB01 y 0,09 en IB03 y IB05. Iguala la media porque **gana mucho en IB11** (Formentera: 0,502 frente a 0,630), donde Open-Meteo falla más. Sin IB11 la distancia sería mayor. Su sesgo es también mayor (+0,14 frente a +0,04 mm/día).

**Sorpresa respecto a lo esperado:** esperaba que ERA5-Land (0,1°) fuera mejor que ERA5 (0,25°), y es al revés. Con nuestra validación, ERA5-Land queda a +0,050 y ERA5 a +0,026. El crudo también lo dice: la ET0 cruda de ERA5 está más cerca de PM (0,839) que la de ERA5-Land (0,864).

**Qué significa para el proyecto:**
1. **Por primera vez hay una vía abierta (CC-BY) que la regla da por equivalente:** ERA5 del CDS con nuestro procesado. Pero es equivalente por muy poco (+0,026, y +0,015 en 2026), peor en la mayoría de estaciones y con más sesgo. Si se adopta, conviene confirmarla en Andalucía (06), donde no hay islas pequeñas.
2. **Latencia:** ERA5 se publica unos 5 días después del tiempo real (ficha del CDS; no medido aquí). Para el día de hoy hará falta la previsión de ECMWF (abierta, CC-BY desde octubre de 2025; estudio 04), como ya pasaba con AgERA5.
3. **La ventaja de Open-Meteo es sobre todo el modelo IFS de 9 km:** su propio ERA5 queda a +0,048. El IFS del catálogo de tiempo real de ECMWF también es CC-BY. Un estudio con el IFS histórico (si su acceso lo permite) podría cerrar del todo la distancia.

![RMSE por fuente](figures/01_delta_por_fuente.png)

Ficheros: `results/interpretation.json`, `paired_ci.csv`, `metrics_global.csv`, `metrics_by_station.csv`, `validacion_interna.csv`, `model_selection.csv`, `validacion_procesado.csv`, `predictions_test.csv.gz`, `predictions_2026.csv.gz`, `run_manifest.json`; 384 celdas en `results/cells/` (ajustadas en GitHub Actions, workflow `estudio_0342_fit`, ~1 h 30 min con 4 núcleos). Reproducir: `PYTHONPATH=src python3 studies/03_4_2_fuentes_abiertas/run.py fit --workers 4` y `... report`.

## Ejecución

0. **Verificación** (sin ajustar modelos): lista exacta de variables de ERA5-Land, ERA5 y de las HR a hora fija de AgERA5, y qué modelo hay en cada periodo de Open-Meteo (2 estaciones × 2 años, con `best_match` y con modelos explícitos). Informe corto a Josep; si algo no coincide, se para y se propone.
1. Código con tests: `tools/agg_hourly.py`, producto `agera5_rh` en `tools/fetch_agera5.py`; validación del procesado.
2. Descarga de las 9 estaciones (2004-01-01..2026-10-31) con manifiesto y SHA256; el crudo horario fuera de git (release), tablas diarias y manifiestos en el repo.
3. Ajuste: fuentes × {S0, S0H, S2, S2H} × F1/F2, HGB y Ridge (del orden de una hora con 2 procesos), informe, `interpretation.json` y cierre según `docs/COMO_ACTUALIZAR.md`.

## Salvedades

- **Validación del procesado:** con las aclaraciones A–C pasan 63 de 64 comprobaciones frente al homólogo de Open-Meteo. La excepción es la Tmax de ERA5 en IB01 en 2022: RMSE 0,121 frente al umbral de 0,1, sin desfase (−0,03). Probablemente se debe a que Open-Meteo usa los extremos horarios de ERA5, que no vienen en la serie temporal del CDS.
- **Convenciones de Open-Meteo que imitamos** (comprobadas, `tools/agg_hourly.py`):
  - El día es UTC+1 fijo, sin horario de verano, aunque se pida «Europe/Madrid».
  - Viento, HR, radiación y ET0 se calculan con las marcas 00..23; Tmax y Tmin con 01..24.
  - La temperatura y el punto de rocío se corrigen a la altitud de la estación con −6,5 K/km. La cota de la celda es el geopotencial, o 0 m si la celda tiene más mar que tierra.
- **IB11 en ERA5-Land se completa con ERA5:** su celda es mar y no hay ninguna celda de tierra en 16 km. Open-Meteo hace lo mismo.
- **La equivalencia de ERA5 es justa:** el IC 90 % acaba en +0,046 y depende mucho de IB11, la estación donde Open-Meteo falla más.

- **Post hoc:** 2020–2025 y 2026 ya se han visto en el 03.2, 03.4 y 03.4.1. Conjuntos y regla se fijan antes de calcular; por eso conviene confirmar una candidata en el 06.
- Que `best_match` sea IFS desde 2017 sale de la documentación de Open-Meteo y no está verificado. Si es falso, Q4 se reinterpreta **antes** de calcular.
- Si es cierto, el HGB de referencia se entrenó con una mezcla de fuentes (ERA5 hasta 2016, IFS después) y se prueba solo con IFS. Las fuentes abiertas son homogéneas en todo el periodo.
- Expectativa, no resultado: ERA5 a 0,25° debería ser peor que ERA5-Land a 0,1° en islas pequeñas. Y el viento de ERA5 en Baleares fue el origen del sesgo de AgERA5 (2,58 frente a 1,25 m/s a 2 m), así que puede heredarlo.
- Las agregaciones diarias de ERA5 las hacemos nosotros; el máximo y el mínimo de una serie horaria subestiman el extremo real, igual que en Open-Meteo.
- Licencias: citadas de las fichas oficiales; confirmar por escrito antes de cobrar.
- Referencia calculada.
