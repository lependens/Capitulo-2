# Prompt para el chat que ejecuta el estudio 06.4

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 06.4 (previsión de la ET0 de la semana que viene en Andalucía y Extremadura)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español, corto y claro.

**Lee primero:**
- `studies/06_4_prevision_peninsula/README.md` y `config/thresholds_estudio_06_4.json`: criterios **ya congelados**; son la especificación.
- `studies/04_prevision_et0/README.md` (fase A y fase B) y su código (`normalize.py`, `run.py`, `faseB/`, `src/openmeteo_et0/prevision04.py`): reutilízalo importándolo.
- `studies/06_1_limpieza_hgb/README.md` (lista limpia, M\*), `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Reglas de oro:**
- **Cupo de Open-Meteo:** no lances ninguna descarga hasta que haya acabado la del 07 (`estudio07_openmeteo`). Antes de lanzar, dime cuántas llamadas ponderadas necesitas y cómo las repartes por días para dejar sitio a la web.
- Los modelos se entrenan con fechas objetivo hasta 2024 y se evalúan de 2025 a octubre de 2026, sin el grupo de la estación. No ajustes nada mirando el test.
- **No toques ningún dato de Castilla-La Mancha, Murcia, Galicia ni Baleares.**

**Orden de trabajo:**
1. **Fase B primero (no gasta cupo):** amplía la captura ECMWF abierta (`ecmwf_forecast`) a los puntos de las 126 estaciones. PR, comprueba la primera captura y avísame.
2. **Descarga** de *previous runs* (`best_match` e `ecmwf_ifs025`) de las 126, con el workflow `backfill`, cuando el 07 haya acabado. Crudos en release, manifiesto y SHA256.
3. **Fase A prerregistrada:** métodos, métricas e hipótesis del JSON, con IC por bloques estación-mes y solidez (semana de red y jerárquico).
4. **Informe:** H64.1–H64.3, la regla literal, informativos (estación del año, altitud, comparación con Baleares) y qué error puede anunciar la web.
5. **Modelos congelados** para la fase B (SHA256 y ficha) y seguimiento semanal como el del 04.
6. **Cierre** de la fase A según `docs/COMO_ACTUALIZAR.md`, fila de `ESTADO.md` y aviso corto para el chat director.

**Reglas:**
- Sin ANN. Tests: `PYTHONPATH=src python3 -m unittest discover -s tests`.
- GitHub con `gh api` (GraphQL da 403). Puedes fusionar tú los PR de datos, código e informe con los tests en verde.
- Cita siempre a SiAR (MAPA), Open-Meteo y ECMWF (CC BY 4.0).
