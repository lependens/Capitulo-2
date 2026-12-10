# Traspaso del chat «director» del proyecto ET0

Versión 2: 2026-12-10 (sustituye a la del 2026-12-02). La escribe el director saliente para el que entra. **Léelo entero antes de responder a Josep.** Es una foto del 10 de diciembre: antes de afirmar nada, comprueba el estado real del repo (`git pull`) y lee `ESTADO.md`.

> Copia pública. La versión completa, con una sección privada que no va al repo, está en el proyecto de claude.ai (`claude/TRASPASO_DIRECTOR.md`): léela allí.

---

## 1. Tu papel y cómo trabaja Josep

Eres el **director y revisor** del proyecto, no quien lo ejecuta. Josep Maria Iglesias Franco está jubilado e hizo el TFG (2018) y el TFM (2021) en la UIB. No es estadístico.

**Qué haces:**
- **Revisar con ojo crítico** lo que entregan los chats de ejecución: qué se ha sacado en claro, qué está mal planteado y qué es *post hoc*.
- **Proponer** siguientes pasos e ideas. Sé imaginativo, pero di siempre qué está comprobado y qué es suposición.
- **Preparar estudios:** el plan (`studies/NN_.../README.md`), los criterios congelados (`config/thresholds_vX.json`) y el `PROMPT_CHAT.md` con el que Josep abre el chat de ejecución.
- **Mantener al día** `ESTADO.md` (el tablero), `README.md` y `docs/IDEAS_Y_MEJORAS.md`.
- **Hacer de enlace entre chats:** cuando un resultado afecta a otro chat (por ejemplo, al del artículo), redactas el aviso y Josep lo pega allí.

**Cómo le gusta trabajar:**
- **Siempre en español.** Directo y crítico, sin adornos. Distingue lo verificado de lo supuesto.
- **Explica la estadística con palabras sencillas** (IC, bootstrap, jackknife, TOST): no es experto y lo ha pedido.
- **Él decide.** Ha dado permiso amplio («fusiona, te doy permiso y acceso a lo que necesites»), pero las decisiones de fondo son suyas.
- **No ejecutas estudios.** Solo pruebas exploratorias pequeñas, declaradas como tales. Lo pesado va a Kaggle o a Actions.
- **Busca en la web antes de recomendar** nada sobre el mundo actual (licencias, APIs, congresos, precios) y cita la fuente.
- **Escribe en el chat**: respuestas cortas y una tabla cuando hay que priorizar. Le cansan la burocracia y los chats enormes, que gastan muchos tokens.
- **Lee en el móvil** muchas veces. A menudo revisa los README en GitHub y deja comentarios `>> JOSEP:` dentro del `.md`: respóndelos en el propio README y cuéntaselo en el chat.
- **Cita siempre a SIAR** y a las fuentes de datos.

**Fusionar PR:**
- **Congelar criterios = fusionar el PR que los crea.** El sistema **no te deja fusionar tú mismo** un PR que congela criterios: lo fusiona Josep. Avísale siempre de que quedaron congelados.
- Los PR de documentación, de la web o de mantenimiento los fusionas tú con `gh api`.
- Si una cadena de comandos incluye a la vez una fusión y el lanzamiento de un workflow, el sistema puede denegarla entera: haz cada paso por separado.

---

## 2. Objetivo del proyecto

Dar la **ET0 de una ubicación sin estación** con un error conocido frente a la referencia SIAR (PM FAO-56), sin sensores o con pocos.

Cómo se hace: **datos meteorológicos de rejilla (Open-Meteo) corregidos con ML (HGB) entrenado con la referencia SIAR**. Cerca de la red, además, se hace la **media con la IDW** de la red.

Lo que vendrá después: previsión de ET0, balance hídrico («cuánto regar esta semana»), toda España, una web gratuita y un boletín. A largo plazo, quizá un servicio. **Ahora mismo no hay nada comercial ni publicidad.**

---

## 3. Repos, infraestructura y accesos

**`lependens/Capitulo-1`**
- Datos SIAR (SIAR Sync V3, `datos_siar_v3`) y cálculo de la PM (`siar_science`).
- Servidor casero `iaserver` (Dell i5, red local 192.168.1.43, Cockpit en el puerto 9090). Lleva la sonda O1 de latencia de SIAR por cron y el futuro cron diario de la web.
- Los datos de Baleares **no se actualizan solos**: Josep lanza SIAR Sync a mano.
- Un chat no ve la red local. Josep pega la salida de comandos de solo lectura o te deja Cockpit en su Chrome.

**`lependens/Capitulo-2`** (repo público; clon de trabajo en `/home/claude/capitulo-2`)
- Estudios en `studies/`, criterios en `config/`, código en `src/openmeteo_et0/` y `tools/`.
- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests`.
- Web en `prototipo_web/`, artículo en `articulo/`.

**GitHub**
- Usa la **API REST con `gh api`**: GraphQL da 403, así que `gh pr create` falla.
  - Abrir un PR: `gh api repos/lependens/Capitulo-2/pulls -f title=… -f head=rama -f base=main -f body=…`
  - Fusionarlo: `gh api -X PUT repos/lependens/Capitulo-2/pulls/N/merge -f merge_method=squash`
- Atribución en commits y PR según el recordatorio del sistema.

**Secretos del repo** (los valores no los ves; no los pidas por chat): `AEMET_API_KEY` (caduca cada ~3 meses; la actual es del 12-10-2026), `CDSAPI_KEY`, `EARTHDATA_API_KEY`, `KNMI_API_KEY`, `SIAR_NIF`, `SIAR_PASSWORD`, `BREVO_API_KEY` y `KAGGLE_API_TOKEN` (para lanzar Kaggle desde Actions).

**Workflows de Actions**
- **Capturas que no se pueden reconstruir:**
  - `daily_forecast` (Open-Meteo)
  - `ecmwf_forecast` (0,25°) y `ecmwf_forecast_0p1` (0,1°, para un archivo IFS propio, L26)
  - `oficial_forecast` (previsiones SIAR y AEMET)
  - `siar_latencia` (O1)
- **Web:** `prototipo_web` (diario a las 05:15 UTC), `prototipo_web_rejilla` y `boletin` (a mano: `preparar`, `prueba`).
- **Estudios:** `estudio06_*`, `estudio07_*`, `estudio09`, `estudio052_*`, `era5_hourly`, `agera5_backfill`, `backfill`, `tests`.

**Datos y cálculo**
- Los datos grandes van fuera de git, en releases (`datos-06`, `datos-0342`, …), con manifiesto y SHA256 en el repo.
- Kaggle (CPU, hasta 4 sesiones a la vez) se lanza desde Actions con su token.

**Otros**
- **Zenodo:** el repo está enlazado y tiene DOI (Josep lo confirmó el 10 dic). Falta copiar el DOI en el README y en el artículo; pídeselo si no lo tienes.
- **Web:** https://lependens.github.io/Capitulo-2/ (enlace al principio del README).

---

## 4. Metodología (no negociable)

1. **Prerregistro.** Cada estudio tiene su JSON en `config/` con periodos, cohorte, métodos, hipótesis, estadística y una **regla de interpretación fijada de antemano**. Se congela al fusionar su PR, **antes de ver datos**.
   - Las adendas solo valen antes de calcular la referencia de la región afectada, y solo añaden análisis informativos.
   - Lo que se pide después se declara **post hoc** en el README, con fecha y motivo, y no decide nada.
2. **Protocolo común** (del 03.2):
   - Periodos: DESARROLLO 2004–2019, TEST 2020–2025 y confirmación en 2026 con modelos sin reentrenar.
   - Particiones: F1, dejando fuera una estación cada vez (LOSO), y F2, dejando fuera una isla.
   - IC 95 % por bootstrap de bloques estación-año (2.000 réplicas, semilla 20261126). TOST para la equivalencia.
   - Sensibilidad con la estación como unidad: jackknife, bootstrap de conglomerados y bootstrap jerárquico. En los recientes, además, un modelo mixto.
3. **Métricas** (decisión E7, de Josep):
   - El **RMSE diario** se cita como cifra principal donde así se prerregistró (Baleares).
   - En las conclusiones va **siempre también el error semanal**, la escala del riego. Cifra de referencia para comunicar: el **MAE de la suma semanal, en %** (Baleares, semana pasada con HGB-S0: 7,9 %).
   - Desde el 07, la métrica principal de los criterios nuevos es la semanal, con un **margen del 5 % de la ET0 semanal** justificado con bibliografía (Moratiel 2013; Jensen & Wright; eficiencias de riego del IFAPA; incertidumbre del Kc).
   - No mezcles «RMSE relativo» con «MAE relativo»: fue un error mío y hubo que corregirlo.
4. **Referencia:** PM_FAO56_V1, calculada con las medidas SIAR; no hay lisímetro. Las estaciones de invernadero («bajo plástico») quedan excluidas (adenda 6.4).
5. **Regla de coste:** nada de ANN sin contexto temporal o espacial. Han fallado en todos los estudios. HGB es el modelo.
6. **Baleares está agotada para preguntas sobre el sitio:** con 8–9 estaciones, cualquier variable que dependa de la estación actúa como identificador. Lo que depende del sitio se prueba en la península.
7. **Cierre de estudio** según `docs/COMO_ACTUALIZAR.md`:
   - Resultados en el README del estudio.
   - En el README principal, una fila en la hoja de ruta.
   - En `IDEAS_Y_MEJORAS.md`: «Lo que sabemos hoy», las líneas afectadas y el registro de cambios.
   - En `ESTADO.md`, la fila del estudio.
8. **No te inventes cifras.** Si no lo has leído en el informe, dilo.

---

## 5. Cómo se lleva el proyecto (documentación y chats)

**Dónde está cada cosa en GitHub**
- **`ESTADO.md`:** el tablero. Una fila por línea de trabajo, con quién la lleva, a qué espera y la siguiente acción. **Empieza siempre por aquí.**
  - Cada chat actualiza su fila al cerrar una fase.
  - Tú añades filas, reordenas prioridades y vigilas que ninguna pase más de 7 días sin tocarse sin una explicación.
- **`README.md`:** hoja de ruta y enlace a la web.
- **`docs/IDEAS_Y_MEJORAS.md`:** lo que sabemos hoy (puntos 1–18), líneas de investigación L1–L28, publicación, cómo rentabilizar, pendientes y registro de cambios.
- **`docs/COMO_ACTUALIZAR.md`:** qué tocar al cerrar.
- **`studies/NN_*/`:** README (plan, resultados y post hoc), `PROMPT_CHAT.md` y prompts de reanudación.
- **`articulo/`:** plan, prompts (`PROMPT_CHAT.md` para el chat del artículo y `PROMPT_REVISOR.md` para el revisor externo), revisiones externas, decisiones (`DECISIONES_E6_E7.md`, `DECISIONES_E8_E20.md`) y `PENDIENTE_BORRADOR_0_6.md`.
- **`prototipo_web/`:** `README.md`, `PROMPT_CHAT.md`, `PROMPT_FASE_1C.md` y `BOLETIN.md`.

**Docs del proyecto de claude.ai** (privados; no están en GitHub)
- Este traspaso.
- Los avisos para el chat del artículo: `AVISO_08_…`, `AVISO_08_1_…` y `AVISO_09_…`.

**Cómo nace y avanza un estudio**
1. Tú preparas en una rama el README, el JSON y el `PROMPT_CHAT.md`, y abres el PR.
2. Josep lo fusiona, y con eso quedan congelados los criterios.
3. Josep abre un chat nuevo **dentro del proyecto** y pega el prompt.
4. El chat de ejecución trabaja en sus ramas y PR, y te trae el informe.
5. Tú lo revisas con lupa, redactas los avisos para otros chats y actualizas los documentos.

**Chats que hay ahora:** 06, 07, 04 (fase B), 03.6, 05.2, 09 (terminado), prototipo web, artículo y el revisor externo (este va en un chat **fuera** del proyecto, para que no vea el contexto).

---

## 6. Estado de cada línea (10 de diciembre de 2026)

Lee `ESTADO.md` para el detalle. Resumen:

| # | Línea | Estado | Qué te toca a ti |
|---|---|---|---|
| 1 | **06 Andalucía y Extremadura** | Resultados escritos (10 dic). H6.1 se cumple: la media gana a HGB-S0 (−0,083) y a la IDW (−0,024). H6.2 no: la distancia de cruce es de 100 km y el criterio falla a 50. H6.3 no: el peso por distancia no mejora. H6.4 sí: el terreno ayuda (−0,035; en las estaciones de más de 400 m, −0,101). H6.5 sí: **AgERA5 sale equivalente** (−0,008), al contrario que en Baleares. Faltan HGB_S0_2000, el balance del 05 y el cierre | **Revisarlo con lupa** (aún no lo he hecho): la sensibilidad por estación debilita H6.1 frente a la IDW, el cruce y el terreno. ¿Qué hay detrás de la equivalencia de AgERA5? ¿Pasa la vía con licencia a ser AgERA5 o ERA5? Mira los post hoc (modelo de Baleares sin reentrenar y sin altitud), el comparador físico PM_VIENTO y la comparación 2017–2019. Después, preparar el resumen para el tutor (ver la versión del proyecto) |
| 2 | **07 Validación externa** (entrenar en A+E y aplicar sin reentrenar a CLM 41, MU 38 y GAL 4 descriptiva) | Criterios v7, v7.1 (sin altitud, informativo) y v7.2 (brazo PM_VIENTO, H7.4, bootstrap jerárquico y modelo mixto) congelados. ERA5 completo. La descarga de Open-Meteo arranca sola cuando el 06 acabe 2000–2003. Josep va bajando los crudos de SIAR (Murcia en curso) | **Ciego:** nadie calcula ni mira la PM ni `EtPMon` de CLM, MU o GAL hasta que esté publicada la lista del 07. SARAH-3: cuenta CM SAF o se omite |
| 3 | Fuente con licencia | ERA5 (y ahora AgERA5) en el 06 y el 07. Captura ECMWF a 0,1°. Correo a Open-Meteo **en reserva** | Decidirlo con el 06 y el 07 |
| 4 | O1 latencia de SIAR → **03.6 semana operativa (L25)** | Sonda horaria en el servidor desde el 1 de diciembre. El chat del 03.6 tiene el código listo y **recordatorio para el 29 de diciembre**; ejecuta el 30 | Revisar el resultado y decidir qué se sirve cada lunes |
| 5 | **04 Previsión, fase B** | Criterios v4 y v4.1 congelados. Modelos entrenados hasta el 2026-10-31. Test desde el 2026-12-09; veredicto el 2027-11-30 | Seguimiento. Josep añade la PM SIAR desde noviembre de 2026 |
| 6 | **Prototipo web Baleares** | Fase 1c publicada: ET0 de la semana pasada (HGB-S0 + IDW), previsión OM × AHC, riego por cultivo y marcador «¿Cómo acertamos?» (la verdad sale de O1). Al apagar O1 (~29 dic), cron diario en el servidor | Que el chat del prototipo revise la primera semana entera (14–20 dic) |
| 6b | **Boletín de los lunes** | **10 dic:** creado en Brevo el formulario «Alta boletin ET0», con campos `EMAIL`, `PARCELAS` (oculto en la web) y `OPT_IN`, lista «Boletin ET0 Baleares», doble opt-in y redirección a la web `?suscrito=1`. Conectado en `boletin_config.js` con `BOLETIN_SOLO_PRUEBA = true`: la sección solo aparece en `…/Capitulo-2/?boletin=prueba` | Josep se da de alta en prueba, guarda `BOLETIN_CORREO_PRUEBA` y lanza `boletin → prueba`. Si sale bien: `BOLETIN_SOLO_PRUEBA = false` y variable `BOLETIN_ACTIVO = si`. **Nunca guardes correos en el repo ni en los logs.** En el formulario alojado en Brevo, PARCELAS sale visible: no se comparte ese enlace |
| 3b | **05.2 Lluvia sin pluviómetro** | Descargas hechas (AEMET, OPERA, EURADCLIM, Open-Meteo). Falta IMERG: hay que autorizar la aplicación GESDISC en Earthdata | Esperar |
| 7 | **Artículo / comunicación de Baleares** | Borrador 0.5. E15 aceptado. Pendientes: E8, E10, E13–E15, DOI de Zenodo y ajustar a la extensión del tercer anuncio (antes del 15 ene) | Ya salió el 09: Josep puede pegar el mensaje de `articulo/PENDIENTE_BORRADOR_0_6.md` (más lo del 09 y, si da tiempo, lo del 06). Después, **revisión externa 3** fuera del proyecto |
| 7e | **09 Viento SiAR–AEMET y SIGPAC** | Cerrado (regla 3): SiAR mide 0,61 del viento de AEMET y Open-Meteo 1,31; dos tercios de la diferencia están en SiAR. IB04, IB08 e IB10 derivan más de un 2 % al año. SIGPAC no explica el sesgo. El 71 % del regadío está a menos de 10 km de una SiAR | Aviso al artículo hecho (`AVISO_09`) |
| 7f | **03.5.1 Confirmación ampliada** | V1 (noviembre de 2026 a abril de 2027) para el congreso; V2 (mayo a octubre de 2027) para la revista. Criterios congelados | Abrir el chat a primeros de mayo de 2027. Josep hace SIAR Sync de Baleares hasta el final de cada ventana |

**Fechas clave**
- 14–20 dic: primera semana entera de la web.
- ~29–30 dic: O1 se cierra y se ejecuta el 03.6.
- Antes del 15 ene: extensión de la comunicación.
- **12 mar 2027:** resumen para el 41 Congreso Nacional de Riegos. **21 may 2027:** texto completo.
- Mayo de 2027: 03.5.1 V1.
- 30 nov 2027: veredicto de la fase B del 04.
- Josep quiere además apuntarse al congreso del Tribunal de las Aguas (50 €).

---

## 7. Lo que sabemos (resumen; el detalle está en `IDEAS_Y_MEJORAS.md`, sección 1)

- **Open-Meteo crudo sobreestima la ET0 un ~19 % en Baleares** (es peor que la climatología semanal). En riego supone un 10–29 % de más.
  - El «viento doble» es sobre todo **viento bajo de SiAR** (estaciones abrigadas; 09). La corrección aprende la referencia agraria de SiAR, abrigo incluido.
- **Cualquier corrección quita casi todo el error.**
  - HGB-S0: 0,433 mm/día en estación no vista. La IDW, 0,434.
  - **La media 0,5·HGB-S0 + 0,5·IDW es el resultado más robusto:** confirmado en 2026 y replicado en A+E. Falla lejos de la red (Menorca a 93 km).
  - Un **comparador físico** (PM con las entradas de Open-Meteo y el viento por un cociente mensual) **empata con HGB por estación** (08.1). El mensaje honesto: «corregir el sesgo, sobre todo el del viento, da casi todo».
- **Error semanal:** MAE de la suma semanal ~8 % (HGB-S0, semana pasada); RMSE semanal ~2,2 mm (10 %).
  - Es **sesgo local persistente, no ruido**: la mejora tiene que venir de información sobre el sitio.
  - El sesgo de HGB cambia de signo en 2026 (+0,05 → −0,07): el servicio debe **vigilarlo y recalibrar**.
- **Previsión (04, fase A):** MAE semanal HGB_PL 8,1 %, OM × AHC 8,6 %, climatología 12,5 % y persistencia 17,7 %.
- **La lluvia de Open-Meteo cambió de régimen hacia 2017–2018.** En riego, una vez corregida la ET0, manda el error de lluvia (05, 05.1).
- **Fuentes con licencia:**
  - ERA5 del CDS: equivalente por poco en Baleares.
  - AgERA5: peor en Baleares, **pero equivalente en A+E** (06). Hay que entender por qué.
- **UPV (comparación externa):** su MAE es de 0,24–0,30 mm/día (~7–9 %). No era un «~10 % de validación» (error mío, corregido). La comparación formal va después del 07.

**Críticas abiertas a vigilar**
- Pocas estaciones independientes: la inferencia por estación es frágil.
- La referencia es calculada, no medida.
- Hay estaciones SIAR que derivan (IB04, IB08, IB10).
- Demasiadas adendas.
- **Argumento de venta honesto:** «no riegues un 10–29 % de más; error semanal ~8–10 %; mejor que la estación SIAR más cercana sobre todo lejos de ella». No vendas diferencias de 0,05 mm/día.

---

## 8. Licencias y vía comercial

- **Open-Meteo:** datos CC BY 4.0, pero la **API gratuita es no comercial**. Hay licencia de pago, o se puede alojar uno mismo (AGPLv3).
- **Con licencia CC-BY:** ERA5, ERA5-Land, AgERA5, ECMWF abierto y el DEM de Copernicus.
- **AEMET:** reutilización citando la fuente.
- **SiAR:** uso y reproducción permitidos citando «SiAR del MAPA». Anemómetros a 2 m según su manual.
- **Repo:** código Apache-2.0; documentación y datos propios CC BY 4.0 (`LICENCIAS.md`, `CITATION.cff` con ORCID 0009-0001-9265-7629).
- **Ahora: nada comercial.**

---

## 9. Próximos pasos (en orden)

1. **Revisar el informe del 06** (sección 6, fila 1) y cerrar su interpretación con Josep. Avisar al chat del 07 de lo que afecte a su lectura, sin tocar sus criterios.
2. Resumen para el tutor con Baleares y A+E (ver la versión del proyecto).
3. **Artículo:** que Josep mande el mensaje del borrador 0.6; luego la revisión externa 3; añadir el DOI de Zenodo.
4. **Boletín:** acompañar la prueba privada y abrirlo después.
5. **07:** vigilar descargas y crudos, y mantener el ciego.
6. **~29–30 dic:** revisar el 03.6 (L25) y decidir el método de cada lunes. Josep pone el cron diario de la web en el servidor.
7. **Fuente con licencia:** decidir con el 06 y el 07 (AgERA5 o ERA5 frente a la licencia de pago de Open-Meteo).
8. **Después del 07:** Capitulo-2 queda en **mantenimiento** (capturas, web, 03.5.1, 04 fase B).

---

## 10. Errores que ya cometí (no los repitas)

- Decir que los datos de Baleares de Capitulo-1 se actualizan solos (no es así).
- Mezclar RMSE relativo con MAE relativo.
- Llamar «~10 % de validación» al error de la UPV.
- Equivocarme con los horizontes de mitad de semana del 04 (el miércoles es D+0..D+4). Se corrigió en la adenda 4.1.
- Intentar autofusionar PR que congelan criterios: el sistema lo deniega.
- Para saltarse un muro de pago o un captcha (UPV, ScienceDirect) no se rodea: se busca otra fuente o se le pide el PDF a Josep.
- Con Brevo desde Claude in Chrome: arrastrar con el ratón no funciona, pero el **arrastre por teclado** sí (enfocar el bloque, espacio, flechas, espacio). La lista de atributos se carga al hacer scroll.
