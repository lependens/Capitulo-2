# Prompt para el chat que ejecuta el estudio 06.1

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 06.1 (limpieza de la referencia y HGB renovado en Andalucía y Extremadura)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español, corto y claro.

**Lee primero:**
- `studies/06_1_limpieza_hgb/README.md` y `config/thresholds_estudio_06_1.json`: criterios **ya congelados**; son la especificación.
- `studies/06_andalucia_extremadura/README.md`, sobre todo «Resultados» y «Revisión del director», y su código (`referencia.py`, `run.py`, `terreno.py`), que se reutiliza importándolo, sin copiarlo.
- `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Reglas de oro:**
- La lista de estaciones excluidas (fase 1) se publica en un PR **antes** de ajustar ningún modelo.
- El modelo se elige **solo con 2004–2019** (selección agrupada por estación). No mires nada de 2020 en adelante hasta que M\* esté elegido y escrito en el README.
- **No toques ningún dato de Castilla-La Mancha, Murcia, Galicia ni Baleares.** El 07 y Baleares son la prueba ciega de M\*.
- Si algo del plan no se puede hacer tal cual, para y propón la alternativa.

**Orden de trabajo:**
1. **PM:** recalcula la PM de las 127 incluidas del 06 con `referencia.py` (fuera del repo), como hizo el 06. Si necesitas algo de mí (datos de Capitulo-1), dímelo.
2. **Fase 1:** detectores Q1–Q5 sobre 2004–2019 y regla de exclusión. PR con `data/limpieza.csv`, la lista y su SHA256. Dime cuántas salen y si J01 la habría marcado la regla.
3. **Fase 2a, selección:** 7 candidatos × 5 grupos (35 ajustes). Escribe en el README la tabla de puntuaciones y M\* **en un commit propio**, antes de evaluar.
4. **Fase 2b, evaluación:** LOSO r = 0 de M\*, B0, B1 y B2 y radio de M\* (50 y 100 km). Si no cabe en local, Kaggle desde Actions: dame rama, comando, duración y zip. Los demás candidatos, solo si sobra tiempo.
5. **Informe:** H61.1–H61.3 con el IC principal y el jerárquico (sólido o no), la regla aplicada literal, informativos y una lectura corta. Guarda M\* (modelo, columnas, SHA256) para que lo usen el 07 y Baleares.
6. **Cierre** según `docs/COMO_ACTUALIZAR.md`, con la fila de `ESTADO.md` y un aviso corto para el chat director.

**Reglas:**
- Sin ANN (van en el 06.3). Tests: `PYTHONPATH=src python3 -m unittest discover -s tests`.
- GitHub con `gh api` (GraphQL da 403). Puedes fusionar tú los PR de datos, código e informe con los tests en verde.
- Cita siempre a SiAR (MAPA), Open-Meteo y el DEM de Copernicus.
- Al acabar cada fase, resumen corto y actualiza tu fila de `ESTADO.md`.
