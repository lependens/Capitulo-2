# Decisiones sobre E8–E20 de la revisión externa 2 (2026-12-08)

Del chat director, para Josep y para el chat del artículo.

| Id | Decisión | Quién y cuándo |
|---|---|---|
| E9, E11, E16, E17, E18, E19, E20 | **Estudio 08.1** (post hoc declarado, lista cerrada en `config/thresholds_v8_1.json`) | Chat del 08.1, en cuanto se fusionen sus criterios |
| E12 | **Dentro del 08.1**, solo descriptivo (sesgo por año y estación con los ciclos del IFS marcados). Es barato y el revisor lo pide como contexto, no como prueba | Chat del 08.1 |
| E8 | **Para la revista.** En el 07 (aún sin PM): adenda 7.2 con bootstrap jerárquico y modelo mixto como sensibilidad. En el 06 (PM ya calculada; sin métricas todavía): post hoc declarado, ver abajo. En la comunicación, una frase: «con 9 estaciones la inferencia por estación es limitada (jackknife del 08)» | Adenda 7.2 (Josep fusiona); 06 (su chat) |
| E16, brazo físico en la península | **07: brazo principal nuevo**, PM con el viento corregido, con su hipótesis H7.4 (adenda 7.2, antes de la PM). **06: no se puede como adenda**, porque su PM ya está calculada. Se añade como **informativo post hoc declarado antes de ver ninguna métrica del 06**; al no tener parámetros que ajustar, el riesgo de sesgo es muy bajo, pero se etiqueta así | Josep avisa al chat del 06 (mensaje abajo) |
| E10 | **Limitación en el congreso; no se analiza.** Calidad del viento SiAR, deriva de sensores y pares SiAR–AEMET son justo la línea de la tesis del grupo (A1, A2, A3). Hacerlo aquí la duplicaría o se le adelantaría. Texto de limitación: «no se ha evaluado la calidad de los sensores SiAR (viento, radiación) ni su representatividad frente a estaciones AEMET; trabajos en curso del grupo lo abordan» (redactarlo con el tutor) | Chat del artículo, con el tutor |
| E14, día de SiAR | **Se resuelve con documentación**, sin análisis: el chat del artículo mira el manual de la Web API de SiAR («Formato de registro», registro diario) y cita qué intervalo horario cubre el registro diario. Si no lo dice, se pregunta al buzón del SiAR y, mientras tanto, se declara como supuesto | Chat del artículo |
| E14, SIGPAC | **Limitación.** Es la línea A2/R1 del tutor (fracción regada); no se hace aquí antes de hablar con él | Josep, en la reunión con el tutor |
| E15 | **Lo decide Josep.** Recomendación del director: **aceptar el título y el encuadre.** Es lo que dicen los datos: el resultado robusto es el sesgo de Open-Meteo (sobre todo el viento) y que cualquier corrección sensata lo arregla; HGB es una opción equivalente que no necesita la red del día. Es un mensaje más honesto y más útil para el regante | Josep |
| E13 | Verificada (tabla siguiente) | — |

## E13: bibliografía (verificada en la web el 2026-12-08)

| Cita | Resultado | Referencia correcta |
|---|---|---|
| Martí y Gasque (2010) | Existe | Martí, P., Gasque, M. (2010). *Ancillary data supply strategies for improvement of temperature-based ETo ANN models*. Agric. Water Manag. 97(7), 939–955 |
| Martí et al. (2010, JIDE) | Existe, **pero es una «Discussion»**, no un artículo | Martí, P., Gasque, M., Royuela, A. (2010). Discussion of «Forecasting weekly evapotranspiration with ARIMA and artificial neural network models». J. Irrig. Drain. Eng. 136(6), 440–444. **Mejor citar en su lugar** Martí, P., González-Altozano, P., Gasque, M. (2011). *Reference evapotranspiration estimation without local climatic data*. Irrig. Sci. 29(6), 479–495, doi:10.1007/s00271-010-0243-3 (ET0 solo con estaciones vecinas: muy pertinente) |
| Shiri et al. (2013) | **No encontrado con ese año.** El candidato más probable es Shiri, J., Sadraddini, A.A., Nazemi, A.H., Kisi, O., Landeras, G., Fakheri Fard, A., Martí, P. (2014). *Generalizability of Gene Expression Programming-based approaches for estimating daily reference evapotranspiration in coastal stations of Iran*. J. Hydrol. 508, 1–11 (en línea a finales de 2013) | Confirmar en el PDF del revisor o sustituir por esta |
| Paredes et al. (2018), DOI | Existe | Paredes, P., Fontes, J.C., Azevedo, E.B., Pereira, L.S. (2018). *Daily reference crop evapotranspiration in the humid environments of Azores islands using reduced data sets: accuracy of FAO-PM temperature and Hargreaves-Samani methods*. Theor. Appl. Climatol. 134, 595–611, doi:10.1007/s00704-017-2295-2. (Su artículo compañero: 134, 1115–1133, doi:10.1007/s00704-017-2329-9.) Si el revisor se refería a otro Paredes de 2018, confirmar |

## Mensaje para el chat del 06

> Antes de mirar ninguna métrica del 06, añade como informativo **post hoc declarado** (fecha de hoy, sin métricas vistas) el comparador físico: PM FAO-56 con las entradas de Open-Meteo y el viento multiplicado por el cociente medio mensual SIAR/Open-Meteo de las otras estaciones (2004-2019, LOSO), con la misma implementación que el E4.7 del 08. Compáralo con HGB_S0 (RMSE diario, error semanal, IC de bloques y jackknife por estación). Además, como sensibilidad de H6.1–H6.5: bootstrap jerárquico (estaciones y, dentro, años) y modelo mixto con la estación como efecto aleatorio. No cambia la regla de interpretación.
