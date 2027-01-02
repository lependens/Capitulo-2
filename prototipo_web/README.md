# Prototipo web Baleares: «cuánto regar esta semana»

Estado: **FASE 1c EN MARCHA** (2026-12-08; fase 1 publicada el 2026-12-04). Sección [«Fase 1c»](#fase-1c-previsión-diaria-ajuste-a-mitad-de-semana-y-marcador). Plan aprobado por Josep el 2026-12-04; prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md). Cómo está hecha la fase 1: sección [«Fase 1: cómo está hecho»](#fase-1-cómo-está-hecho).

No es un estudio prerregistrado: es un **producto de prueba** que usa lo que ya está decidido. No se sacan conclusiones científicas de él. Los errores que publica son los medidos en los estudios (03.2, 05.1, 03.5); el prototipo no los recalcula.

## Qué hace

Una página web pública y gratuita, **sin anuncios, sin cookies, sin analítica y sin guardar datos personales**. El usuario pincha en el mapa o escribe sus coordenadas, elige cultivo y sistema de riego, y ve:

1. **ET0 de la semana pasada** en su punto, corregida con HGB-S0, con su error publicado (MAE de la suma semanal de la media HGB-S0 + IDW: 7,4 % en 2020–2025 y 6,1 % en 2026, 05.1).
2. **Lluvia de la semana pasada y de los días ya pasados de esta** con los pluviómetros SIAR + AEMET (Baleares, 05.2; Andalucía y Extremadura, 05.3; secciones «Lluvia SIAR + AEMET»).
3. **ET0 prevista para la semana que viene**, de dos formas:
   - la previsión de Open-Meteo pasada por HGB-S0, marcada como **experimental** hasta que el 04 la valide;
   - una referencia: el promedio de la semana pasada con la climatología (~14 % de error, prueba exploratoria del 2026-12-03).
4. **Necesidad de riego** de la semana: en mm y en litros por árbol o por m², según el cultivo (Kc de FAO-56, los mismos que el 05) y la eficiencia del sistema.
5. **Aviso:** Open-Meteo sin corregir sobreestima la ET0 un ~19 % en Baleares (01), y los riegos «inteligentes» que lo usan riegan de más.

**En la ubicación de una estación SIAR**, la página muestra los datos de la propia estación, citando a SIAR, y no el modelo.

**Fuera de Baleares** muestra «todavía no disponible» hasta que se cierren el 06 y el 07. También marca «fuera de dominio» si la altitud del punto queda fuera del rango de las estaciones de entrenamiento.

## Arquitectura (sin servidor expuesto)

| Pieza | Dónde | Qué hace |
|---|---|---|
| Modelo de servicio | `prototipo_web/modelo/` | HGB-S0 entrenado una vez con las 9 estaciones de Baleares (2004–2025, cohorte del 03.2) y los hiperparámetros del 03.2. Se guarda con versión de scikit-learn, SHA256 y ficha (inputs, rango de dominio, errores publicados) |
| Rejilla | `prototipo_web/datos/rejilla.csv` | Puntos de tierra de Baleares cada ~0,05° (~5 km), con altitud del DEM de Copernicus (el mismo del 06) y distancia a la estación SIAR más cercana |
| Descarga semanal | GitHub Actions, lunes por la mañana | Open-Meteo `forecast` con `past_days=7` y `forecast_days=7` para toda la rejilla. Los datos se guardan en el repo, así no se depende de Open-Meteo en el momento de la consulta |
| Cálculo semanal | el mismo workflow | Aplica el modelo, calcula ET0 pasada y prevista, lluvia y referencia climatológica. Escribe ficheros JSON pequeños en `prototipo_web/site/data/` |
| Página | GitHub Pages (`prototipo_web/site/`) | HTML + JS estático. El mapa usa Leaflet con teselas de OpenStreetMap, citadas. El balance por cultivo se calcula en el navegador |
| Servidor de casa (`iaserver`) | opcional | Copia de respaldo del mismo script por cron, **sin exponer nada a internet** (solo conexiones salientes). Fase 1b: aporta los datos SIAR de la semana para mostrar las estaciones y, cuando lo decidan O1 y L25, la media modelo + red cerca de las estaciones |

**Climatología de referencia:** semana ISO de 2004–2019 de la ET0 SIAR de la estación más cercana. Es provisional; si se quiere por punto, se usa el histórico corregido de la rejilla.

## Fases

| Fase | Contenido | Espera a |
|---|---|---|
| 1 | Modelo de servicio, rejilla, workflow semanal, página con ET0 pasada y prevista, lluvia y riego por cultivo | nada (la descarga de la rejilla es pequeña: unos 250 puntos, una llamada por punto a la semana) |
| 1b | Datos SIAR de la semana (servidor) en las estaciones; media modelo + red cerca de ellas | **decidido por el 03.6 (2-1-2027)**: ver «Fase 1b» |
| 2 | Boletín de los lunes por correo (ubicaciones y cultivo), con un servicio externo con doble opt-in, política de privacidad y baja con un clic. Los correos **no** se guardan en el servidor ni en el repo | Fase 1 funcionando |
| 3 | Lluvia del 05.2, previsión validada del 04, extensión a la península | 05.2, 04, 06, 07 |

## Fuentes y atribución (en el pie de la página)

- **SiAR**, Ministerio de Agricultura, Pesca y Alimentación: datos de las estaciones y referencia de entrenamiento.
- **Open-Meteo.com**, CC BY 4.0; API gratuita de uso no comercial. Por eso no hay anuncios ni cobro.
- **ECMWF** (modelo IFS que sirve Open-Meteo) y **Copernicus DEM** (altitud), con sus atribuciones.
- **OpenStreetMap** (mapa).
- FAO-56 (Kc).
- Proyecto ET0 (TFG/TFM de Josep).

## Lo que la página debe decir con honestidad

- El error es **semanal: 7,4 % (2020–2025) y 6,1 % (2026) en Baleares** (MAE de la suma semanal; sobre todo un sesgo propio de cada sitio, mayor lejos de las estaciones). Más allá de eso, lo que más se equivoca es la lluvia y el Kc.
- La previsión es experimental.
- Es una herramienta de apoyo, no sustituye al asesoramiento técnico.
- Fuera de Baleares no hay error conocido.

## Fase 1: cómo está hecho

| Pieza | Fichero | Notas |
|---|---|---|
| Modelo de servicio | [`modelo/entrenar.py`](modelo/entrenar.py) → `modelo/hgb_s0.joblib` + [`modelo/ficha.json`](modelo/ficha.json) | HGB-S0 con las 13 entradas S0 del 03.2 (su código, importado sin tocarlo), 9 estaciones, 67.721 días válidos de 2004–2025. Hiperparámetros: `learning_rate` 0,1 y `max_leaf_nodes` 31, los que eligió la selección LOSO del 03.2 en 10 de 12 particiones (IB03: 15 hojas; Mallorca informativo: 0,03 y 15); resto como en el 03.2 (500 iteraciones, sin parada temprana, `random_state` 0). scikit-learn 1.9.1 (la del 03.2), SHA256 en la ficha y comprobado antes de cada uso |
| Rejilla | [`rejilla.py`](rejilla.py) → [`datos/rejilla.csv`](datos/rejilla.csv) + manifiesto | Workflow `prototipo-web-rejilla`. Nodos múltiplos de 0,05°; tierra = polígonos de Natural Earth 1:10m y DEM > 0. 186 puntos: **104 dentro del dominio** (4–120 m), 76 por encima de 120 m (interior de Mallorca y Tramuntana) y 6 por debajo de 4 m |
| Semanal | [`semanal.py`](semanal.py) + workflow `prototipo-web` (lunes 05:15 UTC y a mano) | Descarga cruda en `datos/semanas/` con el manifiesto de las capturas; ficheros de la página en `site/data/` (`semana_<fecha>.json`, `ultimo.json`, `semanas.json`; ~95 kB por semana). Peso en la cuota de Open-Meteo: 186 llamadas ponderadas por semana |
| Página | [`site/`](site/) | Leaflet + OSM; balance en [`site/balance.js`](site/balance.js), probado con node en `tests/test_prototipo_web.py`; castellano y catalán |
| Respaldo en casa | [`servidor/README.md`](servidor/README.md) | Cron de solo lectura, sin puertos; solo descarga si GitHub no ha salido |

**Comprobación del modelo.** Aplicado a la cohorte del 03.2 da RMSE 0,285 mm/día frente a 0,433 publicado: mismo orden de magnitud, **mejor porque la cohorte está dentro del entrenamiento**. No es un error y no se publica; la página usa solo los errores de los estudios (lista en la ficha).

**Variables de `forecast` frente a `archive`.** Mismos nombres y unidades en las 5 diarias y las 2 horarias de S0 (`semanal.py` lo comprueba en cada descarga contra una respuesta de `archive` del repo y lo deja en el JSON de la semana; primera descarga: sin diferencias). Lo que sí cambia es el **modelo meteorológico** detrás: `archive` es reanálisis y `forecast` es `best_match` operativo (sus `past_days` son análisis y previsiones a corto plazo). El 03.5 midió ese cambio para el día pasado (O2: +0,023 mm/día con `historical_forecast`; 9,5 % semanal en 2026), y el 04 para la previsión (HGB-S0 transferido: 8,9 % semanal, exploratorio; peor en D+5–7). Son los errores que muestra la página.

**Decisiones del producto** (no estaban fijadas en el plan; son reglas sencillas y citables, no resultados):

1. **Semanas.** Con la fecha F de la ejecución, semana pasada = F−7…F−1 y próxima = F…F+6 (un lunes, semanas ISO).
2. **Referencia de la semana próxima** = para cada día, 0,5 × media diaria de la ET0 corregida de la semana pasada + 0,5 × climatología de su semana ISO. Climatología: media de `ET0_PM_FAO56_V1` (la referencia del proyecto, calculada con los datos SIAR) de la estación más cercana, 2004–2019, misma regla de objetivo válido que el 03.2.
3. **Lluvia efectiva:** la lluvia de un día cuenta si es ≥ 0,2 × ET0 de ese día; por debajo se evapora (FAO-56, cap. 8).
4. **Riego** con Kc del calendario del 05 (`thresholds_v5.json`, `balance.kc_series`) o de la fase que elija el usuario (desarrollo y final: media de los Kc de sus extremos). Semana pasada: neto = máx(0, ETc − lluvia efectiva). Semana próxima: neto = máx(0, ETc − sobrante), donde el sobrante es la lluvia efectiva de la semana pasada que excede su ETc, con tope en RAW = p × TAW (FAO-56 ec. 82–83; Zr, p y suelo del 05). Bruto = neto / eficiencia; 1 mm = 1 L/m².
5. **Eficiencias orientativas:** goteo 90 %, aspersión 75 %, superficie 60 % (FAO, *Irrigation Water Management*, Training manual 4, 1989), o la que ponga el usuario.
6. **Punto del usuario →** punto de rejilla más cercano (hasta 4,5 km; si no, «sin dato»); fuera de la caja de Baleares, «no disponible». A menos de 1 km de una estación SIAR, aviso con enlace a la web de SiAR (fase 1b: sus datos). El enlace es a la portada de SiAR: no hay una URL por estación comprobada.
7. **Sin cookies ni almacenamiento**: el idioma y el formulario no se guardan. Leaflet se carga de unpkg.com con SRI.

## Fase 1c: previsión diaria, ajuste a mitad de semana y marcador

Prompt: [`PROMPT_FASE_1C.md`](PROMPT_FASE_1C.md). Los números del marcador son **descriptivos**; el veredicto sobre la previsión lo da la fase B del 04 (`config/thresholds_v4.json`, congelado).

| Pieza | Fichero | Notas |
|---|---|---|
| Ejecución diaria | workflow `prototipo-web`, 05:15 UTC todos los días | Misma descarga (`past_days=7`, `forecast_days=7`) más un lote con las 9 estaciones SIAR en su posición y altitud: 195 llamadas ponderadas al día. Crudo en `datos/semanas/` (~200 kB al día comprimido) |
| Registro | [`registro.py`](registro.py) → `site/data/registro/AAAA-MM-DD.json` + `indice.json` | Una emisión por día y punto: `e` ET0 estimada HGB-S0 de los 7 días pasados, `oe` Open-Meteo cruda de esos días, `l` lluvia, `p` ET0 prevista × AHC de hoy a +6, `o` prevista cruda, `h` HGB-S0 sobre la previsión (no se muestra). ~52 kB. **Se escribe una vez y no se borra.** Rellenado hacia atrás con las descargas del 4 y el 7 de diciembre (sin estaciones: aún no se descargaban) |
| Esta semana | `semanal.py` (`ficha_punto`) | Lunes–domingo en curso. «Actualizada hoy»: días ya pasados con la estimación de la emisión de hoy + días que faltan con su previsión × AHC. «Previsión del lunes»: la emisión del lunes. Semana pasada (ISO): para cada día, la estimación de la emisión más reciente que lo cubre |
| Riego de la semana | [`site/balance.js`](site/balance.js) (`semanaEnCurso`) | Neto = ETc lunes–domingo − sobrante de la semana pasada (tope RAW) − lluvia efectiva de los días ya pasados. La lluvia prevista no se cuenta |
| Verdad | [`verdad.py`](verdad.py) | `EtPMon` de la **sonda O1** (`data/raw/siar_latencia/capturas/`), la última captura de cada estación y fecha civil. Los datos SIAR de Capitulo-1 no se usan: no se actualizan solos |
| Marcador | [`marcador.py`](marcador.py) → `site/data/marcador.json`; pestaña «¿Cómo acertamos?» | Solo en las 9 estaciones. Semana cerrada y con verdad de los 7 días. Métodos: (a) lunes, (b) miércoles, (c) viernes, (d) climatología, (e) como la semana pasada, (f) estimación HGB-S0 al acabar la semana. MAE de la suma semanal en mm y en % de la suma real media; acumulado y «ajuste a mitad de semana» con solo los pares que tienen las tres versiones |
| Estaciones en la página | `app.js` | A menos de 1 km de una estación, la semana pasada muestra la ET0 y la lluvia de SIAR (con su atribución) en vez del modelo, si SIAR tiene los 7 días |
| Puntos amarillos | `app.js` | Por encima de 120 m: el valor con «sin error conocido: el modelo no se ha probado a esta altitud» y sin cifra de error. Los de menos de 4 m (naranjas), igual: sin cifra de error |

Decisiones de esta fase:
1. **«Como la semana pasada» (e)** = la estimación HGB-S0 de la semana anterior que había el lunes (lo que el producto sabe al emitir), no el dato SIAR.
2. **Climatología (d)** = la misma referencia de la página: media de `PM_FAO56_V1` de la estación, 2004–2019, por semana ISO. La verdad es `EtPMon`; las dos son PM de SIAR con pequeñas diferencias de cálculo.
3. **Primera semana puntuable con las tres versiones**: del 14 al 20 de diciembre (el lunes 7 aún no había estaciones en la descarga). La del 7 al 13 tendrá miércoles, viernes, climatología y estimación final, pero no la del lunes.
4. **El cron de GitHub se retrasa** (el lunes 7 la ejecución de las 05:15 salió a las 16:54 UTC). La fecha de emisión es la del día local de la ejecución; si un día no sale, no hay emisión y ese método no se puntúa esa semana.

## Errores en la web: una sola métrica (2026-12-11)

Por encargo del chat director, todos los errores que muestra la web (y el boletín) son el **MAE de la suma semanal en %** (MAE / suma real media), la misma métrica del marcador «¿Cómo acertamos?» (`marcador.py`, `_resumen`).

| Cifra en la web | Valor | Origen |
|---|---|---|
| ET0 de la semana pasada (media HGB-S0 + IDW que sirve la web) | 7,4 % (2020–2025) y 6,1 % (2026) | 05.1: MAE de la suma semanal / ET0 media, media S0 |
| Previsión de la semana (× AHC) | ≈ 9 %, experimental | 04, exploratorio |
| Climatología | ≈ 12 % | prueba del director |
| Open-Meteo sin corregir | ~19 % por encima | 01 |

Antes la semana pasada decía «≈ 10 % (05.1)», que era el RMSE semanal de HGB-S0 solo. «Lo que debes saber» explica además que el error es sobre todo un sesgo propio de cada sitio, mayor lejos de las estaciones (Menorca), y que el sesgo cambió de signo en 2026 y se vigila en el marcador.

## Media con la IDW y marcador sin la propia estación (2026-12-11)

- **La web de Baleares sirve ahora la media del 05.1** en los días pasados: 0,5 × HGB-S0 + 0,5 × IDW (potencia 2, todas las estaciones con dato ese día) de la `EtPMon` SIAR de la sonda O1 (`idw.py`, `semanal.anadir_media_idw`). Si un día no hay ningún dato SIAR (p. ej. ayer, por la latencia), ese día queda HGB-S0 solo. Antes la web servía HGB-S0 solo, aunque los textos ya citaban el error de la media (7–8 %).
- **Registro:** `e` = la estimación servida (la media); nuevos `eH` (HGB-S0), `eI` (IDW) y, en las 9 estaciones, `eL` = 0,5 × HGB-S0 **entrenado sin esa estación** (`modelo/loso/`, 9 modelos con su SHA256 en `modelo/loso/ficha.json`, `modelo/entrenar_loso.py`) + 0,5 × IDW **sin esa estación**.
- **Marcador:** en las estaciones usa `eL` cuando la emisión lo tiene. La página lo avisa: «marcador sin la propia estación desde AAAA-MM-DD». Antes de esa fecha es optimista. La previsión × AHC usa un AHC con las 9 estaciones (efecto pequeño; no se ha separado).
- **Puntos amarillos (> 120 m):** «Aquí no tenemos estaciones para comprobarlo. En la península, el modelo sin altitud mantiene un error parecido hasta los ~1.000 m, pero en Baleares no lo hemos verificado», sin cifra de error.

## Fase 1b: reglas del estudio 03.6 (2027-01-02)

El [03.6](../studies/03_6_semana_operativa/README.md) midió con las latencias reales de SIAR (O1) cómo debe montarse la semana pasada. La web ya servía la media desde el 11-12 con las capturas del servidor; cambia esto:

- **Semana pasada:** media 0,5 × HGB-S0 + 0,5 × IDW de las estaciones que SIAR ya ha publicado (como hasta ahora). La emisión del lunes sale en la primera ejecución del día (cron 05:15 UTC: 06:15 en invierno, 07:15 en verano), después de las 06:00 que fija la regla. Sin cambios en el código.
- **Ayer (nuevo):** si al emitir hay menos del 50 % de las estaciones de Baleares con el dato de ayer, ayer queda HGB-S0 solo; la emisión de un día posterior lo sustituye por la media cuando llega el dato (`semanal.anadir_media_idw`, `AYER_MIN_FRAC_BALEARES`). Antes bastaba una estación. La península no cambia: la regla se midió solo en Baleares.
- **Revisiones (nuevo aviso):** cada emisión usa la última captura de SIAR, así que la semana ya se recalculaba sola. Si la semana pasada ha cambiado más de un 1 % desde la emisión del lunes (SIAR revisó o llegó un día que faltaba), la página lo dice: «Recalculada con datos del SiAR llegados después del lunes (el lunes dábamos X mm)» (`ficha_punto`, campo `et0_pasada_lunes`).
- **Fuente SIAR:** la sonda O1 del servidor (`data/raw/siar_latencia/capturas`), que sigue en marcha como captura diaria. **No hay que apagarla**: si se apaga, la web vuelve a HGB-S0 solo en todos los días.

## Península (experimental): decisiones del director (2026-12-12)

- **Media servida: 0,5 × M\* + 0,5 × IDW de la red SIAR** (sin J01). Es una **decisión de servicio del director**. La regla del 06.1 mantenía la media del 06 (HGB-S0 del 06 + IDW), pero esta vale lo mismo (8,6 % frente a 8,9 % de MAE semanal) y evita los fallos del HGB-S0 del 06 en altura. No contradice el 06.2: su regla 2 elige entre el mapa del sesgo y M\* como método **sin red**, y gana M\*; lo que se sirve aquí es otra cosa (M\* con la red).
- **Dominio:** verde dentro del rango de altitud de las 126 estaciones de entrenamiento (1–1.201 m); por encima de 800 m, con el error y la nota «comprobado con solo 7 estaciones»; amarillo, por encima de 1.201 m **y** a más de 100 km de cualquier estación (sin error conocido); naranja, por debajo de 1 m. Los nodos con DEM ≤ 0 que caen en tierra (costa, marismas) se quedan con altitud 0 y en naranja; los de agua, fuera.
- **Marcador:** en cada estación, el modelo entrenado **sin su grupo** (10 grupos, `modelo_peninsula/`) y la IDW sin la estación. El 06.2 comprobó que el modelo completo da 0,15 puntos de ventaja en las estaciones que ya vio.
- **Previsión:** Open-Meteo × AHC de la península (pool limpio, 2017–2019), experimental: 10,5 % de error semanal (06.4, fase A, 28-12). El texto es el de `contrato_v1/regiones.json`; si cambia allí, hay que cambiarlo en `app.js` (lo avisa un test).
- **Descarga diaria:** no se activa hasta que el chat del 07 confirme que ha acabado su descarga de Open-Meteo.

## Textos revisados (06_catalan, director 16-12)

Aplicadas en ES y CA las propuestas de `Capitulo-1/cierre_chatgpt/resultados/06_catalan.md`, por la prioridad del director:

- **Cifras exactas con su método:** «error absoluto medio de la ET0 semanal, en relación con la ET0 media: 7,4 % (2020–2025) y 6,1 % (2026), estudio 05.1» (MAE de la suma semanal de la media HGB-S0 + IDW). Previsión del lunes: 8,6 % (RAW_AHC, `best_match`, 04 fase A); media histórica: 12,5 % (CLIMA, 04 fase A). Ya no aparece «7–8 %» ni «≈ 9 %» ni «≈ 12 %».
- **Necesidad neta frente a agua a aplicar:** la cifra grande es el agua a aplicar (bruta, con la eficiencia); debajo, la necesidad neta del cultivo.
- **«Sin datos personales»** quitado de la cabecera: el pie explica que el alta del boletín envía a Brevo el correo y los datos indicados. Formulario y política incluyen el caudal del riego.
- **Leyenda de la versión ES:** el HTML estático ya tiene la leyenda con amarillo; los límites de altitud salen de los datos.
- **Marcador de la previsión con AHC sin la estación:** en los días de previsión, el marcador usa la previsión cruda (`o`, ya guardada en el registro) × el AHC mensual medio de las **otras 8** estaciones (`datos/ahc_sin_estacion.json`, `semanal.py ahc-sin`, misma función `lc.mean_coefs` del 03.2 sin la evaluada). Se aplica también a las emisiones pasadas, porque `o` está en todas. La web sigue sirviendo el AHC de las 9. Efecto el 16-12 (8 casos): miércoles 16,0 → 16,9 %, viernes 15,9 → 16,4 %.
- **Topónimos y mapa:** Santa Eulària des Riu, Calvià, s'Estany des Peix (los códigos IB01, IB10 e IB11 no cambian); título de pestaña, etiqueta del mapa, botones de zoom y marcadores traducidos; la política abre en el idioma activo.
- **Suelos (comprobado antes de cambiar):** la segunda opción usa en `config/thresholds_v5.json` la clase T19 *Silty clay loam* (155 mm/m), así que «Franco-arcilloso» era inexacto: ahora «Franco arcillo-limoso» / «Franc argilós llimós». Los valores no cambian.

## Península: cálculo diario (director 17-12)

El 07 confirma M\* a ciegas (MAE semanal: 9,7 % en Castilla-La Mancha y 8,6 % en Murcia, frente al 8,8 % de Andalucía y Extremadura). Decisión del director: modelo peninsular = M\*, con la media M\* + IDW cerca de la red. `semanal_peninsula.py` lo hace con las mismas piezas que Baleares:

- **Descarga** (`descargar`): Open-Meteo forecast de los 1.328 puntos de la rejilla y las 126 estaciones, en 30 lotes de 50 como máximo, con peso **1.454** al día (tope por ejecución: 1.700). Se descarga una sola vez al día, aunque el workflow corra cuatro veces. Lo crudo **no va al repo** (unos 240 KB comprimidos al día): se guarda 7 días como artefacto del workflow.
- **Cálculo** (`calcular`): M\* (SHA256 comprobado) sobre las entradas de S0 sin la altitud. En los días pasados, 0,5 × M\* + 0,5 × IDW de la `EtPMon` SIAR del día (capturas del servidor, sin J01). En las estaciones, además, el modelo sin su grupo KMeans y la IDW sin la estación (`eL`, para el marcador). Previsión = Open-Meteo × AHC mensual de la península. El registro se escribe una vez al día en `site/data/peninsula/registro/`. En la rejilla guarda solo lo que usa la página (`e`, `oe`, `l`, `p`, con 2 decimales): unos 250 KB al día.
- **Página** (`pagina`) y **marcador** (`marcador`): se rehacen en cada ejecución desde el registro y no van al repo. Climatología de cada estación: `datos/clima_peninsula.json` (media 2004–2019 de la PM del 06 por semana ISO).
- **Textos**: «experimental» en toda la península. Estimación: «error medio de la ET0 semanal ≈ 9 % (06.1), también lejos de las estaciones; confirmado a ciegas en otras regiones (07)». Por encima de 800 m y en los puntos `alto_cerca`, la nota de las 7 estaciones. Previsión: experimental, con el error de la fase A del 06.4. Media histórica: 13,5 % (la de la estación más cercana, con la vecina a 17 km de mediana) y, si el punto es una estación, 10,4 %; exploratorio (06.4, `INFORME_FASE_A.md`, revisión del director). El boletín sigue siendo solo de Baleares.
- **Marcador**: en los días de previsión usa el AHC de las 126 estaciones; la evaluada pesa 1/126. No se ha hecho un AHC sin la estación porque necesitaría el panel del 06, que no está en el workflow.
- **Activación**: los pasos de descarga y cálculo solo se ejecutan con la variable del repo `PENINSULA_ACTIVA = si`. Hay que crearla cuando el chat del 06.4 confirme su reparto de la cuota.

Cuota de Open-Meteo (todos los manifiestos del repo, peso ponderado por día UTC): varios días ya han pasado de 9.000. El 1, 2 y 3-12 pasaron de 10.000 (06 y datos/raw), y el 16-12 llegó a ~18.570 al solaparse el 07 (~11.600) con el arranque del 06.4 (~6.500). Con el 06.4 a ~6.500 al día, Baleares (~210) y la península (~1.454) sumarían ~8.200.

## Lluvia SIAR + AEMET en Baleares (Josep, 28-12)

La web de Baleares usa la fuente R4 del [05.2](../studies/05_2_lluvia_sin_estacion/README.md). Código: [`lluvia.py`](lluvia.py). La península tiene su propia sección, más abajo.

**Cálculo**, por punto y día ya pasado:
1. IDW de potencia 2 de los pluviómetros SIAR y AEMET con dato ese día, con las reglas del 05.2 («Ip» = 0, «Acum» = sin dato, día 07–07 asignado al día en que empieza).
2. Hasta que llega AEMET (3–4 días), solo SIAR. Cada ejecución recalcula la semana pasada y la actual.
3. Sin dato de SIAR ni de AEMET, Open-Meteo (la que guarda el registro, que no cambia).
4. En Menorca, los días sin ningún pluviómetro AEMET **de Menorca** y sin IB08, Open-Meteo.

**Datos**
- **SIAR:** las capturas de la sonda, sin peticiones nuevas. Un día vale si el registro es válido (con `EtPMon`), la misma regla que el resto de la web. Por eso no se usa la lluvia suelta de IB08 del 17-12 (2,98 mm), que viene en un registro roto con la radiación a 0.
- **AEMET:** OpenData, climatología diaria, 44 estaciones en dos peticiones al día (la API admite 25 estaciones por petición) de los últimos 14 días. Crudo, `manifest.csv` y SHA256 en `datos/aemet/`, unos 44 KB al día.
- **Clave:** solo en la cabecera `api_key` de la primera petición. No se siguen redirecciones, y los errores dan el código HTTP o el tipo de fallo, sin texto de la respuesta. Hay tests que buscan la clave en ficheros, manifiesto y mensajes.
- **Si algo falla,** la web se publica igual: usa la última descarga guardada de AEMET, o solo SIAR, o Open-Meteo.

**En pantalla y en el boletín:** qué fuente se ha usado cada día («SiAR + AEMET: 4 días · solo SiAR: 2 días»), «provisional» si algún día no tiene AEMET, y los errores semanales: 3,6 mm con SIAR + AEMET, 4,5 mm solo con SIAR y 5,8 mm con Open-Meteo.

**Comprobaciones** (`comprobar_lluvia.py`, también en los tests)
- Reproduce R4 en las 9 estaciones sin la propia ni los AEMET a menos de 2 km: MAE semanal de 3,621 mm en 2.727 semanas (publicado: 3,62). La diferencia diaria máxima es de 0,0005 mm, el redondeo de la tabla.
- Regla de Menorca: en IB08, sin AEMET ni su propia estación, Open-Meteo da 6,22 mm y la red SIAR sola 6,87.
- Informativo: con AEMET solo de lunes a jueves y SIAR el resto, lo que se ve un lunes, el error sería de unos 4,0 mm.
- Riego antes y después, con el cálculo del 27-12 (semana del 21-12, franco arenoso, goteo, 200 puntos). En la semana pasada la lluvia media de la rejilla pasa de 7,1 a 8,8 mm, y en los días pasados de la actual, de 7,4 a 12,8. El riego medio del césped baja de 0,40 a 0,08 mm y el de los cítricos, de 0,11 a 0,05. Por puntos, el cambio va de −4,7 a +1,5 mm. En almendro, viña y tomate no cambia: ya era 0. Es una semana de diciembre con poca demanda, así que dice poco del efecto en temporada; el del año entero está en el 05.2.

## Lluvia SIAR + AEMET en Andalucía y Extremadura (05.3, 2027-01-01)

Instrucciones: [`studies/05_3_lluvia_peninsula/AVISO_WEB.md`](../studies/05_3_lluvia_peninsula/AVISO_WEB.md). Mismo código que Baleares (`lluvia.py`), con estas diferencias:

- **50 km como máximo** del pluviómetro al punto. Sin ninguno a esa distancia, Open-Meteo.
- **AEMET:** 203 pluviómetros, 9 peticiones al día, crudo en `datos/aemet_peninsula/` (unos 110 KB al día). Se piden en un paso propio, después de guardar Baleares. Con dos grupos seguidos sin respuesta se para, para no agotar el tiempo.
- **SIAR:** las capturas del servidor. Desde este cambio `tools/siar_peninsula.py` guarda también las otras 15 estaciones activas de las 10 provincias (J01 entre ellas), **solo para la lluvia**: SIAR ya las devolvía en la misma respuesta. Cuentan además las de Murcia y Castilla-La Mancha que estén a 50 km o menos.
- **Murcia y Castilla-La Mancha siguen con Open-Meteo.**

**Control** (`comprobar_lluvia_peninsula.py`; un mes, en los tests): en las 126 estaciones y 314.496 días (2020-01 a 2026-10), la función de la web y `calculo.fuentes` dan lo mismo (diferencia máxima, 10⁻¹³ mm). Rehace los errores del estudio: 2,64 mm por semana con SIAR + AEMET, 2,95 solo con SIAR y 2,76 el lunes.

**Con la red que se capturaba hasta hoy** (sin esas 15 estaciones) el mismo cálculo da 2,68 mm; con ellas, 2,64.

**Sin AEMET** (Baleares y península): si no hay ningún día de AEMET en la semana pasada, la página dice que faltan sus datos y enseña el error de SIAR solo (`aviso_lluvia_siar`), y el índice de la v1 cambia `lluvia_pasada` a «Pluviómetros de SiAR (faltan los datos de AEMET)».

**Diferencia con el estudio:** el 05.3 quita los meses en que un pluviómetro marca 0 y sus vecinos 20 mm o más. La web no puede saberlo hasta que acaba el mes y no lo aplica.

## App de riego separada de la página informativa (Josep, 28-12)

> La app ya no está en este repo: se lleva en [lependens/mi-riego](https://github.com/lependens/mi-riego). Lo que sigue describe cómo era al trasladarla.

- **Página informativa** (`site/index.html`, `app.js`): mapa, tablas, marcador y alta del boletín. Es la portada. `detalle.html` solo redirige.
- **App** (`site/app/`): responde a «cuántos riegos y de cuántas horas» en cada parcela y sector, y lleva el cuaderno. Mismos datos semanales que la página.

| Fichero de `site/app/` | Qué hace |
|---|---|
| `sectores.js` | De la necesidad semanal (`balance.js`, sin cambios) a horas. Litros = mm a aplicar × marco (o superficie); horas = litros ÷ caudal ÷ riegos, redondeadas a 5 minutos (a 1 minuto por debajo de 30). Con menos de 1 mm dice «No hace falta regar». La lluvia que falta no se cuenta como cero |
| `cultivos.js` | Calendario de Kc (reproduce `balance.kc_series` del 05; hay test), doce cultivos más y ajuste por copa |
| `cuaderno.js` | Riegos, abonados y notas; CSV |
| `app.js`, `textos.js`, `app.css` | Pantallas y textos (ES y CA) |
| `sw.js`, `app.webmanifest` | Instalable y con apertura sin cobertura. **Al cambiar un `?v=` en `index.html`, cambiarlo también en `sw.js`** (hay test) |

Decisiones de cálculo, **no validadas en campo**:
1. **Copa.** Cítricos: Kc de la tabla 12 de FAO-56 para 20, 50 y 70 % de copa, interpolado. Almendro, olivo, frutales y aguacate: factor de la ecuación 98 relativo a la copa a la que se refiere la tabla (olivo 50 %; el resto, 70 %, supuesto), con Kc mínimo 0,15. La ecuación es para el Kc basal: usarla con el Kc único es una simplificación. La viña no se ajusta. Sin indicar la copa, se calcula como árbol adulto y se avisa. La reserva de agua del suelo no se reduce en árboles jóvenes.
2. **Riego hecho.** Se descuentan los mm brutos apuntados esta semana (caudal × tiempo ÷ superficie) y lo que falta se reparte en los días marcados que quedan. Si no se apunta nada, el plan es el de siempre. Lo regado la semana pasada no entra.
3. **Cultivos nuevos.** Fases, Kc, raíces (extremo inferior) y p de las tablas 11, 12 y 22. Los anuales necesitan fecha de siembra. Aguacate y alfalfa, Kc constante: FAO no da fases para el aguacate; en invierno pueden pasarse.
   Raíces de cítricos según la copa: 0,8, 1,1 y 1,2 m para 20, 50 y 70 % (tabla 22). Tablas 11 y 22 y Kc medio y final de la 12 contrastados con la web de la FAO el 28-12; el Kc inicial no se pudo leer allí (es una imagen).
4. **Cuaderno.** Registro personal, no el cuaderno oficial: sin fitosanitarios ni SIEX.

- **Guardado:** `localStorage` (`et0_parcelas_v1`, la misma clave que antes, y `et0_cuaderno_v1`). Sin cuentas: copia de seguridad en un archivo.
- **SIGPAC:** servicio público de consultas del FEGA (`sigpac-hubcloud.es/servicioconsultassigpac`), sin clave y con CORS abierto (comprobado el 28-12). Solo se llama si el usuario pulsa buscar. No está documentado como servicio con garantía: si falla, la parcela se sitúa en el mapa.
- **Foto aérea:** PNOA del IGN (CC BY 4.0). Tipografía Archivo (SIL OFL 1.1), servida desde la propia web.
- Marcos, goteros y caudales de partida: solo rellenan el formulario, no salen de ningún estudio.
- **Datos caducados:** si la última semana descargada acabó hace más de 7 días (móvil sin cobertura), la app no da ninguna cantidad.
- **Eficiencia escrita por el usuario:** solo vale entre 30 y 100 %; si no, se usa la habitual y se avisa.
- **Mala cobertura:** si la red no contesta en 4 s, `sw.js` abre la copia y la actualiza por detrás.

## Reparto con Mi riego (Josep, 28-12)

La app de riego es un proyecto aparte, [lependens/mi-riego](https://github.com/lependens/mi-riego), y **los dos repos son independientes: no hay que avisarse de los cambios**. Aquí siguen la investigación, la página informativa, el marcador, el boletín y los datos semanales.

- **Lo único que los une son los datos estables de `data/v1/`:** [`CONTRATO_DATOS.md`](CONTRATO_DATOS.md). Ese formato no cambia; solo se añade.
- **Todo lo demás se puede cambiar libremente:** `ultimo.json`, `balance.js`, la página y el boletín. La app lleva su propio cálculo.
- **Regiones y cifras de error:** en `contrato_v1/regiones.json`. La app las lee sola.
- **`site/app/` solo redirige** a https://lependens.github.io/mi-riego/ (PR #307, 28-12). No se borra: hay móviles con la app antigua instalada.

## Murcia y Castilla-La Mancha (preparadas el 28-12, SIN activar)

Encargo de Josep. Mismo modelo que Andalucía y Extremadura, sin reentrenar: **0,5 × M\* + 0,5 × IDW** (07 y 07.1). Código: `zonas/zonas.py` (ficha, rejilla, media histórica) y `semanal_zonas.py`, que usa el de `semanal_peninsula.py`. La salida de Andalucía y Extremadura es idéntica a la de antes.

| | Murcia | Castilla-La Mancha |
|---|---|---|
| Error de la ET0 semanal (MAE, 2020–2025, 07) | **8,2 %** | **9,0 %** |
| Rejilla de 0,1° | 117 puntos | 829 puntos |
| Estaciones SIAR activas | 29 | 39 (AB01, de baja) |
| Altitud comprobada | 6–693 m | 365–1.109 m |
| Puntos con error publicado | 89 | 718 (285 por encima de 800 m) |
| Open-Meteo, llamadas al día | 146 | 868 |

**Gasto:** 1.014 llamadas al día. Con Baleares (209), Andalucía y Extremadura (1.454) y la captura diaria (11), unas **2.690**, de las 9.000 que nos permitimos.

Decisiones:
1. **La IDW usa las estaciones de las cuatro regiones.** Así se midió en el 07 (decisión E2). Con solo las de la zona, el 8,2 % y el 9,0 % no corresponderían. Diferencia: aquí no entran J01 (regla del 06.1) ni las 4 de Galicia, a más de 350 km.
2. **Dominio:** las altitudes de las estaciones con las que se midió el error en cada zona. Por encima, `fuera_alto`, y por debajo, `fuera_bajo`, sin error conocido aunque haya una estación cerca.
3. **Por encima de 800 m, en Castilla-La Mancha el error fue del 13,7 %** con 5 estaciones (07.1, `metrics_altitud.csv`). La página enseña esa cifra en esos puntos, no el 9,0 %.
4. **Previsión y lluvia, sin error conocido.** La previsión es Open-Meteo × AHC mensual de Andalucía y Extremadura.
5. **Marcador:** M\* no ha visto estas estaciones, así que «sin la estación» es el propio M\* y la IDW sin ella.
6. **Media histórica:** PM del 07 recalculada con su `referencia.py` y Capitulo-1 `870f751`; recuentos idénticos a los publicados.

**Pasos con fechas (director, 29-12): [`ACTIVAR_MURCIA_CLM.md`](ACTIVAR_MURCIA_CLM.md).** Propuesto para el domingo 3-1, sin esperar al 10, bajando los topes de descarga. El solape de cajas ya está resuelto (PR #319 y Mi riego). Lo que sigue es el plan original.

**Para activarlas**, cuando acaben las descargas del 06.4, el 05.3 y el 10:
1. Captura SIAR en el servidor (`servidor/README.md`), al menos dos noches antes.
2. El director resuelve el solape de cajas de la v1 (abajo) y añade las entradas a `contrato_v1/regiones.json`.
3. Variable del repo `MURCIA_CLM_ACTIVA` = `si`, mejor un **domingo por la noche**: la descarga del lunes trae los 7 días anteriores y la semana pasada sale completa desde el primer día.

**Para el director, contrato v1**
- **Solape de cajas, sin resolver.** El contrato dice que si dos cajas se solapan gana la primera. 712 de los 829 puntos de Castilla-La Mancha y 68 de los 117 de Murcia caen en la caja de `peninsula`, y 225 de esa caen en la de Castilla-La Mancha: ningún orden sirve. Hace falta que la app busque el punto más cercano entre **todas** las regiones cuya caja lo contiene. Hasta que la app lo haga, no conviene añadir las entradas.
- Valores para las entradas:

| | `murcia` | `castilla_la_mancha` |
|---|---|---|
| `origen` | `murcia/ultimo.json` | `castilla_la_mancha/ultimo.json` |
| `bbox` (oeste, sur, este, norte) | −2,3; 37,3; −0,7; 38,8 | −5,4; 38,0; −0,9; 41,4 |
| `max_km` | 8 | 8 |
| `min_puntos` (de 146 y 868) | 140 | 850 |
| `dominios_con_error` | `dentro` | `dentro`; `sobre_800`, a decidir (13,7 %) |

## C. Valenciana y Aragón (preparadas el 2027-01-02, APAGADAS)

Estaciones, rejilla, cálculo, textos ES y CA y captura SIAR. La C. Valenciana ya lleva la cifra del estudio 10 (8,3 % semanal), su media histórica y el workflow (`CV_ACTIVA`, solo detrás de Murcia y CLM); la previsión y la lluvia, sin error conocido. Aragón sigue sin ninguna cifra porque no se ha medido (estudio 11). Datos, gasto y pasos para encender: [`ACTIVAR_CV_ARAGON.md`](ACTIVAR_CV_ARAGON.md).
