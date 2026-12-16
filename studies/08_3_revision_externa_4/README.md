# Estudio 08.3: análisis pedidos por la revisión externa 4 (post hoc)

Estado: **EJECUTADO (2026-12-16), POST HOC.** Reglas de lectura en [`config/thresholds_v8_3.json`](../../config/thresholds_v8_3.json), fijadas antes de calcular (2026-12-16). Origen: [`articulo/REVISION_EXTERNA_4.md`](../../articulo/REVISION_EXTERNA_4.md), sección 5. Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

**Post hoc y declarado (2026-12-16; motivo: la revisión externa 4 los pide después de leer los resultados):** no cambia ninguna hipótesis ni ningún veredicto prerregistrado. Solo Baleares, con los datos y las predicciones ya existentes; todo local, sin descargas ni Kaggle.

| | Qué | Cómo se lee |
|---|---|---|
| **E25** | Mezclas sencillas: 0,5 × corrección física + 0,5 × IDW, y 0,5 × coeficiente mensual + 0,5 × IDW, frente a la media HGB + IDW | Si alguna mezcla vale lo mismo que la media (±0,05 mm/día), el artículo dirá que lo que funciona es **combinar una corrección del sesgo con la red**, no HGB en concreto. Si la media gana con solidez, HGB aporta algo. Si no, «sin diferencia concluyente» |
| **E26** | C1 y C2 con peso igual por estación, sin IB08 o IB10, y dejando fuera cada mes o cada año | Cuántas variantes mantienen el resultado; si alguna lo invierte, se dice |
| **E27** | Diferencias semanales pareadas en mm (abril a septiembre) | Descriptivo |
| **E28** | Sesgo de HGB en enero–octubre de cada año frente a 2026 | Si 2026 se sale del rango de los otros años, «el sesgo cambió en 2026»; si no, que no se distingue de la variación normal |
| **E29** | Matriz 2 × 2: ET0 (SiAR o corregida) × lluvia (SiAR u Open-Meteo) | Cuánto error es de la ET0 y cuánto de la lluvia |
| **E31** | Detalles del riego: unidades excluidas, imputación, semanas perdidas, tomate, viña en IB05, filas descartadas | Descriptivo |

E30 (cronología de 2026) y E32 (Zenodo, licencia SIGPAC, línea 101 del README del 08.2) no son cálculos: los resuelven el chat director y el del artículo.

Prioridad: **E25 → E26 → E27 → E31 → E28 → E29**. Plazo: antes de Navidad si se puede; en todo caso, antes del resumen del 12 de marzo.

---

## Decisiones de implementación (no fijadas en el JSON; escritas el 2026-12-16, antes de calcular)

1. **E25, TOST.** IC 90 % del *bootstrap* de bloques (el principal de «comun», como el TOST del 03.5), sobre el RMSE diario (el margen está en mm/día). Como solidez, el mismo IC 90 % con la estación como unidad (*bootstrap* y *jackknife*). Diferencia = mezcla − media HGB + IDW: negativa si gana la mezcla.
2. **E25, regla.** Se aplica en cada periodo y en el orden en que está escrita. Si una mezcla es equivalente (primera rama) y a la vez la media gana con IC 95 %, manda la primera rama, pero se dicen las dos cosas. Si los dos periodos no dan la misma rama, se informa cada uno y no se elige.
3. **E26.** C1 y C2 son hipótesis de 2026; en 2020–2025 se calculan las mismas diferencias como descriptivas. «Peso igual» = media de los 9 RMSE por estación. El IC 95 % que cuenta es el de bloques (el prerregistrado); los de estación van al lado. Con k estaciones, *jackknife* con t de k − 1 g. l.
4. **E27.** Diferencia de MAE de la suma semanal sobre las mismas semanas; abril–septiembre = semanas con el jueves en esos meses (como el 08).
5. **E28.** 1 de enero a 31 de octubre de cada año, días de la cohorte. La regla se aplica al conjunto de las 9 estaciones; por estación, descriptivo.
6. **E29, cultivo.** «El de más estación-años» no decide: los seis cultivos tienen los mismos 48 válidos. Se usa el **césped** (único activo los 365 días con Kc constante y el de más riegos al año, así que el que menos depende de un riego suelto), suelo franco-arenoso; los otros cinco y el otro suelo van al CSV.
7. **E29, «ET0 corregida».** HGB-S0, la corrección que tendría la misma finca sin red del día; la media HGB + IDW, al lado. Referencia: ET0 y lluvia de SiAR. El reparto se da como los dos efectos por separado y su interacción.

---

# Resultados (post hoc)

**En una frase:** mezclar la IDW con una corrección sencilla (viento calibrado o coeficiente mensual) queda a 0,02–0,03 mm/día de la media HGB + IDW, dentro del margen de ±0,05, así que **la ventaja viene de combinar una corrección del sesgo con la red, no de HGB en particular**; C1 y C2 aguantan en las 14 variantes de 2026; en mm, la media gana 0,2–0,3 mm por semana; el sesgo de HGB en 2026 se sale del rango de 2020–2025; y en el balance, cambiar la lluvia de SiAR por la de Open-Meteo mueve el riego tanto o más que cambiar la ET0.

## Cómo se ejecutó

```
python studies/08_3_revision_externa_4/run.py     # comprobación, E25–E29 y E31 -> results/ (~7 s)
```

`run.py` importa el 08.1 (y con él 08, 03.2, 03.3, 03.5, 05 y 05.1). **No se reentrena ni se descarga nada.** Lo nuevo es el mismo motor de IC del 08.1 para cualquier número de estaciones, con IC 90 % y peso igual. Semilla 20261126, 2.000 réplicas. Tests: `tests/test_estudio_08_3.py`.

**Controles** (si alguno falla, el script se para; `results/run_manifest.json`): el motor da lo mismo que el del 08.1; C1 y C2 = 03.5; MAE en mm = 08.2; sesgo de 2026 = E12 del 08.1; error del riego con HGB y con la media = 05. Todos pasan.

**Comprobación previa a E25** (`e25_comprobacion_cohortes.csv`). HGB, IDW, OM × AHC y la corrección física, leídos de su fichero o función de origen, tienen predicción **en las mismas filas y con la misma partición que la media**: 19.251 días en 2020–2025 (SHA256 `7f24e7d9…`) y 2.664 en 2026 (`ad2c2692…`). La media es 0,5 × HGB + 0,5 × IDW (diferencia máxima 5·10⁻⁶, redondeo del CSV). La estación evaluada no interviene en ningún componente.

## E25. Mezclas sencillas

`e25_mezclas_ic.csv`, `e25_mezclas_metricas.csv`, `e25_mezclas_por_estacion.csv`. RMSE diario (mm/día); positivo = la mezcla tiene más error que la media.

| Mezcla − media HGB + IDW | Periodo | Δ | IC 90 % bloques (TOST) | IC 95 % bloques | IC 95 % *bootstrap* por estación | IC 95 % *jackknife* | Gana la mezcla |
|---|---|---|---|---|---|---|---|
| Física + IDW | 2020–25 | +0,026 | [+0,010; +0,042] | [+0,006; +0,046] | [−0,018; +0,068] | [−0,030; +0,082] | 4 de 9 |
| Coef. mensual + IDW | 2020–25 | +0,027 | [+0,017; +0,036] | [+0,015; +0,038] | [+0,002; +0,050] | [−0,001; +0,055] | 3 de 9 |
| Física + IDW | 2026 | +0,022 | [+0,006; +0,038] | [+0,002; +0,041] | [−0,012; +0,053] | [−0,019; +0,063] | 4 de 9 |
| Coef. mensual + IDW | 2026 | +0,026 | [+0,013; +0,038] | [+0,010; +0,041] | [−0,001; +0,048] | [−0,004; +0,056] | 3 de 9 |

| Fuente | RMSE 2020–25 | Sesgo | MAE sem. | MAE sem. abr–sep | RMSE 2026 | Sesgo | MAE sem. | MAE sem. abr–sep |
|---|---|---|---|---|---|---|---|---|
| Media HGB + IDW | 0,377 | +0,044 | 7,4 % | 6,2 % (1,9 mm) | 0,388 | −0,006 | 6,1 % | 5,3 % (1,7 mm) |
| **Física + IDW** | 0,403 | +0,087 | 8,6 % | 7,0 % (2,1 mm) | 0,410 | +0,018 | 6,7 % | 5,7 % (1,9 mm) |
| **Coef. mensual + IDW** | 0,404 | +0,023 | 8,4 % | 6,9 % (2,1 mm) | 0,413 | −0,043 | 6,9 % | 6,1 % (2,0 mm) |
| HGB | 0,433 | +0,042 | 7,9 % | 7,0 % (2,1 mm) | 0,439 | −0,071 | 6,9 % | 6,1 % (2,0 mm) |
| IDW | 0,434 | +0,047 | 9,1 % | 7,2 % (2,2 mm) | 0,457 | +0,059 | 7,5 % | 6,3 % (2,1 mm) |

**Regla aplicada literalmente:** «Si MIX_FIS o MIX_AHC queda dentro de ±0,05 mm/día (TOST, IC90) de la media HGB + IDW, el artículo dirá que la ventaja de la media viene de combinar una corrección del sesgo con la red, no de HGB en particular» → **quedan dentro las dos, en los dos periodos: primera rama.**

Lo que hay que decir al lado:
- **La media sigue siendo algo mejor:** el IC 95 % por bloques queda por encima de 0 en los cuatro casos. Con la estación como unidad no se sostiene (el *jackknife* incluye el 0 en los cuatro).
- **La equivalencia es menos firme por estación:** con IC 90 % por *jackknife* solo la cumple el coeficiente mensual + IDW en 2020–2025 ([+0,004; +0,050]). La física + IDW llega a +0,071 y +0,055, y el coeficiente en 2026, a +0,050 (por encima del margen por 0,0003).
- **Las mezclas mejoran a la IDW sola** (2026: −0,047 [−0,066; −0,029] y −0,043 [−0,065; −0,022]) y recuperan el 53–55 % de la ventaja de la media sobre la IDW en 2020–2025 y el 62–68 % en 2026. El resto, 0,02–0,03 mm/día, es lo que añade HGB.
- **Esa diferencia viene sobre todo de IB08 e IB10** (2026: 0,536 y 0,466 con física + IDW, frente a 0,440 y 0,386 con la media). Sin esas dos estaciones, física + IDW da lo mismo que la media (−0,005 [−0,019; +0,008] en 2020–2025 y 0,000 [−0,013; +0,012] en 2026), y el coeficiente + IDW queda a +0,012 y +0,017. Es una comprobación añadida, que no pide el JSON ni entra en la regla (`e25_mezclas_sin_ib08_ib10.csv`).

## E26. Sensibilidad de C1 y C2

`e26_sensibilidad_c1_c2.csv`. Quitar una estación es quitar sus filas de evaluación, no sacarla de la red ni del entrenamiento.

| 2026 | C1: media − HGB [bloques] | *jackknife* | C2: media − IDW [bloques] | *jackknife* |
|---|---|---|---|---|
| *Todas las filas (03.5)* | *−0,052 [−0,072; −0,032]* | *[−0,089; −0,014]* | *−0,069 [−0,093; −0,046]* | *[−0,114; −0,024]* |
| Peso igual por estación | −0,053 [−0,071; −0,034] | [−0,089; −0,016] | −0,067 [−0,085; −0,044] | [−0,107; −0,027] |
| Sin IB08 | −0,065 [−0,085; −0,045] | [−0,089; −0,041] | −0,056 [−0,081; −0,034] | [−0,096; −0,016] |
| Sin IB10 | −0,049 [−0,069; −0,030] | [−0,092; −0,006] | −0,062 [−0,081; −0,043] | [−0,111; −0,013] |
| Sin IB08 ni IB10 | −0,064 [−0,084; −0,046] | [−0,093; −0,036] | −0,046 [−0,066; −0,028] | [−0,086; −0,007] |
| Dejando fuera un mes (10), rango de Δ | −0,044 (sin abril) a −0,060 (sin julio) | todos < 0 | −0,059 (sin junio) a −0,076 (sin septiembre) | todos < 0 |

| 2020–2025 (descriptivo) | Media − HGB [bloques] | Media − IDW [bloques] |
|---|---|---|
| *Todas las filas* | *−0,056 [−0,070; −0,042]* | *−0,058 [−0,073; −0,042]* |
| Peso igual por estación | −0,057 [−0,067; −0,047] | −0,056 [−0,067; −0,045] |
| Sin IB08 / sin IB10 / sin las dos | −0,066 / −0,059 / −0,071 | −0,052 / −0,050 / −0,042 |
| Dejando fuera un año (6), rango de Δ | −0,049 (sin 2024) a −0,062 (sin 2023) | −0,054 (sin 2023) a −0,061 (sin 2024) |

**Regla aplicada literalmente:** «se informa en cuántas variantes C1 y C2 mantienen el signo y el IC95 por debajo de 0; si alguna lo invierte, el artículo lo dice» → **en 2026, C1 y C2 mantienen el signo y el IC 95 % por debajo de 0 en 14 de 14 variantes; en 2020–2025, en 10 de 10. Ninguna lo invierte.** También en todas con los dos IC por estación.

El umbral práctico de 0,05 es más frágil: en 2026 la estimación se queda por debajo en 5 de 14 variantes con C1 (sin IB10, sin abril, mayo, agosto o septiembre) y en 1 de 14 con C2 (sin IB08 ni IB10).

## E27. Diferencias semanales pareadas en mm

`e27_mm_pareados.csv`. MAE de la suma semanal (mm/semana), abril–septiembre; 1.348 y 212 semanas.

| A − B | Periodo | MAE A | MAE B | Δ | IC bloques | IC *bootstrap* por estación | IC *jackknife* | Gana A |
|---|---|---|---|---|---|---|---|---|
| Media − HGB | 2020–25 | 1,87 | 2,10 | −0,23 | [−0,39; −0,08] | [−0,54; +0,06] | [−0,60; +0,14] | 6 de 9 |
| Media − IDW | 2020–25 | 1,87 | 2,16 | −0,30 | [−0,48; −0,11] | [−0,63; +0,06] | [−0,71; +0,12] | 6 de 9 |
| Media − HGB | 2026 | 1,74 | 2,01 | −0,27 | [−0,51; −0,05] | [−0,62; +0,09] | [−0,71; +0,17] | 8 de 9 |
| Media − IDW | 2026 | 1,74 | 2,07 | −0,33 | [−0,51; −0,14] | [−0,59; −0,09] | [−0,64; −0,01] | 7 de 9 |

**Regla:** descriptivo, con IC. La ganancia es de 0,2–0,3 mm por semana, el 0,8–1,0 % de la ET0 semanal (30–33 mm). Con la estación como unidad solo se sostiene media − IDW en 2026.

## E31. Detalles del riego y de las filas

**Estación-años excluidos del balance** (más de 36 días sin dato; `e31_exclusiones.csv`). Los seis pierden días en temporada de riego, y cuatro en junio–agosto:

| Estación-año | Días sin dato | Abr–sep | Jun–ago | Del – al |
|---|---|---|---|---|
| IB02 2024 | 45 | 45 | 22 | 25 may – 16 sep |
| IB02 2025 | 130 | 100 | 32 | 20 mar – 29 oct |
| IB04 2022 | 67 | 55 | 25 | 7 ago – 12 oct |
| IB05 2022 | 38 | 38 | 0 | 4 abr – 11 may |
| IB08 2024 | 91 | 91 | 90 | 3 jun – 1 sep |
| IB10 2025 | 89 | 57 | 0 | 28 feb – 27 may |

**Fracción imputada** (`e31_imputacion.csv`). En los 48 válidos, 17 de 17.536 días de ET0 (0,10 %) y 2 de lluvia (0,01 %); de abril a septiembre, 4 de 8.784 (0,05 %). En los 6 excluidos, el 21 % del año y el 35 % de abril a septiembre. El resultado principal casi no depende del relleno; el de las 54 unidades, sí.

**Semanas perdidas** (algún día fuera de la cohorte; `e31_semanas.csv`):

| | Posibles | Usadas | Perdidas |
|---|---|---|---|
| 2020–2025 | 2.808 | 2.719 | 89 (3,2 %) |
| 2020–2025, abr–sep | 1.413 | 1.348 | 65 (4,6 %); 24 en IB02, 15 en IB08, 11 en IB10 |
| 2026 | 378 | 353 | 25 (6,6 %) |
| 2026, abr–sep | 234 | 212 | 22 (9,4 %); **11 en IB10** (de 26) |

**Tomate entre campañas.** El ciclo va del 15 de abril al 6 de septiembre (145 días). Fuera de él no hay balance: cada trasplante empieza con el déficit a 0 (capacidad de campo), no se arrastra el del año anterior y la lluvia de fuera del ciclo no entra (370 mm/año de media, frente a 109 dentro). R = riego + déficit al acabar el ciclo. Los otros cinco cultivos sí llevan balance continuo desde el 1 de enero de 2020.

**Viña en IB05 en 2024 (39,2 %)** (`e31_vina_IB05.csv`). Es **de más: +84 mm** (300 con HGB frente a 216 de referencia), en suelo franco-arenoso y sin ningún día rellenado. HGB da 5 riegos en lugar de 4; de los 84 mm, 44 son más ETc y 41 más percolación. El quinto riego cae el 13 de agosto, justo antes de 41 mm de lluvia (14 y 15 de agosto), y 34 mm se pierden por percolación. En suelo franco-arcilloso, el mismo caso da −27 mm (−9,6 %) con 4 riegos en los dos. El máximo refleja un riego discreto, no un error de ET0 del 39 % (la ETc sale un 9 % mayor).

**Las 72 filas descartadas en 2026** (`e31_filas_2026.csv`). De 2.736 quedan 2.664. En 70 falta **solo la humedad máxima**, en 1 la temperatura mínima (IB10, 12 de agosto) y en 1 todo (IB06, 23 de marzo). Por estación: IB10 43, IB11 12, IB03 11, IB04 4, IB05 1, IB06 1. Son de marzo a agosto. No se ha comprobado por qué falta; en IB10, la mediana de los días con dato es 100 %, lo que sería compatible con un sensor saturado.

**70.861 frente a 67.721** (`e31_recuento_filas.csv`). Cuentan cosas distintas:
- **70.861** son los pares PM–EtPMon de Capitulo-1 en 2004–2025: 67.690 de las 9 activas, más 2.928 de IB07 y 243 de IB101, ya no activas.
- **67.721** son los días con PM válida de las 9 activas (48.470 + 19.251); 31 no tienen par.
- Con las 9 del estudio, PM y EtPMon difieren lo mismo: RMSE 0,028 y sesgo −0,002 mm/día.

**Regla:** descriptivo.

## E28. Sesgo de HGB en enero–octubre

`e28_sesgo_ene_oct.csv` y `e28_rango.csv`. Sesgo diario medio (mm/día), 1 de enero a 31 de octubre:

| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | **2026** | ¿Fuera del rango? |
|---|---|---|---|---|---|---|---|---|
| **9 estaciones** | +0,02 | +0,06 | +0,02 | +0,02 | +0,12 | +0,06 | **−0,07** | **sí** |
| IB01 | −0,12 | +0,02 | −0,06 | −0,02 | −0,08 | −0,13 | −0,26 | sí |
| IB02 | −0,19 | −0,04 | −0,06 | −0,15 | +0,11 | −0,08 | −0,33 | sí |
| IB03 | +0,21 | +0,20 | +0,14 | +0,15 | +0,21 | +0,13 | +0,12 | sí |
| IB04 | +0,05 | +0,11 | +0,15 | +0,03 | +0,22 | +0,13 | −0,03 | sí |
| IB05 | +0,25 | +0,35 | +0,24 | +0,15 | +0,29 | +0,29 | +0,19 | no |
| IB06 | +0,15 | −0,01 | +0,07 | +0,10 | +0,24 | +0,20 | −0,07 | sí |
| IB08 | +0,38 | +0,30 | +0,28 | +0,27 | +0,29 | +0,34 | +0,19 | sí |
| IB10 | −0,05 | −0,02 | −0,05 | +0,10 | −0,02 | −0,30 | −0,22 | no |
| IB11 | −0,54 | −0,33 | −0,49 | −0,46 | −0,17 | −0,21 | −0,23 | no |

**Regla aplicada literalmente:** «si el sesgo de 2026 queda fuera del rango de los años 2020–2025, el artículo mantiene "el sesgo cambió en 2026"» → **−0,071 queda fuera de [+0,016; +0,116]: se mantiene.** Con peso igual por estación, igual (−0,073 frente a [+0,016; +0,122]). En 6 de 9 estaciones 2026 se sale, siempre por abajo.

El calendario no lo explica, porque la ventana es la misma. Es un solo año frente a seis: dice que 2026 es distinto de los anteriores, no por qué, ni que vaya a seguir así.

## E29. Matriz ET0 × lluvia

`e29_matriz_et0_lluvia.csv` y `e29_lluvia_frente_a_et0.csv`. **Césped, suelo franco-arenoso, 48 estación-años** (necesidad neta de referencia, 641 mm/año). Error frente a ET0 de SiAR + lluvia de SiAR; IC 95 % por bloques:

| Necesidad neta simulada con… | Sesgo (mm/año) | Sesgo (%) | Error absoluto (mm/año) | Error absoluto (%) |
|---|---|---|---|---|
| ET0 SiAR + lluvia SiAR | 0 | 0 | 0 | 0 |
| **ET0 HGB** + lluvia SiAR | +8 [−10; +25] | +2,2 [−0,6; +5,0] | 50 [39; 61] | 7,8 [6,2; 9,7] |
| ET0 SiAR + **lluvia Open-Meteo** | −50 [−64; −35] | −7,8 [−10,1; −5,4] | 60 [48; 71] | 9,4 [7,6; 11,3] |
| **ET0 HGB + lluvia Open-Meteo** | −46 [−64; −27] | −6,1 [−8,8; −3,2] | 63 [50; 76] | 9,5 [7,6; 11,3] |
| *Interacción* | *−3 [−13; +6]* | *−0,5 [−2,0; +1,0]* | *26 [20; 33]* | *4,1 [3,1; 5,1]* |

Con la media HGB + IDW en lugar de HGB: solo ET0, 51 mm (8,2 %); las dos, 67 mm (10,1 %).

**Regla:** descriptivo: reparte el error entre ET0 y lluvia.
- **El sesgo es de la lluvia:** la de Open-Meteo quita 50 mm/año; la ET0 de HGB añade 8, con el IC incluyendo 0.
- **El error absoluto es de las dos, y no se suma:** 50 y 60 mm por separado, 63 juntas. En 33 de 48 estación-años van en sentidos opuestos y se compensan en parte.
- **En césped no se distingue cuál pesa más:** |lluvia| − |ET0| = +10 mm [−8; +26]. En suelo franco-arenoso, la lluvia pesa más con IC por bloques en almendro (+19 [+3; +34]), olivo (+28 [+9; +46]) y cítricos (+27 [+9; +44]); en viña (+15 [−2; +31]) y tomate (−5 [−18; +9]), no. Con *jackknife*, ninguno de los seis en ese suelo.

## Qué cambia en el artículo

Aviso completo en [`AVISO_PARA_ARTICULO.md`](AVISO_PARA_ARTICULO.md) (y en el documento del proyecto `claude/AVISO_08_3_PARA_ARTICULO.md`). Lo principal: el mensaje de la media pasa a ser «combinar una corrección del sesgo con la red», y entra la matriz ET0 × lluvia.

## Salvedades

- **Post hoc** de principio a fin, con datos de Baleares ya vistos, incluido 2026. Las mezclas de E25 no son confirmatorias en ningún periodo.
- 9 estaciones: los IC por estación tienen poca potencia; un *jackknife* que incluye el 0 no demuestra que no haya diferencia.
- Las variantes de E26 comparten casi todas las filas: «14 de 14» mide estabilidad, no son 14 pruebas independientes.
- E29 es un balance simulado (dotación completa, parámetros de tabla, riego por umbral), y la interacción es grande por estación-año (26 mm) porque un riego de más o de menos mueve el total.
- 2026 es enero–octubre y un solo año.

Fuentes: SiAR (Ministerio de Agricultura, Pesca y Alimentación) y Open-Meteo (CC BY 4.0).
