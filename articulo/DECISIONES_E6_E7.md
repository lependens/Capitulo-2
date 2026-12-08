# Decisiones sobre E6 y E7 de la revisión externa 1 (2026-12-08)

Para el chat del artículo. E7 lo ha decidido Josep; E6, el chat director por encargo de Josep.

## E7: métrica principal

**Decisión de Josep:**
- **Cifra principal y contraste de hipótesis: el RMSE diario**, porque es lo prerregistrado en Baleares. Se cita siempre.
- **El error semanal acompaña siempre a las conclusiones** y a la lectura práctica, porque es la escala a la que se usa la ET0 para regar. Se presenta como descriptivo post hoc en Baleares, sin esconderlo ni darle categoría de prueba.

Cómo escribirlo:
- **En Métodos:** «la métrica prerregistrada es el RMSE diario; como el riego se programa por semanas, se informa además el error de la suma semanal (descriptivo, no prerregistrado en Baleares)».
- **En cada conclusión:** primero la cifra diaria con su IC; después, la semanal.
- **Apoyo bibliográfico verificado** para usar la escala acumulada o semanal:
  - Peddinti, S.R. (2026). *Lead-time and cumulative-error evaluation of NBM-derived reference evapotranspiration forecasts using CIMIS records in California*. Agricultural Water Management 337, 110857. doi:10.1016/j.agwat.2026.110857 (evalúa el error acumulado de la ETo).
  - Gao, R., Safeeq, M., Abatzoglou, J.T., Viers, J.H. (2026). *Multi-scale assessment of wavelet-guided deep learning for reference evapotranspiration forecasting to support vineyard water management*. Agricultural Water Management 338. doi:10.1016/j.agwat.2026.110892 (escala de varias semanas).
  - Práctica de asesoramiento en España: recomendaciones semanales de riego ajustadas con la semana previa (IFAPA, Sistema de Asesoramiento al Regante; IVIA). Citar el documento concreto que se use.
- **En los estudios posteriores** (07, 04 y 03.6) el error semanal sí está prerregistrado como métrica principal. La revista podrá darlo como titular.

## E6: bibliografía (verificada el 2026-12-08)

| Cita del revisor | Verificación | Referencia |
|---|---|---|
| Pelosi (2023) | Existe | Pelosi, A. (2023). Agricultural Water Management 289, 108556 (evaluación de CERRA como sustituto de los datos agrometeorológicos para la ETo). **Confirmar el título exacto** en el PDF antes de citar. Relacionado y muy pertinente: Pelosi, A., Chirico, G.B. (2021). *Regional assessment of daily reference evapotranspiration: can ground observations be replaced by blending ERA5-Land meteorological reanalysis and CM-SAF satellite-based radiation data?* Agric. Water Manag. 258, 107169. doi:10.1016/j.agwat.2021.107169 |
| Ippolito et al. (2024) | Existe | Ippolito, M., De Caro, D., Cannarozzo, M., Provenzano, G., Ciraolo, G. (2024). *Evaluation of daily crop reference evapotranspiration and sensitivity analysis of FAO Penman-Monteith equation using ERA5-Land reanalysis database in Sicily, Italy*. Agric. Water Manag. 295, 108732. doi:10.1016/j.agwat.2024.108732 |
| egusphere-2025-4221 | Existe (preprint, sin revisar por pares) | Muhammad, H., Finkele, K., Flattery, P., Jarmain, C., Lanigan, G., Sweeney, C. (2025). *An Adaptive Method to Estimate Evapotranspiration using Satellite and Reanalysis Products*. EGUsphere, doi:10.5194/egusphere-2025-4221. Citar como preprint |
| Peddinti (2026) | Existe | La de E7 arriba |

Además, del mismo grupo de la UPV (Júcar) y de Palermo: García-Prats et al. (2023), interpolación dinámica de la PM-ETo en el Júcar (Agric. Water Manag. 287), y el trabajo con AgERA5 y ERA5-Land en Sicilia y el Júcar (J. Hydrol. Reg. Stud., 2025). Conviene citarlos en la introducción.

## E6: umbrales de B5.1–B5.3 (estudio 05)

En `config/thresholds_v5.json` están fijados, pero **el porqué no se escribió antes**. Hay que decirlo así, sin inventar una justificación retrospectiva. Texto propuesto:

> «Los umbrales del balance se fijaron antes del análisis como criterios de práctica, no estadísticos: B5.1 exige que el exceso de riego con Open-Meteo sin corregir se cumpla en **todas** las combinaciones de cultivo y suelo, porque el mensaje que se quería sostener es general; 5 puntos de error de riego se eligieron como diferencia mínima con relevancia práctica, del orden de la variación que introducen la eficiencia de aplicación del riego (80–90 %; IFAPA) y la incertidumbre del coeficiente de cultivo. Son criterios exigentes y declarados; su justificación no se documentó en el momento.»

Si el tutor conoce una referencia de «diferencia de riego relevante», se añade.
