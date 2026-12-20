# Prompt del chat de ejecución del 08.4

Pega esto en un chat nuevo del proyecto ET0:

---

Responde y escribe todo en español. Ejecuta el estudio 08.4 (post hoc, lo deseable de la revisión externa 5) del repo `lependens/Capitulo-2`. Añade el repo con `add_repo` (acceso push) y clónalo.

**Lee primero:** `studies/08_4_revision_externa_5/README.md`, `config/thresholds_v8_4.json` (congelado: es la especificación; no lo cambies), `studies/08_3_revision_externa_4/README.md` y su `run.py`, `articulo/REVISION_EXTERNA_5.md` y `docs/COMO_ACTUALIZAR.md`.

**Qué hacer:**
1. Escribe `studies/08_4_revision_externa_5/run.py` importando el 08.3 sin copiarlo (como el 08.3 importa el 08.1). Lo nuevo: `MIX_CRUDO` y el peso igual por estación de abril–septiembre. Comprueba primero que reproduces las cifras de E25 del 08.3 (`e25_mezclas_ic.csv`) con su código.
2. E33 y E34 tal como dice el JSON. IC principal: *jackknife* de estación con t (8 g. l.); secundario: bloques del 08.3. Guarda los extremos con 4 decimales y aplica la regla sin redondear.
3. `results/`: CSV de cada parte, `interpretation.json` con la regla aplicada literalmente y `run_manifest.json` con los SHA256 de las entradas.
4. Informe en el README del estudio (resultados y lectura de cada regla). Explica la estadística con palabras sencillas: Josep no es estadístico.
5. Aviso para el chat del artículo en `studies/08_4_revision_externa_5/AVISO_PARA_ARTICULO.md`, con las frases propuestas y las secciones donde van (como el del 08.3).
6. Cierre según `docs/COMO_ACTUALIZAR.md`: README principal, `docs/IDEAS_Y_MEJORAS.md` (punto nuevo de «Lo que sabemos hoy» y registro) y la fila 7g de `ESTADO.md`.
7. Tests en verde: `PYTHONPATH=src python3 -m unittest discover -s tests`. GitHub con `gh api` (GraphQL da 403). Puedes fusionar tus PR de código e informe.

**Reglas:** sin descargas ni reentrenamientos; local (no hace falta Kaggle). No cambies ninguna hipótesis ni veredicto prerregistrado. Distingue lo comprobado de lo supuesto. Cita SiAR (MAPA) y Open-Meteo. Al acabar, resume a Josep en pocas líneas: E33 (a), (b) y las mezclas; E34; enlace al PR y al aviso.
