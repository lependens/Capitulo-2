# Prompt para el chat del 04: preparar la fase B, 2026-12-07

Pegar en el chat del 04 que ya está abierto (o en uno nuevo del proyecto).

---

Vamos a preparar la **fase B (confirmatoria) del estudio 04, previsión de ET0**, en `lependens/Capitulo-2`. Respóndeme en español.

**Lee primero:**
- `studies/04_prevision_et0/README.md` (fase A).
- El PR de criterios con `config/thresholds_v4.json` revisado por el director: métrica principal semanal, margen del 5 %, P4_1–P4_5, regla fijada, seguimiento en vivo solo descriptivo e informativo de la semana actualizada a mitad de semana.
- `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Orden:**
1. **Antes de congelar** (lo exige el propio JSON):
   - Descarga las *previous runs* `best_match` y `ecmwf_ifs025` de 2026-01-01 a 2026-11-30 para las 9 estaciones, con el workflow `backfill`, crudo con hash en el manifiesto y sin pasar la cota de llamadas.
   - Comprueba que el periodo de entrenamiento queda completo (2024 → 2026-11-30).
   - **No evalúes nada con fechas objetivo desde el 2026-12-02.**
   - Dime cuando esté, para que yo fusione el PR de criterios (congelarlos).
2. **Revisión del JSON:** si ves algo que no se puede aplicar tal cual, dímelo antes de que lo fusione. Fíjate sobre todo en:
   - cómo se define la emisión y el horizonte en cada captura;
   - la semana actualizada a mitad de semana;
   - P4_5 con la captura ECMWF propia.
3. **Después de congelar:**
   - Entrena los modelos de la fase B (un HGB por horizonte; rejilla y selección del 03.2) con 2024 → 2026-11-30 y guárdalos con hash. Kaggle solo si no cabe en local.
   - Prepara el **seguimiento semanal descriptivo**: cada lunes, el error de la semana cerrada (necesita la PM SIAR de la semana; mientras no la tengamos del servidor, déjalo preparado y documentado).
   - Una función que el prototipo web pueda importar para mostrar «cómo acertó la previsión».
4. **Fase B propiamente dicha:** al completar el año de captura (2027-11-30). Hasta entonces, nada de veredictos.

**Reglas:**
- Sin ANN.
- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests`.
- GitHub con `gh api`. Puedes fusionar PR de datos y código con los tests en verde. **Los criterios los fusiona Josep.**
- Al cerrar cada paso, actualiza tu fila de `ESTADO.md`.
