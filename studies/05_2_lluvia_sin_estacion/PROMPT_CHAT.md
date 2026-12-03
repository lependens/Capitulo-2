# Prompt para el chat que ejecuta el estudio 05.2

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 05.2 (la lluvia de una finca sin pluviómetro, Baleares)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español.

**Lee primero:**
- `studies/05_2_lluvia_sin_estacion/README.md` y `config/thresholds_v5_2.json`: criterios **ya congelados**, son la especificación.
- `studies/05_balance_hidrico/` (balance) y `studies/05_1_lluvia_kc_dual/` (lluvia SIAR y de Open-Meteo, `rain_daily.csv.gz`, error semanal): código que se reutiliza.
- `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Regla de oro:** no compares ninguna fuente nueva (AEMET, radar, satélite) con la lluvia SIAR hasta tener todas las descargas con manifiesto. Nada se ajusta después de ver resultados. Si algo no se puede hacer tal cual, para y propón la alternativa.

**Orden de trabajo:**
1. **Fase 0: inventario y licencias.** Escribe en el README lo que compruebes y lo que no.
   - Pluviómetros AEMET de Baleares en OpenData (inventario de estaciones y valores climatológicos diarios; la clave está en el secreto `AEMET_API_KEY`, úsala desde Actions): cuántos, desde cuándo, huecos y su día pluviométrico.
   - Acceso al archivo OPERA (Open Radar Data de EUMETNET), su licencia y su producto de acumulado horario.
   - EURADCLIM v3 (KNMI, CC-BY).
   - IMERG V07 Late.
2. **Descargas** de 2020-01-01 a 2026-10-31, solo de los 9 puntos SIAR y los pluviómetros. En git, solo las series extraídas, con manifiesto y SHA256. Mira antes el ritmo de las descargas: la cuota de Open-Meteo la está usando el 06 y este estudio no la necesita.
3. **Cálculo** con todas las fuentes del JSON. LOSO: la estación evaluada y los pluviómetros AEMET a menos de 2 km quedan fuera. Pasos:
   - Elige R8 con 2020–2022 (regla del JSON) y evalúala en 2023–2025 y 2026.
   - Error de lluvia semanal y diario.
   - Balance del 05 con la ET0 de HGB-S0 y cada lluvia.
   - Es pequeño: en local.
4. **Informe:** H52.1–H52.3, la regla aplicada y qué lluvia usaría el servicio. **Cierre** según `docs/COMO_ACTUALIZAR.md`, incluida la fila de `ESTADO.md`.

**Reglas:**
- Sin ANN. Importa el código del 05 y el 05.1, no lo copies.
- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests`.
- GitHub con `gh api`. Puedes fusionar PR de datos, código e informe con los tests en verde.
- Al acabar cada fase, resumen corto y actualiza la fila de `ESTADO.md`.
- Si ves un error en el plan, dímelo antes de seguir.
