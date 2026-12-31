# 4. Resultados, estudio a estudio (4.7–4.14)

Mismo formato y convenciones que [4.1–4.6](04a_resultados.md). En 2026 el IC 95 % usa bloques estación-mes (90 bloques) y la cohorte F1 tiene 2.664 filas (enero-octubre).

---

## 4.7 Estudio 03.5: confirmación en 2026 y comprobaciones para el servicio

**Pregunta.** Tres estudios (03.2, 03.3, 03.1.2) coincidían, todos *post hoc*, en que **promediar** el modelo con la IDW de la red del día mejora a los dos. ¿Se confirma en un periodo que nadie había mirado? Y tres preguntas para montar el servicio: (O1) ¿a qué hora publica SIAR el dato del día?; (O2) ¿cuánto se pierde aplicando HGB-S0 a la Open-Meteo «del mismo día» en lugar del reanálisis, que llega con ~5 días de retraso?; (O3) ¿y si solo hay la red de ayer?

**Criterio** (`config/thresholds_v3_5.json`, 2026-11-30, antes de que la PM, el Open-Meteo y las predicciones de 2026 entraran en el historial del repositorio; los datos brutos de SiAR de 2026 estaban en Capitulo-1 desde el 16 de noviembre, 3.7.4). Periodo: 2026-01-01 a 2026-10-31. Modelos de 2004–2019 sin reentrenar; peso de la media fijo (0,5). Hipótesis en F1:
- **C1:** media HGB-S0 + IDW < HGB-S0. **C2:** media < IDW. **C3:** media HGB-S2 + IDW < HGB-S2 (usuario con termohigrómetro).
- **C4** (informativo): aviso si el RMSE de 2026 de HGB-S0 o de la IDW cambia más de 0,10 frente a 2020–2025.
- **Regla:** C1 y C2 → la media queda **confirmada** cerca de la red y pasa a brazo principal en Andalucía; si además los dos Δ ≤ −0,05, «con interés práctico». Solo una → confirmación parcial. Ninguna → el 0,377 fue efecto del periodo.

**Controles.** La referencia de 2026 se construyó con el código de Capitulo-1 y reproduce la de 2025 y la de 2020–2025 (diferencia máxima 2,7·10⁻¹⁵ mm/día). Las 126 celdas reajustadas reproducen sus 794.286 predicciones de 2020–2025 con diferencia máxima 0,0. Las 72.324 filas de Open-Meteo de 2004–2025 quedan idénticas byte a byte. Nada se reajustó para 2026.

**Resultado.**

| | Comparación (F1, 2026) | RMSE A | RMSE B | Δ [IC 95 %] | ¿Se cumple? |
|---|---|---|---|---|---|
| **C1** | media HGB-S0 + IDW frente a HGB-S0 | 0,388 | 0,439 | −0,052 [−0,072; −0,032] | **sí** |
| **C2** | media HGB-S0 + IDW frente a IDW | 0,388 | 0,457 | −0,069 [−0,093; −0,046] | **sí** |
| **C3** | media HGB-S2 + IDW frente a HGB-S2 | 0,362 | 0,388 | −0,026 [−0,046; −0,006] | **sí** (pequeña) |
| C4 | HGB-S0: 0,439 frente a 0,433; IDW: 0,457 frente a 0,434 | | | +0,006 y +0,023 | sin aviso |

**Veredicto (regla literal).** **La media HGB-S0 + IDW queda confirmada con interés práctico.** Salvedad del propio README: C1 pasa el umbral por 0,002 y su IC llega a −0,032; el interés práctico se apoya sobre todo en C2. Con termohigrómetro la media también se confirma, pero la mejora (−0,026) está por debajo del umbral práctico. 2026 no es un año atípico (C4). La ganancia se mantiene casi entera: −0,052 en 2026 frente a −0,056 en 2020–2025.

![Hipótesis en 2026](../../studies/03_5_confirmacion_2026/figures/01_hipotesis_F1_2026.png)

**F2 (informativo, prerregistrado).** Fuera Ibiza, la media gana a los dos (−0,045 frente a HGB-S0). **Fuera Menorca pierde frente al modelo: +0,054 [+0,023; +0,083]**: IB08 está a 93 km de la red de entrenamiento y su IDW es mala (0,591). Es lo mismo que en 2020–2025 y apunta a que el peso de la red debería bajar con la distancia.

**Comprobaciones para el servicio (sin veredicto).**

| | Pregunta | Resultado (F1) | Lectura |
|---|---|---|---|
| O2 | HGB-S0 con la Open-Meteo del mismo día (`historical_forecast`) | 0,462 frente a 0,439: +0,023 [+0,002; +0,042] | **Usable** (regla fijada: Δ ≤ +0,05): el modelo entrenado con reanálisis vale con datos recientes |
| O3 | La media con la IDW **de ayer** | 0,526: +0,139 frente a la media del día; +0,087 frente a HGB-S0 solo | **No sirve**: la media solo tiene sentido con el dato SIAR del día |
| O1 | ¿A qué hora publica SIAR? | **En curso**: sonda propia cada hora desde el 1 de diciembre; necesita 28 días válidos | Si ≥ 90 % de los estación-días están completos a las 08:00 de d+1, la media puede servir la ET0 de ayer a primera hora |

**Lo *post hoc*.** La media gana a HGB-S0 en 8 de 9 estaciones (pierde solo en IB08) y en las cuatro estaciones del año; en 2026 la mayor ganancia está en primavera, no en verano. Parte de la ganancia es compensación de sesgos: HGB-S0 subestima (−0,071), la IDW sobreestima (+0,059) y la media queda en −0,006. Sin ningún sensor, la media empata con HGB-S2 (equivalentes por TOST).

**Salvedades.** Diez meses y 9 estaciones. La referencia de 2026 se construyó con `tools/build_reference_from_raw.py` sobre los datos de SIAR Sync, porque la cadena de Capitulo-1 acaba en 2025 (desviación aprobada antes de calcular). `historical_forecast` es la serie archivada; lo que recibe el servicio por la mañana puede diferir algo. La confirmación vale para Baleares; la geometría de otra red es el estudio 06.

---

## 4.8 Estudios 03.4, 03.4.1 y 03.4.2: ¿hay una fuente con licencia comercial que iguale a Open-Meteo?

**Por qué.** La API gratuita de Open-Meteo solo permite uso no comercial. Para un servicio con anuncios o de pago hace falta su suscripción, un servidor propio o una fuente con licencia que lo permita. Los tres estudios buscan esa fuente con el mismo protocolo del 03.2 y confirmación en 2026. El criterio de éxito en los tres es la **equivalencia con HGB-S0 de Open-Meteo (TOST, IC 90 % dentro de ±0,05)** o ser mejor.

### 03.4: AgERA5

**Criterio** (`config/thresholds_v3_4.json`, 2026-12-01, antes de descargar nada). AgERA5 v2.0 (Copernicus, CC BY 4.0): diario, 0,1°, con la ET0 FAO-56 ya calculada. **A1:** HGB-S0_AG equivalente o mejor que HGB-S0. A2: la media con la red sigue funcionando. A3: A1 en 2026. **Regla:** si A1 se cumple, AgERA5 pasa a ser la fuente del servicio y del estudio 06.

**Resultado.** 48 celdas; 9 × 8.340 días sin huecos.

| | Comparación | RMSE A | RMSE B | Δ [IC 95 %] | IC 90 % | ¿Se cumple? |
|---|---|---|---|---|---|---|
| **A1** | HGB-S0_AG − HGB-S0 | 0,516 | 0,433 | +0,083 [+0,064; +0,103] | [+0,067; +0,099] | **no** |
| A2 | media AgERA5 + IDW − HGB-S0_AG | 0,412 | 0,516 | −0,105 [−0,122; −0,087] | | sí |
| A3 | A1 en 2026 | 0,516 | 0,439 | +0,076 [+0,048; +0,105] | | **no** |

**Veredicto:** **AgERA5 no pasa a ser la fuente** del servicio ni del 06. AgERA5 **crudo** es algo mejor que Open-Meteo crudo (0,711 frente a 0,752; −0,040 [−0,070; −0,010]), con el mismo origen del sesgo (viento a 2 m de 2,58 m/s frente a 1,25), pero corregido no lo alcanza. Publica con **8 días de retraso** (una sola medición).

**Lo *post hoc*.** La validación interna ya lo anticipaba (0,466 frente a 0,424). Pierde en 8 de 9 estaciones. Explicación posible: el S0 de AgERA5 tenía 6 variables y el de Open-Meteo, 9 (sin humedad relativa). Eso motivó el 03.4.1.

### 03.4.1: AgERA5 con los mismos *inputs*

**Criterio** (`config/thresholds_v3_4_1.json`, aprobado por Josep el 2026-12-01). Conjuntos por **paridad**: cada variable de Open-Meteo con su equivalente en AgERA5; el viento máximo, que AgERA5 no publica, sale de los dos lados. **P1:** con los mismos *inputs*, AgERA5 equivalente a Open-Meteo. **P2:** AgERA5 (8 variables) equivalente al HGB-S0 actual (9). **P3:** P2 en 2026. Regla: P2 → AgERA5 sustituye la conclusión del 03.4; solo P1 → la ventaja era el viento máximo; ni P1 → el 03.4 se mantiene.

**Resultado.** 120 celdas.

| | Comparación | Δ [IC 95 %] | ¿Cumple? |
|---|---|---|---|
| P1 | HGB-S0P_AG − HGB-S0P_OM | +0,086 [+0,065; +0,108] | no |
| P2 | HGB-S0P_AG − HGB-S0 | +0,087 [+0,065; +0,108] | no |
| P3 | P2 en 2026 | +0,082 [+0,054; +0,109] | no |

**Veredicto: caso 3, el 03.4 se mantiene.** Quitar el viento máximo a Open-Meteo no cambia nada (+0,000 [−0,002; +0,002]) y la humedad de AgERA5 tampoco aporta (+0,003). **La diferencia es de la fuente:** la humedad de AgERA5 frente al sensor es peor que la de Open-Meteo (HR media, RMSE 8,9 % frente a 7,3 %). Es *post hoc* respecto al 03.4 (los periodos ya se habían mirado), por eso los conjuntos se fijaron por una regla de paridad y no se probó ninguno más.

### 03.4.2: ERA5, ERA5-Land y AgERA5 con los *inputs* que ofrezca cada fuente

**Criterio** (`config/thresholds_v3_4_2.json`, aprobado por Josep el 2026-12-01). Fuentes candidatas: ERA5 horario (0,25°) y ERA5-Land horario (0,1°) del CDS, agregados por nosotros al día con las convenciones de Open-Meteo (`tools/agg_hourly.py`), y AgERA5. Versión S0 o S0H (con 5 humedades horarias), elegida por validación interna. Hipótesis:
- **Q1:** alguna fuente abierta equivalente o mejor que HGB-S0. **Q2:** se mantiene en 2026.
- Q3: ¿aportan las humedades horarias? Q4 (diagnóstico): ¿la ventaja de Open-Meteo es su modelo IFS? Q5: ¿está validado nuestro procesado? Q6: ¿funciona la media con la red?
- **Regla:** una fuente que cumple Q1 y Q2 pasa a **candidata**; la adopción la decide Josep. No se corrige por multiplicidad: cada fuente se juzga contra el margen fijo.

**Resultado.** 384 celdas, ajustadas en GitHub Actions.

| Fuente (versión elegida) | RMSE 2020–25 | Δ [IC 95 %] | IC 90 % | 2026: Δ [IC 95 %] | ¿Cumple? |
|---|---|---|---|---|---|
| **ERA5 del CDS (S0H)** | 0,459 | +0,026 [−0,000; +0,050] | [+0,005; +0,046] equivalente | +0,015 [−0,012; +0,043] | **sí** |
| ERA5-Land del CDS (S0H) | 0,483 | +0,050 [+0,022; +0,076] | [+0,027; +0,072] | +0,036 [+0,007; +0,065] | no |
| AgERA5 (S0) | 0,520 | +0,087 [+0,065; +0,108] | [+0,069; +0,105] | +0,082 [+0,054; +0,109] | no |
| *Open-Meteo con ERA5-Seamless (diagnóstico Q4)* | 0,481 | +0,048 [+0,021; +0,074] | — | +0,027 [−0,003; +0,058] | — |

**Veredicto: caso 1. ERA5 horario del CDS es candidata**, pero **equivalente por muy poco**: el IC 90 % acaba en +0,046, a 0,004 del margen. Pierde en 8 de 9 estaciones (de 0,01 a 0,09 mm/día) e iguala la media porque gana mucho en IB11, donde Open-Meteo falla más (0,502 frente a 0,630). Tiene más sesgo (+0,14 frente a +0,04).

**Las demás preguntas.**
- **Q3:** las humedades horarias apenas aportan (−0,002 a +0,001).
- **Q4:** el mismo Open-Meteo servido con ERA5 empeora +0,048: la mayor parte de la ventaja de Open-Meteo parece venir de su modelo IFS a 9 km, aunque formalmente queda por debajo del umbral de la regla.
- **Q5:** el procesado está validado: nuestro ERA5-Land y el de Open-Meteo dan lo mismo (+0,000 [−0,003; +0,004]); 63 de 64 comprobaciones de agregación pasan.
- **Q6:** la media con la red funciona con cualquier fuente (con ERA5, 0,394 frente a 0,377 con Open-Meteo).
- **F2:** ERA5 es mejor que Open-Meteo fuera Ibiza (−0,058) y algo peor fuera Menorca (+0,011).
- Sorpresa: ERA5-Land, con malla más fina, queda peor que ERA5.

![Δ por fuente](../../studies/03_4_2_fuentes_abiertas/figures/01_delta_por_fuente.png)

**Salvedades de los tres.** Los periodos 2020–2025 y 2026 se habían mirado ya en el 03.2 y en los estudios anteriores, así que una candidata debe confirmarse en otra región (06). Que `best_match` sea IFS desde 2017 sale de la documentación de Open-Meteo y no está verificado; si lo es, el HGB-S0 de referencia se entrenó con una mezcla de fuentes. ERA5 llega con unos 5 días de retraso (según su ficha; no medido aquí): para los días recientes haría falta la previsión abierta de ECMWF. Licencias según las fichas oficiales; confirmar por escrito antes de cobrar.

---

## 4.9 Estudio 04, fase A: previsión de la ET0 a 1–7 días (exploratorio)

**Pregunta.** ¿Se puede dar la ET0 de los próximos días en una ubicación sin estación, con un error conocido por horizonte y mejor que las alternativas gratuitas?

**Estatus: exploratorio, sin veredicto.** La fase A construye la cadena y afina el diseño mirando todo lo que quiere; no decide nada. La fase B (confirmatoria) evalúa capturas propias que todavía no existían cuando se fijaron sus criterios (`thresholds_v4.json` y adenda 4.1, congelados): test desde el 2026-12-09, veredicto el 2027-11-30. Capítulo 8.

**Qué se hizo.**
- **Inventario:** solo la *Previous Runs API* de Open-Meteo da horizonte (desde 2024); `historical_forecast` es horizonte ≈ 0.
- **Datos:** *previous runs* `best_match` e IFS 0,25°, 2024–2025, unas 4.500 llamadas; ~6.000 filas por horizonte. LOSO de 9 particiones.
- **Métodos:** persistencia de la red de ayer (`PERS_Dm1`), climatología, ET0 prevista cruda (`RAW`) y × AHC mensual (`RAW_AHC`), HGB-S0 del 03.2 aplicado a la previsión, un HGB con el horizonte como *input* (`HGB_L`) y **un HGB por horizonte (`HGB_PL`)**, todos entrenados con previsiones tal como se emitieron.

**Resultado (RMSE diario, `best_match`).**

| L | Persistencia (ayer) | Climatología | ET0 prevista | × AHC | HGB-S0 del 03.2 | HGB por horizonte |
|---|---|---|---|---|---|---|
| 1 | 0,801 | 0,680 | 0,644 | 0,436 | 0,438 | **0,387** |
| 3 | 0,838 | 0,681 | 0,680 | 0,490 | 0,491 | **0,420** |
| 5 | 0,883 | 0,682 | 0,761 | 0,596 | 0,589 | **0,463** |
| 7 | 0,887 | 0,683 | 1,159 | 0,826 | 0,838 | **0,523** |

**Suma semanal D+1..D+7** (MAE de la suma relativo a la PM media):

| Método | `best_match` | Solo verano | IFS 0,25° | IFS, verano |
|---|---|---|---|---|
| Persistencia (red de ayer) | 17,7 % | 13,4 % | 17,5 % | 13,4 % |
| Climatología | 12,5 % | 9,7 % | 12,4 % | 9,7 % |
| ET0 prevista × AHC | 8,6 % | 6,6 % | 10,4 % | 9,6 % |
| **HGB por horizonte** | **8,1 %** (1,64 mm) | **6,5 %** | **9,0 %** | **7,6 %** |

Por estación del año (`best_match`, HGB por horizonte): invierno 12,2 %, primavera 7,0 %, verano 6,5 % y otoño 11,6 %. No se compara con la literatura: Medina y Tian (2020) trabajan con otra región, otro producto y otra referencia, y la cifra no es comparable directamente.

**Lectura exploratoria.**
1. La persistencia no es rival: la red de ayer ya es peor que la climatología en D+1. **El rival real es la ET0 prevista × AHC mensual:** el HGB por horizonte le saca −0,05 en D+1–2 (IC por bloques estación-mes [−0,067; −0,031]), −0,07 a −0,08 en D+3–4 y −0,13 a −0,30 en D+5–7.
2. **Entrenar con previsiones compensa:** el modelo del reanálisis aplicado a la previsión vale hasta D+3–4 y se rompe después (+0,3 en D+7).
3. Salto en D+6–7 por el cambio de resolución temporal de la previsión; el modelo por horizonte lo absorbe.
4. El error reciente de la red no aporta. Un modelo por horizonte es algo mejor que uno con L como *input* (≤ 0,02).
5. `best_match` es algo mejor que IFS 0,25° (+0,05 en D+1), pero IFS es la fuente con licencia y la de la captura propia.

**Salvedades.** Separación solo espacial (entrena y evalúa en 2024–2025); `previous_dayN` es algo optimista frente a una captura real (unas 12 h más de plazo); ~22 meses de datos; `best_match` cambia de modelos sin avisar.

---

## 4.10 Estudio 05: cuánto cambia el riego según la fuente de ET0

**Pregunta.** Los estudios anteriores deciden por diferencias de 0,03–0,05 mm/día de RMSE diario, un 1–2 % de una ET0 media de ~2,9 mm/día, menos que la incertidumbre del Kc (10–20 %). En una ubicación sin estación, ¿cuánto se desvía **el agua de riego** de una temporada según la fuente de ET0?

**Criterio** (`config/thresholds_v5.json`, PR #35, 2026-11-30, antes de calcular nada). Balance FAO-56 (capítulo 3.4) con 6 cultivos y 2 suelos, la lluvia de la propia estación para todas las fuentes, unidad estación-año (48 válidas de 54), e = R_fuente / R_PM − 1. Hipótesis (umbral práctico de 5 puntos):
- **B5.1:** Open-Meteo crudo riega más de un 10 % de más (sesgo > +10 % con IC > +5 % **en todas** las combinaciones de cultivo y suelo).
- **B5.2:** HGB-S0 es la fuente más fiel por finca (menos error que la IDW y que la estación más cercana, con IC < 0, en al menos 4 de 6 cultivos).
- **B5.3:** entre las fuentes corregidas, la diferencia es menor de 5 puntos.
- B5.4 (informativo): las medias del 03.3 no cambian el riego.

No entrena modelos: usa las predicciones guardadas del 03.2 y del 03.3.

**Riego de referencia** (PM de la estación, lluvia SIAR, suelo franco-arenoso): de 315 mm/año (viña) a 641 (césped).

**Resultado.** Error absoluto medio de e (%), F1, franco-arenoso:

| Fuente | Césped | Almendro | Olivo | Viña | Cítricos | Tomate |
|---|---|---|---|---|---|---|
| Open-Meteo crudo | 23,4 | 16,7 | 23,4 | 20,6 | 29,9 | 12,6 |
| PM estación más cercana | 12,4 | 10,8 | 13,3 | 11,5 | 14,4 | 8,4 |
| OM + AHC mensual | 9,5 | 7,9 | 11,2 | 8,9 | 10,9 | 7,5 |
| IDW mismo día | 10,9 | 9,9 | 11,9 | 9,8 | 12,3 | 6,9 |
| **HGB-S0** | **7,8** | **6,9** | **9,1** | 8,4 | 9,1 | 6,3 |
| HGB-S2 | 8,8 | 8,5 | 9,6 | 7,4 | 9,9 | 6,9 |
| media S0 | 8,2 | 7,6 | 9,4 | 7,8 | 8,9 | 5,7 |

Sesgo de Open-Meteo crudo: de +10,2 % (tomate) a +29,2 % (cítricos) en el franco-arenoso.

**Veredicto (regla literal).**
- **B5.1: no se cumple (11 de 12).** Falla solo el tomate en suelo franco-arcilloso, con +9,996 %, a 0,004 puntos del umbral. La regla dice: «si B5.1 no se cumple, el argumento del riego de más no se sostiene y se dice así». Lectura que no cambia el veredicto: en las otras 11 combinaciones Open-Meteo crudo riega un 15–29 % de más (el tomate arenoso, +10,2 %), con todos los IC por encima de +5 %. El umbral de «todas las combinaciones» se fijó al congelar.
- **B5.2: no se cumple (3 de 6; hacían falta 4).** HGB-S0 tiene menos error que la IDW y que la estación más cercana en los seis cultivos, pero con IC < 0 en las dos comparaciones solo en césped, almendro y cítricos. Ninguna diferencia llega a 5 puntos.
- **B5.3: no se cumple (9 de 12).** La que se aleja es siempre **la PM de la estación más cercana**: 10,4 puntos en el olivo arcilloso, 5,3 en la viña arcillosa y en los cítricos arenosos. Entre OM + AHC, IDW, HGB-S0 y HGB-S2, menos de 5 puntos en todos los casos.
- **B5.4:** las medias del 03.3 quedan a menos de 2,1 puntos de HGB-S0, todos los IC incluyen 0. **La mejora de RMSE de la media no se nota en litros.**

![Error de riego por fuente y cultivo](../../studies/05_balance_hidrico/figures/error_riego_por_fuente_y_cultivo.png)

**Variantes informativas.**
- **F2 (17 unidades):** lejos de la red, la estación más cercana y el AHC transferido empeoran; los modelos aguantan mejor (HGB-S2, 6–11 %).
- **Con la lluvia de Open-Meteo para el usuario y la PM con lluvia SIAR como referencia**, el caso real: todas las fuentes corregidas riegan **un 2–12 % de menos** (HGB-S0 de −3,5 a −9,5 %) y su error por finca sube a 7–15 %. Open-Meteo crudo queda en +5 a +17 % porque sus dos errores se compensan en parte. **Corregida la ET0, la lluvia pesa tanto como la ET0.**
- Con las 54 unidades (incluidas las de más de 36 días rellenados), B5.2 se cumpliría (4 de 6) y B5.1 fallaría en el tomate con los dos suelos.

**Añadido (estudio 08, post hoc; 4.12):** IC de la tabla, percentil 90 por estación-año (HGB-S0: 15–26 %) y mediana (2–8 %). Frente al coeficiente mensual, HGB-S0 no se distingue en ningún cultivo.

**Lectura del README.** Corregir Open-Meteo es lo que importa (sin corregir, +10 a +29 % de media y hasta +57 % en la peor estación, IB08, cítricos). Entre correcciones, las diferencias caben en la incertidumbre del Kc (frase del README del 05, sin cita; la comunicación no la usa). El error por finca es mayor que el medio: en IB08 e IB11 las fuentes corregidas se desvían entre −21 y +27 % en el total de 2020–2025.

**Salvedades.** Necesidades netas a plena dotación (Ks = 1) y eficiencia 1; en olivo, almendro y viña el riego real en Baleares suele ser deficitario. Kc tabulados de FAO-56 sin ajuste local. El riego por umbral es discreto: con 4–5 riegos al año un riego más o menos mueve mucho e. Reanálisis, no previsión.

---

## 4.11 Estudio 05.1: lluvia corregida, Kc dual y error de la ET0 semanal

**Pregunta.** El 05 dejó dos preguntas y una cifra pendiente: (L1) ¿se puede corregir la lluvia de Open-Meteo con la de SIAR para que no cueste agua?; (L2) ¿se reduce el efecto de esa lluvia con un Kc dual, que deja evaporar del suelo la lluvia pequeña?; y ¿cuál es el error de la ET0 **semanal**, la que importa para regar?

**Criterio** (`config/thresholds_v5_1.json`, 2026-12-01; la tabla de Kc dual, aprobada en su propio PR #46 antes de calcular):
- **L1:** el mapeo de cuantiles mensual de la lluvia de Open-Meteo, aprendido en 2004–2019 sin la estación evaluada, reduce el error de riego en ≥ 3 puntos en 4 de 6 cultivos.
- **L2:** con Kc dual, la diferencia entre regar con la lluvia de Open-Meteo y con la de SIAR se reduce a la mitad (cociente < 0,5 con IC) en 4 de 6 cultivos.
- **Error semanal y mensual:** descriptivo, la cifra de precisión del servicio.
- **Regla:** sin L1, la lluvia de Open-Meteo se usa con un aviso; sin L2, la conclusión del 05 se mantiene; el error semanal se publica como precisión del servicio.

**Controles.** El modo de Kc simple reproduce exactamente las 28.512 filas del 05. La lluvia SIAR de 2004–2019 se exportó con el mismo procedimiento, que reproduce byte a byte la de 2020–2025.

**Las lluvias** (F1, 2020–2025): SIAR 489 mm/año y 14,3 % de días con más de 1 mm; Open-Meteo cruda 503 mm y 20,8 % (correlación diaria 0,64); **corregida por cuantiles, 638 mm (+30 %)**; IDW de la lluvia SIAR 483 mm (correlación 0,74).

**Resultado y veredicto.**
- **L1: no se cumple (0 de 6).** El mapeo no mejora el riego en ningún cultivo y en los cítricos empeora (+2,2 puntos [+0,3; +4,3]). **Causa (*post hoc*, descriptivo): la lluvia de Open-Meteo `archive` cambió de régimen hacia 2017–2018**: hasta 2016 daba un 74 % de la de SIAR; desde 2018, entre el 88 y el 112 % (104 % de media), con más días de lluvia. Una corrección aprendida con el régimen antiguo sube una lluvia que ya no se queda corta. **Regla: la lluvia de Open-Meteo se usa con un aviso.**
- **L2: no se cumple (1 de 6, el olivo).** El efecto sigue a la superficie de suelo que evapora: casi nulo en el césped y en los cítricos, de la mitad donde hay suelo desnudo (almendro, a 0,03 del umbral, e invierno del olivo). **La conclusión del 05 se mantiene.**

![Lluvia de Open-Meteo por año](../../studies/05_1_lluvia_kc_dual/figures/lluvia_open_meteo_por_anio.png)

**Error de la ET0 semanal y mensual** (F1; semanas lunes-domingo completas: 2.719 en 2020–2025, con 20,2 mm/semana de media, y 353 en 2026, con 24,9 mm, más peso del verano).

| Fuente | MAE semana 2020–25 | MAE semana 2026 | RMSE semana 2020–25 | RMSE semana 2026 | RMSE mes 2020–25 |
|---|---|---|---|---|---|
| Open-Meteo crudo | 20,3 % (4,10 mm) | 12,0 % | 23,0 % (4,7 mm) | 14,8 % | 21,9 % |
| PM estación más cercana | 10,4 % (2,10) | 8,6 % | 13,0 % | 10,7 % | 11,8 % |
| OM + AHC mensual | 9,0 % (1,83) | 8,5 % | 12,5 % | 10,8 % | 11,0 % |
| IDW mismo día | 9,1 % (1,85) | 7,5 % | 11,6 % | 9,3 % | 10,5 % |
| **HGB-S0** | **7,9 % (1,60)** | **6,9 %** | **10,6 % (2,2 mm)** | **8,7 %** | **9,3 %** |
| media S0 | 7,4 % (1,51) | 6,1 % | 9,7 % | 7,8 % | 8,8 % |

El RMSE es el descriptivo planificado del 05.1. El **MAE relativo y sus IC se añadieron *post hoc* el 2026-12-08** (`semanal_mae.py`, mismas semanas). Diferencias pareadas del MAE semanal (puntos de %, IC 95 %; bloques estación-año en 2020–2025 y estación-mes en 2026):

| A − B | 2020–2025 | 2026 |
|---|---|---|
| HGB-S0 − Open-Meteo crudo | −12,4 [−14,1; −10,8] | −5,1 [−6,9; −3,3] |
| HGB-S0 − estación más cercana | −2,4 [−3,4; −1,5] | −1,7 [−2,7; −0,5] |
| HGB-S0 − IDW | −1,2 [−2,1; −0,4] | −0,5 [−1,5; +0,4] |
| HGB-S0 − OM + AHC mensual | −1,1 [−1,9; −0,4] | −1,6 [−2,4; −0,7] |
| media S0 − HGB-S0 | −0,5 [−0,9; −0,01] | −0,8 [−1,4; −0,3] |

**Lectura.**
- **Cifra del servicio:** con HGB-S0, la ET0 de una semana se equivoca en unos 1,6 mm de MAE (7,9 %; 6,9 % en 2026), o 2,2 mm de RMSE (10,6 %). Gana a la estación más cercana en los dos periodos con IC por debajo de 0; a la IDW, solo en 2020–2025.
- **Acumular apenas reduce el error relativo** (RMSE del 10,6 % semanal al 9,3 % mensual). **El error es en buena parte sesgo propio de cada sitio que persiste**: la descomposición del 08 (4.12) le atribuye casi la mitad de la suma de cuadrados (sesgo de la estación 37 % y estación × temporada 12 %). El argumento anterior, con errores diarios independientes, no tenía en cuenta la autocorrelación del error y se ha quitado. La siguiente mejora tiene que venir de información sobre el sitio, no de más variables meteorológicas.
- En la suma semanal, la media con la red **de ayer** sigue mejorando a HGB-S0 (8,1 % frente a 8,7 % de RMSE en 2026), al contrario que en el RMSE diario (O3 del 03.5).

**Salvedades.** Lluvia SIAR como verdad, con sus errores de pluviómetro. Kc dual con parámetros tabulados (la fracción de cobertura del almendro y la viña, sin cita directa de FAO-56). El cambio de régimen de la lluvia de Open-Meteo se vio al mirar los resultados: es una explicación, no un criterio. 9 estaciones, 6 años, F1 optimista.

---

## 4.12 Estudio 08: robustez para la comunicación (post hoc)

**Pregunta.** Responde a E2, E3 y E4 de la revisión externa 1 de la comunicación ([`../REVISION_EXTERNA_1.md`](../REVISION_EXTERNA_1.md)): ¿se sostienen los contrastes principales cuando la unidad es la estación? ¿Perjudica el cambio de modelo de `best_match` hacia 2017? ¿Cómo es el error en la temporada de riego y en la finca peor servida?

**Criterio** (`config/thresholds_v8.json`, 2026-12-08). **Todo es post hoc:** la lista de análisis y sus reglas de lectura se cerraron antes de calcularlos, pero sobre 2020–2025 y 2026, que ya se habían mirado. **Ningún veredicto prerregistrado cambia.** Es un estudio aparte para que no se mezcle con lo prerregistrado de 03.2, 03.3, 05 y 05.1. `run.py` importa el código de esos estudios. Controles: reproduce los IC de bloques de H1 y H2, el MAE semanal del 05.1, un IC del 05 y el RMSE sin altitud del 03.3 (`results/run_manifest.json`).

**E2. IC por estación** (RMSE diario, F1, 2020–2025; `results/e2_ic_por_estacion.csv`):

| A − B | Δ | IC bloques (54) | IC *bootstrap* por estación (9) | IC *jackknife* (9) | Gana HGB | p signos |
|---|---|---|---|---|---|---|
| **H1:** HGB-S0 − OM + AHC | −0,050 | [−0,069; −0,029] | [−0,088; −0,005] | [−0,101; +0,002] | 7 de 9 | 0,18 |
| **H2:** HGB-S0 − estación más cercana | −0,051 | [−0,084; −0,018] | [−0,100; −0,002] | [−0,115; +0,013] | 7 de 9 | 0,18 |
| HGB-S0 − IDW | −0,002 | [−0,030; +0,026] | [−0,050; +0,047] | [−0,062; +0,059] | 4 de 9 | 1,00 |
| HGB-S0 − Ridge | −0,051 | [−0,070; −0,032] | [−0,091; −0,012] | [−0,101; −0,002] | 6 de 9 | 0,51 |

H1 y H2 se sostienen con el *bootstrap* por estación, por muy poco, pero **no con el *jackknife***. Valen para estos 9 sitios; no se puede afirmar que se extiendan a otros emplazamientos de la red. Con 9 estaciones, ninguna prueba por estación tiene mucha potencia: la de signos no puede dar p < 0,05 con 7 de 9. HGB − Ridge es la única diferencia que mantiene el IC por debajo de 0 con los tres métodos.

**E3. `best_match`: HGB-S0 entrenado solo con 2017–2019** (`results/e3_comparaciones.csv`). 2020–2025: 0,450 frente a 0,433 (+0,017 [+0,007; +0,027], equivalente por TOST ±0,05); 2026: +0,032 [+0,014; +0,052]. En la semana, +0,2 y +0,5 puntos (IC con 0). Si el cambio de modelo perjudicara, entrenar con el periodo homogéneo debería mejorar, y no lo hace. La prueba mezcla la homogeneidad con tener 5 veces menos datos.

**E4. Comprobaciones descriptivas:**

- **Ridge semanal** (E4.1): MAE semanal del 10,1 %, peor que el coeficiente mensual (9,0 %) y casi igual que la estación más cercana (10,4 %). HGB-S0 − Ridge: −2,1 puntos [−3,0; −1,3].
- **Temporada** (E4.2; `e4_2_temporada.csv`): de abril a septiembre, MAE semanal de HGB-S0 7,0 %, IDW 7,2 %, OM + AHC 7,8 %, estación más cercana 8,3 %, Open-Meteo crudo 12,4 % y media 6,2 % (1.348 semanas). En invierno (DEF), Open-Meteo crudo llega al 54 % y HGB-S0 al 12,0 %. En verano (JJA), la IDW iguala o mejora a HGB-S0 (6,6 frente a 6,8 %). 2026 sale mejor por el año, no por su calendario: reponderado con los meses de 2020–2025 da lo mismo (6,9 %), y 2020–2025 de enero a octubre da 7,5 %.
- **Sin altitud, por estación** (E4.3): quitar la altitud mejora 6 de 9 estaciones, pero empeora mucho IB08 (+0,136) e IB10 (+0,101), y eso decide el global (+0,026). Sin altitud, HGB-S0 gana a la IDW en 1 de 9 estaciones (p = 0,04 en contra) y a la estación más cercana en 4 de 9. La altitud ayuda sobre todo a identificar IB08 e IB10.
- **Peor finca** (E4.4; `e4_4_peor_finca.csv`): percentil 90 de |e| del riego anual por estación-año, franco-arenoso. HGB-S0: césped 16,5; almendro 14,9; olivo 26,3; viña 24,1; cítricos 24,6; tomate 15,4 %. Open-Meteo crudo: 24–52 %. Máximo de HGB-S0: 39,2 % (viña, IB05 2024). Mediana de HGB-S0: 2–8 %. El error típico es bajo, pero la cola es ancha y se concentra en pocas estación-años.
- **Descomposición del error semanal** (E4.5): HGB-S0 = sesgo de la estación 36,8 % + estación × temporada 12,3 % + residuo 50,9 % de la suma de cuadrados; IDW 51,9 / 7,9 / 40,2 %. Lo que HGB-S0 gana a la IDW en la semana viene del sesgo por estación; en el residuo, la IDW es algo mejor.
- **IC de la tabla del riego** (E4.6; `e4_6_ic_tabla3.csv`): HGB-S0 gana con IC < 0 a Open-Meteo crudo en los 6 cultivos, a la estación más cercana en 4 (no en viña ni tomate) y a la IDW en 3 (césped, almendro, cítricos). **Frente al coeficiente mensual, en ningún cultivo**, y la media empata con HGB-S0 en todos.
- **Comparador físico: PM con Open-Meteo y viento corregido** (E4.7): cociente mensual entre el viento SIAR y el de Open-Meteo a 10 m de las otras 8 estaciones, sin el 0,748. RMSE 0,463 mm/día, sesgo +0,128 (el 76 % menos que Open-Meteo crudo) y MAE semanal del 9,2 %. Frente a HGB-S0: +0,030 [−0,003; +0,064] diario y +1,3 [+0,2; +2,5] puntos semanal; empata con el coeficiente mensual. El sesgo que queda encaja con el rango diurno estrecho de la rejilla (4.1), que no se corrige.

**Salvedades.** Todo post hoc; 9 estaciones (el *bootstrap* de conglomerados es poco fiable con tan pocos grupos, por eso se dan los tres métodos); E3 mezcla homogeneidad y tamaño del entrenamiento; E4.7 usa la PM de `src/openmeteo_et0/pm.py` y el viento SIAR a 2 m (capítulo 2).

**Lectura para el informe.** Lo que cambia es el alcance, no los veredictos. Las ventajas de HGB-S0 sobre la corrección mensual y la estación más cercana son reales en estas 9 estaciones, pero no se pueden generalizar a otros sitios, y en el riego no se distinguen del coeficiente mensual. El diagnóstico del viento se confirma con un método que no usa el 0,748. El error útil para el regante es del 7 % semanal en la temporada de riego, y en el balance simulado el percentil 90 del error anual por estación-año es del 15–26 % según el cultivo (no es el peor caso ni el error semanal).

---

## 4.13 Estudio 08.1: robustez 2 para la comunicación (post hoc)

**Pregunta.** Responde a la revisión externa 2 (E9, E11, E12, E16–E20): ¿se sostienen H1 y H2 en 2026 con la estación como unidad? ¿Hay correcciones sin la red del día mejores que el coeficiente mensual? ¿Es estable el sesgo? ¿Cuánto gana HGB-S0 a una corrección física del viento?

**Criterio** (`config/thresholds_v8_1.json`, 2026-12-09). **Post hoc:** la lista de análisis y sus reglas de lectura se cerraron antes de ejecutar, pero sobre periodos ya vistos. Ningún veredicto prerregistrado cambia. Dos reglas del JSON cambian el texto: la 2 (mensaje central) y la 3 (limitación por el sesgo inestable). Cifras: `studies/08_1_robustez_2/results/`.

**E9. 2026 con IC por estación** (RMSE diario; `e9_2026_ic_por_estacion.csv`):

| A − B (2026) | Δ | IC bloques | IC *bootstrap* por estación | IC *jackknife* | Gana HGB | p signos |
|---|---|---|---|---|---|---|
| H1: HGB-S0 − OM + AHC | −0,064 | [−0,089; −0,039] | [−0,093; −0,029] | [−0,104; −0,024] | 8 de 9 | 0,04 |
| H2: HGB-S0 − estación más cercana | −0,083 | [−0,127; −0,036] | [−0,143; −0,031] | [−0,155; −0,011] | 8 de 9 | 0,04 |
| HGB-S0 − IDW | −0,017 | [−0,057; +0,024] | [−0,074; +0,023] | [−0,084; +0,049] | 3 de 9 | 0,51 |

En 2026, **H1 y H2 sí se sostienen con los tres IC por estación**. En 2020–2025 no lo hacían con el *jackknife* (4.12). En el MAE semanal de 2026, el *jackknife* llega a +0,1 puntos. MAE semanal de abril a septiembre (`e9_abr_sep_mae_ic.csv`): HGB-S0 7,0 % en 2020–2025, con IC de bloques [6,1; 8,0], por estación [5,5; 9,0] y *jackknife* [4,7; 9,3]; en 2026, 6,1 % [5,4; 6,9]. Resto de fuentes en 2026: IDW 6,3; media 5,3; OM + AHC 7,8; estación más cercana 7,4; Open-Meteo crudo 7,7 %.

**E11. Comparadores sin la red del día:**
- La IDW de los coeficientes mensuales de las vecinas da 0,497 mm/día, peor que el coeficiente medio (+0,014 [+0,008; +0,020]).
- La regresión mensual con término independiente da 0,481, igual que el coeficiente (−0,002).
- HGB-S0 les gana por 0,064 y 0,048, con IC por estación > 0, salvo la regresión de 2020–2025 con el *jackknife* (−0,003).
- En 2026: 0,493 y 0,503.

**E12. Estabilidad del sesgo (solo descriptivo).** El sesgo diario de HGB-S0 por año es +0,01, +0,05, +0,02, +0,01, +0,10 y +0,05 mm/día de 2020 a 2025, y **−0,07 en 2026** (cambio de signo; −0,12). En 7 de 9 estaciones hay algún salto de más de 0,1 mm/día entre años consecutivos. Ciclos del IFS (página oficial de cambios de ECMWF): 47r1 30-06-2020, 47r2 11-05-2021, 47r3 12-10-2021, 48r1 27-06-2023, 49r1 12-11-2024 y 50r1 12-05-2026. No se puede atribuir nada a los ciclos, y 2026 es solo enero–octubre. **Regla 3: limitación para el servicio, que tendría que recalibrar.**

**E16. Corrección física completa (PM con Open-Meteo y viento corregido):** RMSE 0,463 mm/día en 2020–2025 y 0,455 en 2026.

| HGB-S0 − físico | Δ | IC bloques | IC *bootstrap* por estación | IC *jackknife* | Gana HGB |
|---|---|---|---|---|---|
| RMSE diario 2020–2025 | −0,030 | [−0,064; +0,003] | [−0,105; +0,043] | [−0,128; +0,068] | 4 de 9 |
| RMSE diario 2026 | −0,016 | [−0,050; +0,019] | [−0,076; +0,044] | [−0,092; +0,060] | 4 de 9 |
| MAE semanal 2020–2025 (puntos) | −1,3 | [−2,5; −0,2] | [−4,1; +1,2] | [−4,5; +1,9] | 4 de 9 |

**Empatan con la estación como unidad.** La ventaja de HGB-S0 sale de IB08 (+0,21) e IB10 (+0,20). Frente al coeficiente mensual, el físico empata (−0,020 [−0,051; +0,007]). En el riego (franco-arenoso), el |e| medio del físico es: césped 10,3; almendro 9,3; olivo 11,3; viña 8,5; cítricos 11,8; tomate 7,9 %. Riega algo de más (sesgo +4,0 a +6,7 %), en línea con su sesgo diario de +0,128. HGB-S0 − físico va de −0,2 a −2,8 puntos. Solo es significativo por bloques en el césped (−2,5 [−4,9; −0,0]), y con el IC por estación incluye el 0 en los 6 cultivos. **Regla 2: «una corrección sencilla del sesgo, sobre todo del viento, consigue casi lo mismo que el modelo».**

**E17. Media − HGB-S0 por estación.** Se sostiene con todo. En 2020–2025, −0,056 (por estación [−0,081; −0,028]; *jackknife* [−0,090; −0,022]). En 2026, −0,052 ([−0,079; −0,019]; [−0,089; −0,014]). Gana en 8 de 9 estaciones en los dos periodos. En la semana, el IC por estación incluye el 0.

**E18. Ridge-S0.** En 2026, RMSE 0,491 y MAE semanal 8,3 %. HGB-S0 − Ridge −0,052 [−0,078; −0,023], pero con el IC por estación incluye el 0 ([−0,099; +0,003]). De abril a septiembre, Ridge da 8,1 % (2020–2025) y 7,2 % (2026).

**E19. *Skill* frente a la climatología semanal.** La climatología de una semana es 7 × la PM diaria media de esa semana ISO en 2004–2019. Con la de la propia estación, el error es del 11,6 %; con la de la estación más cercana, del 14,0 %. Frente a esta última, el *skill* es: HGB-S0 0,44, media 0,47, OM + AHC 0,36, IDW 0,35, físico 0,34 y estación más cercana 0,26. Open-Meteo crudo es peor que la climatología (−0,44; −0,75 frente a la de la propia estación).

**E20. Distancia a la estación de entrenamiento más cercana** (km): IB03 10,7; IB05 10,7; IB06 16,0; IB02 16,0; IB10 22,4; IB04 22,4; IB01 31,7; IB11 31,7; IB08 92,8. La figura 1 de la comunicación ordena las estaciones así.

**Lectura para el informe.** Cambian dos cosas del mensaje. Primero, una corrección física sencilla consigue casi lo mismo que HGB-S0; qué aprende el modelo no se deduce de esta comparación. Segundo, el sesgo no es estable, y un servicio tendría que vigilarlo (no se ha comprobado que recalibrar mejore). En 2026, H1 y H2 salen más sólidas que en 2020–2025.

---

## 4.14 Estudio 09: viento SiAR frente a AEMET y entorno regado

**Pregunta.** ¿El «viento doble» de Open-Meteo frente a SiAR es un error de Open-Meteo o de SiAR? ¿Explica el regadío del entorno el sesgo local? Responde a E10 y E14 de la revisión externa 2.

**Criterio** (`config/thresholds_v9.json`, congelado el 2026-12-09, antes de comparar el viento de AEMET y de calcular el SIGPAC).

**Datos:**
- **AEMET OpenData**, velocidad media diaria de 2004 a 2025, 9 pares SiAR–AEMET a 0,2–9,7 km (unos 47.600 días). La altura del anemómetro de AEMET es de 10 m según la ficha OMM/OSCAR en 4 estaciones, y por defecto en el resto; se pasa a 2 m con el factor 0,748.
- **SIGPAC de Baleares** (FOGAIBA, cartografía de agosto de 2026, CC BY-SA): fracción regada a 500 m, 1 km y 5 km.

**Resultados** (`studies/09_viento_entorno_baleares/results/`):

| Hipótesis | Resultado | Veredicto |
|---|---|---|
| H9.1 SiAR abrigada (mediana SiAR/AEMET < 0,85 e IC < 1) | **0,613** [0,567; 0,656]; *jackknife* por par [0,393; 0,833]; 8 de 9 pares < 1 (IB11, 1,07) | **Sí**, también con el *jackknife* |
| H9.2 Open-Meteo excesivo (mediana Open-Meteo/AEMET > 1,15 e IC > 1) | **1,310** [1,271; 1,355]; *jackknife* por par [0,867; 1,753]; 7 de 9 > 1 | **Sí** con el IC del JSON; **no** con el *jackknife* |

- **Regla 3: las dos cosas.** El viento medio a 2 m es de 1,25 m/s en SiAR, 2,16 en AEMET y 2,72 en Open-Meteo. Open-Meteo da 2,14 veces el viento de SiAR. En escala logarítmica, **el 64 % de la diferencia está en SiAR (mide poco) y el 36 % en Open-Meteo (da de más)**, con mucha variación entre pares.
- **Estaciones del año.** Open-Meteo/AEMET es de 1,70 en invierno, 1,54 en otoño, 1,27 en primavera y **1,05 en verano**. SiAR/AEMET va de 0,59 a 0,62.
- **Aeropuertos** (informativo). Open-Meteo/AEMET: 0,99 (Ibiza), 1,05 (Menorca) y 0,83 (Palma). SiAR/AEMET: 0,46, 0,26 y 0,39.
- **Deriva.** El viento de SiAR baja en 7 de 9 estaciones (Sen, p < 0,05; IB10 −4,5 %/año, IB08 −3,6, IB05 −2,0). Frente a su AEMET vecina, deriva más de un 2 %/año en IB10 (−4,9), IB08 (−2,9) e IB04 (−2,1): en esas tres, la referencia no es homogénea. Post hoc: IB08 e IB10 son las estaciones de las que sale la ventaja de HGB-S0 sobre el físico (4.13).
- **Entorno regado («efecto oasis»): sin apoyo.** La fracción regada no ordena ni el cociente de viento (ρ de Spearman −0,50, −0,48 y −0,30; p ≥ 0,17) ni el sesgo de HGB-S0 por estación (ρ de +0,20 a +0,33). IB08, la estación más abrigada (0,29), no tiene regadío alrededor. Con 9 puntos es ausencia de señal, no prueba de ausencia.
- **Cobertura.** De las 19.796 ha regadas, el 32 % está a menos de 5 km de una SiAR, el 71 % a menos de 10 km y el 95 % a menos de 20 km. En Menorca, el 27 % está a menos de 10 km.

**Salvedades.** La altura del anemómetro de AEMET no está verificada in situ. AEMET no es una verdad absoluta: hay cambios de emplazamiento, como B346X → B341X. El IC de bloques está estratificado por par y no recoge la variación entre pares; por eso se da el *jackknife* al lado.

**Lectura para el informe.** La referencia de todo el trabajo es la **ET0 agraria de SiAR**, cuyas estaciones miden menos viento que AEMET por causas no identificadas. Es la que usa el regante que sigue a SiAR, pero no tiene por qué ser la de un emplazamiento estándar FAO-56, y en tres estaciones deriva con el tiempo. **Pendiente del tutor:** el viento de SiAR toca una línea de trabajo del grupo. En la comunicación, el 09 va como apoyo de la interpretación, marcado para poder quitarlo.

---

## 4.15 Estudio 08.2: análisis pedidos por la revisión externa 3 (post hoc)

**Criterio:** `config/thresholds_v8_2.json` (2026-12-12), con las reglas de lectura fijadas antes de calcular. No cambia ninguna hipótesis.

- **E23, tabla 1a pareada.** El 01 y el 08.1 usan los mismos 19.251 días (mismo SHA256). RMSE diario de 2020–2025: ET0 nativa de Open-Meteo 0,752; PM con sus entradas 0,737; PM de SiAR con solo su viento 0,658; PM con el viento calibrado 0,463. Calibrar el viento baja el RMSE 0,27–0,29 mm/día con los tres tipos de IC y en las 9 estaciones. Calcular la PM con las entradas de la rejilla cambia poco: −0,015, y con la estación como unidad el IC incluye 0.
- **E22, C2 con la estación como unidad.** −0,069; *bootstrap* por estación [−0,104; −0,035], *jackknife* [−0,114; −0,024]. Gana en 8 de 9 estaciones (pierde en IB02 por +0,005). C2 se mantiene como confirmación.
- **E24, error semanal en mm.** De abril a septiembre, la media falla 1,9 mm/semana en 2020–2025 y 1,7 en 2026; HGB, 2,1 y 2,0; la IDW, 2,2 y 2,1; Open-Meteo sin corregir, 3,7 y 2,6. Es descriptivo (`e24_mae_semanal_mm.csv`).
- **E21, corte del día ±1 h.** No se midió: del producto `archive` faltan variables horarias. Queda como limitación.

Detalle: [`studies/08_2_revision_externa_3/README.md`](../../studies/08_2_revision_externa_3/README.md).

## 4.16 Estudio 08.3: análisis pedidos por la revisión externa 4 (post hoc)

**Criterio:** `config/thresholds_v8_3.json`. No cambia ninguna hipótesis ni ningún veredicto. Cambia una lectura: la de E25.

- **E25, mezclas sin aprendizaje automático.** La media de la IDW con el viento calibrado tiene +0,026 mm/día más de error que la media HGB + IDW en 2020–2025 y +0,022 en 2026. Con el coeficiente mensual, +0,027 y +0,026. Las dos quedan dentro de ±0,05 (IC 90 %) en los dos periodos. **Lectura:** la ventaja de la media viene de combinar una corrección del sesgo con la red, no de HGB en particular. Con IC 95 % por bloques la media con HGB gana en los cuatro casos; con *jackknife*, en ninguno. Sin IB08 ni IB10, la mezcla con el viento calibrado da lo mismo: −0,005 y 0,000.
- **E26, sensibilidad de C1 y C2.** Mantienen el signo y el IC 95 % por debajo de 0 en 14 de 14 variantes de 2026 y en 10 de 10 de 2020–2025: peso igual por estación, sin IB08, sin IB10 y dejando fuera un mes o un año. La estimación de C1 baja de 0,05 en 5 de las 14.
- **E27, diferencias pareadas en mm/semana** (abril a septiembre). Media − HGB: −0,23 (2020–2025) y −0,27 (2026). Media − IDW: −0,30 y −0,33. Con la estación como unidad, solo se sostiene frente a la IDW en 2026.
- **E28, sesgo por ventana.** En enero-octubre fue de +0,02 a +0,12 mm/día en 2020–2025 y de −0,07 en 2026: fuera del rango en el conjunto y en 6 de 9 estaciones.
- **E29, ET0 frente a lluvia** (césped, franco-arenoso, 48 estación-años). Error absoluto anual: 50 mm cambiando solo la ET0, 60 cambiando solo la lluvia y 63 cambiando las dos. El sesgo viene de la lluvia (−50 frente a +8 mm/año).
- **E31, detalles.** La comparación con EtPMon pasa a 67.690 estación-días de las nueve estaciones. Se documentan las 72 filas descartadas en 2026, las semanas perdidas, los seis estación-años excluidos del riego, la imputación (0,10 % de ET0) y la viña de IB05 en 2024 (+84 mm).

Detalle: [`studies/08_3_revision_externa_4/README.md`](../../studies/08_3_revision_externa_4/README.md).

## 4.17 Estudio 08.4: análisis pedidos por la revisión externa 5 (post hoc)

**Criterio:** `config/thresholds_v8_4.json`. No cambia ninguna hipótesis ni ningún veredicto. IC *jackknife* de estación salvo que se diga otra cosa.

- **E33, mezcla con Open-Meteo sin corregir.** RMSE diario de 0,502 mm/día en 2020–2025 y 0,468 en 2026.

  | Mezcla sin corregir − … (mm/día) | 2020–2025: Δ [IC 95 %] / por bloques | 2026: Δ [IC 95 %] / por bloques |
  |---|---|---|
  | Coeficiente mensual + IDW | +0,0979 [−0,0030; +0,1989] / [+0,0614; +0,1310] | +0,0545 [−0,0503; +0,1592] / [+0,0215; +0,0861] |
  | Viento calibrado + IDW | +0,0986 [+0,0312; +0,1660] / [+0,0738; +0,1208] | +0,0584 [−0,0326; +0,1493] / [+0,0299; +0,0860] |
  | IDW sola | +0,0672 [−0,0248; +0,1593] / [+0,0330; +0,0974] | +0,0113 [−0,0665; +0,0891] / [−0,0166; +0,0392] |
  | Media HGB + IDW | +0,1248 [+0,0168; +0,2327] / [+0,0852; +0,1618] | +0,0804 [−0,0228; +0,1837] / [+0,0436; +0,1156] |

  **Lectura:** sin diferencia concluyente con la estación como unidad. Con nueve estaciones no se demuestra que corregir antes de promediar sea necesario, ni que dé lo mismo. En 2020–2025 la mezcla sin corregir gana a las corregidas en IB02, IB03 e IB11, donde los sesgos de la IDW y de Open-Meteo se compensan.
- **E33, mezclas corregidas en la semana.** Viento calibrado menos coeficiente mensual: +0,17 puntos (IC 90 % [−0,9614; +1,2984]) en 2020–2025 y −0,26 ([−0,8504; +0,3325]) en 2026. Equivalentes entre sí con el margen de ±5 puntos, que es ancho.
- **E34, mismo peso por estación** (abril a septiembre, mm/semana). Media − HGB: −0,21 [−0,5871; +0,1637] y −0,29 [−0,7248; +0,1495]. Media − IDW: −0,31 [−0,7210; +0,1052] y −0,36 [−0,6839; −0,0347]. Ningún contraste cambia de signo ni de lado del 0.
- **E34, semanas válidas:** 2.719 de 2.808 en 2020–2025 y 353 de 378 en 2026. IB10 es la que más pierde en 2026 (13 de 42; 11 de 26 de abril a septiembre).
- **Sin hacer:** el balance de riego de las mezclas, la exposición de cada estación y las marcas de calidad.

Detalle: [`studies/08_4_revision_externa_5/README.md`](../../studies/08_4_revision_externa_5/README.md).

## Resumen de 4.7–4.14

| Estudio | Veredicto | Consecuencia |
|---|---|---|
| 03.5 | Media HGB-S0 + IDW confirmada en 2026 con interés práctico (C1 −0,052, C2 −0,069); necesita la red del día | Brazo principal en Andalucía; el servicio da la media si SIAR ha publicado y HGB-S0 si no |
| 03.4 / 03.4.1 | AgERA5 no sustituye a Open-Meteo (+0,083 / +0,086), tampoco con los mismos *inputs* | La diferencia es de la fuente |
| 03.4.2 | ERA5 horario del CDS equivalente por poco (+0,026); la ventaja de Open-Meteo es sobre todo el IFS | Primera vía con licencia comercial; confirmar en el 06 |
| 04 fase A | HGB por horizonte, 8,1 % de error semanal (exploratorio) | Fase B con capturas reales hasta noviembre de 2027 |
| 05 | B5.1 falla por 0,004 puntos (11 de 12); B5.2 y B5.3 fallan; la estación más cercana es la peor corrección | Corregir importa; elegir entre correcciones, poco; la lluvia pasa a mandar |
| 05.1 | La lluvia de Open-Meteo no se corrige con su histórico (cambio de régimen hacia 2017–2018); Kc dual no cambia la conclusión; ET0 semanal con HGB-S0: MAE 7,9 % | El servicio usa la lluvia de Open-Meteo con aviso y publica el error semanal |
| 08 (post hoc) | H1 y H2 no se sostienen con el *jackknife* por estación; `best_match` no perjudica (+0,017, equivalente); abril–septiembre 7,0 %; p90 de riego por finca 15–26 %; en el riego HGB-S0 no se distingue del coeficiente mensual; la PM con viento corregido quita el 76 % del sesgo | Las ventajas valen para estos 9 sitios, sin generalizar; se cuentan así en la comunicación 0.3 |
| 08.1 (post hoc) | En 2026, H1 y H2 se sostienen con los tres IC por estación; HGB-S0 empata con la PM con viento corregido por estación; media − HGB-S0 sólida por estación; el sesgo cambia de signo en 2026 | Mensaje central: una corrección sencilla del sesgo, sobre todo del viento, consigue casi lo mismo que el modelo; recalibrar el servicio |
| 09 | SiAR registra 0,61 veces el viento de AEMET y Open-Meteo 1,31: el 64 % de la diferencia está en SiAR; deriva en IB10, IB08 e IB04; el regadío del entorno no explica nada | La referencia es la ET0 agraria de SiAR, de viento bajo por causas no identificadas (pendiente del tutor) |
