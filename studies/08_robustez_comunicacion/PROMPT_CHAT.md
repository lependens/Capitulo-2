# Prompt para el chat que ejecuta el estudio 08

---

Vamos a ejecutar el **estudio 08 (robustez para la comunicación, post hoc declarado)** de `lependens/Capitulo-2`. Respóndeme en español.

**Lee primero:**
- `studies/08_robustez_comunicacion/README.md` y `config/thresholds_v8.json` (la lista cerrada de análisis).
- `articulo/REVISION_EXTERNA_1.md` (E2–E4).
- Los resultados de 03.2, 03.3, 03.5, 05 y 05.1.
- `docs/COMO_ACTUALIZAR.md`.

**Reglas:**
- Solo los análisis del JSON, todos, y se publican todos. Si alguno no se puede hacer tal cual (por ejemplo, porque falta una celda), dilo y propón la alternativa antes de hacer otra cosa.
- Importa el código de los estudios; no lo copies. E3 con el mismo LOSO y los mismos hiperparámetros del 03.2.
- Resultados en `studies/08_robustez_comunicacion/results/` e informe en su README, marcado como post hoc.
- Al acabar, avisa al chat del artículo de qué cifras cambian en la comunicación. Actualiza la fila de `ESTADO.md` y el registro de `docs/IDEAS_Y_MEJORAS.md`.
- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests`. GitHub con `gh api`. Puedes fusionar tus PR de código y resultados.
