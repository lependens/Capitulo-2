# Prompt para el chat que ejecuta el estudio 07

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 07 (validación externa en Castilla-La Mancha, Murcia y Galicia)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español.

**Lee primero:**
- `studies/07_validacion_externa/README.md` y `config/thresholds_v7.json`: criterios **ya congelados**, son la especificación.
- `studies/06_andalucia_extremadura/`: código que se reutiliza (`catalogo.py`, `referencia.py`, `run.py`, `era5.py`) y del que dependen la lista, los hiperparámetros y la tabla de decisión.
- `studies/05_1_lluvia_kc_dual/` (error semanal).
- `docs/COMO_ACTUALIZAR.md` y `ESTADO.md` (si existe).

**Regla de oro:** no se calcula ni se mira ninguna PM, ni la columna `EtPMon` de los crudos de estas regiones, hasta que la lista de estaciones incluidas esté publicada con su SHA256. Nada se ajusta después de ver resultados. Si algo no se puede hacer tal cual, para y propón la alternativa.

**Orden de trabajo:**
1. **Fase 0 (ya):** catálogo de las tres regiones a partir del catálogo guardado por el 06, con el prefiltro de fechas del 06. Ojo: el prefijo `C` de Galicia solo con dígitos detrás. Después, descargas de ERA5 del CDS (herramientas del 03.4.2 y del 06 sin cambios) y, si es viable, de SARAH-3 para Galicia. Crudos fuera de git (release `datos-07`) con manifiesto y SHA256.
2. **Fase 0b:** Open-Meteo `archive` para estas estaciones **cuando acabe la descarga del 06**, con el mismo workflow y la misma cota de llamadas. Comprueba antes en el repo que la del 06 ha terminado.
3. **Referencia:** cuando yo tenga los crudos de SIAR Sync de estas regiones y el 06 esté cerrado, dime qué ejecutar. Control obligatorio: el mismo procedimiento reproduce la referencia de Baleares.
4. **Lista de incluidas** según la regla del JSON: publícala en un PR antes de calcular nada. Si CLM o MU quedan con menos de 10, esa región pasa a descriptiva.
5. **Predicción registrada:** en un commit propio, escribe en el README la predicción del error semanal de HGB-S0-T por región (el del 06 en r = 0, sin ajustar).
6. **Cálculo:**
   - HGB-S0-T: un solo ajuste con las del 06 en 2004–2019 y los hiperparámetros del 06.
   - LOSO dentro de cada región: HGB-S0-L y HGB-S0-TL.
   - IDW, vecina, AHC, ERA5 y los condicionales del 06.
   - Error semanal, sesgo por estación, control de dominio, 2026 y la transferencia a Baleares.
   - Es pequeño: local si cabe; si no, Kaggle (dame rama, comando, duración y zip).
7. **Informe:** H7.0–H7.3 por región, Galicia descriptiva, la regla aplicada y la fila de la tabla de decisión del servicio. **Cierre** según `docs/COMO_ACTUALIZAR.md`, incluida la fila de `ESTADO.md`.

**Reglas:**
- Sin ANN. Importa el código de otros estudios, no lo copies.
- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests`.
- GitHub con `gh api`. Puedes fusionar PR de datos, código e informe con los tests en verde.
- Al acabar cada fase, resumen corto y actualiza tu fila de `ESTADO.md`.
- Si ves un error en el plan, dímelo antes de seguir.
