# Prompt para el chat que ejecuta el estudio 03.6 (L25)

Copiar desde la línea siguiente hasta el final. **Abrirlo cuando O1 haya cerrado** (~29 de diciembre de 2026; mira la fila 4 de `ESTADO.md`).

---

Vamos a ejecutar el **estudio 03.6 (L25: ET0 semanal operativa con las latencias reales de SIAR)** de `lependens/Capitulo-2`. Respóndeme en español.

**Lee primero:**
- `studies/03_6_semana_operativa/README.md` y `config/thresholds_v3_6.json`: criterios congelados, son la especificación.
- `studies/03_5_confirmacion_2026/` (O1: `O1_DISENO.md`, la sonda y sus capturas en `data/raw/siar_latencia/`).
- Las predicciones del 03.2 y del 03.5 y el error semanal del 05.1.
- `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Orden de trabajo:**
1. **Cierre de O1:** latencia por estación, día de la semana y hora; revisiones (primer valor frente al último). Escribe el resultado de O1 en el README del 03.5.
2. **Simulación del JSON:** horas 6, 8, 10 y 12; regla del 90 % y Monte Carlo. Métodos: HGB_S0, MEDIA_IDEAL y MEDIA_OPER_T; 2020–2025 con IC y 2026 descriptivo. Añade el «ayer» de la actualización diaria.
3. **Informe:** H36.1, H36.2, la regla aplicada y qué debe hacer la web (semana pasada, ayer, recálculo si SIAR revisa). Cierre según `docs/COMO_ACTUALIZAR.md` y fila de `ESTADO.md`.
4. **Si la regla dice usar la media:** abre un PR para la fase 1b de la web con lo mínimo que haga falta (datos SIAR de la semana desde la captura diaria del servidor).

**Reglas:** sin ANN; tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`); GitHub con `gh api`. Puedes fusionar tus PR de código e informe.
