# Prompt del chat de ejecución del 05.3

Pega esto en un chat nuevo del proyecto ET0:

---

Responde y escribe todo en español. Ejecuta el estudio 05.3 (lluvia de una finca sin pluviómetro en Andalucía y Extremadura) del repo `lependens/Capitulo-2`. Añade el repo con `add_repo` (acceso push) y clónalo; Capitulo-1, solo lectura.

**Lee primero:** `studies/05_3_lluvia_peninsula/README.md`, `config/thresholds_v5_3.json` (congelado: es la especificación; no lo cambies), `studies/05_2_lluvia_sin_estacion/` (README, `run.py` y `adenda2.py`), `tools/download_052.py`, `tools/probe_052.py`, `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Regla de oro:** no compares ninguna fuente con la lluvia SIAR hasta tener todas las descargas en `main` con manifiesto. Si algo del plan no se puede hacer tal cual, para y propón la alternativa.

**Orden de trabajo:**
1. **Fase 0.** Inventario de pluviómetros AEMET de las provincias de las dos comunidades y sus limítrofes: cuántos, huecos y distancia a las 126 estaciones. Límite de días por petición. Escríbelo en el README.
2. **Lluvia SIAR.** Expórtala de `datos_siar_v3` con commit y SHA256. Aplica la limpieza del JSON y publica la lista de meses quitados **antes** de calcular errores.
3. **AEMET, primero:** 2020-01-01 a 2026-10-31 desde Actions, con el secreto `AEMET_API_KEY`, que caduca hacia el 12 de enero. Manda la clave en la cabecera, nunca en la URL, y que no salga en ficheros, registros ni mensajes de error.
4. **Open-Meteo** (`archive_lluvia`): empieza solo cuando el 06.4 haya acabado su descarga. Con el resto de tareas, ningún día debe pasar de 9.000 llamadas.
5. **Cálculo** en local, importando el código del 05 y el 05.2 sin copiarlo. Comprueba antes que tu IDW reproduce R4 en Baleares (3,62 mm).
6. **Informe:** H53.1–H53.3, regla aplicada literalmente, `interpretation.json` y manifiesto. Contrasta la cifra principal con una segunda cuenta independiente. Explica la estadística con palabras sencillas: Josep no es estadístico.
7. **Cierre** según `docs/COMO_ACTUALIZAR.md` (README principal, `docs/IDEAS_Y_MEJORAS.md` y la fila 3c de `ESTADO.md`) y un aviso corto para el chat del prototipo web con lo que debe cambiar.

**Reglas:** tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). GitHub con `gh api` (GraphQL da 403). Comprueba la primera ejecución real de cada workflow nuevo. Puedes fusionar tus PR de datos, código e informe. Distingue lo comprobado de lo supuesto y cita SiAR (MAPA), AEMET y Open-Meteo. Al acabar cada fase, resume a Josep en pocas líneas y actualiza `ESTADO.md`.
