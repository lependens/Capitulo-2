# Prompt para el chat que ejecuta el estudio 06

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 06 (Andalucía y Extremadura)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español.

**Lee primero:** `studies/06_andalucia_extremadura/README.md` y `config/thresholds_v6.json` (criterios **ya congelados**: son la especificación); `studies/03_2_loso_openmeteo_ml/` y `studies/03_5_confirmacion_2026/` (código que se reutiliza: S0, IDW, AHC, bootstrap, construcción de la referencia con `tools/build_reference_from_raw.py`); `studies/03_4_agera5/README.md` (fuente AgERA5, en paralelo); `docs/COMO_ACTUALIZAR.md`.

**Regla de oro:** no se mira ninguna PM de estas regiones hasta que la lista de estaciones incluidas esté publicada con su SHA256 y los descriptores de terreno calculados. Nada se ajusta después de ver resultados. Si algo no se puede hacer tal cual, para y propón la alternativa.

**Orden de trabajo:**
1. **Fase 0 (empezar ya, aunque falte la PM):** catálogo de estaciones SIAR de Andalucía y Extremadura (código, coordenadas, altitud) desde Capitulo-1 o la API SIAR. Descarga de Open-Meteo `archive` (2004–2026-10) para esos puntos con el `backfill` del repo, **repartida en varios días** para respetar el límite gratuito (unas 10.000 llamadas al día), y de AgERA5 con la herramienta del 03.4. Los crudos van **fuera de git** (servidor o assets de una release) con manifiesto y SHA256 en el repo; dime cuál propones antes de descargar.
2. **Referencia:** cuando yo tenga los datos de SIAR Sync de estas regiones, dime qué ejecutar en el servidor. Control obligatorio: el mismo procedimiento reproduce la referencia de Baleares.
3. **Lista de estaciones** según la regla de inclusión y subconjunto de 40 para la curva de radio (semilla 20261201): publícalos en un PR antes de entrenar.
4. **Terreno:** descriptores desde Copernicus DEM GLO-30 (o SRTM) con fuente y SHA256; comprueba la licencia del DEM y dímela.
5. **Cálculo:** hiperparámetros una vez (validación agrupada en DESARROLLO), LOSO r = 0 y exclusión por radio, con todos los métodos del JSON. En Kaggle si no cabe en local: dame rama, comando, duración estimada y qué zip descargar.
6. **Informe** con la curva de error frente a distancia, la distancia de cruce, H6.1–H6.5, la regla aplicada y la tabla de decisión del servicio; balance hídrico (05) sobre estas estaciones como informativo. **Cierre** según `docs/COMO_ACTUALIZAR.md`.

**Reglas:** sin ANN; importa el código de otros estudios, no lo copies; tests con `PYTHONPATH=src python3 -m unittest discover -s tests`; GitHub con `gh api`; puedes fusionar PR de datos, código e informe con los tests en verde. Al acabar cada fase, resumen corto. Si ves un error en el plan, dímelo antes de seguir.
