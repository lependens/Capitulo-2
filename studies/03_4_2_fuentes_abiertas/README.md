# Estudio 03.4.2: ¿hay una fuente abierta con la que HGB iguale a Open-Meteo?

Estado: **PLAN, criterios CONGELADOS** en `config/thresholds_v3_4_2.json` (aprobados por Josep el 2026-12-01, antes de descargar nada nuevo o de ajustar ningún modelo).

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

## Ejecución

0. **Verificación** (sin ajustar modelos): lista exacta de variables de ERA5-Land, ERA5 y de las HR a hora fija de AgERA5, y qué modelo hay en cada periodo de Open-Meteo (2 estaciones × 2 años, con `best_match` y con modelos explícitos). Informe corto a Josep; si algo no coincide, se para y se propone.
1. Código con tests: `tools/agg_hourly.py`, producto `agera5_rh` en `tools/fetch_agera5.py`; validación del procesado.
2. Descarga de las 9 estaciones (2004-01-01..2026-10-31) con manifiesto y SHA256; el crudo horario fuera de git (release), tablas diarias y manifiestos en el repo.
3. Ajuste: fuentes × {S0, S0H, S2, S2H} × F1/F2, HGB y Ridge (del orden de una hora con 2 procesos), informe, `interpretation.json` y cierre según `docs/COMO_ACTUALIZAR.md`.

## Salvedades

- **Post hoc:** 2020–2025 y 2026 ya se han visto en el 03.2, 03.4 y 03.4.1. Conjuntos y regla se fijan antes de calcular; por eso conviene confirmar una candidata en el 06.
- Que `best_match` sea IFS desde 2017 sale de la documentación de Open-Meteo y no está verificado. Si es falso, Q4 se reinterpreta **antes** de calcular.
- Si es cierto, el HGB de referencia se entrenó con una mezcla de fuentes (ERA5 hasta 2016, IFS después) y se prueba solo con IFS. Las fuentes abiertas son homogéneas en todo el periodo.
- Expectativa, no resultado: ERA5 a 0,25° debería ser peor que ERA5-Land a 0,1° en islas pequeñas. Y el viento de ERA5 en Baleares fue el origen del sesgo de AgERA5 (2,58 frente a 1,25 m/s a 2 m), así que puede heredarlo.
- Las agregaciones diarias de ERA5 las hacemos nosotros; el máximo y el mínimo de una serie horaria subestiman el extremo real, igual que en Open-Meteo.
- Licencias: citadas de las fichas oficiales; confirmar por escrito antes de cobrar.
- Referencia calculada.
