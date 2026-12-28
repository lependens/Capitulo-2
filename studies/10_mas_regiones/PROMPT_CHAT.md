# Prompt del chat de ejecución del estudio 10

Pega esto en un chat nuevo del proyecto ET0, **después** de fusionar el PR que congela los criterios:

---

Responde y escribe todo en español. Ejecuta el estudio 10 (Comunitat Valenciana y previsión en más regiones) del repo `lependens/Capitulo-2`. Añade el repo con `add_repo` (acceso push) y clónalo; Capitulo-1, solo lectura.

**Lee primero:** `studies/10_mas_regiones/README.md`, `config/thresholds_v10.json` (congelado: es la especificación; no lo cambies), `studies/07_validacion_externa/` (README, `datos.py`, `referencia.py`, `lista.py`, `run.py`), `studies/07_1_local_sin_altitud/run.py`, `studies/06_4_prevision_peninsula/`, `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Regla de oro:** nadie calcula ni mira la ET0 de la Comunitat Valenciana (tampoco `EtPMon`) hasta que la lista de estaciones esté publicada en `main` con su SHA256. Si algo del plan no se puede hacer tal cual, para y propón la alternativa.

**Hoy mismo, sin esperar a nada:**
1. **Catálogo y lista.** Catálogo de A, CS y V desde el guardado por el 06. Referencia PM fuera del repo, control de Baleares y lista de incluidas, mirando solo recuentos y QA. Si existe `Capitulo-1/cierre_chatgpt/resultados/15_inventario_valencia.md`, contrástalo.
2. **Código de las partes A y B**, importando el del 07 y el 07.1 sin copiarlo, probado con datos sintéticos. Comprueba que tu cadena reproduce M\* en Murcia y Castilla-La Mancha (8,6 % y 9,7 % de MAE semanal, 07).
3. **Workflow de descarga** de Open-Meteo, con el modelo del 07: no baja nada mientras al 06.4 o al 05.3 les quede algún trozo. Con el resto de tareas, ningún día debe pasar de 9.000 llamadas.
4. **La cifra de la UPV.** Busca en el original el MAE diario de 0,24–0,30 mm/día y anota página o tabla. No rodees muros de pago: si hace falta, pide el PDF a Josep.

**Después:**
5. **Partes A y B**, en cuanto estén los datos. Aplica la regla literalmente.
6. **Parte C**, solo con la fase A del 06.4 cerrada: descarga de *previous runs*, cálculo y regla.
7. **Informe:** resultados, `interpretation.json` y manifiesto. Contrasta la cifra principal con una segunda cuenta independiente. Mira los resultados por estación: di si una o dos sostienen un veredicto. Explica la estadística con palabras sencillas.
8. **Cierre** según `docs/COMO_ACTUALIZAR.md` y un aviso corto para el director con las cifras publicables. `prototipo_web/contrato_v1/regiones.json` lo edita el director.

**Reglas:** tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). GitHub con `gh api` (GraphQL da 403). Comprueba la primera ejecución real de cada workflow nuevo. Puedes fusionar tus PR de datos, código e informe. No toques la captura `estudio10_ecmwf`. Distingue lo comprobado de lo supuesto y cita SiAR (MAPA), Open-Meteo y ECMWF. Al acabar cada fase, resume a Josep en pocas líneas y actualiza la fila 1f de `ESTADO.md`.
