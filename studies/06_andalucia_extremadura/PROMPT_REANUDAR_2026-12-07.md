# Mensaje para el chat del 06 (reanudar tras SIAR Sync), 2026-12-07

Pegar en el chat del 06 que ya está abierto (o en uno nuevo, junto con `PROMPT_CHAT.md`).

---

Novedades antes de seguir con el 06. Respóndeme en español.

1. **SIAR Sync ya tiene Andalucía y Extremadura completas** (2000-01-01 a 2025-12-31, sin fechas pendientes) en `datos_siar_v3` de Capitulo-1. Hay un inventario de cantidad en Capitulo-1: `data_quality/siar/inventario-andalucia-extremadura-20261206/`. Úsalo solo como inventario. **No compares ninguna ET0 con modelos ni con Open-Meteo fuera del orden del plan.**
2. **Adenda 4 congelada** ([`config/thresholds_v6_4.json`](../../config/thresholds_v6_4.json)):
   - **Exclusión:** fuera del universo toda estación con «bajo plástico» en el nombre del catálogo (H102 y H103 pasaban el prefiltro). Excluidas del entrenamiento, la evaluación, el pool de la IDW y de la vecina, y los grupos espaciales.
   - **Antes de calcular la PM:** aplícala en el código (`catalogo.py`, `referencia.py` o donde se construya la lista), con un test. Después regenera `catalogo_descarga.csv` y el manifiesto si cambian.
   - **Lo que no se toca:** J01 y los valores extremos. Añade el informativo «sin J01».
3. **Métrica para comunicar errores en el informe**: además de las del JSON, da el **MAE de la suma semanal en %** (MAE de la suma lunes–domingo / media de la suma de PM). Es la de referencia del proyecto: Baleares, semana pasada con HGB-S0, 7,9 %.
4. **Orden, sin cambios:** PM fuera del repo → lista de incluidas + SHA256 en un PR → Kaggle → informe.
   - **Open-Meteo:** si su descarga aún no ha terminado (~9–10 dic), espera o dime qué falta.
   - **Kaggle:** dame rama, comando, duración estimada y nombre del zip.
5. **Al cerrar cada fase**, actualiza tu fila de `ESTADO.md`.
