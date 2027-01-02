# Prompt del chat del estudio 15

Pega esto en un chat nuevo del proyecto **cuando el PR de los criterios esté fusionado**:

---

Ejecuta la **fase 1 del estudio 15** de `lependens/Capitulo-2` (¿un modelo por zona o uno para todos?). Responde y escribe en español, corto y sencillo. Añade el repo con `add_repo` (acceso push); Capitulo-1, solo lectura.

**Lee primero:** `studies/15_modelos_por_zonas/README.md`, `config/thresholds_v15.json` con su adenda `config/thresholds_v15_1.json` (congelados: son la especificación; no los cambies), `studies/07_1_local_sin_altitud/` (el diseño más parecido), `studies/06_1_limpieza_hgb/` (receta de M\*) y `studies/10_mas_regiones/run.py`.

**Regla de oro:** nadie lee la ET0 de Aragón, Navarra, Castilla y León ni Madrid (tampoco `EtPMon`). Que el código se niegue, con un test.

1. **Datos.** Las entradas de Open-Meteo están en `data/openmeteo_archive.csv.gz` del 06, el 07 y el 10. La PM: Andalucía y Extremadura, de la release `datos-06`; las demás, rehechas con `referencia.py` del 07 y del 10, fuera del repo. No descargues nada de Open-Meteo.
2. **Código antes que resultados.** Escríbelo, pruébalo con datos inventados y fusiónalo. Lo que el JSON no fije, déjalo escrito en el código antes de calcular. Control: con la receta y las estaciones de M\* tienes que reproducir M\* y sus errores del 07 y del 10.
3. **Fase 1.** Bloques, candidatos, P1 por comunidad y finalista con la regla literal. Después, la segunda lectura, sin cambiar al finalista.
4. **Cierra el finalista:** ajustado con las 251 estaciones, en `main`, con SHA256 y la regla para asignar estaciones nuevas. **Hazlo antes de que el estudio 11 abra la ET0 de Aragón** (hacia el 12 de enero). Apunta la fecha y la hora.
5. **Segunda cuenta** con código aparte. Informe en el README, fila 1k de `ESTADO.md` y aviso corto para el director. La fase 2 espera al cierre del 11 y del 13.

**Reglas:** sin redes neuronales. Tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). GitHub con `gh api` (GraphQL da 403). Puedes fusionar tus PR de código, datos e informe. No toques la web ni el servidor. Separa lo comprobado de lo supuesto.
