# Lo que debe revisar el tutor

Para el informe técnico ([`informe_tecnico/`](informe_tecnico/README.md)) y el borrador de la comunicación al 41 Congreso Nacional de Riegos ([`articulo/comunicacion_riegos.md`](articulo/comunicacion_riegos.md)). Preparado el 2026-12-08 y actualizado el mismo día tras la revisión externa 1 ([`REVISION_EXTERNA_1.md`](REVISION_EXTERNA_1.md); la comunicación pasa al borrador 0.2, y al 0.3 con el estudio 08 y las decisiones E6–E7). Ordenado de lo que hay que decidir a lo que hay que comprobar. Las respuestas pueden ir aquí mismo con `>> TUTOR:`.

## 0. Lo que debe ver el tutor del borrador 0.6.1 (2026-12-12)

Antes de la revisión externa 3 y del envío del resumen (12 de marzo de 2027):

1. **Estudio 09 y limitaciones de E10 (viento SiAR, AEMET, deriva de sensores).** Mientras no lo vea, va en la comunicación como apoyo de la interpretación (3.6 y frases marcadas entre `<!-- 09 -->` y `<!-- /09 -->`), y se puede quitar sin rehacer el texto. El director decidió no analizarlas porque son la línea de tesis del grupo (A1–A3). Después se hizo el estudio 09 (SiAR/AEMET 0,61; Open-Meteo/AEMET 1,31; deriva en IB10, IB08 e IB04; sin relación con el regadío SIGPAC), y el 0.6 lo usa en 2.1, 3.1, 3.6, la discusión y las limitaciones. **¿Puede publicarse en la comunicación sin adelantarse a los trabajos del grupo? ¿Cómo hay que redactar la limitación?** El texto lo marca con [PENDIENTE tutor].
2. **Umbrales de las hipótesis de riego (B5).** Que Open-Meteo riegue de más en *todas* las combinaciones y que 5 puntos de e sean la menor diferencia relevante se fijaron como criterios prácticos. ¿Le parece defendible la justificación de 2.4?
3. **Shiri et al.** El revisor 2 citó «Shiri et al. (2013)», que no existe con ese año. El candidato es Shiri et al. (2014), *J. Hydrol.* 508, 1–11. ¿Es ese, o hay otro trabajo que conozca? Está fuera del texto hasta que se confirme.
4. **Paredes et al. (2018).** El director verificó un Paredes 2018 de las Azores (*Theor. Appl. Climatol.*). Pero la comunicación cita otro: Paredes, Martins, Pereira, Cadima y Pires (2018), *Agric. Water Manag.* 210, 340–353 (corrección del sesgo del ERA-Interim, doi:10.1016/j.agwat.2018.08.003), que es el que sostiene la frase. Confirmar.
5. **Coautoría y afiliación**, y los trabajos del grupo que haya que citar.
6. **Encuadre (E15, aceptado por Josep):** el mensaje central es ahora el sesgo de Open-Meteo y que una corrección sencilla, sobre todo del viento, consigue casi lo mismo que HGB.
7. **Conclusión principal tras la revisión externa 4 (borrador 0.8).** La conclusión 1 sigue la redacción del revisor: la confirmación en 2026 de la media HGB + IDW frente a sus dos componentes, con el MAE semanal en mm y la condición de tener el dato SiAR del día. El sesgo de Open-Meteo y la calibración del viento pasan a la conclusión 2, y los resultados negativos de riego, al resumen. Ya no hay regla de distancia. ¿Le parece bien este orden?
8. **Título y énfasis tras el 08.3 (borrador 0.9).** Las medias de la IDW con una corrección sencilla, sin aprendizaje automático, quedan a menos de 0,05 mm/día de la media con HGB. El título («su corrección con aprendizaje automático») sigue siendo correcto, pero el resultado principal ya no depende del aprendizaje automático. ¿Mantenerlo, o poner el énfasis en combinar una corrección del sesgo con la red? Lo deciden Josep y el tutor.
   **Decisión provisional de Josep (2026-12-17):** se mantienen de momento el título y el enfoque. Queda abierta la posibilidad de cambiarlos, a decidir con el tutor antes del resumen (12 mar 2027). Alternativa propuesta: «¿Qué ET0 usar en un punto sin estación? Open-Meteo corregido y la red SiAR en Baleares», con el énfasis en combinar una corrección del sesgo con la red. Si se cambia, hay que revisar el título, el resumen, el *abstract*, la conclusión 1 y la introducción.
   **Revisión externa 5 (2026-12-17):** el revisor prefiere el título alternativo, aunque considera defendible el actual. Con la auditoría estadística, la media con HGB no se distingue de las mezclas sin aprendizaje automático cuando la estación es la unidad.

## 1. Decisiones

1. **Autoría y afiliación.** Josep como primer autor; quién más firma. Josep no tiene afiliación institucional ahora: ¿cómo se firma (independiente, UIB a través del coautor, o el programa de doctorado si se matricula antes)?
2. **Dónde enviar.** Propuesta: comunicación al 41 Congreso Nacional de Riegos (resumen hasta el 12 de marzo de 2027, texto hasta el 21 de mayo; área 1, programación del riego, o área 3, inteligencia artificial y apoyo a la decisión). Después, un artículo de revista con Andalucía y Extremadura (estudios 06 y 07). ¿Está bien el orden? ¿Encaja con otros trabajos del grupo en preparación, para no solaparse ni competir?
3. **Originalidad.** Las actas del congreso se publican con identificador permanente. ¿Qué se reserva para la revista (la península) para que el artículo aporte datos nuevos?
4. **Informe técnico en Zenodo** (con DOI, para citarlo desde la comunicación): ¿se publica, con qué autoría y cuándo? Falta también la licencia del repositorio.
5. **Declaración de uso de IA.** Texto en el capítulo 0 del informe y en la comunicación. ¿Es suficiente para el congreso y para las revistas del área?

## 2. Puntos científicos que un revisor atacará

1. **Referencia calculada, no medida.** Toda la validación es contra la PM FAO-56 calculada con los sensores de la estación. ¿Hay acceso a datos de lisímetro del grupo para una validación, aunque sea parcial (línea L10)?
2. **La métrica principal se eligió después.** Los contrastes prerregistrados son de RMSE diario (03.2, 03.5) y de riego (05). El MAE semanal y sus IC se añadieron *post hoc* el 2026-12-08, a petición de Josep. El RMSE semanal era descriptivo planificado (05.1). **Tras la revisión externa, la comunicación 0.2 usa como principal el RMSE diario prerregistrado y presenta el MAE semanal como descriptivo** (condición obligatoria del revisor). ¿De acuerdo?
3. **Resultados en el borde del umbral práctico** (0,05 mm/día), que se informan tal cual:
   - 03.2: H1 se queda 0,0002 por debajo del umbral práctico (significativa pero pequeña, como dice el README del 03.2) y H2 lo supera por 0,001; los borradores 0.2 y 0.3 decían por error que H1 lo superaba (revisión externa 2). Sin IB01 (la estación que hace fallar a las redes neuronales), H2 baja a −0,032. **Sin la altitud como entrada**, HGB-S0 ya no gana a la estación más cercana (−0,025 [−0,057; +0,003]) y pierde frente a la IDW (+0,024 [+0,006; +0,042]) (03.3, `paired_ci.csv`).
   - 03.5: C1 lo pasa por 0,002; el interés práctico se apoya en C2.
   - 03.4.2: ERA5 es equivalente con 0,004 de margen, gracias sobre todo a IB11.
   - 05: B5.1 falla por 0,004 puntos (11 de 12 combinaciones).
4. **HGB-S0 empata con la IDW del día** en RMSE diario; en la semana le gana en 2020–2025 pero no en 2026. Su ventaja real está lejos de la red y en la previsión. ¿Está bien contado así?
5. **El mismo TEST (2020–2025) se ha mirado en todos los estudios** desde el 03.2, y no se corrige por multiplicidad (39 hipótesis en 10 estudios). Lo importante se confirmó en 2026 (03.5). ¿Basta?
6. **Pocas estaciones lejos de la red.** F2 tiene 3 particiones con 1–2 estaciones en las islas pequeñas. IB11 está en Formentera y se agrupa con Ibiza.
7. **Altura del anemómetro.** Se toma 2 m. El manual de la web SiAR lo dice para la red (sept. 2025, p. 70), pero las fichas de las estaciones no dan la altura (IB01, IB05, IB08 e IB11 consultadas): documentado, no verificado estación por estación. El diagnóstico del sesgo de Open-Meteo (estudio 01) depende de ello; el comparador físico del 08 (viento corregido con el cociente SiAR/Open-Meteo, sin el 0,748) lo confirma.
8. **Qué modelo hay detrás de Open-Meteo `best_match`.** Según su documentación, IFS a 9 km desde 2017 y ERA5 antes; no está verificado. La lluvia muestra un cambio de régimen hacia 2017–2018 (05.1). Si es así, el modelo se entrenó con una mezcla de fuentes.
9. **Entorno regado de las estaciones.** La rejilla no simula el riego; parte del sesgo de Open-Meteo puede deberse a ese contraste, y una parcela de secano podría tener otro. Es el terreno del grupo: ¿cómo citarlo y tratarlo?
10. **Balance hídrico simplificado.** Plena dotación (Ks = 1), eficiencia 1, Kc de FAO-56 sin ajuste local; la fracción de cobertura del almendro y la viña en el Kc dual, sin cita directa de FAO-56 (05.1, PR #46).
11. **Referencia de 2026.** Se construyó con `tools/build_reference_from_raw.py` sobre los datos de SIAR Sync, porque la cadena de Capitulo-1 acaba en 2025. Reproduce 2025 y 2020–2025 con diferencia máxima de 2,7·10⁻¹⁵ mm/día.

## 3. Cifras y textos que conviene corregir o aclarar

1. Las **78.232 filas** de la referencia que cita el plan incluyen 7.618 de tres estaciones inactivas (IB07, IB09, IB101); las 9 activas tienen 70.385 con PM válida (informe, capítulo 2).
2. El prototipo web dice que Open-Meteo sobreestima un «~19 %» citando el estudio 01; la cifra está en el 05.1 (sesgo de la suma semanal, +18,7 %). El 01 da el sesgo en mm/día (+0,542).
3. Los títulos del TFG y del TFM no aparecen en el informe (opcional).

## 4. Bibliografía

1. Las referencias marcadas con † en [`informe_tecnico/referencias.md`](informe_tecnico/referencias.md) están incompletas en los README o se completaron de memoria: hay que comprobar autores, títulos, páginas y DOI.
2. **Posicionamiento frente a la literatura.** El estudio de *Agronomy* 16(2), 253 (2026), en Turquía, corrige ERA5-Land con RF y XGBoost frente a la PM de 33 estaciones (RMSE 0,43 mm/día, con separación temporal). ¿Qué más hay sobre corrección de reanálisis o previsión para ET0 con validación espacial, y sobre productos tipo AgERA5 o ERA5-Land en España?
3. **Trabajos del grupo** que deberían citarse (representatividad de las estaciones, sesgo de los productos en rejilla en zonas regadas).
4. El revisor externo sugiere además Pelosi (2023), Ippolito et al. (2024), el preprint de Irlanda egusphere-2025-4221 y Peddinti (2026, AWM). Sin verificar.
5. **Umbrales del riego (B5.1–B5.3).** El revisor pregunta por qué B5.1 exigía «todas» las combinaciones y de dónde salen los 5 puntos. No está justificado por escrito.

## 5. Licencias

1. **SiAR:** uso con cita; el uso comercial no se menciona. Confirmar con el MAPA antes de cualquier servicio de pago.
2. **Open-Meteo:** datos CC BY 4.0, API gratuita no comercial. Los resultados se presentan como investigación.
3. **ERA5 (Copernicus):** CC BY 4.0, uso comercial con atribución; es la candidata para un servicio con licencia.

## 6. Comunicación: lo que falta

- Extensión, plantilla y forma de envío: en el tercer anuncio de AERYD (antes del 15 de enero de 2027). El borrador 0.2 es más largo que el 0.1 (más métodos, robustez y una tabla suplementaria), con una figura y tres tablas; se recortará cuando se sepa el límite.
- ~~Revisión simulada en un chat externo~~: hecha el 2026-12-08 ([`REVISION_EXTERNA_1.md`](REVISION_EXTERNA_1.md)). Quedan pendientes los análisis y cambios elevados al chat director (E1–E7).
- Inscripción de al menos un autor antes del 21 de mayo de 2027.
