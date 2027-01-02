# Prompt del chat del estudio 14

Dos momentos. **El código, cuando convenga; el examen, no antes del 11 de octubre de 2027.**

---

Ejecuta el **estudio 14** de `lependens/Capitulo-2` (la semana pasada con ECMWF). Responde y escribe en español, corto y sencillo.

**Lee primero:** `studies/14_ecmwf_semana_pasada/README.md`, `config/thresholds_v14.json` (congelado: es la especificación; no lo cambies), `config/thresholds_v4_1.json` y `v4_2.json`, `src/openmeteo_et0/ecmwf_daily.py`, `studies/04_prevision_et0/faseB/` y `prototipo_web/semanal.py`, `idw.py` y `registro.py`.

**Regla de oro:** ningún error de ECMWF de la semana pasada se calcula ni se mira antes del 11 de octubre de 2027.

**Momento 1: código**
1. Escribe el cálculo completo y pruébalo con datos inventados y con los días anteriores al 4 de enero de 2027, solo para ver que funciona, sin calcular errores.
2. Comprueba que la IDW de cada lunes reproduce el `eL` de la web y que los modelos de los pliegues coinciden con el manifiesto. Regenéralos en una carpeta aparte.
3. Añade un recuento de días con captura (sin errores) y fusiónalo todo en `main` con tests.

**Momento 2: examen (desde el 11-10-2027)**
1. Amplía la referencia PM hasta el 3 de octubre, con manifiesto.
2. Comprueba los mínimos. Si no se cumplen, aplica la prórroga.
3. Ejecuta una vez, haz la segunda cuenta y aplica la regla literal.
4. Informe en el README, `ESTADO.md`, `docs/IDEAS_Y_MEJORAS.md` y aviso corto para el director.

**Reglas:** tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). GitHub con `gh api`. Puedes fusionar tus PR de código, datos e informe. No toques la web ni el servidor.
