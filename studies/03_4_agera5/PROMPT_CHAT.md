# Prompt para el chat que ejecuta el estudio 03.4

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 03.4 (AgERA5 como fuente con licencia comercial)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español.

**Lee primero:** `studies/03_4_agera5/README.md` y `config/thresholds_v3_4.json` (criterios **congelados**); `studies/01_et0_vs_pm/`, `studies/03_2_loso_openmeteo_ml/` y `studies/03_5_confirmacion_2026/` (código a reutilizar); `src/openmeteo_et0/store.py` (crudo con manifiesto y SHA256); `docs/COMO_ACTUALIZAR.md`.

**Orden de trabajo:**
1. **Herramienta de descarga** `tools/fetch_agera5.py` con `cdsapi`, dataset `sis-agrometeorological-indicators-timeseries` (AgERA5 v2.0): serie por punto 2004-01-01 a 2026-10-31 con las variables del JSON. Comprueba en la documentación del CDS los nombres exactos de variables y el formato, y dímelos antes de descargar. La clave está en el secreto de GitHub `CDSAPI_KEY` (yo la he creado); nunca la escribas en el repo ni en los logs. Workflow manual `agera5_backfill.yml` como el `backfill`. Si el CDS no es accesible desde Actions, dime qué ejecutar en mi servidor.
2. Descarga de Baleares (9 puntos) a `data/raw/agera5/` con manifiesto. La herramienta debe servir también para cientos de puntos (estudio 06), con los crudos fuera de git.
3. **Informativo primero:** AgERA5 crudo frente a PM y frente a Open-Meteo crudo, variable a variable (como el estudio 01), y retraso real de publicación (último día disponible frente a hoy).
4. **HGB-S0_AG y S2_AG** con el protocolo del 03.2, confirmación 2026 con los modelos de DESARROLLO, A1–A3, regla literal, `interpretation.json`.
5. **Cierre** según `docs/COMO_ACTUALIZAR.md`, y avisa al estudio 06 (README) de si AgERA5 queda como fuente principal.

**Reglas:** criterios congelados; si algo no se puede hacer tal cual, para y propón. Sin ANN. Tests con `PYTHONPATH=src python3 -m unittest discover -s tests`. GitHub con `gh api`; puedes fusionar con tests en verde. Cita siempre AgERA5 (Copernicus, DOI 10.24381/f9c1f09d). Resumen corto al acabar cada fase.
