# Prompt para el chat del prototipo web: fase 1c (previsión diaria, ajuste a mitad de semana y marcador), 2026-12-07

Pegar en el chat del prototipo (o en uno nuevo del proyecto, junto con `PROMPT_CHAT.md`).

---

Vamos con la **fase 1c del prototipo web Baleares** (`lependens/Capitulo-2`, `prototipo_web/`). Respóndeme en español. Es producto, no estudio: no cambies nada de `studies/` ni de `config/`. Los números del marcador son descriptivos; el veredicto lo da la fase B del 04 ([`config/thresholds_v4.json`](../config/thresholds_v4.json), congelado).

**Qué hay que añadir:**
1. **Actualización diaria.** El workflow pasa de semanal a diario (05:15 UTC), con la misma descarga (`past_days=7`, `forecast_days=7`, ~186 puntos; vigila la cuota de Open-Meteo).
2. **«Esta semana» (lunes–domingo en curso):** días ya pasados con la ET0 estimada (HGB-S0, como la semana pasada) + días que faltan con la previsión del día (ET0 prevista × AHC). El lunes es la previsión a 7 días; el miércoles, 2 estimados + 5 previstos; etc. La página muestra la del lunes y la actualizada de hoy, y el riego de la semana con las dos.
3. **Registro de previsiones:** cada día se guarda, por punto, la previsión emitida (fecha de emisión, días objetivo, valores). Ficheros pequeños en `prototipo_web/site/data/registro/` y un índice. No borrar nunca: es el histórico del marcador.
4. **Marcador** (página propia o pestaña «¿Cómo acertamos?»), **solo en las 9 estaciones SIAR**, que es donde hay verdad:
   - **Verdad (corregido el 2026-12-08):** los datos SIAR de Baleares en Capitulo-1 **no** se actualizan solos (SIAR Sync solo recoge las fechas que Josep le pide; `datos_siar_v3/IB*` llega a 2026-10-28). La fuente es la **sonda de latencia O1** del servidor, que desde el 1 de diciembre guarda cada hora los registros diarios completos de las estaciones de Baleares en Capitulo-2 (`data/raw/siar_latencia/capturas/*.csv`, con `EtPMon` y todas las variables). Por cada estación y fecha civil, usa la última captura. Dilo en la página: es la ET0 que publica SIAR. Si una semana no está completa, no se puntúa.
   - **Cuando acabe O1 (~29 de diciembre)** hará falta mantener una captura diaria ligera en el servidor (una consulta al día por estación). Deja escrito en `prototipo_web/servidor/README.md` qué cron hace falta, para que Josep lo programe; no modifiques SIAR Sync.
   - Para cada semana cerrada: error de la suma semanal de (a) la previsión del lunes, (b) la actualizada del miércoles, (c) la del viernes, (d) la climatología, (e) «como la semana pasada», y (f) la estimación de la semana pasada con HGB-S0. En mm y en % (MAE de la suma semanal / suma real).
   - Acumulado desde el inicio: cuánto baja el error al ajustar a mitad de semana. Gráfico sencillo por semanas.
   - Aviso: «descriptivo, pocas semanas; la evaluación formal es el estudio 04».
5. **En las estaciones SIAR**, la ficha del punto muestra los datos de SIAR de la semana pasada (con su atribución) en lugar del modelo.
6. **Puntos en amarillo (por encima de 120 m):** el modelo no ha visto ninguna estación por encima de 120 m. Muestra el valor con el aviso «sin error conocido: el modelo no se ha probado a esta altitud» y sin la cifra de error. No los quites.
7. **Tests** (registro, ensamblado de la semana en curso, marcador con un caso a mano) y cierre: captura de la página, fila de `ESTADO.md` y una línea en el registro de `docs/IDEAS_Y_MEJORAS.md`.

**Fuera de esta fase:** media modelo + red (necesita O1/L25) y vía comercial con la captura ECMWF (L28, sin validar).

**Reglas:** sin ANN; `PYTHONPATH=src python3 -m unittest discover -s tests`; GitHub con `gh api`; puedes fusionar tus PR con los tests en verde.
