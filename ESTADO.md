# Estado del proyecto: dónde está cada cosa y quién la mueve

**Léelo primero si vuelves tras unos días.** Es la única página que dice qué está en marcha, quién lo lleva y a qué espera. Los resultados no están aquí: están en el README de cada estudio y, resumidos, en [`docs/IDEAS_Y_MEJORAS.md`](docs/IDEAS_Y_MEJORAS.md).

Última actualización: 2026-12-09 (chat del 08.1).

## En marcha y pendiente (por prioridad)

**Espera a:**
- **Josep:** datos, una decisión o abrir un chat.
- **Tiempo:** una descarga o una captura que tiene que acumular días.
- **Ejecución:** el chat ya tiene lo necesario.
- **Director:** hay que preparar el plan o los criterios.

| # | Qué | Para qué sirve | Chat a cargo | Espera a | Siguiente acción | Actualizado |
|---|---|---|---|---|---|---|
| 1 | [06 Andalucía y Extremadura](studies/06_andalucia_extremadura/README.md) | Saber si funciona fuera de Baleares y a qué distancia de una estación compensa el modelo | chat del 06 | **chat del 06**: la descarga de Open-Meteo **ha terminado** (2.856 de 2.856). Josep revisó Andalucía y Extremadura con SIAR Sync: si cambió algún crudo después de calcular la PM, recalcular la PM y volver a publicar la lista con su SHA256 **antes** de Kaggle | Lista publicada (127 incluidas, 40 de radio). Al acabar Open-Meteo: Kaggle (Josep sube los datos y lanza) e informe | 2026-12-09 |
| 2 | [07 Validación externa](studies/07_validacion_externa/README.md) | Saber si sirve en toda España sin reentrenar y si el error anunciado es fiable | chat del 07 | **tiempo** (ERA5 del CDS en marcha; Open-Meteo del 06: 1.873 trozos pendientes) y **Josep** (SARAH-3 **se omite**, decidido el 2026-12-07; crudos SIAR de CLM, MU y Galicia) | Fase 0 hecha: catálogo 41/38/4. Fase 0b (Open-Meteo) al acabar la del 06. **No calcular la PM de CLM, Murcia ni Galicia** | 2026-12-08 |
| 3 | Fuente con licencia: ERA5 (en el 06 y el 07) y archivo ECMWF propio (L26) | Poder poner anuncios o cobrar | director | **director** | Captura ECMWF a 0,1° funcionando. Correo a Open-Meteo **en reserva**: solo si ninguna fuente abierta iguala sus resultados (06, 07, L28) | 2026-12-08 |
| 4 | O1 latencia de SIAR → L25 error semanal operativo | Decidir qué se ofrece cada lunes (modelo o media) | servidor (automático); después, director | **tiempo** (sonda horaria desde el 1 dic; ~29 dic) | Al acabar, preparar L25 | 2026-12-02 |
| 5 | [04 Previsión, fase B](studies/04_prevision_et0/README.md) | Decir cuánto regar la semana que viene | chat del 04 | **Josep** (añadir la PM SIAR desde 2026-11) | Criterios v4 + adenda v4.1 congelados (PR #117, 2026-12-08). Modelos de la fase B entrenados (HGB por horizonte L = 0..7, `best_match` e IFS, hasta 2026-10-31, SHA256); seguimiento semanal descriptivo y `prevision04.acierto_semana` para la web listos; test desde el 2026-12-09, primera semana entera el 14 dic; veredicto el 2027-11-30 | 2026-12-08 |
| 6 | [Prototipo web Baleares](prototipo_web/README.md) (gratis, sin anuncios ni datos personales) | Probarlo de verdad: ET0 de la semana pasada y de esta semana (la del lunes y la actualizada cada día), lluvia, riego por cultivo y marcador «¿Cómo acertamos?» en las 9 estaciones; boletín en fase 2 | chat del prototipo | **tiempo** (primera semana con las tres versiones: 14–20 dic) y **Josep** (al apagar O1 ~29 dic: cron diario de `prototipo_web/servidor/README.md`) | Fase 1c publicada (PR #113): workflow diario 05:15 UTC, registro de emisiones, marcador con verdad de la sonda O1 (descriptivo; el veredicto es la fase B del 04). Revisar el 9 dic la primera emisión diaria con estaciones | 2026-12-08 |
| 3b | [05.2 Lluvia de una finca sin pluviómetro (Baleares)](studies/05_2_lluvia_sin_estacion/README.md) | Decir «cuánto ha llovido en tu finca» y completar el balance de riego | chat del 05.2 | **Josep**: autorizar la aplicación «NASA GESDISC DATA ARCHIVE» en el perfil de Earthdata y comprobar que `EARTHDATA_API_KEY` es un token EDL (IMERG da HTTP 401 con la clave actual) | Descargados con manifiesto: AEMET (44), OPERA 2020–2026 (53 puntos), EURADCLIM 2020–2023, Open-Meteo 2026; verdad SIAR 2026 exportada. Código del cálculo y reglas congelados (PR #130). Falta IMERG; nada comparado aún | 2026-12-08 |
| 4b | [03.6 Semana operativa (L25)](studies/03_6_semana_operativa/README.md) | Decidir si la semana pasada se da con la media (según cuándo publica SIAR) y a qué hora se calcula | chat del 03.6 (**abrir cuando cierre O1**, ~29 dic) | **tiempo** (O1) | Criterios congelados (`thresholds_v3_6.json`) | 2026-12-08 |
| 7 | [Artículo e informe técnico de Baleares](articulo/README.md) | Enseñarlo al tutor y publicarlo (41 Congreso Nacional de Riegos: resumen hasta el 12 mar 2027, texto hasta el 21 may; revista con la península) | chat del artículo | **Josep** (decidir E15, el nuevo título y encuadre; llevar E8–E20 al chat director) | Informe técnico completo; **comunicación en borrador 0.5** (2026-12-08) tras la revisión externa 2 (revisor nuevo y segunda ronda del revisor 1: revisión menor) (`articulo/REVISION_EXTERNA_2.md`): corregido el error de H1 (0,0002 por debajo del umbral), encuadre hacia el sesgo de Open-Meteo y la media con la IDW, y figura 1 rehecha. **E9, E11, E12 y E16–E20 hechos en el [08.1](studies/08_1_robustez_2/README.md) (2026-12-09): incorporar sus cifras (aviso en `claude/AVISO_08_1_PARA_ARTICULO.md` del proyecto); la regla 2 cambia el mensaje central (el comparador físico empata con HGB por estación) y la regla 3 añade «recalibrar» como limitación.** Pendiente: E8, E10, E13–E15, DOI de Zenodo (E5) y ajustar a la extensión del tercer anuncio (antes del 15 ene) | 2026-12-08 |
| 7c | Revisión externa 1: lo que decide Josep | Cerrar la comunicación (resumen hasta el 12 mar 2027; texto hasta el 21 may) | Josep y tutor | **Josep**: **E5** solo falta Zenodo (error de verificación al registrarse). **E7 decidido** (RMSE diario principal + semanal siempre en conclusiones) y **E6 resuelto** por el director: ver `articulo/DECISIONES_E6_E7.md`. **E1 hecho**: 2 m según el manual de la web SiAR; las fichas no dan la altura (`articulo/REVISION_EXTERNA_1.md`, sección 4) | — | 2026-12-08 |
| 7e | [09 Viento SiAR–AEMET y entorno regado (Baleares)](studies/09_viento_entorno_baleares/README.md) | Saber si el «viento doble» de Open-Meteo es error del producto o estaciones SiAR abrigadas; cobertura de la superficie regada | chat del 09 (**sin abrir**) | **Josep**: fusionar el PR de criterios y abrir el chat | Fase 0: inventario AEMET con viento, pares y SIGPAC | 2026-12-09 |
| 6b | [Boletín de los lunes](prototipo_web/BOLETIN.md) | Mandar cada lunes cuánto regar por parcela | chat del prototipo | **Josep** (cuenta de Brevo, remitente y secreto `BREVO_API_KEY`) | Política de privacidad, formulario y envío | 2026-12-08 |
| — | Capturas diarias: `daily_forecast`, `ecmwf_forecast`, `oficial_forecast` | Datos que no se pueden reconstruir (04 fase B, L26) | Actions (automático) | — | Revisar si un workflow falla | 2026-12-02 |

## Cerrado (detalle en cada estudio)

01, 02, 03.1, 03.1.2, 03.2, 03.3, 03.4, 03.4.1, 03.4.2, 03.5, 05, 05.1 [08](studies/08_robustez_comunicacion/README.md) (post hoc, 2026-12-08) y [08.1](studies/08_1_robustez_2/README.md) (post hoc, 2026-12-09; cifras de los dos avisadas al chat del artículo): ver la hoja de ruta del [README](README.md).

## Cómo se mantiene esta página

- **Cada chat actualiza su fila** al acabar una fase, en el mismo PR que la cierra: columnas «Espera a», «Siguiente acción» y «Actualizado». Si un estudio se cierra, su fila pasa a «Cerrado».
- **El chat director** añade filas para lo nuevo, reordena prioridades y comprueba en cada revisión que ninguna fila tiene más de 7 días sin tocar sin una explicación.
- Una fila es una línea. Lo que no quepa va al README del estudio.
