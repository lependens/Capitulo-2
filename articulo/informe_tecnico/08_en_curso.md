# 8. En curso y siguiente

Sin resultados: solo qué se está midiendo, con qué criterio y cuándo se sabrá. Estado a 2026-12-08 (`ESTADO.md`).

| Qué | Pregunta | Criterio | Estado y fecha |
|---|---|---|---|
| **O1** (del 03.5) | ¿A qué hora publica SIAR el dato del día, y lo corrige después? | Lectura fijada en `O1_DISENO.md`: si ≥ 90 % de los estación-días están completos a las 08:00 de d+1, la media puede dar «la ET0 de ayer» a primera hora | Sonda propia cada hora desde el 2026-12-01; necesita 28 días válidos (hacia el 29 de diciembre) |
| **03.6** Semana operativa | ¿La media con los datos que SIAR ha publicado el lunes a las 08 h gana a HGB-S0 en la semana? ¿A qué hora se calcula? | `thresholds_v3_6.json` (H36.1, H36.2), congelado el 2026-12-08 | Se ejecuta al cerrar O1 |
| **04, fase B** Previsión | ¿Gana el HGB por horizonte a la persistencia, a la ET0 prevista × AHC y a la previsión oficial, con capturas reales? | `thresholds_v4.json` y adenda 4.1, congelados antes de que existan los datos | Modelos entrenados (hasta el 2026-10-31); test desde el 2026-12-09; seguimiento semanal descriptivo; **veredicto el 2027-11-30** |
| **05.2** Lluvia sin pluviómetro | ¿Pluviómetros de AEMET, radar (OPERA, EURADCLIM) o satélite (IMERG) dan la lluvia de una parcela mejor que Open-Meteo o la red SIAR? | `thresholds_v5_2.json` y adenda 1 | Fase 0 hecha; descargas de radar y satélite pendientes de claves |
| **06** Andalucía y Extremadura | ¿A qué distancia de la red compensa el modelo? ¿Se replica la media? ¿Debe bajar el peso de la red con la distancia? ¿Ayudan el terreno y el entorno regado? ¿Se confirma ERA5? | `thresholds_v6.json` y 4 adendas, congelados antes de calcular ninguna PM de esas regiones | 127 estaciones incluidas; descarga de Open-Meteo en curso |
| **07** Validación externa | ¿Sirve el modelo peninsular sin reentrenar en Castilla-La Mancha y Murcia (Galicia, descriptiva)? ¿Es correcto el error que anunciaríamos? | `thresholds_v7.json`, congelado antes del 06; métrica principal: error semanal, margen de equivalencia del 5 % | Fase 0 hecha; espera al 06 |
| Prototipo web | Producto de prueba, gratuito, sin anuncios ni datos personales: ET0 de la semana pasada y prevista, lluvia y riego por cultivo | No es un estudio: publica los errores medidos en los estudios, no los recalcula | Fase 1c en marcha |

**Líneas abiertas sin estudio** (`docs/IDEAS_Y_MEJORAS.md`): lisímetro (L10), IFS histórico de ECMWF o Open-Meteo autoalojado como fuente con licencia, el peso de la red según la distancia (L21), el entorno regado (L22), y Baleares con entrenamiento ampliado a la península (L24).
