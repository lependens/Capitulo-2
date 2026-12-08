# 4. Resultados, estudio a estudio (4.1–4.6)

Cada apartado sigue el mismo orden: pregunta, criterio fijado antes, resultado, veredicto (la regla aplicada tal cual), lo *post hoc* y las salvedades. Cifras en mm/día de RMSE frente a PM_FAO56_V1 en TEST 2020–2025 (cohorte de 19.251 filas), salvo que se diga otra cosa. Δ = A − B: negativo significa que A gana. Los corchetes son IC 95 % por *bootstrap* de bloques estación-año (capítulo 3.5). Las cifras salen del README y de `results/` de cada estudio; no se ha recalculado nada.

---

## 4.1 Estudio 01: Open-Meteo frente a la PM de SIAR

**Pregunta.** ¿Se parece la ET0 de Open-Meteo a la PM calculada con los datos SIAR más que las fórmulas de V2 de pocos *inputs*? Y si no, ¿qué variable de la rejilla falla?

**Criterio** (`config/thresholds.json`, congelado el 2026-11-25, antes de descargar nada): **competitivo** si el RMSE global ≤ 0,62 (el de Valiantzas sin ajustar en V2), |sesgo| ≤ 0,15 y RMSE ≤ 1,0 en cada estación; **utilizable** si el RMSE global ≤ 0,95 (el de HS-Ra sin ajustar); **no competitivo** por encima.

**Resultado.** Producto `archive`, 9 estaciones, 2020–2025.

| Método | RMSE | Sesgo |
|---|---|---|
| Open-Meteo `et0_fao_evapotranspiration` | 0,752 | +0,542 |
| HS-Ra sin ajustar | 0,949 | +0,578 |
| Valiantzas sin ajustar | 0,624 | +0,237 |
| HG-Rs sin ajustar | 0,567 | +0,294 |

Control: las fórmulas de V2 sin ajustar reproducen los RMSE publicados (0,949 y 0,624).

**Veredicto:** **utilizable, no diferencial** (RMSE entre 0,62 y 0,95; además, IB08 supera 1,0). Con la ventana 2021–2025 sale casi lo mismo (0,746; +0,541); se publican las dos porque Capitulo-1 no fija una sola.

**Diagnóstico de *inputs*.** Se recalcula la PM sustituyendo los *inputs* del sensor por los de Open-Meteo de uno en uno (`diagnose_inputs.py`). La PM propia reproduce PM_FAO56_V1 con error máximo de 3·10⁻⁶ mm/día. El viento de Open-Meteo se pasa de 10 a 2 m (× 0,748).

| Escenario (PM recalculada frente a PM_FAO56_V1) | RMSE | Sesgo |
|---|---|---|
| Solo temperatura de Open-Meteo | 0,124 | −0,049 |
| Solo humedad | 0,168 | −0,010 |
| Solo radiación | 0,304 | +0,147 |
| **Solo viento** | **0,658** | **+0,509** |
| Todos los *inputs* de Open-Meteo | 0,737 | +0,521 |
| ET0 nativa de Open-Meteo | 0,752 | +0,542 |

**Lectura.**
- Casi todo el error es **sesgo**: positivo en las 9 estaciones y los 12 meses, el 52 % del error cuadrático (sin el sesgo medio, el RMSE bajaría de 0,752 a 0,521).
- El sesgo viene casi entero del **viento**: a 2 m, 2,60 m/s en Open-Meteo frente a 1,25 en SIAR (correlación 0,68).
- La temperatura de la rejilla tiene un **rango diurno 5 °C más estrecho** (Tmin +3,2 °C, Tmax −1,8 °C) y la radiación es algo mayor (+1,5 MJ/m²/día); pesan poco en la ET0.
- El sesgo absoluto es mayor en otoño e invierno (+0,6–0,7 en octubre-diciembre) y, en relación con la ET0, enorme en invierno (+60 % en diciembre-enero) y pequeño en verano (+6–11 %).
- Peores estaciones: IB08 (RMSE 1,04; sesgo +0,94) e IB10 (0,91; +0,76). IB11 tiene el menor sesgo (+0,23) pero un RMSE alto: su error es sobre todo ruido.

![Sesgo por estación y mes](../../studies/01_et0_vs_pm/figures/03_sesgo_estacion_mes.png)

![Sustitución de inputs](../../studies/01_et0_vs_pm/figures/04_sustitucion_inputs.png)

**Salvedades.**
- La diferencia de viento mezcla el efecto de la rejilla (mar y tierra, rugosidad) con la altura real del anemómetro de cada estación. Se toma 2 m, como dice el manual de la web SiAR para la red, pero las fichas de las estaciones no dan la altura (capítulo 2).
- La ET0 nativa de Open-Meteo no es idéntica a la PM recalculada con sus *inputs* diarios (RMSE 0,23, correlación 0,992): su documentación dice que se calcula por horas y se suma.
- La comparación con los modelos AHC, ML y ANN de V2 sobre las mismas claves quedó para el estudio 02.

---

## 4.2 Estudio 02: Open-Meteo + coeficiente por estación (AHC) frente a V2

**Pregunta.** Corrigiendo Open-Meteo con un coeficiente por estación, como hace V2 con sus fórmulas, ¿compite con los modelos de V2?

**Criterio** (`config/thresholds_v2.json`, 2026-11-26): mismo protocolo que V2. Coeficiente a = Σ(x·PM)/Σ(x²) por estación, ajustado solo con DESARROLLO (2004–2019, 48.445 pares), en tres granularidades (anual, estacional y mensual); ninguna se elige mirando TEST. **Comparación A:** ¿mejora Open-Meteo + AHC a las fórmulas de V2 y a sus AHC? **Comparación B:** ¿siguen ganando el ML y las ANN de V2? Cada comparación se informa por separado, sin nota compuesta, y siempre en la misma granularidad.

**Resultado.**

| | Open-Meteo crudo | OM + AHC anual | estacional | mensual |
|---|---|---|---|---|
| RMSE | 0,752 | 0,534 | 0,454 | 0,427 |
| Sesgo | +0,542 | +0,103 | +0,016 | −0,005 |
| R² | 0,806 | 0,902 | 0,929 | 0,938 |

Diferencias pareadas, ANN A de V2 − OM + AHC, misma granularidad (54 bloques estación-año):

| Granularidad | HS-Ra ANN | HG-Rs ANN | Valiantzas ANN |
|---|---|---|---|
| Anual | −0,001 [−0,035; +0,035] empate | −0,166 [−0,198; −0,134] gana la ANN | −0,113 [−0,148; −0,082] gana la ANN |
| Estacional | +0,069 [+0,043; +0,096] gana OM + AHC | −0,117 [−0,139; −0,096] gana la ANN | −0,038 [−0,063; −0,017] gana la ANN |
| Mensual | +0,108 [+0,085; +0,132] gana OM + AHC | −0,099 [−0,119; −0,080] gana la ANN | −0,004 [−0,027; +0,017] empate |

**Veredicto.**
- **A:** Open-Meteo + AHC mejora a las tres fórmulas sin ajustar en las tres granularidades, al AHC de HS-Ra en todas y al de Valiantzas en estacional y mensual. **No** mejora al AHC de HG-Rs (0,395–0,413) ni, en anual, al de Valiantzas (0,512).
- **B:** el ML y las ANN de **HG-Rs** (con radiación medida) ganan en todas las granularidades y en las 9 estaciones (ANN 0,328–0,368). Los de **Valiantzas** ganan en anual y estacional y empatan en mensual (0,423–0,441 frente a 0,427). Los de **HS-Ra** no superan a OM + AHC estacional ni mensual. Mejor V2 (ANN de HG-Rs) 0,328 frente al mejor OM + AHC, 0,427.

**Lectura.**
- La diferencia depende de la época: de octubre a febrero OM + AHC mensual iguala a la ANN de Valiantzas (0,25–0,32); de abril a septiembre, que es cuando más se riega, se queda en 0,44–0,61 frente a 0,25–0,31 de la ANN de HG-Rs.
- El coeficiente medio pasa de ≈0,60 (diciembre-enero) a ≈0,95 (junio-julio): Open-Meteo sobreestima mucho más en invierno, y por eso la corrección mensual mejora tanto a la anual (0,534 → 0,427).
- **Variantes más justas** (`fair_variants.py`): con el viento de Open-Meteo sustituido por 2 m/s fijos, la PM propia con AHC mensual da 0,465 frente a 0,446 con su viento: una vez calibrado, el viento aporta poco. Hargreaves-Samani con las temperaturas de Open-Meteo da 0,988 frente a 0,620 con las de SIAR: el rango diurno estrecho de la rejilla rompe las fórmulas basadas en Tmax − Tmin. Lo que sirve de Open-Meteo es su radiación y su humedad; sus temperaturas no sustituyen al sensor en modelos de pocos *inputs*.
- **Deriva:** el sesgo anual de OM + AHC va de +0,06 a +0,18 según el año (2024 el peor); con ajuste mensual, los coeficientes de 2004–2019 se mantienen razonablemente en 2020–2025.

![RMSE por mes](../../studies/02_openmeteo_ahc/figures/02_rmse_por_mes.png)

![Coeficientes mensuales](../../studies/02_openmeteo_ahc/figures/05_coeficientes_mensuales.png)

**Salvedades.** Open-Meteo usa todas las entradas y las fórmulas de V2, pocas: la comparación no es de iguales. El coeficiente ajustado sobre reanálisis puede no transferirse a la previsión. El catálogo derivado de V2 estaba aún en borrador. El IC no incluye la incertidumbre del entrenamiento (un solo ajuste por celda) y **no es una validación en estación no vista**: aquí todo se calibra en la propia estación. Eso es justo lo que cambia a partir del 03.1.

---

## 4.3 Estudio 03.1: los modelos de pocos *inputs* en una estación no vista

**Pregunta.** En V2 todos los modelos se ajustan y se evalúan en la misma estación. ¿Cuánto empeoran al aplicarse en una estación que no han visto, que es donde estaría el usuario, y siguen siendo útiles?

**Criterio** (`config/thresholds_v3_1.json`, 2026-11-26). Tres familias de V2: HS-Ra (Tmax, Tmin, Ra; termómetro), Valiantzas (+ humedad media; termohigrómetro) y HG-Rs (Tmax, Tmin, radiación; piranómetro). Modelos conjuntos entrenados con las otras 8 estaciones (Ridge, HGB primario, RF y tres ANN, entre ellas una réplica de la ANN A de V2). Hipótesis con el HGB en F1:
- **H1 (degradación):** pierde frente al mejor modelo local de V2 de su familia (IC > 0).
- **H2:** frente a la PM de la estación más cercana.
- **H3:** frente a OM + AHC mensual transferido.
- **Regla:** el cambio de rumbo hacia Open-Meteo corregido queda justificado si, con los sensores baratos (HS-Ra y Valiantzas), el HGB conjunto **no gana** ni a la estación más cercana ni a OM + AHC transferido (extremo superior del IC ≥ 0 en ambas). HG-Rs se informa aparte, porque el piranómetro es caro.

**Ejecución y controles.** 432 celdas (12 particiones × 3 familias × 2 variantes × 6 modelos); 288 en Kaggle. Las fórmulas reproducen V2 (RMSE 0,9491, 0,6236 y 0,5670; diferencias ≤ 4·10⁻⁶), y el AHC local y las ANN de V2 dan los RMSE publicados. Los inputs de sensor de 2004–2019 se exportaron de los ficheros de Capitulo-1 y coinciden con la exportación de 2020–2025 en sus 19.272 filas con 0 discrepancias.

**Resultado (F1).**

| Método | HS-Ra | Valiantzas | HG-Rs |
|---|---|---|---|
| Fórmula (= V2) | 0,949 | 0,624 | 0,567 |
| AHC transferido, anual / mensual | 0,748 / 0,743 | 0,600 / 0,600 | 0,441 / 0,435 |
| **HGB conjunto** | **0,633** (+0,16) | **0,518** (+0,10) | **0,421** (+0,07) |
| V2 local, mejor (ANN E anual) | 0,533 | 0,421 | 0,368 |

Comparadores: estación más cercana 0,484; IDW 0,434; Open-Meteo crudo 0,752; OM + AHC mensual transferido 0,483.

| Hipótesis | HS-Ra | Valiantzas | HG-Rs |
|---|---|---|---|
| H1, frente al mejor local | +0,100 [+0,082; +0,119] | +0,098 [+0,074; +0,119] | +0,053 [+0,039; +0,067] |
| H2, frente a la estación más cercana | +0,149 [+0,123; +0,174] | +0,035 [+0,004; +0,062] | −0,063 [−0,094; −0,034] |
| H3, frente a OM + AHC transferido | +0,150 [+0,120; +0,180] | +0,036 [+0,002; +0,069] | −0,062 [−0,098; −0,025] |

**Veredicto.**
- **H1 se cumple en las tres familias:** al salir de su estación, el modelo pierde 0,10 mm/día con HS-Ra y Valiantzas (+19 % y +23 %) y 0,05 con HG-Rs (+14 %).
- **H2 y H3:** HS-Ra pierde por mucho; Valiantzas pierde por poco (0,035 y 0,036, «significativa pero pequeña»); HG-Rs gana (unos −0,06).
- **Regla: se cumple. El cambio de rumbo a Open-Meteo corregido queda justificado.** Con piranómetro, el modelo conjunto gana a la estación más cercana y a OM + AHC, y empata con la IDW (−0,014 [−0,041; +0,013]).
- RF y las tres ANN dan el mismo veredicto en las tres familias; las diferencias entre ANN (≤ 0,015) están dentro del ruido entre semillas (0,001–0,005).

![Degradación de local a no vista](../../studies/03_1_loso_inputs_siar/figures/01_degradacion_local_no_vista.png)

**Lo *post hoc*** (pedido por Josep tras ver los resultados; no cambia la regla):
- **Comparador anual.** OM + AHC **anual** transferido da 0,575: frente a él Valiantzas ganaría (−0,057). La regla usa el mensual, que es el rival más exigente; elegir el anual después de ver los datos favorecería al modelo.
- **Equivalencia (TOST ±0,05):** Valiantzas no es equivalente a la estación más cercana (margen mínimo 0,058) ni a OM + AHC transferido (0,063); sí a OM + AHC mensual de la estación más cercana (0,041). HG-Rs es equivalente a la IDW (0,037).
- **Frente a la IDW**, el rival más exigente, Valiantzas pierde con claridad: +0,084 [+0,060; +0,106].
- **Por estación:** ninguna de las 9 da la vuelta a una hipótesis. Las dos victorias de Valiantzas (IB01 frente a la estación más cercana, IB11 frente a OM + AHC) se deben a que ahí falla el comparador, no a que el modelo mejore.
- **Distancia a la red** (descriptivo, sin IC): de 10–22 km a 93–130 km, la estación vecina pasa de 0,435 a 0,645 y la IDW de 0,371 a 0,524, mientras los modelos de sensor casi no se mueven (Valiantzas 0,498 → 0,522). Lejos de la red el sensor tendría sentido, pero con muy pocas estaciones por banda.
- **Variante con calendario y altitud:** empeora a los árboles y **rompe las ANN** (0,51–1,25 mm/día, sesgo negativo, mucha dispersión entre semillas). Se explicó en el 03.2.

**Lo bueno y lo malo** (valoración del README, Parte IV).
- Bueno: los modelos de V2 **transfieren** (pierden, pero no se rompen); con termohigrómetro se queda cerca de un reanálisis corregido; con piranómetro gana con margen; la calidad es más pareja entre estaciones que la de OM + AHC (desviación típica del RMSE 0,040–0,072 frente a 0,123).
- Malo: con solo temperatura no vale la pena (pierde contra todo, en las 9 estaciones); la premisa original de V2 («cualquiera puede estimar la PM con pocos sensores») no se sostiene donde no hay estación; los sensores son SIAR calibrados, así que estos números son un límite superior para un sensor de usuario.
- La búsqueda bibliográfica rápida muestra que evaluar modelos de pocos *inputs* fuera de su estación está establecido (Wang et al., 2019, y otros; capítulo de referencias). Lo distinto aquí es comparar con las alternativas operativas de red con contrastes pareados y una regla fijada antes.

---

## 4.4 Estudio 03.2: Open-Meteo corregido con ML en una estación no vista

**Pregunta.** En una ubicación sin estación SIAR, ¿un modelo conjunto que corrige Open-Meteo con ML, entrenado con las otras estaciones, se acerca a la PM más que las alternativas sencillas?

**Criterio** (`config/thresholds_v3.json`, PR #8, 2026-11-26). Escenarios S0 (sin sensor), S1 (+ termómetro), S2 (+ termohigrómetro), L1 y L2 (solo sensor) y S0 + coordenadas (sensibilidad); cinco modelos (Ridge, HGB primario, RF, ANN-S, ANN-M). Hipótesis con HGB en F1:
- **H1 (principal):** HGB-S0 < OM + AHC mensual transferido (IC < 0).
- **H2:** HGB-S0 < PM de la estación más cercana.
- **H3:** HGB-S2 < HGB-S0 (el sensor aporta).
- **H4:** HGB-L1 y HGB-L2 > HGB-S0 (los modelos solo de sensor son peores).
- Umbral práctico: una diferencia significativa menor de 0,05 se informa como «significativa pero pequeña».

El diseño se escribió **después** de una prueba exploratoria con otro corte temporal (entrenamiento hasta 2022), declarada en el README como el origen del cambio de rumbo.

**Ejecución y controles.** 360 celdas (12 particiones × 6 escenarios × 5 modelos); RF y ANN en 4 sesiones de Kaggle. Particiones y comparadores idénticos al 03.1 (mismos RMSE), L1 y L2 reproducen el 03.1, y HGB no recorta ninguna predicción a 0.

**Resultado (F1).**

| Método | RMSE | MAE | Sesgo | R² |
|---|---|---|---|---|
| Open-Meteo crudo | 0,752 | 0,626 | +0,542 | 0,806 |
| OM + AHC mensual transferido | 0,483 | 0,350 | −0,002 | 0,920 |
| PM de la estación más cercana | 0,484 | 0,363 | +0,038 | 0,920 |
| IDW de las 8 estaciones de entrenamiento | 0,434 | 0,324 | +0,047 | 0,935 |
| **HGB-S0 (sin sensor)** | **0,433** | 0,315 | +0,042 | 0,936 |
| HGB-S1 (+ termómetro) | 0,411 | 0,302 | +0,096 | 0,942 |
| **HGB-S2 (+ termohigrómetro)** | **0,396** | 0,292 | +0,087 | 0,946 |
| HGB-L1 / L2 (solo sensor) | 0,668 / 0,553 | | | |
| HGB-S0 + coordenadas | 0,479 | 0,355 | +0,046 | 0,921 |
| *Techo local: OM + AHC mensual (02)* | *0,427* | | | |
| *Techo local: ANN E de V2, HG-Rs* | *0,368* | | | |

| Hipótesis | Δ [IC 95 %] | Veredicto |
|---|---|---|
| **H1** HGB-S0 − OM + AHC transferido | −0,050 [−0,069; −0,029] | **Se cumple**, significativa pero pequeña (\|Δ\| = 0,0498) |
| **H2** HGB-S0 − estación más cercana | −0,051 [−0,084; −0,018] | **Se cumple** (supera el umbral por 0,001) |
| **H3** HGB-S2 − HGB-S0 | −0,037 [−0,062; −0,012] | **Se cumple**, significativa pero pequeña |
| **H4** L1 − S0 / L2 − S0 | +0,235 [+0,199; +0,274] / +0,120 [+0,079; +0,162] | **Se cumple** |

**Veredicto.** El cambio de rumbo se sostiene, **con ganancias modestas** (−10 % frente a las alternativas sencillas). Lo que no entraba en las hipótesis y hay que decir: **la IDW del mismo día empata con HGB-S0** (−0,002 [−0,030; +0,026]); solo S2 la supera, y por poco (−0,039 [−0,074; −0,003]). Sin sensor, el modelo iguala a interpolar la red del día; su ventaja es que no necesita esa red (vale lejos de ella y con previsión). Al completar RF y las ANN el veredicto no cambia. **Añadido (estudio 08, post hoc; 4.12):** con la estación como unidad, H1 y H2 se sostienen con el *bootstrap* por estación pero no con el *jackknife* (hasta +0,002 y +0,013): valen para estos 9 sitios, sin generalizar.

![RMSE por escenario y modelo](../../studies/03_2_loso_openmeteo_ml/figures/01_rmse_escenario_modelo.png)

**Secundario (sin veredicto).**
- **Por estación:** HGB-S0 va de 0,36 (IB10) a 0,63 (IB11); gana a OM + AHC transferido en 7 de 9. En Mallorca central (IB04, IB05, IB06) la IDW es la mejor opción y el termohigrómetro empeora el modelo.
- **F2, lejos de la red:** fuera Ibiza, HGB-S0 0,509 frente a 0,587 (OM + AHC), 0,745 (estación más cercana) y 0,612 (IDW); fuera Menorca, 0,458 frente a 0,587, 0,561 y 0,568. **Gana a los tres en las dos islas** (IC < 0). Fuera Mallorca (informativo, 3 estaciones de entrenamiento), 0,477, peor que OM + AHC (0,428).
- **Coordenadas:** empeoran (+0,046 [+0,025; +0,067]): memorizan la estación.
- **RF** da las mismas conclusiones (+0,01 a +0,03 peor que HGB).
- **Las ANN fallan por una sola estación:** IB01 (120 m) está por encima del rango de altitud de entrenamiento (4–82 m). ANN-M da 2,77 allí y sesgo −2,52; en las otras 8 estaciones va bien. Una red con ReLU extrapola linealmente; los árboles dan el valor del extremo visto.

![ANN por estación y altitud](../../studies/03_2_loso_openmeteo_ml/figures/04_ann_por_estacion_altitud.png)

**Lo *post hoc*.**
- **Frente a los techos locales:** HGB-S0, sin ver la estación, empata con OM + AHC mensual calibrado en ella (+0,006 [−0,009; +0,020]) y con la ANN local de V2 con termohigrómetro (+0,012 [−0,011; +0,039]); solo la ANN local con piranómetro sigue por delante (+0,065). Parte de esa ventaja viene de que Open-Meteo aporta viento y radiación, no solo del ML.
- **Sin IB01:** las ANN empatan con HGB en S0–S2; H1–H3 siguen cumpliéndose, pero H2 baja a −0,032 [−0,063; −0,001]: buena parte de la ventaja frente a la estación más cercana viene de IB01, cuya vecina (IB11, en Formentera, a 32 km) da allí 0,571.
- **Media HGB-S0 + IDW:** sus errores solo se correlacionan 0,51 y la media simple da 0,377 (−0,056 [−0,070; −0,042]). Es el indicio que el 03.3 prerregistra y el 03.5 confirma.

**Lo malo** (Parte IV del README). Ganancias en el borde del umbral práctico; sin sensor no mejora a la IDW; con sensor aparece un sesgo positivo (+0,09–0,10) que no se ha investigado; las ANN fallan en silencio fuera del rango de entrenamiento; el escenario es favorable (reanálisis, sensores calibrados, estaciones bajas y costeras). No responde qué pasa en altura (ninguna estación supera los 120 m) ni con previsión.

---

## 4.5 Estudio 03.1.2: sensor local + red SIAR, y previsión a D+1

**Pregunta.** En una ubicación sin estación, ¿cuánto mejora combinar un sensor barato con la red SIAR del día, frente a usar solo la red o solo el sensor? ¿Sirve esa combinación para dar la ET0 de mañana sin modelo meteorológico?

**Criterio** (`config/thresholds_v3_1_2.json`, PR #16, 2026-11-27). Mismo protocolo que el 03.1. *Inputs* de red: **R1** (IDW de la PM del día y distancia d₁ a la estación más cercana) y **R3** (PM de las 3 estaciones más cercanas, ordenadas por distancia, y sus distancias); la estación evaluada nunca entra en su red. Escenarios: **B** (mismo día, principal), **C** (previsión a d+1 con el sensor y la red de d, principal), B-ayer (red de d−1) y A (distancia a la costa), estos dos sin veredicto. Modelos: Ridge, HGB y ANN-M. Hipótesis con HGB en F1:
- **G1:** sensor + red (S+R1) mejora a la IDW. **G2:** S+R1 mejora al sensor solo. **G3:** un modelo con la red sola (R) mejora a la IDW.
- **P1:** la previsión C con S+R1 gana a la persistencia (la IDW de hoy como valor de mañana). **P2:** el sensor aporta en la previsión (S+R1 frente a R).
- **Regla, con Valiantzas en B:** G1 con |Δ| ≥ 0,05 → «sensor + red»; equivalencia por TOST → «basta la red, el sensor solo se justifica lejos de ella»; S+R1 pierde → «el sensor no aporta». En C, si P1 falla, la previsión sin modelo meteorológico no aporta.

**Ejecución.** 780 celdas (576 de Ridge y HGB, 204 de ANN-M), todas en Kaggle. Cohortes: 19.251 filas en B y 19.216 en C.

**Resultado (B, F1, HGB).**

| Conjunto | Termómetro (HS-Ra) | Termohigrómetro (Valiantzas) | Piranómetro (HG-Rs) |
|---|---|---|---|
| S (solo sensor, del 03.1) | 0,633 | 0,518 | 0,421 |
| S+R1 | 0,455 | 0,435 | 0,362 |
| S+R3 | 0,413 | 0,385 | 0,343 |
| R (solo red) | 0,429 | 0,429 | 0,429 |
| IDW (comparador) | 0,434 | 0,434 | 0,434 |

| Hipótesis | HS-Ra | Valiantzas | HG-Rs |
|---|---|---|---|
| G1, S+R1 − IDW | +0,020 [−0,000; +0,041] | +0,001 [−0,021; +0,022] | −0,072 [−0,093; −0,052] |
| G1 con R3 | −0,021 [−0,034; −0,008] | −0,049 [−0,065; −0,035] | −0,092 [−0,111; −0,073] |
| G2, S+R1 − S | −0,178 [−0,206; −0,152] | −0,083 [−0,108; −0,060] | −0,058 [−0,077; −0,038] |
| P1, C: S+R1 − persistencia IDW | −0,037 [−0,050; −0,024] | −0,044 [−0,058; −0,031] | −0,057 [−0,069; −0,045] |
| P2, C: S+R1 − R | +0,014 [+0,000; +0,029] | +0,007 [−0,009; +0,023] | −0,006 [−0,020; +0,009] |

G3: R − IDW = −0,006 [−0,023; +0,011], equivalentes por TOST: **no se cumple**.

**Veredicto (regla literal).**
- **Termohigrómetro cerca de la red: basta la red.** S+R1 y la IDW del día son equivalentes (+0,001; IC 90 % [−0,018; +0,019]). El sensor solo se justificaría lejos de la red. S+R3 queda en el límite (−0,0495 frente a −0,05) y no rige.
- **Con piranómetro: sensor + red** gana con interés práctico (−0,072; con R3, −0,092). El 0,343 de HG-Rs S+R3 es la cifra más baja de F1 de todo el proyecto, con un sensor caro y la red del mismo día.
- **G2 se cumple en las tres familias:** la red es la mayor fuente de información.
- **Previsión a d+1:** P1 se cumple, pero por poco; P2 no: el sensor no añade nada a la red para prever mañana. El horizonte cuesta +0,23 a +0,31 mm/día, y la mejor previsión de C (0,655) queda muy lejos de Open-Meteo + AHC del propio día d+1 (0,483, que es reanálisis, no previsión). Para prever hace falta un modelo meteorológico: es el estudio 04.

![El sensor y la red frente a la IDW](../../studies/03_1_2_loso_sensor_red/figures/01_G1_G3_vs_IDW.png)

**Secundario (sin veredicto).**
- **F2:** en Ibiza el termohigrómetro solo gana a la IDW (0,532 frente a 0,612) y **añadir la red lo empeora** (S+R1 0,608). En Menorca, S+R1 pierde frente a la IDW y S+R3 gana. Con una o dos estaciones por isla, es una pista, no una prueba.
- **Red de ayer (B-ayer):** pierde casi todo su valor; con termohigrómetro, 0,529, prácticamente el sensor solo (0,518). Solo el piranómetro conserva ventaja.
- **Distancia a la costa (A):** no mejora nada (+0,006 a +0,025 con HGB) y en F2 cambia de signo según la isla: se comporta como una etiqueta de estación. El diagnóstico previo, sin entrenar, ya salió plano. Queda cerrada para Baleares.

**Lo *post hoc*.**
- La equivalencia media esconde heterogeneidad: S+R1 gana a la IDW en 5 estaciones y pierde en 4 (IB04, IB05, IB08, IB11); S+R3 gana o empata en 8 de 9.
- **La red extrapola mal lejos de la red:** en entrenamiento la mediana de d₁ es de 16–31 km; en F2 vale 93–130 km.
- **La media simple termohigrómetro + IDW** recupera lo que el modelo con la red como *input* pierde: 0,410 en F1 (−0,025 frente a la IDW) y 0,489 en Ibiza (frente a 0,612). No sirve con termómetro.
- La ANN-M es inestable con *inputs* de red (desviación típica entre semillas de hasta 0,22) y no aportó nada: 12,8 horas de Kaggle sin ningún veredicto que dependa de ella.

**Lo que no responde.** A qué distancia de la red compensa el sensor (no hay ninguna partición entre 32 y 93 km), cuánto se pierde con un sensor de usuario real, cuándo publica SIAR los datos del día, ni qué pasa combinando sensor, red **y** Open-Meteo.

---

## 4.6 Estudio 03.3: la red como *input* del modelo y el objetivo residual

**Pregunta.** Dos indicios del 03.2: (L3) ¿mejora la ET0 de una ubicación sin estación si al modelo Open-Meteo + ML se le añade la red SIAR del día?; (L5) ¿deja de romperse la ANN si predice la corrección (PM − ET0 de Open-Meteo) en lugar de la PM?

**Criterio** (`config/thresholds_v3_3.json`, 2026-11-27). Protocolo del 03.2. Brazo primario de L3: **S0+R1** (HGB con S0, la IDW del día y d₁). Brazos informativos: la **media fija** (0,5 × HGB-S0 + 0,5 × IDW), la media ponderada (peso elegido en validación interna), `residuo_IDW`, S2+R1 y S0+R1 con la red de ayer. L5: objetivo residual (S0_res), sin altitud, altitud recortada y control de dominio. Hipótesis:
- **H33.1:** S0+R1 mejora a HGB-S0. **H33.2:** S0+R1 mejora a la IDW. **H33.3:** en F2, S0+R1 no empeora más de +0,05 frente a HGB-S0.
- **H5.1:** la ANN-M residual mejora a la ANN-M del 03.2. **H5.2:** con HGB, el objetivo residual es equivalente (TOST).
- **Regla:** (1) H33.1 y H33.2 con |Δ| ≥ 0,05 y sin empeorar en F2 → modelo + red en toda Baleares; (2) igual pero empeora en F2 → solo cerca de la red; (3) mejora menor de 0,05 → se queda HGB-S0; (4) sin mejora → la red no aporta. Si solo cumple un brazo informativo, se informa como *post hoc*. L5: si la ANN residual queda a menos de 0,05 de HGB-S0, las ANN vuelven para Andalucía; si no, se aparcan. El control de dominio se adopta en el servicio pase lo que pase.

Antes de ajustar ningún modelo se fijaron cuatro aclaraciones, entre ellas cómo tratar el hueco de la regla y que «altitud recortada» es idéntica a HGB-S0 por construcción con árboles.

**Ejecución.** 234 celdas (84 HGB, 24 Ridge, 90 HGB-S0 anidados para los residuos y 36 ANN-M en Kaggle). Ninguna fila se quedó sin red.

**Resultado (F1).**

| Método | RMSE | Δ frente a HGB-S0 [IC 95 %] |
|---|---|---|
| HGB-S0 (03.2) | 0,433 | — |
| IDW del día | 0,434 | +0,002 [−0,026; +0,030] |
| **S0+R1 HGB (primario)** | 0,444 | +0,011 [−0,012; +0,033] |
| S2+R1 HGB | 0,423 | (peor que HGB-S2, 0,396) |
| S0+R1 con la red de ayer | 0,454 | +0,021 [+0,007; +0,036] |
| S0_res HGB | 0,431 | −0,002 [−0,004; +0,000] |
| S0_res ANN-M / ANN-M S0 (03.2) | 0,996 / 1,020 | +0,563 / +0,587 |
| Sin altitud, HGB / ANN-M | 0,459 / 0,452 | +0,026 / +0,019 |
| `residuo_IDW` (informativo) | 0,400 | −0,032 [−0,050; −0,014] |
| **Media fija (informativo)** | **0,377** | **−0,056 [−0,070; −0,042]** |
| Media ponderada (informativo) | 0,378 | −0,055 |

| Hipótesis | Resultado | Veredicto |
|---|---|---|
| H33.1 | +0,011 [−0,012; +0,033] | No se cumple |
| H33.2 | +0,009 [−0,016; +0,034] | No se cumple |
| H33.3 (F2) | Ibiza +0,166 [+0,141; +0,199]; Menorca +0,118 [+0,091; +0,137] | **Empeora más de 0,05** en las dos islas |
| H5.1 | −0,025 [−0,039; −0,006] | Se cumple, pero la mejora es pequeña |
| H5.2 | −0,002, IC 90 % [−0,004; +0,000] | Equivalentes |

**Veredicto (regla literal).**
- **L3, caso (4): la red no aporta como *input*.** S0+R1 no mejora a HGB-S0 ni a la IDW y empeora mucho fuera de la isla. **Se queda HGB-S0.**
- **L5: las ANN quedan aparcadas.** El objetivo residual apenas mejora la ANN (de 1,020 a 0,996) y queda a +0,563 de HGB-S0. El fallo es la altitud, no el objetivo: sin altitud la ANN da 0,452, no se rompe en IB01 (0,375) y es estable entre semillas, pero sigue peor que HGB.
- **Control de dominio, adoptado:** marca el 32,1 % de las filas de F1 (casi todo por altitud). Separa exactamente los fallos de la ANN (dentro 0,432, fuera 1,686); con HGB el error es el mismo dentro y fuera (0,433).
- **HGB sin altitud frente a los comparadores** (lectura añadida el 2026-12-08 a raíz de la revisión externa; filas ya presentes en `results/paired_ci.csv`): sigue ganando a OM + AHC (−0,024 [−0,039; −0,010]), pero **ya no a la estación más cercana** (−0,025 [−0,057; +0,003], el IC cruza 0) y **pierde frente a la IDW** (+0,024 [+0,006; +0,042]). Parte de la ventaja de HGB-S0 sobre la estación más cercana puede venir de la altitud como identificador parcial del sitio; en otra región no tiene por qué repetirse.

![Δ frente a HGB-S0](../../studies/03_3_om_red_residual/figures/01_delta_vs_hgb_s0_F1.png)

**Lo *post hoc*.**
- **La media fija cumpliría el caso (1)**: −0,056 frente a HGB-S0 y −0,058 frente a la IDW, sin empeorar en F2 (Ibiza −0,004, Menorca +0,015). Gana a HGB-S0 en las cuatro estaciones del año, sobre todo en verano (0,487 frente a 0,582), y en 8 de 9 estaciones (pierde en IB08, Menorca). Sin sensor, empata con HGB-S2. Pero **es un recálculo con las mismas predicciones y el mismo TEST que el 03.2, no una réplica**; lo único nuevo es que la media ponderada, con el peso elegido sin ver TEST, sale 0,5. Por eso se prerregistró después en el 03.5 con datos de 2026.
- Los dos errores se compensan porque son poco parecidos (correlación 0,51) y sus sesgos por estación suelen tener signo contrario.
- `residuo_IDW` casi no tiene sesgo global (−0,007), lo que interesa para el balance hídrico, pero es inestable lejos de la red (Mallorca +0,102).
- **Por qué falla S0+R1** (hipótesis, sin comprobar): d₁ es casi constante en cada estación y actúa como identificador de sitio. La apoyan IB05 (d₁ por debajo del rango de entrenamiento, pasa de 0,41 a 0,54) e IB08 (d₁ = 93 km, de 0,46 a 0,58); la contradice IB03, con el mismo d₁ que IB05, que mejora. La ablación sin d₁ quedó propuesta, no ejecutada.

**Lo malo.** El brazo primario estaba mal diseñado y era previsible: el 03.1.2 ya había visto que d₁ extrapola mal, pero los dos estudios se diseñaron en paralelo. La media empeora donde la red está lejos (IB08). Un aviso de dominio que salta en un tercio de las filas se acabaría ignorando: hace falta un umbral que distinga «fuera de rango» de «fuera de rango y peligroso para este modelo».

---

## Resumen de 4.1–4.6

| Estudio | Veredicto | Lo que se lleva al siguiente |
|---|---|---|
| 01 | Open-Meteo utilizable, no diferencial; sesgo +0,54 por el viento | Hay que corregirlo |
| 02 | OM + AHC mensual 0,427 en la propia estación; las ANN de V2 ganan con radiación medida | La calibración local no existe donde no hay estación |
| 03.1 | Los modelos de pocos *inputs* pierden 0,05–0,10 fuera de su estación; regla de cambio de rumbo cumplida | Probar Open-Meteo corregido en estación no vista |
| 03.2 | HGB-S0 0,433: gana a las correcciones sencillas (H1, H2), empata con la IDW, gana lejos de la red | HGB es el modelo; las ANN extrapolan la altitud |
| 03.1.2 | Con termohigrómetro, cerca de la red basta la red; con piranómetro, sensor + red | La red como *input* falla lejos; promediar funciona (*post hoc*) |
| 03.3 | La red como *input* no aporta; las ANN se aparcan; control de dominio adoptado | Confirmar la media HGB-S0 + IDW con datos nuevos (03.5) |
