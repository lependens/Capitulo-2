# Prompt del chat de ejecución del estudio 13

Pega esto en un chat nuevo del proyecto ET0 **cuando el estudio 11 esté cerrado** y las tres regiones estén en `datos_siar_v3` de Capitulo-1:

---

Responde y escribe todo en español, corto y sencillo. Ejecuta el estudio 13 (Navarra, Castilla y León y Madrid a ciegas) del repo `lependens/Capitulo-2`. Añade el repo con `add_repo` (acceso push) y clónalo; Capitulo-1, solo lectura.

**Lee primero:** `studies/13_navarra_cyl_madrid/README.md`, `config/thresholds_v13.json` (congelado: es la especificación; no lo cambies), `studies/11_aragon/` entero, `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Regla de oro:** nadie calcula ni mira la ET0 de estas regiones (tampoco `EtPMon`) hasta que las tres listas de estaciones estén en `main` con su SHA256. Si algo del plan no se puede hacer tal cual, para y propón la alternativa.

1. **Listas.** Catálogo con la regla de coordenadas de `src/openmeteo_et0/utm.py`, control de Baleares, PM fuera del repo, QA y recuentos de días. Di si están LE08 y las de Madrid. Comprueba que el control web–API del 11 se cumplió.
2. **Código.** Importa el del 11, sin copiarlo. Comprueba que reproduce M\* en Murcia, Castilla-La Mancha y Aragón. Lo que el JSON no fije, al docstring antes de ver ninguna ET0.
3. **Descarga** de Open-Meteo como en el 11, en el grupo `estudio06-descarga`, detrás de los anteriores y con el tope vigente. Comprueba la primera ejecución real. Publica los cortes de viento antes de calcular errores.
4. **Cálculo.** Aplica A0–A7 literalmente, región por región. Segunda cuenta independiente de cada cifra principal. Di si una o dos estaciones sostienen un veredicto y qué pasa quitando cada año. En Castilla y León, pon delante lo que pasa a 800 m o más.
5. **Cierre** según `docs/COMO_ACTUALIZAR.md` y aviso corto para el director con las cifras publicables. `prototipo_web/contrato_v1/regiones.json` lo edita el director.

**Reglas:** tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). GitHub con `gh api` (GraphQL da 403). Puedes fusionar tus PR de datos, código e informe. No toques el servidor ni la web. Explica la estadística con palabras sencillas y separa lo comprobado de lo supuesto. Cita SiAR (MAPA) y Open-Meteo. Al acabar cada fase, resume a Josep en pocas líneas y actualiza la fila 1j de `ESTADO.md`.
