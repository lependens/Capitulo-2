# Estudio 07: validación externa en Castilla-La Mancha, Murcia y Galicia

Estado: **EJECUTADO (2026-12-16)**. Criterios congelados en [`config/thresholds_v7.json`](../../config/thresholds_v7.json) al fusionar el PR que los crea (2026-12-02). Se congeló **antes de calcular ninguna PM de estas tres regiones y antes de conocer ningún resultado del 06**. Prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

**Ejecución (2026-12-03): fase 0.** Catálogo en `data/` (`datos.py catalogo`, del Info/ESTACIONES guardado por el 06): 41 CLM, 38 MU y 4 Galicia tras el prefiltro, como en el JSON. ERA5 del CDS con `.github/workflows/estudio07_era5.yml` (crudos en la release `datos-07`). ERA5 completo (83 estaciones, tabla diaria `data/era5_h_d.csv.gz`). **Fase 0b (2026-12-09):** `.github/workflows/estudio07_openmeteo.yml`, mismo flujo y cota que el 06; no descarga mientras al 06 le quede algún trozo (también 2000–2003) y comparte su grupo de concurrencia. SARAH-3 se omite (decisión de Josep, 2026-12-16).

**EJECUTADO (2026-12-16).** Resultados en [«Resultados»](#resultados-2026-12-16-runpy-fit-y-report-en-local). En CLM HGB-S0-T no corrige la rejilla (H7.0 no) y la altitud lo explica; en Murcia se cumplen H7.0–H7.3; Galicia necesita validación propia.

**Fase 1 (2026-12-16): lista de incluidas publicada antes de calcular ninguna métrica.** Procedimiento del 06 sin cambios (`referencia.py`, que importa el del 06): **control de Baleares superado** (19.272 filas de 2020–2025 iguales, diferencia máxima 3·10⁻⁸ mm/día, `results/control_baleares.json`). PM de las 83 estaciones calculada **fuera del repo** con los crudos de Capitulo-1 `870f751` (`datos_siar_v3`, hasta el 2026-11-29); solo se publican los recuentos de días válidos y el QA (83 PASS); la PM no se ha mirado. `lista.py`: **40 CLM, 29 MU, 4 Galicia** (CLM y MU confirmatorias, ≥ 10; Galicia descriptiva); ninguna bajo plástico. `data/estaciones_incluidas.csv`, SHA256 `96233d91971fb3b313b5ad32efcedc1a952bba98df50ca06d70a1aaded657775` (todos los SHA256 en `data/lista.manifest.json`).

## Por qué

El 06 mide el modelo dentro de Andalucía y Extremadura, dejando fuera una estación cada vez. Pero el servicio tendrá que dar la ET0 en regiones donde el modelo **no ha visto ninguna estación**. La pregunta que decide si se puede extender a toda España es:

1. **¿Sirve el modelo peninsular sin reentrenar en otra región?** ¿O hay que entrenar con estaciones de cada región (techo local)?
2. **¿Se mantiene la media modelo + red** fuera de la zona de entrenamiento?
3. **¿Es correcto el error que anunciaríamos?** El producto promete un error conocido: hay que comprobar que el error medido en el 06 predice el de una región nueva.

## Diseño (detalle en el JSON)

- **Entrenamiento:** las estaciones incluidas del 06, 2004–2019, con los hiperparámetros que eligió el 06. No se vuelve a elegir nada.
- **Regiones de prueba:**

| Región | Estaciones (prefiltro de fechas del 06) | Papel |
|---|---|---|
| Castilla-La Mancha (AB, CR, CU, GU, TO) | 41, de 365 a 1.109 m (dentro del rango de altitud del 06, 1–1.201 m) | confirmatoria |
| Murcia (MU) | 38: 24 de la red regional y 14 del Ministerio | confirmatoria, también por red |
| Galicia (C0, LU) | 4: C01, C02, LU01, LU02 (331–412 m, desde 2005) | **descriptiva** |

- **Métricas principales:** error de la **ET0 semanal** (suma lunes–domingo, en mm y %) y **sesgo por estación**. El RMSE diario pasa a secundario (lo pedía el traspaso: 0,05 mm/día no cambia el riego).
- **Margen de equivalencia: 5 % de la ET0 semanal media** de cada región (en Baleares sería ~1 mm/semana). No hay un estándar único en la bibliografía. Se justifica con tres argumentos:
  - el ruido de sensores de la propia estación mueve la ET0 diaria menos de un 5 % (Moratiel et al., 2013, NHESS);
  - el error de aplicación del riego supera al de la ET (Jensen y Wright), y los servicios de asesoramiento asumen eficiencias del 80–90 % (IFAPA);
  - el Kc tiene una incertidumbre del 10–20 %.

### Métodos

| Método | Qué es |
|---|---|
| OM crudo | la rejilla sin corregir |
| **HGB-S0-T** | **principal**: entrenado en Andalucía y Extremadura, aplicado sin reentrenar |
| HGB-S0-L | techo local: entrenado con las demás estaciones de la misma región |
| HGB-S0-TL | ampliado: Andalucía y Extremadura + la región (informativo) |
| IDW, PM vecina | la red (todas las estaciones incluidas salvo la evaluada) |
| media-T | 0,5 × HGB-S0-T + 0,5 × IDW |
| AHC transferido y AHC vecina | informativos (¿basta un coeficiente mensual?) |
| ERA5 | informativo (vía con licencia) |
| media_wd, terreno | condicionales: entran solo si el 06 los adopta |

### Hipótesis (por región; CLM y MU)

| | Pregunta | Se cumple si |
|---|---|---|
| H7.0 | ¿Corrige la rejilla? | HGB-S0-T < OM crudo (IC 95 % < 0) |
| H7.1 | ¿Transfiere sin reentrenar? | HGB-S0-T equivalente al techo local (TOST, margen del 5 %) o mejor |
| H7.2 | ¿Se replica la media? | media-T gana a la IDW y a HGB-S0-T |
| H7.3 | ¿Vale el error anunciado? | error semanal ≤ 1,25 × el del 06, y estaciones con sesgo > 0,2 mm/día como mucho 15 puntos más que en el 06 |

**Predicción registrada:** antes de calcular, el chat de ejecución escribe aquí la predicción numérica del error semanal de HGB-S0-T en cada región: el del 06, sin ajustar. Después se compara con lo observado.

**Predicción registrada (2026-12-16, commit propio, antes de calcular ninguna métrica de CLM, Murcia o Galicia).** Es el error del 06 en r = 0 (TEST 2020–2025), sin ajustar (`studies/06_andalucia_extremadura/results/error_semanal.csv` y `metrics_by_station.csv`, método `HGB_S0`):

| Región | RMSE semanal relativo de HGB-S0-T (predicción) | Umbral H7.3a (1,25 ×) | Estaciones con \|sesgo\| > 0,2 mm/día (predicción) | Umbral H7.3b (+15 puntos) |
|---|---|---|---|---|
| Castilla-La Mancha | 15,2 % (3,75 mm/semana) | ≤ 19,0 % | 55,9 % | ≤ 70,9 % |
| Murcia | 15,2 % (3,75 mm/semana) | ≤ 19,0 % | 55,9 % | ≤ 70,9 % |
| Galicia (descriptiva) | 15,2 % | — (regla 5: el doble, 30,4 %) | 55,9 % | — |

Informativo, misma fuente: MAE semanal 10,6 %. Los mm/semana son los del 06; en cada región el porcentaje se calcula sobre la media de la suma semanal de PM de su cohorte, como manda el JSON.

### Informativos previstos

- Galicia completa, por estación y sin IC.
- SARAH-3 en Galicia: ¿mejora la radiación de satélite a la de Open-Meteo en el clima nublado?
- Murcia por red.
- Control de dominio (inputs fuera del rango de entrenamiento).
- Confirmación 2026.
- **Transferencia a Baleares (L24):** el modelo peninsular aplicado a las 9 de Baleares frente al HGB-S0 del 03.2. La PM de Baleares ya es conocida: se declara.

### Regla de interpretación (tabla de decisión del servicio)

1. **H7.1 sí:** la región se sirve con el modelo peninsular. Si se cumple en CLM y MU, la regla para una región nueva es: modelo peninsular + validación descriptiva con sus estaciones. **H7.1 no:** hay que entrenar con estaciones de cada región; HGB-S0-TL dice si basta con añadirlas.
2. **H7.2 sí:** la media también cerca de la red en regiones nuevas; si no, solo HGB-S0-T.
3. **H7.3 sí:** se puede publicar el error del 06 como error esperado; si no, solo el medido en cada región.
4. **H7.0 no:** esa región no se sirve.
5. **Galicia:** si su error semanal supera el doble del del 06, el servicio no cubre el clima atlántico sin validación propia.

## Resultados (2026-12-16, `run.py fit` y `report` en local)

**Cómo se calculó.** `run.py` importa el `run.py` del 06 (panel, red, AHC, HGB con los hiperparámetros de su `seleccion.json`, PM_VIENTO del E4.7 del 08, IC pareado de bloques, bootstrap jerárquico, error semanal); 152 ajustes HGB en local (~45 min): 6 entrenados una vez con las 127 del 06 (2004–2019), 73 LOSO dentro de cada región (HGB-S0-L) y 73 ampliados (HGB-S0-TL). M\* del 06.1 aplicado sin reentrenar (SHA256 de su ficha). El 06.3 está en reserva: no entra. Decisiones E1–E9 en el docstring de `run.py`, fijadas antes de ver nada. Ficheros: [`results/interpretation.json`](results/interpretation.json), `metrics.csv` (TEST y 2026), `metrics_strata.csv` (altitud, red de Murcia, dominio), `metrics_by_station.csv`, `galicia_por_estacion.csv`.

**Cohorte (TEST 2020–2025):** CLM 87.362 días en 40 estaciones, Murcia 62.772 en 29, Galicia 8.444 en 4. Todos los métodos, principales e informativos, sobre las mismas filas; solo salen 263 días sin PM válida.

**Error semanal** (RMSE de la suma lunes–domingo, % de la ET0 semanal media de la región; entre paréntesis, MAE semanal en %):

| Método | CLM | Murcia | Galicia (descr.) |
|---|---|---|---|
| Open-Meteo crudo | 20,2 (15,3) | 14,2 (11,2) | 21,6 (17,4) |
| **HGB-S0-T** (06, sin reentrenar) | **19,9** (13,7) | **10,5** (8,2) | **25,8** (22,3) |
| HGB-S0-L (techo local) | 17,0 (11,9) | 15,0 (11,3) | 13,3 (9,8) |
| HGB-S0-TL (06 + región) | 18,2 (12,2) | 10,5 (8,1) | 22,8 (19,0) |
| IDW | 12,5 (8,9) | 10,9 (8,5) | 34,0 (27,6) |
| PM vecina | 14,9 (10,2) | 14,6 (11,3) | 14,9 (10,7) |
| media-T | 14,9 (10,5) | **9,9** (7,7) | 28,6 (24,7) |
| PM_VIENTO_T (adenda 7.2) | 15,9 (11,0) | 11,7 (9,0) | 18,9 (14,5) |
| Open-Meteo × AHC (06) | 14,9 (10,4) | 11,4 (8,8) | 14,6 (11,0) |
| HGB-S0-T sin altitud (7.1) | 14,5 (10,6) | 10,7 (8,4) | 23,4 (19,7) |
| HGB-S0-T sin J01 (7.3) | 17,4 (12,7) | 10,5 (8,2) | 25,7 (22,3) |
| HGB-S0-T sin altitud ni J01 (7.3) | 14,2 (10,4) | 10,7 (8,4) | 23,0 (19,5) |
| M\* del 06.1 (7.3) | 13,3 (9,7) | 11,1 (8,6) | 20,1 (16,6) |
| 0,5 M\* + 0,5 IDW | **12,5** (9,0) | 10,4 (8,2) | 25,9 (21,8) |

ET0 semanal media: CLM 23,4 mm, Murcia 25,0, Galicia 15,4; margen del 5 %: 1,17, 1,25 y 0,77 mm/semana.

**Predicción registrada frente a lo observado:** 15,2 % en las tres. Observado: CLM 19,9 % (peor), Murcia 10,5 % (mejor), Galicia 25,8 % (peor).

### Hipótesis (Δ del RMSE semanal en mm/semana, IC 95 % de bloques estación-año; el IC 90 % para TOST)

| | CLM | Murcia |
|---|---|---|
| **H7.0** ¿corrige la rejilla? HGB-S0-T − OM | −0,09 [−0,54; +0,36] → **no** | −0,91 [−1,15; −0,69] → **sí** |
| **H7.1** ¿transfiere? HGB-S0-T − HGB-S0-L | +0,67 [+0,22; +1,15], IC 90 % [+0,30; +1,08] dentro de ±1,17 → **sí por TOST**, aunque es peor que el techo local | −1,11 [−1,37; −0,81] → **sí** (mejor que el local) |
| **H7.2** ¿se replica la media? | media-T − IDW +0,58 [+0,37; +0,78] → **no** (la media pierde con la IDW) | −0,26 [−0,35; −0,17] y frente a HGB-S0-T −0,16 [−0,24; −0,09] → **sí** |
| **H7.3** ¿vale el error anunciado? | (a) 19,9 % > 19,0 % → no; (b) 60 % de estaciones con \|sesgo\| > 0,2 ≤ 70,9 % → sí → **no** | (a) 10,5 % ≤ 19,0 %; (b) 51,7 % → **sí** |
| **H7.4** ¿aporta el modelo sobre la corrección física? HGB-S0-T − PM_VIENTO_T | +0,92 [+0,47; +1,38]: **PM_VIENTO es mejor**, por debajo del margen y sin equivalencia (IC 90 % hasta +1,30) | −0,31 [−0,48; −0,15], IC 90 % dentro de ±1,25 → **equivalentes** |

**Sensibilidad (adenda 7.2; manda el bootstrap jerárquico, adenda 7.3).** Bootstrap jerárquico (estaciones y, dentro, años) sobre el RMSE semanal:

- **CLM H7.1 cambia de veredicto:** +0,67 con IC 90 % [−0,23; +1,61], que se sale del margen. Con la estación como unidad, **no se puede afirmar la equivalencia**.
- CLM H7.2: +0,58 [+0,07; +1,07], igual (no).
- CLM H7.4: IC 95 % [−0,13; +2,08], de modo que PM_VIENTO ya no es significativamente mejor.
- Murcia H7.1 −1,11 [−1,74; −0,46] y H7.2 (−0,26 [−0,47; −0,07] y −0,16 [−0,32; −0,02]) se mantienen. H7.4: IC 90 % [−0,62; −0,01], dentro del margen: siguen equivalentes.

Modelo mixto (`mixto.py` en Actions, [`results/sensibilidad_mixto.json`](results/sensibilidad_mixto.json); error semanal **absoluto**, en mm/semana): todos los signos coinciden con los del principal. CLM H7.1 +0,40 [+0,33; +0,47], H7.2 frente a la IDW +0,36, H7.4 +0,61; Murcia H7.1 −0,78, H7.2 −0,21 y −0,14, H7.4 −0,19. En Murcia H7.2 frente a HGB-S0-T y en Galicia no convergió del todo. Como dice la adenda 7.3, sus IC son demasiado estrechos: no cambian ningún veredicto.

### Regla aplicada (tabla de decisión del servicio)

| Regla | CLM | Murcia | Galicia |
|---|---|---|---|
| 4. H7.0 | **no**: con HGB-S0-T esta región no se sirve | sí | (descriptiva: HGB-S0-T peor que Open-Meteo crudo, +0,66 [+0,33; +1,02]) |
| 1. H7.1 | sí por la regla literal (TOST), **no con la sensibilidad**; HGB-S0-TL mejora poco (−0,38) | sí: se sirve con el modelo peninsular | — |
| 2. H7.2 | no | sí: la media también lejos del entrenamiento | — |
| 3. H7.3 | no: solo el error medido en la región | sí: se puede anunciar el error del 06 | — |
| 5. Galicia | — | — | 25,8 % < 30,4 % (el doble del 06): la regla literal **no** se dispara, pero HGB-S0-T no corrige la rejilla |
| 7. H7.4 | la corrección física es mejor que HGB-S0-T (sin llegar al margen) | equivalentes: la corrección física es tan buena y más sencilla | PM_VIENTO_T mejor por encima del margen |

**Fila de la tabla de decisión del servicio:** el modelo peninsular del 06 (HGB-S0 con altitud, entrenado en Andalucía y Extremadura) **no se puede extender sin validación propia**. Cumple todo en Murcia (≤ 400 m en su mayoría) y falla en la meseta y en Galicia. Como solo una de las dos regiones confirmatorias lo cumple, **la regla «modelo peninsular + validación descriptiva» no se activa**.

### Informativos

- **La altitud explica el fallo en la meseta (adenda 7.1 y 7.3).**
  - En CLM, quitar la altitud baja el error de HGB-S0-T de 19,9 % a 14,5 %: −1,26 mm/semana [−1,67; −0,87].
  - Quitar J01 baja menos, a 17,4 % (−0,57 [−0,95; −0,23]); las dos cosas juntas, a 14,2 %.
  - En Murcia nada de eso cambia (±0,05).
  - Por altitud en CLM, HGB-S0-T da 8,9 % por debajo de 400 m (2 estaciones), 18,5 % entre 400 y 800 m (33) y **31,2 % por encima de 800 m** (5), peor que Open-Meteo crudo (24,3 %).
  - Lo que sospechaba la revisión del director se confirma en regiones que ningún modelo había visto: sobre todo por la altitud, y en parte por J01.
- **M\* del 06.1, prueba ciega:**
  - En CLM da 13,3 %, el mejor modelo sin red: −1,53 frente a HGB-S0-T y +0,20 [+0,09; +0,32] frente a la IDW.
  - Su media con la IDW **empata con la IDW** (−0,01 [−0,06; +0,05]).
  - En Murcia, 11,1 %, algo peor que HGB-S0-T (+0,16 [+0,03; +0,29]).
  - En Galicia, 20,1 %.
- **Estaciones en las que HGB-S0-T es peor que Open-Meteo crudo** (RMSE diario): CLM 12 de 40, Murcia 7 de 29, Galicia 3 de 4. Son las mismas con J01 en el entrenamiento y sin él.
- **Galicia (descriptiva).**
  - La IDW da 34 %: con 4 estaciones SIAR, el pool lo dominan estaciones a cientos de km.
  - Lo mejor es la corrección local: PM_VIENTO con el cociente de las otras 3 (11,7 %) y HGB-S0-L (13,3 %).
  - El clima atlántico necesita validación propia, aunque no se supere el doble. Por estación: `galicia_por_estacion.csv`.
- **Murcia por red:** HGB-S0-T 10,4 % en las 14 del Ministerio y 10,6 % en las 15 regionales; sin diferencia de red.
- **Control de dominio** (entradas S0 fuera del p1–p99 del entrenamiento): CLM 17,3 % de las filas, Murcia 5,5 %, Galicia 18,6 %. Dentro del dominio, en CLM HGB-S0-T sigue en 20,4 %: el problema no es extrapolar las entradas.
- **Otros informativos:**
  - Open-Meteo × AHC del 06 da 14,9 % en CLM, mejor que HGB-S0-T (−1,16).
  - ERA5 queda como HGB-S0-T: HGB_S0_E5_T +0,11 en CLM y +0,15 en Murcia.
  - media_wd_T ≈ media-T.
  - HGB_TERRENO_T (H7.1 repetida) es equivalente al local en CLM (−0,04) y mejor en Murcia.
- **2026 (enero–octubre, modelos de 2004–2019):** el mismo orden. CLM: HGB-S0-T 20,3 %, IDW 13,2 %, media M\* 12,9 %. Murcia: 9,2 %, 8,9 % y media-T 8,2 %.
- **Transferencia a Baleares (L24; la PM ya era conocida).** HGB-S0-T da 0,544 mm/día frente a 0,433 del HGB-S0 LOSO del 03.2 (+0,111 [+0,072; +0,156]). En semanal, 15,5 % frente a 10,6 %. El modelo peninsular no sustituye al de Baleares.

### Salvedades

- **H7.1 de CLM depende de la inferencia:** pasa con los bloques estación-año (la unidad del JSON) y no con la estación como unidad. Se informa como «sí por la regla, no sólido».
- **AgERA5:** el 06 lo adoptó como fuente del servicio (su regla 5), pero el JSON del 07 no tiene un brazo de AgERA5 y no se descargó. No se ha probado fuera de Andalucía y Extremadura.
- **SARAH-3 omitido** (decisión de Josep).
- **Galicia:** son 4 estaciones a 331–412 m. La IDW usa el pool completo (lo que tendría el servicio), por eso pesan estaciones lejanas.
- **Ninguna cifra se ajustó después de verla.** El único cambio tras el primer informe fue el texto del veredicto de H7.4 en CLM (la regla (7) no nombra ese caso); los números no cambiaron.

## Ejecución prevista

| Paso | Qué | Cuándo |
|---|---|---|
| 0 | Catálogo de las tres regiones (del catálogo guardado por el 06) y descargas de **ERA5** (cuota del CDS, independiente) y **SARAH-3** (Galicia) | ya |
| 0b | Descarga de **Open-Meteo** para las ~83 estaciones | cuando acabe la del 06 (hacia el 10 de diciembre), para no restarle cuota |
| 1 | Referencia PM con el procedimiento del 06 y control de Baleares; lista de incluidas publicada con SHA256 | cuando Josep tenga los crudos SIAR de las tres regiones **y** el 06 esté cerrado |
| 2 | Predicción registrada (commit propio) | antes del cálculo |
| 3 | Cálculo: un ajuste de HGB-S0-T y LOSO dentro de cada región | local o Kaggle (es pequeño: ~80 estaciones) |
| 4 | Informe y cierre según `docs/COMO_ACTUALIZAR.md` | — |

## Riesgos

- **El ciego es de procedimiento.** Los crudos de SIAR traen la ET0 de SIAR (`EtPMon`); nadie la mira hasta publicar la lista.
- **Depende del 06:** si el 06 se retrasa, el 07 espera; si el 06 cambia de método del servicio, entra como condicional, sin tocar este plan.
- **Galicia:** con 4 estaciones solo es descriptiva. Usar otra red (MeteoGalicia) sería otro estudio, con otra referencia y otra licencia sin verificar.
- **Murcia:** dos redes con mantenimiento distinto; por eso se informa por red.
- **Solape con una posible comparación en la cuenca del Júcar (L27):** incluye estaciones de Albacete y Cuenca. Para no romper el ciego del 07, esa comparación va **después** del 07.

## Adendas del 07

- **7.1** ([`thresholds_v7_1.json`](../../config/thresholds_v7_1.json), 2026-12-08): brazo informativo HGB-S0 sin altitud.
- **7.2** ([`thresholds_v7_2.json`](../../config/thresholds_v7_2.json)): brazo PM_VIENTO e H7.4; sensibilidad con bootstrap jerárquico y modelo mixto (la regla usa la inferencia principal).
- **7.3** ([`thresholds_v7_3.json`](../../config/thresholds_v7_3.json), 2026-12-10, antes de calcular ninguna PM de estas regiones): brazos informativos **sin J01 en el entrenamiento** (HGB-S0, HGB-S0 sin altitud y media). Motivo: la [revisión del director del 06](../06_andalucia_extremadura/README.md#revisión-del-director-2026-12-10) sospecha que J01 (Huesa, 779 m) contamina el modelo a través de la altitud; en el 06, HGB-S0 falla en AL12, GR10 y J04, todas entre 740 y 800 m, justo la altitud de la meseta. Añade también, como informativos, los modelos finales del 06.1 y el 06.3 si existen, elegidos solo con Andalucía y Extremadura: el 07 hace así de prueba ciega de los modelos nuevos. Lectura: el modelo mixto de la 7.2 da IC demasiado estrechos (la sensibilidad fiable es el bootstrap jerárquico), y el terreno entra por la regla literal del 06, que depende sobre todo de AL12.

## Adenda 4 del 06 (2026-12-07)

La exclusión de estaciones **bajo plástico** ([`config/thresholds_v6_4.json`](../../config/thresholds_v6_4.json)) se aplica también al catálogo de Castilla-La Mancha, Murcia y Galicia antes de publicar la lista.
