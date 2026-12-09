# Prompt para el chat que ejecuta el estudio 09

---

Vamos a ejecutar el **estudio 09 (viento SiAR frente a AEMET y entorno regado, Baleares)** de `lependens/Capitulo-2`. Respóndeme en español.

**Lee:**
- `studies/09_viento_entorno_baleares/README.md` y `config/thresholds_v9.json` (criterios congelados).
- `studies/05_2_lluvia_sin_estacion/` (descargas de AEMET ya hechas).
- `studies/01_*` (viento de Open-Meteo) y `studies/03_2_*` (sesgo por estación).

**Orden de trabajo:**
1. **Fase 0:**
   - Inventario de estaciones AEMET automáticas de Baleares con viento: altura del anemómetro según la ficha, años y huecos.
   - Pares con las 9 SiAR.
   - Fuente, fecha y licencia de SIGPAC (recintos con coeficiente de regadío).

   Escríbelo en el README antes de comparar nada.
2. **Descargas** que falten (AEMET hasta 2004 si hace falta, con `AEMET_API_KEY`; SIGPAC de Baleares). Crudos fuera de git si pesan, con manifiesto y SHA256.
3. **Análisis A1–A4 y H9.1–H9.2** según el JSON. Informe con la regla aplicada.
4. **Aviso para el chat del artículo** sobre qué cambia en la comunicación (limitación del viento y del entorno) y cierre según `docs/COMO_ACTUALIZAR.md` (fila de `ESTADO.md` y registro de IDEAS).

**Reglas:** sin ANN; importa el código, no lo copies; tests en verde; GitHub con `gh api`. Puedes fusionar tus PR de datos, código e informe.
