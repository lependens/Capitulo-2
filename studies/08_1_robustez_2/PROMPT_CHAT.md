# Prompt para el chat que ejecuta el estudio 08.1

---

Vamos a ejecutar el **estudio 08.1 (robustez 2, post hoc declarado)** de `lependens/Capitulo-2`. Respóndeme en español. Puede ser el mismo chat que hizo el 08.

**Lee:**
- `studies/08_1_robustez_2/README.md` y `config/thresholds_v8_1.json` (la lista cerrada).
- `articulo/REVISION_EXTERNA_2.md`.
- El código y los resultados del 08, que hay que reutilizar importándolos.

**Reglas:**
- Solo lo del JSON, todo, y se publica todo. Si algo no se puede hacer tal cual, dilo antes.
- **E12:** las fechas de los ciclos del IFS, de la página oficial de cambios de ECMWF, citada.
- **Resultados:** en `studies/08_1_robustez_2/results/` e informe en su README, marcado como post hoc.
- **Al acabar:** escribe un aviso para el chat del artículo con lo que cambia en la comunicación (como hizo el 08), actualiza la fila de `ESTADO.md` y el registro de IDEAS.
- **GitHub y tests:** tests en verde; GitHub con `gh api`; puedes fusionar tus PR de código y resultados.
