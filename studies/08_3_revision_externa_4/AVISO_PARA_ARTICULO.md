# Aviso del estudio 08.3 al chat del artículo (2026-12-16)

El estudio 08.3 (E25–E29 y E31 de la revisión externa 4, **post hoc**, criterios `config/thresholds_v8_3.json`) está en `main`. Informe: `studies/08_3_revision_externa_4/README.md`; cifras: `studies/08_3_revision_externa_4/results/`. **No cambia ninguna hipótesis ni ningún veredicto.** Del borrador 0.8 solo cambia una lectura (E25) y un recuento (70.861 pares PM–EtPMon, punto 4); lo demás se añade. Las frases entre comillas son propuestas.

## 1. Mezclas sencillas (E25): cambia el mensaje de la media

**Regla, literal:** las dos mezclas quedan dentro de ±0,05 mm/día de la media (TOST, IC 90 %) en los dos periodos → «la ventaja de la media viene de combinar una corrección del sesgo con la red, no de HGB en particular».

| Mezcla − media HGB + IDW (RMSE diario) | 2020–25: Δ, IC 90 % / IC 95 % | 2026: Δ, IC 90 % / IC 95 % |
|---|---|---|
| Física (viento calibrado) + IDW | +0,026, [+0,010; +0,042] / [+0,006; +0,046] | +0,022, [+0,006; +0,038] / [+0,002; +0,041] |
| Coeficiente mensual + IDW | +0,027, [+0,017; +0,036] / [+0,015; +0,038] | +0,026, [+0,013; +0,038] / [+0,010; +0,041] |

- **Sección 4, «¿Qué mejora al combinar?».** Se quita: *«No se ha comprobado si una media de la IDW con una corrección sencilla (…) daría lo mismo sin entrenar HGB, así que la conclusión se limita a la media frente a sus dos componentes.»* Entra: *«La ventaja viene de combinar una corrección del sesgo con la red, no de HGB en particular: la media de la IDW con el viento calibrado o con el coeficiente mensual queda a 0,02–0,03 mm/día de la media con HGB, dentro del margen de ±0,05 en los dos periodos (análisis post hoc). HGB añade esa diferencia, pequeña, que no se sostiene con la estación como unidad.»*
- **No hay que escribir que son iguales:** con IC 95 % por bloques la media gana en los cuatro casos; con *jackknife* no (los cuatro incluyen el 0). Y la equivalencia, con IC 90 % por *jackknife*, solo la cumple el coeficiente mensual + IDW en 2020–25.
- **Sección 3.2, párrafo «La media de HGB e IDW».** Añadir las cifras de la tabla y que las mezclas mejoran a la IDW sola (2026: −0,047 [−0,066; −0,029] y −0,043 [−0,065; −0,022]).
- **De dónde sale lo que añade HGB:** de IB08 e IB10, las mismas dos estaciones que le daban ventaja sobre la corrección física. Sin ellas, física + IDW da lo mismo que la media (−0,005 [−0,019; +0,008] y 0,000 [−0,013; +0,012]). Comprobación añadida, fuera de la regla.
- **Tabla S2, dos filas nuevas** (post hoc):

  | Fuente | RMSE 2020–25 | RMSE 2026 | MAE sem. 2020–25 | abr–sep 2020–25 | MAE sem. 2026 |
  |---|---|---|---|---|---|
  | Media viento calibrado + IDW | 0,403 | 0,410 | 8,6 % | 7,0 % | 6,7 % |
  | Media coeficiente mensual + IDW | 0,404 | 0,413 | 8,4 % | 6,9 % | 6,9 % |

- **Tabla 2.2:** una línea al pie con la definición (0,5 × corrección + 0,5 × IDW, sin la estación evaluada).
- **Resumen, *abstract* y conclusión 1.** Añadir: *«Una media de la IDW con una corrección sencilla, sin aprendizaje automático, queda a menos de 0,05 mm/día.»* El título («su corrección con aprendizaje automático») sigue siendo correcto, pero conviene revisar si el énfasis es el adecuado: lo deciden Josep y el tutor.

## 2. Sensibilidad de C1 y C2 (E26): aguantan

**Regla, literal:** en 2026, C1 y C2 mantienen el signo y el IC 95 % por debajo de 0 en **14 de 14** variantes; en 2020–2025, en 10 de 10; ninguna lo invierte.

- **Sección 3.2, párrafo de la media**, añadir: *«El resultado se mantiene con peso igual por estación (C1 −0,053 [−0,071; −0,034]; C2 −0,067 [−0,085; −0,044]), sin IB08, sin IB10, sin las dos (−0,064 [−0,084; −0,046] y −0,046 [−0,066; −0,028]) y dejando fuera cualquiera de los diez meses (C1 de −0,044 a −0,060; C2 de −0,059 a −0,076), siempre con el IC por debajo de 0.»*
- **Honestidad con el umbral:** la estimación de C1 baja de 0,05 en 5 de las 14 variantes y la de C2 en 1. Refuerza el «sin demostrar una mejora de al menos 0,05» que ya está.

## 3. Diferencias pareadas en mm (E27)

- **Sección 3.3** (o nota de la tabla 1), abril a septiembre, mm/semana, IC de bloques / *jackknife*:
  - Media − HGB: −0,23 [−0,39; −0,08] / [−0,60; +0,14] (2020–25); −0,27 [−0,51; −0,05] / [−0,71; +0,17] (2026).
  - Media − IDW: −0,30 [−0,48; −0,11] / [−0,71; +0,12] (2020–25); −0,33 [−0,51; −0,14] / [−0,64; −0,01] (2026).
- Frase: *«La media reduce el error semanal en 0,2–0,3 mm, cerca del 1 % de la ET0 de la semana; con la estación como unidad solo se sostiene frente a la IDW en 2026.»*

## 4. Detalles del riego y de las filas (E31)

- **Sección 2.1, EtPMon.** 70.861 incluye dos estaciones ya no activas (IB07 e IB101). Cambiar *«en 70.861 estación-días de 2004–2025»* por *«en 67.690 estación-días de las nueve estaciones, 2004–2025»*; RMSE 0,028 y sesgo −0,002 no cambian. Los 67.721 son los días con PM válida; 31 no tienen EtPMon comparable.
- **Sección 2.1, cohorte de 2026.** *«Se descartan 72 de 2.736 estación-días: en 70 falta solo la humedad máxima; 43 son de IB10.»* La causa no se ha comprobado.
- **Sección 2.4, semanas.** Se pierden 89 de 2.808 (3,2 %) en 2020–25 y 25 de 378 (6,6 %) en 2026; de abril a septiembre, 65 de 1.413 (4,6 %) y 22 de 234 (9,4 %), 11 de ellas en IB10.
- **Sección 2.4, riego.** Excluidos: IB02 2024 y 2025, IB04 2022, IB05 2022, IB08 2024 e IB10 2025; los seis pierden días entre abril y septiembre, y cuatro en junio–agosto (IB08 2024, 90 de 92). En los 48 válidos se imputa el 0,10 % de los días de ET0 y el 0,01 % de los de lluvia.
- **Sección 2.4, supuestos del balance.** Añadir la excepción: *«En el tomate, cada campaña (15 de abril a 6 de septiembre) empieza a capacidad de campo y no arrastra el balance anterior.»*
- **Sección 3.5, finca peor servida.** *«El peor caso es la viña en IB05 en 2024: +84 mm (300 frente a 216; 39,2 %), con un riego más (5 frente a 4), la víspera de 41 mm de lluvia.»* En suelo franco-arcilloso, el mismo caso da −27 mm (−9,6 %): el máximo depende de un riego discreto.

## 5. Sesgo de 2026 (E28)

**Regla, literal:** −0,071 queda fuera del rango de enero–octubre de 2020–2025 (+0,016 a +0,116) → **se mantiene «el sesgo cambió en 2026»**.

- **Sección 3.2, «Estabilidad del sesgo».** Cambiar *«2026 es además solo enero-octubre; falta comparar el sesgo en las mismas ventanas de enero-octubre de 2020–2025»* por *«En la misma ventana de enero-octubre, el sesgo fue de +0,02 a +0,12 mm/día en 2020–2025 y de −0,07 en 2026, fuera de ese rango en el conjunto y en 6 de las 9 estaciones.»*
- Discusión («El sesgo no es estable») y conclusión 5: sin cambios. Es un solo año; sigue sin atribuirse a nada.

## 6. ET0 frente a lluvia (E29)

Césped, franco-arenoso, 48 estación-años, frente a ET0 y lluvia de SiAR; IC de bloques:

| | Sesgo (mm/año) | Error absoluto (mm/año) | Error absoluto (%) |
|---|---|---|---|
| ET0 de HGB, lluvia de SiAR | +8 [−10; +25] | 50 [39; 61] | 7,8 [6,2; 9,7] |
| ET0 de SiAR, lluvia de Open-Meteo | −50 [−64; −35] | 60 [48; 71] | 9,4 [7,6; 11,3] |
| ET0 de HGB, lluvia de Open-Meteo | −46 [−64; −27] | 63 [50; 76] | 9,5 [7,6; 11,3] |

- **Sección 3.5, «Sensibilidad a la lluvia».** Se quita *«No se ha hecho la comparación cruzada (…), así que no se puede repartir el error entre ellas.»* Entra: *«En el césped, cambiar solo la ET0 da un error absoluto de 50 mm/año y cambiar solo la lluvia, de 60; con las dos, 63, porque en 33 de 48 estación-años van en sentidos opuestos. El sesgo viene de la lluvia (−50 mm/año, frente a +8 de la ET0).»*
- **No escribir que la lluvia pesa más que la ET0 en general:** en césped la diferencia es +10 mm [−8; +26]. Con IC de bloques pesa más en almendro, olivo y cítricos (franco-arenoso); con *jackknife*, en ninguno de los seis.
- **Sección 4, «¿Cuánto cambia el balance?».** Se puede añadir que, con la ET0 ya corregida, el sesgo que queda es el de la lluvia.

## 7. Secciones 2.5 y «Origen de cada cifra»

- **2.5:** añadir las mezclas, la sensibilidad de C1 y C2, el sesgo por ventana y la matriz ET0 × lluvia a la lista de análisis post hoc.
- **Origen:** E25 `e25_mezclas_ic.csv` y `e25_mezclas_metricas.csv`; E26 `e26_sensibilidad_c1_c2.csv`; E27 `e27_mm_pareados.csv`; E28 `e28_rango.csv`; E29 `e29_matriz_et0_lluvia.csv` y `e29_lluvia_frente_a_et0.csv`; E31 `e31_*.csv`.

## Qué no cambia

H1, H2, C1, C2 y B5.1–B5.3 con sus veredictos; las cifras de las tablas 1, 1a, 2, 3 y 4. Quedan fuera E30 (cronología) y E32 (Zenodo, licencia SIGPAC, línea 101 del README del 08.2).

Fuentes: SiAR (MAPA) y Open-Meteo.
