# Prompt para el chat que ejecuta el estudio 07.1

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 07.1 (M\* transferido frente a M\* entrenado en la región, post hoc)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español, corto y claro.

**Lee primero:** `studies/07_1_local_sin_altitud/README.md`, `config/thresholds_estudio_07_1.json` (reglas fijadas antes de calcular), el README y `run.py` del 07 (`studies/07_validacion_externa/`) y el README del 06.1 (receta de M\*). Reutiliza el código del 07 importándolo: mismas cohortes, filas, semanas, `weekly_ci` y `sens`.

**Reglas:**
- Es post hoc: decláralo con fecha y motivo. No cambies ningún veredicto del 07.
- MSTAR_L: columnas S0 sin `altitude_m`, hiperparámetros del 06, entrenado con 2017–2019 de las demás estaciones **de la misma región**. MSTAR_L_2004: igual con 2004–2019. Antes de calcular, escribe en un commit cuántas estaciones entrenan en cada región y periodo.
- Solo las regiones del 07 (y nada de Baleares ni de Andalucía y Extremadura, salvo M\* ya entrenado).

**Orden:** ajustes → Q1, Q2 y Q3 por región con la regla literal → informe en el README (tabla al estilo del 07 con MSTAR_T, MSTAR_L, MSTAR_L_2004, HGB_S0_L, IDW, OM × AHC, PM_VIENTO_T y media_MSTAR_L) → cierre según `docs/COMO_ACTUALIZAR.md`, fila en `ESTADO.md` y un aviso corto para el chat director.

GitHub con `gh api` (GraphQL da 403); puedes fusionar tú los PR con los tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). Cita SiAR (MAPA) y Open-Meteo.
