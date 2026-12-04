# Prototipo web Baleares: «cuánto regar esta semana»

Estado: **PLAN** (2026-12-04, aprobado por Josep). Prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

No es un estudio prerregistrado: es un **producto de prueba** que usa lo que ya está decidido. No se sacan conclusiones científicas de él. Los errores que publica son los medidos en los estudios (03.2, 05.1, 03.5); el prototipo no los recalcula.

## Qué hace

Una página web pública y gratuita, **sin anuncios, sin cookies, sin analítica y sin guardar datos personales**. El usuario pincha en el mapa o escribe sus coordenadas, elige cultivo y sistema de riego, y ve:

1. **ET0 de la semana pasada** en su punto, corregida con HGB-S0, con su error publicado (~10 % semanal, 05.1).
2. **Lluvia de la semana pasada** (Open-Meteo, con el aviso de que reparte la lluvia en más días, 05.1). Se sustituirá por lo que decida el 05.2.
3. **ET0 prevista para la semana que viene**, de dos formas:
   - la previsión de Open-Meteo pasada por HGB-S0, marcada como **experimental** hasta que el 04 la valide;
   - una referencia: el promedio de la semana pasada con la climatología (~14 % de error, prueba exploratoria del 2026-12-03).
4. **Necesidad de riego** de la semana: en mm y en litros por árbol o por m², según el cultivo (Kc de FAO-56, los mismos que el 05) y la eficiencia del sistema.
5. **Aviso:** Open-Meteo sin corregir sobreestima la ET0 un ~19 % en Baleares (01), y los riegos «inteligentes» que lo usan riegan de más.

**En la ubicación de una estación SIAR**, la página muestra los datos de la propia estación, citando a SIAR, y no el modelo.

**Fuera de Baleares** muestra «todavía no disponible» hasta que se cierren el 06 y el 07. También marca «fuera de dominio» si la altitud del punto queda fuera del rango de las estaciones de entrenamiento.

## Arquitectura (sin servidor expuesto)

| Pieza | Dónde | Qué hace |
|---|---|---|
| Modelo de servicio | `prototipo_web/modelo/` | HGB-S0 entrenado una vez con las 9 estaciones de Baleares (2004–2025, cohorte del 03.2) y los hiperparámetros del 03.2. Se guarda con versión de scikit-learn, SHA256 y ficha (inputs, rango de dominio, errores publicados) |
| Rejilla | `prototipo_web/datos/rejilla.csv` | Puntos de tierra de Baleares cada ~0,05° (~5 km), con altitud del DEM de Copernicus (el mismo del 06) y distancia a la estación SIAR más cercana |
| Descarga semanal | GitHub Actions, lunes por la mañana | Open-Meteo `forecast` con `past_days=7` y `forecast_days=7` para toda la rejilla. Los datos se guardan en el repo, así no se depende de Open-Meteo en el momento de la consulta |
| Cálculo semanal | el mismo workflow | Aplica el modelo, calcula ET0 pasada y prevista, lluvia y referencia climatológica. Escribe ficheros JSON pequeños en `prototipo_web/site/data/` |
| Página | GitHub Pages (`prototipo_web/site/`) | HTML + JS estático. El mapa usa Leaflet con teselas de OpenStreetMap, citadas. El balance por cultivo se calcula en el navegador |
| Servidor de casa (`iaserver`) | opcional | Copia de respaldo del mismo script por cron, **sin exponer nada a internet** (solo conexiones salientes). Fase 1b: aporta los datos SIAR de la semana para mostrar las estaciones y, cuando lo decidan O1 y L25, la media modelo + red cerca de las estaciones |

**Climatología de referencia:** semana ISO de 2004–2019 de la ET0 SIAR de la estación más cercana. Es provisional; si se quiere por punto, se usa el histórico corregido de la rejilla.

## Fases

| Fase | Contenido | Espera a |
|---|---|---|
| 1 | Modelo de servicio, rejilla, workflow semanal, página con ET0 pasada y prevista, lluvia y riego por cultivo | nada (la descarga de la rejilla es pequeña: unos 250 puntos, una llamada por punto a la semana) |
| 1b | Datos SIAR de la semana (servidor) en las estaciones; media modelo + red cerca de ellas | O1 / L25 (finales de diciembre) |
| 2 | Boletín de los lunes por correo (ubicaciones y cultivo), con un servicio externo con doble opt-in, política de privacidad y baja con un clic. Los correos **no** se guardan en el servidor ni en el repo | Fase 1 funcionando |
| 3 | Lluvia del 05.2, previsión validada del 04, extensión a la península | 05.2, 04, 06, 07 |

## Fuentes y atribución (en el pie de la página)

- **SiAR**, Ministerio de Agricultura, Pesca y Alimentación: datos de las estaciones y referencia de entrenamiento.
- **Open-Meteo.com**, CC BY 4.0; API gratuita de uso no comercial. Por eso no hay anuncios ni cobro.
- **ECMWF** (modelo IFS que sirve Open-Meteo) y **Copernicus DEM** (altitud), con sus atribuciones.
- **OpenStreetMap** (mapa).
- FAO-56 (Kc).
- Proyecto ET0 (TFG/TFM de Josep).

## Lo que la página debe decir con honestidad

- El error es **semanal ~10 %**. Más allá de eso, lo que más se equivoca es la lluvia y el Kc.
- La previsión es experimental.
- Es una herramienta de apoyo, no sustituye al asesoramiento técnico.
- Fuera de Baleares no hay error conocido.
