# Prompt para el chat que construye el prototipo web

Copiar desde la línea siguiente hasta el final y pegarlo en un chat nuevo del proyecto.

---

Vamos a construir la **fase 1 del prototipo web Baleares («cuánto regar esta semana»)** del repositorio `lependens/Capitulo-2`. Respóndeme siempre en español.

**Lee primero:**
- `prototipo_web/README.md`: la especificación.
- `studies/03_2_loso_openmeteo_ml/` (`run.py`, `loso_common.py`, `loso_models.py`): entradas S0, calendario y HGB.
- `config/thresholds_v5.json` y `studies/05_balance_hidrico/balance.py`: cultivos y Kc de FAO-56.
- `studies/05_1_lluvia_kc_dual/` (error semanal y lluvia).
- `studies/06_andalucia_extremadura/terreno.py` (DEM de Copernicus).
- `src/openmeteo_et0/` (cliente y normalización de Open-Meteo).
- `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Esto es un producto, no un estudio:** no recalcules ni reinterpretes resultados. Los errores que se publican son los de los estudios. No cambies nada de `studies/` ni de `config/`: importa su código.

**Orden de trabajo:**
1. **Modelo de servicio.** Entrena HGB-S0 con las 9 estaciones de Baleares, cohorte 2004–2025.
   - Mismas entradas que el 03.2.
   - Hiperparámetros: los que más eligió el LOSO del 03.2. Documenta cuáles.
   - Guárdalo con `joblib`, con la versión de scikit-learn fijada, su SHA256 y una ficha JSON: entradas, rango de cada entrada y de altitud, y errores publicados con su estudio de origen.
   - Comprobación: aplicado a la cohorte, reproduce el orden de magnitud del 03.2. Que no salga mejor por estar entrenado con todo; si sale, dilo.
2. **Rejilla.** Puntos de tierra de Baleares cada ~0,05°, con:
   - la altitud del DEM de Copernicus;
   - la distancia a la estación SIAR más cercana;
   - la marca de dominio.

   Guarda `prototipo_web/datos/rejilla.csv`.
3. **Descarga y cálculo semanal** (`prototipo_web/semanal.py` y workflow `prototipo_web.yml`, lunes 05:15 UTC y `workflow_dispatch`):
   - **Descarga:** Open-Meteo `forecast` con `past_days=7`, `forecast_days=7` y las variables de S0, por lotes de coordenadas. Guarda la descarga cruda en `prototipo_web/datos/semanas/`, con un manifiesto, igual que las capturas.
     - Comprueba que las variables de `forecast` y `archive` son las mismas que usó el modelo. Si alguna difiere, documéntalo.
     - Respeta la cuota de Open-Meteo: el 06 la comparte hasta ~10 de diciembre.
   - **Cálculo:** ET0 corregida de la semana pasada y de la próxima por punto (más la de Open-Meteo cruda, para el aviso), lluvia de la semana pasada y referencia (promedio de la semana pasada con la climatología de la semana ISO 2004–2019 de la estación SIAR más cercana).
   - **Salida:** ficheros pequeños en `prototipo_web/site/data/` (uno por semana + `ultimo.json`).
4. **Página** (`prototipo_web/site/`, desplegada en GitHub Pages con `actions/deploy-pages`):
   - **Interfaz:** mapa Leaflet + OSM, clic o coordenadas, cultivo, fecha o fase, sistema de riego (eficiencia), marco de plantación o superficie.
   - **Resultado:** ET0 pasada y prevista con su error, lluvia y riego (ETc − lluvia efectiva, en mm y litros), en castellano y catalán si es sencillo.
   - **Estaciones SIAR:** muestra sus datos solo cuando los haya (fase 1b); mientras tanto, un enlace a su ficha de SIAR.
   - **Avisos:** fuera de Baleares, «no disponible»; fuera de dominio, aviso; el aviso de Open-Meteo crudo (+19 %); la previsión, experimental.
   - **Sin** cookies, analítica, formularios que envíen datos ni anuncios.
   - **Pie** con todas las fuentes y licencias del README.
5. **Servidor (opcional, fase 1):** un `prototipo_web/servidor/README.md` con el cron de respaldo, solo de lectura y salida, sin abrir puertos. Yo pego la salida de los comandos.
6. **Tests:** unidades del cálculo semanal y del balance de la página (por ejemplo, la necesidad de riego de un caso a mano). `PYTHONPATH=src python3 -m unittest discover -s tests`.
7. **Cierre de la fase 1:** URL de la página, captura, actualización de la fila de `ESTADO.md` y una línea en `docs/IDEAS_Y_MEJORAS.md` (registro de cambios).

**Reglas:**
- Sin ANN.
- GitHub con `gh api`. Puedes fusionar tus PR con los tests en verde y activar Pages en el repo; si no tienes permiso, dime qué pulsar.
- Si algo del plan no se puede hacer tal cual, para y propón la alternativa.
- Al acabar cada paso, resumen corto.
