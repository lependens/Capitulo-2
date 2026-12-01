# Prompt para el chat que ejecuta el estudio 05.1

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 05.1 (lluvia corregida, Kc dual y error semanal)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español.

**Lee primero:** `studies/05_1_lluvia_kc_dual/README.md` y `config/thresholds_v5_1.json` (congelado salvo la tabla de Kc dual); `studies/05_balance_hidrico/` entero (código `balance.py` y `report.py`, que se reutilizan); `studies/03_5_confirmacion_2026/` (predicciones 2026); `docs/COMO_ACTUALIZAR.md`.

**Orden de trabajo:**
1. **Tabla de Kc dual.** Completa en el JSON Kcb (tabla 17), TEW y REW por suelo (tabla 19), few y fc por cultivo y fase (tablas 20 y 21 y texto del cap. 7) para los 6 cultivos del 05, con cita de cada valor y marcando tus decisiones. PR que solo toque eso y **espera mi aprobación**. No calcules nada antes.
2. **Lluvia:** necesitas Open-Meteo `archive` de lluvia 2004–2019 para ajustar las correcciones en DESARROLLO (el 05 solo bajó 2020–2025): descárgala con el producto `archive_lluvia` del `backfill`, y la lluvia SIAR 2004–2019 de Capitulo-1 con `tools/export_siar_lluvia.py` (pídeme lo que haga falta del servidor). Si el 03.4 ya bajó AgERA5, úsala como informativo.
3. **Código** reutilizando `balance.py` (añade el modo Kc dual, sin romper el simple; tests con un caso a mano y conservación del agua) y las correcciones de lluvia por partición (ajuste solo con estaciones de entrenamiento y DESARROLLO; tests de que la estación evaluada no entra).
4. **Cálculo e informe:** L1, L2, regla literal, informativos, y el **error semanal y mensual** de todas las fuentes de ET0 (2020–2025 F1 y 2026). `interpretation.json`, figuras.
5. **Cierre** según `docs/COMO_ACTUALIZAR.md`.

**Reglas:** criterios congelados; si algo no se puede hacer tal cual, para y propón. Tests con `PYTHONPATH=src python3 -m unittest discover -s tests`. GitHub con `gh api`; puedes fusionar con tests en verde salvo el PR de la tabla de Kc. Resumen corto al acabar cada fase. Si el balance con Kc dual te parece mal planteado, dímelo antes.
