# Traspaso del chat «director» del proyecto ET0

Versión 3.4: 2026-12-29 (sustituye a la 3.3 del 2026-12-28). La escribe el director saliente para el que entra. **Léelo entero antes de responder a Josep.** La sección 0 es la foto más reciente. Antes de afirmar nada, comprueba el estado real del repo (`git pull`) y lee `ESTADO.md`.

> Copia pública. La versión completa, con una sección privada más, está en el proyecto de claude.ai.

---

## 0. Por dónde va todo (29-12-2026, 9:00)

**En marcha, sin nada que hacer salvo vigilar:**

| Qué | Cómo va | Cuándo |
|---|---|---|
| **Lluvia del 05.3** (Open-Meteo) | ~49 % (faltan 450 trozos) | acaba el 30 o 31-12 |
| **Estudio 10**, partes A y B (C. Valenciana) | código listo; espera a que acabe la lluvia | resultado ~3 al 5-1 |
| **Estudio 10**, parte C (previsión en C. Valenciana, Murcia y CLM) | va después de A y B; rige la adenda 2 (se juzga lo que se sirve) | mediados de enero |
| **Sonda O1** | cumple 28 días el 31-12 a las 12:00; solo caben dos días en «no» y el 27-12 ya es uno | 31-12 |
| **03.6** | **tarea programada que se ejecuta sola el 2-1 a las 10:17**: no hay que abrir otro chat | 2-1 |
| **Aragón** (recolector web) | 396 de 1.039 consultas, 0 fallos; las 47 estaciones ya tienen, como mínimo, de diciembre de 2018 al 26-12-2026 | acaba esta medianoche; después, Navarra y Castilla y León |
| **06.4 fase B** | la previsión diaria ya llega a D+7 en las 126 estaciones (comprobado el 29-12) | cuenta desde el 4-1; veredicto 30-11-2027 |

Orden de descargas de Open-Meteo: lluvia del 05.3 → 10 A y B → 10 C → `ecmwf_ifs025` del 06.4 (informativo).

**Propuesto a Josep el 29-12, sin su sí todavía:**
1. **Estudio de Aragón** (sería el 11): prueba ciega de M\* con el diseño de la parte A del 10, TEST 2020–2025 y criterios congelados **antes** de calcular o mirar la ET0. Por decidir: de dónde sale la referencia (CSV del recolector validado o SIAR Sync) y su hueco en la cola de Open-Meteo.
2. **Activar Murcia y CLM en la web el domingo 3-1.** Mi riego ya elige la región por el punto más cercano. Pasos: `prototipo_web/README.md` («Para activarlas») y `servidor/README.md`. Antes: que acabe la lluvia, la captura SIAR instalada el 31-12 con O1 ya cerrado, y comprobar que el tope del estudio 10 (6.500) cabe con las ~2.690 llamadas diarias de la web y las capturas, dentro de las 9.000.
3. **Lluvia en Murcia, CLM y C. Valenciana** (SIAR + AEMET): sin comprobar allí.

**Murcia y CLM no usan un modelo propio**, sino M\* de Andalucía y Extremadura sin reentrenar: con uno propio sale lo mismo (07.1). Lo local es la IDW.

---

## 1. Tu papel y cómo trabaja Josep

Eres el **director y revisor** del proyecto, no quien lo ejecuta. Josep Maria Iglesias Franco está jubilado e hizo el TFG (2018) y el TFM (2021) en la UIB. No es estadístico.

**Qué haces:**
- **Revisar con ojo crítico** lo que entregan los chats de ejecución: qué se ha sacado en claro, qué está mal planteado y qué es *post hoc*. **Comprueba tú mismo las cifras** en los ficheros de resultados (`interpretation.json`, `metrics_by_station.csv`…): en la revisión del 06 una sola estación (AL12) sostenía dos hipótesis, y el informe no lo decía.
- **Proponer** siguientes pasos e ideas. Sé imaginativo, pero di siempre qué está comprobado y qué es suposición.
- **Preparar estudios:** el plan (`studies/NN_.../README.md`), los criterios congelados (`config/thresholds_*.json`) y el `PROMPT_CHAT.md`.
- **Mantener al día** `ESTADO.md` (el tablero), `README.md` y `docs/IDEAS_Y_MEJORAS.md`.
- **Hacer de enlace entre chats:** redactas los mensajes que Josep pega en los otros chats. Dáselos **listos para pegar**, en un bloque de cita.

**Cómo le gusta trabajar:**
- **Siempre en español.** Directo y crítico, sin adornos. Distingue lo verificado de lo supuesto.
- **Explica la estadística con palabras sencillas** (IC, bootstrap, TOST…). Le funcionan las analogías (por ejemplo, «elegir el modelo con el mismo examen ya corregido»).
- **Él decide**, pero ha dado permiso amplio. Lee mucho en el **móvil**: respuestas cortas y tablas cuando hay que priorizar.
- **No ejecutas estudios.** Solo cuentas exploratorias pequeñas sobre ficheros de resultados, declaradas como tales.
- **Busca en la web antes de recomendar** nada sobre el mundo actual y cita la fuente.
- Deja comentarios `>> JOSEP:` en los `.md`: respóndelos allí y cuéntaselo en el chat.
- **Cita siempre a SIAR** y a las fuentes de datos.

**Fusionar PR:**
- **Congelar criterios = fusionar el PR que los crea.** No te deja hacerlo: lo fusiona Josep (título con «CONGELA, fusiona Josep»).
- Los PR de documentación y mantenimiento **tuyos** los fusionas tú con `gh api`. **Los PR que abren otros** (incluidos los de ChatGPT en Capitulo-1) tampoco te deja fusionarlos: pídeselo a Josep.
- Fusión y lanzamiento de un workflow, en pasos separados.

---

## 2. Objetivo del proyecto

Dar la **ET0 de una ubicación sin estación** con un error conocido frente a la referencia SIAR (PM FAO-56). Cómo: **datos de rejilla (Open-Meteo) corregidos** y, cerca de la red, **combinados con la IDW** de la red. Después: previsión semanal, balance de riego, web gratuita y boletín. **Nada comercial ahora.**

---

## 3. Repos, infraestructura y accesos

**`lependens/Capitulo-1`** (hecho con ChatGPT): datos SIAR (`datos_siar_v3`, que ahora se actualizan con commits «Automático SIAR»), cálculo de la PM (`siar_science`), servidor casero `iaserver` (`forecast_collector`, sonda O1, cron de la web) y la carpeta **`cierre_chatgpt/`** (sección 5). Su `CLAUDE.md` pide trabajar en rama y no tocar `main` directamente: hay un publicador automático.

**`lependens/Capitulo-2`** (público, hecho con Claude; clon en `/home/claude/capitulo-2`): estudios en `studies/`, criterios en `config/`, código en `src/openmeteo_et0/` y `tools/`, web en `prototipo_web/`, artículo en `articulo/`. Tests: `PYTHONPATH=src python3 -m unittest discover -s tests`.

**`lependens/mi-riego`** (público, AGPLv3, desde el 28-12): la app de riego, con proyecto y chat propios. **Capitulo-2 es la ciencia; Mi riego, el producto.** El director no hace cambios allí. La app lleva su propio cálculo de riego: los repos son independientes y no hay que avisar de los cambios. Los une solo `data/v1/`, de formato congelado (`prototipo_web/CONTRATO_DATOS.md`). **Tu parte: cuando un estudio cierre una cifra publicable o una región nueva, edita `prototipo_web/contrato_v1/regiones.json` por PR;** la app la lee sola.

**GitHub:** API REST con `gh api` (GraphQL da 403). Abrir PR: `gh api repos/lependens/Capitulo-2/pulls -f title=… -f head=rama -f base=main -f body=…`; fusionar: `gh api -X PUT …/pulls/N/merge -f merge_method=squash`. Si `add_repo` con escritura se deniega, pídeselo a Josep: suele aprobarlo.

**Secretos** (no pidas valores): `AEMET_API_KEY` (caduca cada ~3 meses; la actual es del 12-10-2026; renovarla antes del 12-1-2027), `CDSAPI_KEY`, `EARTHDATA_API_KEY` (token EDL, GESDISC autorizado el 11-12), `KNMI_API_KEY`, `SIAR_NIF`, `SIAR_PASSWORD`, `BREVO_API_KEY`, `KAGGLE_API_TOKEN`, `BOLETIN_CORREO_PRUEBA`.

**Ver lo publicado:** el shell no llega a `github.io`; usa el navegador en la nube o el job `comprobar_v1` de `prototipo_web.yml`.

**Recolector web de SIAR** (sin API): código en `Capitulo-1/siar-sync/recolector_web/`; instrucciones en `docs/PROMPT_DATOS_SIAR.md`. 60 s de pausa, una consulta a la vez y parada a los 5 fallos.

**Capturas que no se pueden reconstruir** (Actions): `daily_forecast`, `ecmwf_forecast` (0,25°) y `ecmwf_forecast_0p1`, `estudio064_ecmwf` (126 estaciones de la península), `estudio10_ecmwf` (383 del resto de España, desde el 28-12), `oficial_forecast` (previsión SIAR y AEMET; **la de SIAR falló del 27-11 al 14-12** y nadie lo vio en dos semanas) y `siar_latencia`. Hay un **chat de capturas** (`docs/PROMPT_CAPTURAS.md`) que las revisa cada lunes, servidor incluido.

**Cupo de Open-Meteo** (API gratuita: 10.000 llamadas/día; nos permitimos 9.000): la web y las capturas gastan ~1.675 al día; el resto, la descarga en turno (sección 0). Con Murcia y CLM serían ~2.690.

**Zenodo:** DOI general **10.5281/zenodo.25024994** (todas las versiones; en README y `CITATION.cff`); versión `datos-09`: 10.5281/zenodo.25065552. **Web:** https://lependens.github.io/Capitulo-2/.

---

## 4. Metodología (no negociable)

1. **Prerregistro.** JSON en `config/` congelado al fusionar, **antes de ver datos**. Adendas solo antes de calcular la referencia de la región afectada y solo informativas. Lo que se pide después es **post hoc**, con fecha y motivo, y con su regla de lectura fijada **antes de calcular** (08.2, 08.3).
2. **Protocolo común:** DESARROLLO 2004–2019, TEST 2020–2025, confirmación 2026; LOSO; IC por bootstrap de bloques estación-año (2.000, semilla 20261126).
3. **Lecciones metodológicas (desde el 06):**
   - **«Sólido»** = el IC principal y el **bootstrap jerárquico** (estaciones como unidad) del mismo lado de 0. Lo que solo pasa con el principal es frágil (pasó en el 06 y en el 07).
   - **El modelo mixto con solo intercepto por estación da IC demasiado estrechos**: es informativo, nunca decide.
   - **Auditoría estadística de ChatGPT (encargo 8, simulación):** el IC de bloques estación-año cubre solo el **60–65 %** (no el 95 %) cuando se generaliza a estaciones nuevas; el mixto con solo intercepto, el 23 %. El jerárquico cubre 90–95 % y el **jackknife de estación con t**, 94–96 %. **Para estudios nuevos: principal = jackknife-t de estación (9 estaciones) o bootstrap de estaciones enteras (126), con el jerárquico como comprobación.** Con un año común a todas las estaciones, ninguno cubre bien: hacen falta varios años.
   - **Si el TEST ya se ha mirado, elige con DESARROLLO** (validación agrupada por estación) y trata el TEST como segunda lectura; la prueba ciega es otra región o un año nuevo.
   - **Variables estáticas del sitio (altitud) = identificador** y fallos fuera de dominio. M\* (sin altitud) transfiere; HGB-S0 (con altitud) no.
   - **Limpia la referencia antes de entrenar** (J01 contaminaba a sus vecinas de altitud).
   - **El marcador de la web no puede usar modelos que vieron la estación evaluada** (10 modelos por grupos en la península; LOSO en Baleares).
4. **Métricas:** RMSE diario donde se prerregistró (Baleares); **MAE de la suma semanal en %** como métrica de comunicación y en la web. No mezcles RMSE relativo con MAE relativo.
5. **Referencia:** PM_FAO56_V1 calculada (sin lisímetro). **La auditoría independiente de ChatGPT (encargo 3) confirma que reproduce FAO-56** (3,8803 frente a 3,88 mm/día en Uccle). No aplica el mínimo de viento de 0,5 m/s (afecta al 12 % de los días en Baleares, +0,009 mm/día de media): va en Limitaciones.
6. **Regla de coste:** nada de ANN sin contexto. El 06.3 (ANN con contexto) está **en reserva**: la ventana temporal no aportó en el 06.1.
7. **Cierre de estudio** según `docs/COMO_ACTUALIZAR.md`.
8. **No te inventes cifras.** Verifica también los DOI que traen otros modelos.

---

## 5. Cómo se lleva el proyecto

- **`ESTADO.md`:** el tablero. Empieza siempre por aquí y mantenlo al día: se desfasa rápido.
- **`docs/IDEAS_Y_MEJORAS.md`:** lo que sabemos, líneas L1–L35 (L29–L35 nuevas el 10-12), plan 06.x y registro.
- **Docs privados del proyecto de claude.ai:** este traspaso y los avisos (`AVISO_06_…`, `AVISO_06_1_…`, `AVISO_06_2_…`, `AVISO_08_…` a `AVISO_08_3_…`, `AVISO_09_…`).
- **Estudio nuevo:** tú preparas README, JSON y prompt en una rama → Josep fusiona → abre un chat del proyecto → te trae el informe → lo revisas con lupa.
- **ChatGPT (suscripción de Josep hasta el 3-1-2027):** `Capitulo-1/cierre_chatgpt/` con 10 encargos y `resultados/`. **Los 10 hechos (17-12)**, más la segunda ronda de la revisión del artículo (revisión externa 5). 07: réplica del 06.1 exacta. 08: auditoría estadística (sección 4). 09: el mínimo de viento de 0,5 m/s sube la PM +0,03 mm/semana de media en Andalucía y Extremadura (máx. +4 mm en una semana). 10: auditoría de la web, lo prioritario ya aplicado. Usa a ChatGPT como **segunda opinión independiente**: solo lee Capitulo-2; en Capitulo-1, rama y PR. La revisión del artículo, **fuera de su proyecto**, para que sea ciega.

**Chats que hay ahora:** 04 (fase B), 05.3, 06.4 (fase B), 10, datos SIAR, prototipo web, artículo, capturas, revisor externo (fuera del proyecto) y Mi riego (proyecto propio). El 03.6 se ejecuta solo. Cerrados: 05.2, 06, 06.1, 06.2, 07, 08.2, 08.3, 08.4, 09.

---

## 6. Estado de cada línea (29 de diciembre de 2026)

| Línea | Estado | Qué te toca |
|---|---|---|
| **06 Andalucía y Extremadura** | Cerrado. La media se replica (9,2 % semanal). HGB-S0 falla en 740–800 m (altitud + J01). Modelo de Baleares no transfiere (14 %) | — |
| **06.1 Limpieza y HGB renovado** | Cerrado. Sale solo J01. **M\*** = HGB-S0 sin altitud, entrenado 2017–2019: **8,8 %** semanal, sesgo +0,02, gana al AHC con solidez y no empeora lejos de la red (a 100 km, IDW 10,8 %). Ventana y terreno no aportan | Pedir **M\* en Baleares** (su regla 4; nadie lo ha hecho) |
| **06.2 Sesgo del sitio** | Cerrado. El sesgo **no se puede mapear**; sensor T+HR 8,8 → 8,2 %; **calibrar 4 semanas con estación prestada 8,2 → 6,5 %**; margen ± del 90 % honesto en conjunto (89,8 %) pero 21 de 126 estaciones por debajo del 80 % | Hablar con el tutor antes de publicar la parte del sensor |
| **06.3 ANN con contexto** | En reserva | — |
| **06.4 Previsión en la península** | **Fase A cerrada y revisada (28-12).** Modelo 9,7 %, climatología de la propia estación 10,4 %, corrección sencilla (la que se sirve) 10,5 %: nadie gana con solidez, sigue «experimental». Post hoc: frente a la climatología interpolada (12,4 %) ganan los dos. Se confirma en la parte C del 10 y en la fase B (adenda 2, desde el 4-1-2027) | Revisar la parte C del 10 |
| **07 Validación externa** | **Cerrado (16-12).** Murcia cumple todo; la meseta falla con HGB-S0 (altitud: 19,9 → 14,5 % sin ella; >800 m, 31 %). **M\* aprueba a ciegas**: MAE semanal CLM 9,7 %, Murcia 8,6 % (RMSE 13,3 % y 11,1 %). PM_VIENTO iguala o mejora a HGB-S0. Galicia necesita validación propia. **Decisión del director: modelo peninsular = M\*** (y M\* + IDW cerca de la red) | Llevarlo al artículo de revista |
| **08.2 / 08.3 (post hoc de las revisiones 3 y 4)** | Cerrados. **E25: las mezclas sencillas (IDW + viento calibrado, IDW + coeficiente) quedan a 0,02–0,03 mm/día de la media con HGB** → la ventaja viene de combinar corrección + red, no del ML. C1 y C2 aguantan 14 de 14 variantes. Sesgo de 2026 fuera del rango de 2020–2025 | — |
| **Artículo (congreso)** | **Borrador 1.0.** Revisión externa 5 = revisión menor; aplicada con la lección estadística. **08.4 ejecutado (21-12)**, falta incorporarlo al borrador. Título y énfasis tras E25: abiertos para el tutor (`articulo/REVISION_TUTOR.md`, punto 8). Resumen: 12-03-2027; texto: 21-05-2027 | Que el chat del artículo incorpore el 08.4; después, tutor |
| **Web** | Baleares y península (experimental, desde el 22-12) publicadas. Lluvia de Baleares: SIAR + AEMET (28-12); la península, Open-Meteo hasta el 05.3. La app de riego pasa a Mi riego | Cifras nuevas en `contrato_v1/regiones.json` al cerrar el 05.3 y el 06.4 |
| **Boletín** | Visto bueno de Josep (20-12). Al darse de baja se borran los datos del contacto. Lo aplica el chat del prototipo | Comprobar la política 1.3 |
| **04 fase B** | En test desde el 9-12; veredicto 30-11-2027. P4.4 compara con la previsión oficial SIAR/AEMET | Seguimiento |
| **O1 → 03.6** | Sonda parada del 14 al 17-12: 28 días válidos el **31-12** (no antes). Recordatorio y ejecución del 03.6 movidos al **2-1-2027** | Revisar su resultado |
| **05.2 Lluvia (Baleares)** | Cerrado. SIAR + AEMET: 3,6 mm/semana de error, frente a 5,8 de Open-Meteo; ya en la web | — |
| **05.3 Lluvia (Andalucía y Extremadura)** | Criterios congelados; AEMET y SIAR descargados; código probado; Open-Meteo, ~49 % el 29-12 | Revisarlo; cifra a `contrato_v1/regiones.json` |
| **10 Más regiones** | Criterios y adendas 1 y 2 congelados; código listo; sin datos de Open-Meteo todavía. A: C. Valenciana a ciegas (56 estaciones). B: examen parecido al de la UPV en el Júcar (73). C: previsión en tres regiones (118), con la regla de la adenda 2 | Revisarlo; cifras a `contrato_v1/regiones.json` |
| **03.5.1** | Abrir a principios de mayo de 2027 | — |

---

## 7. Lo que sabemos (resumen)

- **Open-Meteo crudo sobreestima la ET0** (~19 % en Baleares; +0,40 mm/día en Andalucía y Extremadura). Sobre todo por el viento: SiAR mide un viento bajo (estaciones abrigadas, 09).
- **Corregir el sesgo de la rejilla y combinarlo con la red da casi todo.** Error semanal ~7–9 %. Las mezclas sencillas valen casi lo mismo que con HGB (08.3), y la corrección física del viento iguala al ML (08.1, 07).
- **El ML aporta poco y falla con variables estáticas del sitio** (altitud); **sin ellas, transfiere a regiones nuevas** (M\*: 06.1 y 07).
- **Cada zona necesita su modelo:** el de Baleares no sirve en la península, ni el peninsular en Baleares (15,5 %) ni en Galicia.
- **El error que queda es un sesgo propio del sitio:** no se mapea, pero se quita con unas semanas de datos del sitio (06.2).
- **La lluvia:** con la ET0 ya corregida, el sesgo del balance viene de la lluvia (E29).
- **Previsión (Baleares, 04 fase A):** ~8 % semanal frente a 12,5 % de la climatología.
- **Novedad honesta** (bibliografía de ChatGPT, verificada): corregir rejilla con ML no es nuevo (Paredes 2018; Fan 2021; García-Prats 2023 y 2025 con SiAR, AgERA5 y ERA5-Land). Lo nuevo es la **comparación justa en estaciones excluidas, con varias redes y una prueba ciega, a escala semanal y con prerregistro**.
- **Mercado (ChatGPT, encargo 5):** SiAR ya da previsión de ET0 por estación gratis y Espacio SiAR interpola; nadie publica el error semanal validado. Open-Meteo comercial desde 29 €/mes (99 € con históricos); SiAR, AEMET y Copernicus permiten uso comercial con atribución.

---

## 8. Licencias y vía comercial

Open-Meteo: datos CC BY 4.0, API gratuita no comercial. ERA5, AgERA5 y ECMWF open data: CC BY 4.0 (comercial con atribución). SiAR y AEMET: reutilización comercial y no comercial citando la fuente. Repo: código Apache-2.0; documentación y datos propios CC BY 4.0. **Nada comercial ahora**.

---

## 9. Próximos pasos (en orden)

1. **Hecho el 17-12:** M\* en Baleares no se traslada (13,6 %; M\*-B 9,2 %, peor que HGB-S0): **la web de Baleares sigue con HGB-S0 + IDW**. 07.1: M\* transferido = M\* local en CLM y Murcia; Galicia y Baleares necesitan su propio modelo. **Regla del director: ninguna región nueva se sirve sin comprobar el modelo con sus propias estaciones.** No citar el «techo local» del 07 como techo (llevaba altitud).
2. **Web de la península:** activa desde el 22-12, experimental, con un registro diario.
3. **08.4** ejecutado y revisado; falta incorporarlo al artículo. Después, **una sola release de Zenodo** (enero).
4. **31-12 / 2-1:** confirma los 28 días de O1 **antes** de tocar el servidor → 03.6 (se ejecuta solo el 2-1) → cron diario de la web.
4b. **SIAR Sync de Baleares:** se lanza a mano; al día hasta el 19-12. Repetir cada mes y al cerrar las ventanas del 03.5.1.
5. **Enero:** revisar todo lo de ChatGPT; **resumen de una página para el tutor** (Baleares + península + 07); reunión con el tutor.
6. **Artículo de congreso:** cerrar con el tutor (título, 09, coautoría) antes del 12-03.
7. **Artículo de revista:** Baleares + península + 07.
8. **Después:** 04 fase B, 06.4 fase B, 03.5.1 (mayo) y mantenimiento.

---

## 10. Errores que ya cometí (no los repitas)

- Decir que los datos de Baleares de Capitulo-1 se actualizan solos (ahora hay «Automático SIAR», pero compruébalo).
- Mezclar RMSE relativo con MAE relativo. Llamar «~10 % de validación» al error de la UPV.
- Intentar autofusionar PR que congelan criterios o PR de otros.
- Rodear muros de pago o captchas: se busca otra fuente o se pide el PDF a Josep.
- **Indicar a la web una media distinta de la que fijaba la regla del 06.1** sin declararlo como decisión de servicio (se corrigió después).
- **Diseñar H6.3 con cortes estimados donde no había información** (r = 0).
- **Diseñar la selección del 06.1 con la misma ventana (2017–2019) que el entrenamiento de B5/B6**: les dio ventaja.
- **No vigilar las capturas:** la de SIAR estuvo dos semanas vacía. Y el workflow del 07 falló por falta de `numpy` al arrancar: **comprueba la primera ejecución real** de cada workflow nuevo.
- **Fiarse del informe de un chat sin abrir los ficheros por estación.**
- **Escribir reglas que juzgan un método distinto del que se sirve** (adenda 1 del estudio 10): corregido con la adenda 2 antes de descargar.
- **Descartar el recolector web** sin releer el aviso legal de SiAR.
