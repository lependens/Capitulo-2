# Prompt del chat de ejecución del estudio 11

Pega esto en un chat nuevo del proyecto ET0 **cuando Aragón esté en `datos_siar_v3`** de Capitulo-1 y el PR de criterios esté fusionado:

---

Responde y escribe todo en español, corto y sencillo. Ejecuta el estudio 11 (Aragón a ciegas) del repo `lependens/Capitulo-2`. Añade el repo con `add_repo` (acceso push) y clónalo; Capitulo-1, solo lectura.

**Lee primero:** `studies/11_aragon/README.md`, `config/thresholds_v11.json` (congelado: es la especificación; no lo cambies), `studies/10_mas_regiones/` (README, `datos.py`, `referencia.py`, `lista.py`, `openmeteo.py`, `run.py`, `verificar.py`), `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Regla de oro:** nadie calcula ni mira la ET0 de Aragón (tampoco `EtPMon`) hasta que la lista de estaciones esté en `main` con su SHA256. Si algo del plan no se puede hacer tal cual, para y propón la alternativa.

**1. Antes de abrir ninguna ET0**
- Catálogo de HU, TE y Z desde el guardado por el 06, con las coordenadas de HU04 y HU06 corregidas con las UTM. Añade un test que compare grados y UTM en todas las estaciones del estudio.
- Comprueba si HU11 está en `datos_siar_v3`. Si no está, dilo y sigue sin ella.
- Comprueba el resultado de la comparación web–API (3 estaciones, 30 días). La hace el chat de datos SIAR con `siar-sync/recolector_web/comparacion/web_api.py` de Capitulo-1; tú no tocas el servidor. Si no cumple el JSON, para y avisa.
- Control de Baleares, PM **fuera del repo**, QA y recuentos de días. La web nueva de SiAR deja en blanco las horas de las 00:00: comprueba que eso no quita días válidos.
- Lista de estaciones en `main` con SHA256.

**2. Código y descarga**
- Importa el código del 10 y del 07, sin copiarlo. Pruébalo con datos inventados y comprueba que reproduce M\* en Murcia y Castilla-La Mancha (8,61 % y 9,67 %).
- Lo que el JSON no fije, escríbelo en el docstring **antes** de ver ninguna ET0.
- Workflow de Open-Meteo como el del 10, en el grupo `estudio06-descarga` y **detrás de la parte C del 10**. El `ecmwf_ifs025` del 06.4 espera a que acabes. Usa el tope vigente en `estudio10_openmeteo.yml` y descuenta lo que hayan gastado los demás ese día. Comprueba la primera ejecución real.
- Publica los cortes de los tercios de viento antes de calcular errores.

**3. Cálculo e informe**
- Aplica la regla A1–A6 literalmente.
- Haz una segunda cuenta independiente de la cifra principal.
- Mira los resultados por estación: di si una o dos sostienen un veredicto, y qué pasa quitando cada año.
- Explica la estadística con palabras sencillas. Separa lo comprobado de lo supuesto. Lo que se te ocurra después de ver los datos es *post hoc*: con fecha y sin cambiar la regla.

**4. Cierre** según `docs/COMO_ACTUALIZAR.md`, y un aviso corto para el director con las cifras publicables. `prototipo_web/contrato_v1/regiones.json` lo edita el director.

**Reglas:** tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). GitHub con `gh api` (GraphQL da 403). Puedes fusionar tus PR de datos, código e informe. No toques el servidor, la web ni la captura `estudio10_ecmwf`. Cita SiAR (MAPA) y Open-Meteo. Al acabar cada fase, resume a Josep en pocas líneas y actualiza la fila 1h de `ESTADO.md`.
