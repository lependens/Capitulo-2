# Prompt para el chat que ejecuta el estudio 08.3

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 08.3 (análisis post hoc pedidos por la revisión externa 4)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español, corto y claro.

**Lee primero:** `studies/08_3_revision_externa_4/README.md`, `config/thresholds_v8_3.json` (reglas fijadas antes de calcular), `articulo/REVISION_EXTERNA_4.md` (secciones 1, 4 y 5) y los README y el código del 03.5, 05, 08, 08.1 y 08.2. Reutiliza su código y sus predicciones importándolos; no reentrenes nada.

**Reglas:**
- Es post hoc: decláralo con fecha y motivo. No cambies ninguna hipótesis ni ningún veredicto prerregistrado.
- Solo Baleares. No toques Castilla-La Mancha, Murcia, Galicia, Andalucía ni Extremadura.
- Antes de calcular nada de E25, comprueba que los componentes (corrección física del 08.1, OM × AHC, IDW, HGB) están en las mismas filas y cohortes que la media, y dilo.

**Orden:** E25 → E26 → E27 → E31 → E28 → E29. Al acabar cada uno, resumen corto. Después: informe en el README con cada regla aplicada literalmente; cierre según `docs/COMO_ACTUALIZAR.md`; fila en `ESTADO.md`, y un **aviso para el chat del artículo** con las cifras exactas, la tabla o frase que cambia y en qué sección del borrador 0.8.

GitHub con `gh api` (GraphQL da 403); puedes fusionar tú los PR con los tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). Cita SiAR (MAPA) y Open-Meteo.
