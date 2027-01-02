# Revisión externa 5 de la comunicación (borrador 0.9): segunda ronda

La revisión la hizo ChatGPT el 2026-12-17, en el mismo chat que la revisión 4. Revisó el borrador 0.9, el informe técnico 0.3, la carta de respuesta y los README del 08.2 y del 08.3. El informe original está en Capitulo-1, `cierre_chatgpt/resultados/01b_revision_articulo_ronda_2.md`.

**Dictamen: revisión menor.** El revisor cambia la «revisión mayor» de la ronda anterior porque el 08.3 aportó los controles que faltaban. No pide experimentos nuevos para aceptar la comunicación. Lo que queda son correcciones de interpretación, método y trazabilidad.

**Qué se ha hecho:** borrador **1.0** de la comunicación e informe técnico **0.3.1**. Los cambios se aplicaron junto con la lección de la auditoría estadística del proyecto (`PENDIENTE_REVISION_5.md`). Todas las cifras nuevas se han tomado de ficheros del repositorio: `e25_mezclas_ic.csv`, `e25_mezclas_metricas.csv`, `e25_mezclas_sin_ib08_ib10.csv`, `e31_filas_2026.csv`, `e31_vina_IB05.csv`, `e17_media_ic_por_estacion.csv`, `config/thresholds_v5.json` y el código de `loso_common.py` y del 08.3.

## 1. Condiciones imprescindibles

| # | Condición | Estado | Qué se hizo |
|---|---|---|---|
| 1 | Separar C1/C2 del control exploratorio E25, dar el TOST por estación sin redondeo que decida y limitar a HGB el cambio de signo | **hecho** | El resumen, el *abstract*, 3.2, la discusión y la conclusión 1 presentan E25 como control exploratorio. TOST con IC 90 % *jackknife*: solo coeficiente mensual + IDW en 2020–2025 es equivalente, [+0,0040; +0,0497]; en los otros tres casos el extremo superior es +0,0712, +0,0552 y +0,0503. Con el *jackknife* de 2026, las mezclas frente a la IDW llegan a +0,0004 y +0,011. «Su sesgo cambió» pasa a «el sesgo de HGB cambió». El de la mezcla con viento sigue siendo positivo (+0,087 → +0,018). |
| 2 | Ajustar la cronología a lo que acredita el historial; corregir L114, 116, 188 y 297; poner en 2.4 el criterio del jueves y el denominador fijo | **hecho** | «Se generaron» pasa a «se incorporaron al historial», con lo que acredita y lo que no. «Único periodo no usado antes» pasa a «no usado para entrenar ni para fijar los criterios». IT 4.7 deja de decir «antes de exportar ni mirar ningún dato». IT 3.7.4 explica por qué al principio solo se veía un commit: la copia local era superficial. El apartado de IC en 2.5 está reescrito (punto 3 de la sección 3). L188 dice 8 de 9 en cada contraste y 7 de 9 en los dos a la vez. L297 usa la frase que propone el revisor. El jueves y el denominador fijo están en 2.3. |
| 3 | Quitar las atribuciones físicas no demostradas, también del informe técnico, y separar la PM recalculada de la ET0 nativa | **hecho** | Ya no se presentan como causa el «abrigo», el rango térmico ni que «lo que aprende el modelo es bajar el viento». Cambios en L65, 143, 278, 280, 291, 303 y 324, en IT 00 (resumen), 04b (L331, 361, 401), 05 (L24, 48, 72) y 07. El viento se da con su base: 0,737 → 0,463 (PM con entradas de Open-Meteo) y sesgo +0,521 → +0,128 (−75 %); 0,752 es la ET0 nativa. |
| 4 | Restaurar las definiciones de B5.1 y B5.2, dar el Kc del césped y explicar la interacción de E29; ceñirse a lo simulado | **hecho** | B5.1–B5.3 copian la regla de `thresholds_v5.json`. Césped: Kc constante 0,85 todo el año (también en la tabla S1). La interacción de 26 mm es la media de su valor absoluto por estación-año. Sesgo: −50 (lluvia), +8 (ET0) y −46 (las dos). «Riega de más/de menos» pasa a «necesidad neta simulada». Se aclara que las mezclas sencillas no se simularon en el balance. |
| 5 | Añadir el 08.3 a la ruta de reproducción, enlazar la tabla de C1/C2 por estación y los IC 90 % de E25, e identificar la versión | **hecho, salvo el DOI** | IT 3.7.1: comando del 08.3; su `run.py` deja todos los ficheros idénticos (comprobado el 2026-12-17). Tabla de ficheros: E25 con los IC 90 % sin redondear, y C1/C2 por estación en `e17_media_ic_por_estacion.csv` (08.1) y `e22_c2_por_estacion.csv` (08.2). «Datos y código» distingue la versión de Zenodo de diciembre, anterior al 08.2, del commit de envío. El DOI de envío queda [PENDIENTE] hasta que Josep cree la *release*. |

## 2. Resto de puntos de seguimiento

| Punto | Estado |
|---|---|
| IT 5.2, L48 (generaliza desde Menorca) | **hecho**: da los dos grupos de islas y no fija una regla |
| L297 (altitud como identificador «demostrado») | **hecho**: «puede actuar como identificador» en Baleares; en Andalucía y Extremadura sí lo hizo |
| «Solo sirve» (O3) | **hecho**: se limita a la sustitución probada (red del día anterior) |
| L114 (variabilidad entre años con 10 meses) y estratificación | **hecho**: en 2026 los bloques no recogen variación entre años; la bolsa es común y sin estratificar; el RMSE agrupa las filas antes de la raíz |
| L116 (la prueba de signos como tercer IC) | **hecho**: responde a otra pregunta |
| L226 («año algo más fácil») | **hecho**: se quita y se dan los cambios de la vecina (2,5 → 2,4) y del coeficiente (2,3 → 2,6). No se usa el 7,5 % frente al 6,9 % que propone el revisor, porque no está en el repositorio |
| L186 (Ridge «queda igual») | **hecho**: 0,484 frente a 0,483 |
| L52 (desglose de las 72 filas) | **hecho**: 70 sin humedad máxima, 1 sin temperatura mínima y 1 sin ningún dato; 43 de IB10 |
| L293 (vecina) | **hecho**: «entre las fuentes de la tabla 1» |
| Corchetes de L162 | **hecho**: se nombra cada tipo de IC y se añade una nota sobre el redondeo |
| Figura 1 «de las seis» | **hecho**, en la leyenda |
| Viña: un decimal más | **hecho**: +84,5 mm (300,0 frente a 215,6) |
| Pérdidas de semanas (IB10 11 de 26) | **hecho**: no se dan por aleatorias |
| Arrastre del balance en años excluidos | **hecho**: el balance es continuo y el almacenamiento pasa al año siguiente |
| IT 2.2, poblaciones de EtPMon | **hecho**: 70.861 (con IB07 e IB101), 67.690 y 67.721 |
| Moratiel en IT referencias | **hecho**: título, 13(6), 1401–1410 y DOI, verificados en la página de la revista |
| Índice del IT hasta 4.16 | **hecho** |
| Extensión peninsular (L305), comparabilidad del 06 y el 06.1 | **pendiente**: preferencia del revisor. Se revisa al recortar con el tercer anuncio y con la decisión del director sobre el 07 |
| Limpiar el documento de envío | **pendiente**: al preparar el envío; el inventario va al suplemento |
| Exposición de cada estación y lista de marcas excluyentes | **no hecho**: no está en el repositorio (E34) |

## 3. Lección de la auditoría estadística (director, 2026-12-17)

Aplicada en el borrador 1.0. El *jackknife* de estación con t pasa a ser la **referencia para generalizar a puntos sin estación**: en la simulación cubre el 94–96 %, frente al 60–65 % del IC por bloques. Los bloques describen la variación dentro de las 9 estaciones. Los veredictos prerregistrados se mantienen con el IC con el que se fijaron.

Consecuencias en el texto:
- H1 y H2 de 2020–2025 quedan abiertas con la estación como unidad.
- C1 y C2 se sostienen también por estación: [−0,089; −0,014] y [−0,114; −0,024].
- La confirmación de 2026 queda condicionada a un solo año.
- Las mezclas de E25 no se distinguen de la media con HGB.
- Se añade a «Limitaciones».

El revisor, en cambio, trata el *jackknife* como sensibilidad. Se sigue al director porque la auditoría lo apoya con una simulación de cobertura. El texto explica el motivo.

## 4. Preguntas del revisor

1. **IC 90 % por estación del coeficiente + IDW, sin redondear:** [+0,0040; +0,0497] en 2020–2025 y [+0,0016; +0,0503] en 2026, tal como están en `e25_mezclas_ic.csv`. El margen se aplicó a esos valores completos: equivalente en 2020–2025 y no en 2026.
2. **Bloques:** se remuestrean con reemplazo de una bolsa común, sin estratificar por estación (54 estación-año o 90 estación-mes). El RMSE de cada réplica agrupa todas las filas antes de la raíz (`paired_delta_ci`).
3. **Historial:** la primera respuesta usaba una copia local superficial del repositorio, con el historial cortado el 2026-12-08; la secuencia del 30 de noviembre sale de la API de GitHub. Solo hay registro de cuándo se incorporó cada cosa al repositorio, no del primer cruce local.
4. **Kc del césped e interacción:** Kc 0,85 constante todo el año. La interacción de 26 mm es la media por estación-año de |c − a − b|. Los años excluidos se simulan igual, con la misma ET0 para todas las fuentes en los días sin dato, y su almacenamiento pasa al año siguiente. R se corrige por el cambio de almacenamiento.
5. **Versión verificable:** el commit de `main` que cierre este borrador reproduce E25–E31 con `python studies/08_3_revision_externa_4/run.py` (IT 3.7.1). Los nueve contrastes por estación de C1 y C2 están en `e17_media_ic_por_estacion.csv` y `e22_c2_por_estacion.csv`. La versión de Zenodo que lo congele está pendiente de la *release*.

## 5. Lo deseable que no se ha hecho (para el director, opcional)

| Id | Qué | Por qué no |
|---|---|---|
| **E33** | Media de la IDW con Open-Meteo sin corregir, para separar cuánto aporta corregir antes de promediar. Contrastes semanales de las mezclas y su balance de riego | Cálculo nuevo. El revisor acepta la descripción sin él |
| **E34** | Resultado de temporada con el mismo peso por estación ante las pérdidas de IB10; semanas por estación en el texto; exposición de cada estación y marcas de calidad excluyentes | Cálculo o documentación nuevos. El recuento por estación ya está en `e31_semanas.csv` |

Ninguno condiciona la aceptación según el revisor.

**Actualización (2026-12-31):** el estudio 08.4 los resolvió y están en el borrador 1.1. E33, hecho salvo el balance de riego de las mezclas. E34, hecho salvo la exposición de cada estación y las marcas de calidad, que no están en el repositorio.

## 6. Título

El revisor prefiere la variante «¿Qué ET0 usar en un punto sin estación? Open-Meteo corregido y la red SiAR en Baleares», aunque considera defendible el actual. Lo decide Josep con el tutor (REVISION_TUTOR.md, punto 8).
