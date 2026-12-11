# Prompt para el chat que ejecuta el estudio 06.2

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a ejecutar el **estudio 06.2 (el sesgo del sitio: mapa de corrección, sensor en la finca, calibración con pocas semanas e intervalos)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español, corto y claro.

**Lee primero:**
- `studies/06_2_sesgo_sitio/README.md` y `config/thresholds_estudio_06_2.json`: criterios **ya congelados**; son la especificación.
- `studies/06_1_limpieza_hgb/README.md` (M\*, lista limpia, predicciones fuera de grupo de la selección) y `studies/06_andalucia_extremadura/README.md` (datos, PM_VIENTO, `hier_boot`, `weekly_mae_delta_ci`). Reutiliza su código importándolo, sin copiarlo.
- `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Reglas de oro:**
- Todo se ajusta y se elige con **2017–2019**, dejando fuera la estación evaluada. No mires 2020 en adelante hasta que K\* esté elegido y escrito en el README, en un commit propio.
- **No toques ningún dato de Castilla-La Mancha, Murcia, Galicia ni Baleares** (el 07 sigue a ciegas).
- M\* se usa **sin reentrenar** (`studies/06_1_limpieza_hgb/modelo/`, comprueba el SHA256 de `ficha.json`).
- Si algo no se puede hacer tal cual, para y propón la alternativa.

**Orden de trabajo:**
1. **Datos:** PM y variables medidas de SIAR (T, HR, Rs, viento) de las 126 estaciones, de la release `datos-06` (comprueba los SHA256). Predicciones de M\* fuera de grupo en 2017–2019: si no están guardadas en el 06.1, recalcúlalas con su misma partición y dilo.
2. **Parte 1 (mapa):** K1–K4 en LOSO 2017–2019, tabla y K\* en un commit. Después, TEST.
3. **Parte 2 (sensor):** HGB_N1–N3 (Kaggle desde Actions si no cabe en local: dame rama, comando, duración y zip) y PM_N1–N3 directos. Hargreaves-Samani calibrado como informativo.
4. **Parte 3 (calibración):** k = 2, 4 y 8 semanas desde el primer lunes de abril; se aplica a junio–septiembre; cada año de 2020 a 2025.
5. **Parte 4 (intervalos):** q(m) con 2017–2019; cobertura en TEST total, por mes y por estación; ancho medio.
6. **Informe:** H62.1–H62.5 con el IC principal y el jerárquico (sólido o no), la regla literal, los informativos y una lectura corta. Incluye una **figura del mapa del coeficiente por mes** y una tabla «qué error puede anunciar la web» para cada caso: sin sensor, con sensor N1, N2 o N3, y calibrado 4 semanas.
7. **Requisitos de instalación:** comprueba las referencias del README (FAO-56, anexo 6; OMM n.º 8, edición vigente; ISO 19289:2014) buscándolas en la web, y corrige el texto si algo no cuadra.
8. **Cierre** según `docs/COMO_ACTUALIZAR.md`, con la fila de `ESTADO.md` y un aviso corto para el chat director.

**Reglas:**
- Sin ANN. Tests: `PYTHONPATH=src python3 -m unittest discover -s tests`.
- GitHub con `gh api` (GraphQL da 403). Puedes fusionar tú los PR de datos, código e informe con los tests en verde.
- Cita siempre a SiAR (MAPA), Open-Meteo y el DEM de Copernicus.
- Al acabar cada parte, resumen corto y actualiza tu fila de `ESTADO.md`.
