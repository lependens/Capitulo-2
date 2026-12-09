# Prompt para el chat que ejecuta el 03.5.1 (abrirlo a principios de mayo de 2027 para V1)

---

Vamos a ejecutar la **ventana V1 del estudio 03.5.1 (confirmación ampliada)** de `lependens/Capitulo-2`. Respóndeme en español.

**Lee:**
- `studies/03_5_1_confirmacion_ampliada/README.md` y `config/thresholds_v3_5_1.json` (congelados).
- El código del 03.5, que se reutiliza importándolo, y el del 08 y el 08.1 (IC por estación y comparador físico).

**Orden de trabajo:**
1. **Comprobar los datos:** que la SIAR de Baleares está en `datos_siar_v3` de Capitulo-1 hasta el 2026-04-30 sin huecos grandes (si no, dime qué fechas tengo que pedir a SIAR Sync), y que Open-Meteo `archive` cubre la ventana.
2. **Exportar** la referencia y las entradas de la ventana con las herramientas del 03.5.
3. **Evaluar** con los modelos del 03.5, sin reentrenar.
4. **Informe** con C1–C3, H1–H2 y S1, y la regla aplicada.
5. **Avisar al chat del artículo** de lo que cambia y cerrar (fila de `ESTADO.md` y registro de IDEAS).

**Reglas:** nada de cambiar la ventana, los modelos ni las hipótesis; tests en verde; GitHub con `gh api`; puedes fusionar tus PR de datos y resultados.
