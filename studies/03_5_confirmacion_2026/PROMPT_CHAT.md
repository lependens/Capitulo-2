# Prompt para el chat que ejecuta el estudio 03.5

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 03.5 (confirmación en 2026 de la media modelo + red, y comprobaciones para el servicio)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español.

**Lee primero, en este orden:**
1. `studies/03_5_confirmacion_2026/README.md` y `config/thresholds_v3_5.json` (criterios **ya congelados**; son la especificación).
2. `studies/03_3_om_red_residual/README.md` y su código: medias, IDW, `residuo_IDW`, w de `media_ponderada`.
3. `studies/03_2_loso_openmeteo_ml/` (`loso_common.py`, `loso_models.py`, `run.py`, celdas en `results/cells/`) y `studies/03_1_2_loso_sensor_red/` (modelo S de Valiantzas).
4. `tools/export_reference.py`, `data/reference/*.manifest.json` y `src/openmeteo_et0/` (backfill).
5. `docs/COMO_ACTUALIZAR.md`.

**La regla que da sentido al estudio:** no se mira ningún resultado de 2026 hasta que los datos estén exportados y verificados y los modelos reproduzcan exactamente 2020–2025. Nada se reajusta para 2026: ni modelos, ni pesos, ni periodo, ni cohorte. Si algo no se puede hacer tal cual, para, explícamelo y propón la alternativa; no la apliques por tu cuenta.

**Orden de trabajo:**
1. **Referencia 2026.** Averigua de dónde sale `reference_2020_2025.csv` (fuente y código de Capitulo-1, versión V1 de la PM) y cómo obtener 2026-01-01 a 2026-10-31 de la misma forma. Probablemente haga falta ejecutar algo en mi servidor: dime exactamente qué comandos y qué fichero me pides. **Control obligatorio:** el mismo procedimiento debe reproducir 2025 (diferencia máxima ≤ 0,005 mm/día y mismo `quality_status`). Exporta con su manifiesto y SHA256 (`data/reference/reference_2026.csv`, `siar_inputs_2026.csv`), sin tocar los existentes.
2. **Open-Meteo 2026:** `archive` con el `backfill` del repo, mismas variables y normalización. Para O2, inventaría qué producto da los datos del día tal como se veían en tiempo casi real (`historical_forecast` día 0 o *previous runs* `previous_day1`) y descárgalo para 2026. Documenta qué elegiste y por qué, antes de calcular O2.
3. **Reajuste y control:** reajusta cada HGB con sus `params` y los datos de 2004–2019 de cada partición (HGB-S0, HGB-S2, Valiantzas S, los HGB-S0 anidados de `residuo_IDW`) y comprueba que reproduce las predicciones guardadas de 2020–2025 (≤ 1e-6). Tests para esto y para la IDW de 2026 (la estación evaluada nunca está en el pool).
4. **Cálculo 2026:** cohorte, métodos, C1–C4, F2, por estación y temporada, O2 y O3. `results/` con métricas, `paired_ci.csv`, `equivalencia.csv`, `predictions_2026.csv.gz`, `run_manifest.json` e `interpretation.json` aplicando la regla literal; figuras.
5. **O1, latencia de SIAR:** con las capturas de SIAR Sync de mi servidor (Capitulo-1), hora a la que aparece el dato diario del día d y si cambia después. Dime qué necesitas ver; si es en el servidor, pídeme la salida de comandos de solo lectura.
6. **Informe** en el README: resultados, hipótesis, regla aplicada, O1–O3, y separación clara entre lo planificado y lo *post hoc*. **Cierre** según `docs/COMO_ACTUALIZAR.md`.

**Reglas:**
- No toques datos crudos existentes ni otros estudios; importa su código, no lo copies.
- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests` más los nuevos.
- Para GitHub usa `gh api` (API REST). Puedes fusionar los PR de datos, código e informe con los tests en verde.
- Al acabar cada fase, resumen corto: lo hecho, lo que falta y cualquier desviación.
- Si ves un error en el plan, dímelo con franqueza antes de seguir.
