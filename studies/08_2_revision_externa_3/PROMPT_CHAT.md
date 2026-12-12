# Prompt para el chat que ejecuta el estudio 08.2

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 08.2 (análisis post hoc pedidos por la revisión externa 3)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español, corto y claro.

**Lee primero:** `studies/08_2_revision_externa_3/README.md`, `config/thresholds_v8_2.json` (reglas fijadas antes de calcular), `articulo/REVISION_EXTERNA_3.md` (sección 2), y los README y el código del 03.5, 08 y 08.1. Reutiliza su código importándolo.

**Reglas:**
- Es post hoc: decláralo con fecha y motivo. No cambies ninguna hipótesis ni ningún veredicto prerregistrado.
- **E21 solo si los datos horarios de Open-Meteo de Baleares ya existen** en el repo o en una release. No descargues nada: el cupo está ocupado con el 07, el 06.4 y la web. Si no están, dilo y queda como limitación.
- Solo datos de Baleares. No toques Castilla-La Mancha, Murcia ni Galicia.

**Orden:** E23 (comprobación) → E22 → E24 → E21 (si procede). Después, informe corto en el README con cada regla aplicada literalmente, cierre según `docs/COMO_ACTUALIZAR.md`, fila en `ESTADO.md` y un **aviso para el chat del artículo** con las cifras exactas que puede usar y qué frase cambia.

GitHub con `gh api` (GraphQL da 403); puedes fusionar tú los PR con los tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). Cita SiAR (MAPA) y Open-Meteo.
