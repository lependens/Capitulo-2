# Estudio 05.3: la lluvia de una finca sin pluviómetro (Andalucía y Extremadura)

Estado: **PLAN (2026-12-28).** Criterios en [`config/thresholds_v5_3.json`](../../config/thresholds_v5_3.json), que se congelan al fusionar el PR que los crea, **antes de comparar ninguna fuente**. Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

En Baleares (05.2), sumar los pluviómetros de AEMET a los de SIAR baja el error semanal de la lluvia de 5,8 mm (Open-Meteo) a 3,6 mm, y Josep lo ha elegido para la web. **La península no se puede dar por hecha:** la red es menos densa, hay relieve y otro tipo de lluvia. Regla del proyecto: ninguna región nueva se sirve sin comprobarla con sus propias estaciones.

Con 126 estaciones en vez de 9, este estudio puede dar una respuesta más firme que el de Baleares.

## Qué se compara

| Fuente | Qué es |
|---|---|
| R0 | Open-Meteo, la de la web hoy |
| R2 | Interpolación de los pluviómetros SIAR |
| **R4** | Interpolación de SIAR + AEMET (candidata) |
| R4 del lunes | R4 de lunes a jueves y R2 de viernes a domingo: lo que se vería el lunes, porque AEMET publica con unos 3 días de retraso |

La verdad es el pluviómetro SIAR de cada estación, que no entra en su propia estimación. Tampoco los pluviómetros a menos de 2 km. Radar y satélite quedan fuera: en el 05.2 no aportaron.

## Hipótesis y decisión (detalle en el JSON)

| | Se cumple si |
|---|---|
| H53.1 | R4 mejora a Open-Meteo en ≥ 1 mm/semana, con los dos intervalos por debajo de 0 |
| H53.2 | R4 mejora a R2, con los dos intervalos por debajo de 0 |
| H53.2b | R2 mejora a Open-Meteo en ≥ 1 mm/semana, con los dos intervalos por debajo de 0 |
| H53.3 | R4 mejora el riego en ≥ 2 puntos en 4 de 6 cultivos |

- **H53.1 y H53.2:** la web usa SIAR + AEMET.
- **Solo H53.2b:** la web usa SIAR.
- **En otro caso:** sigue Open-Meteo con su aviso.
- La decisión se aplica por comunidad, y H53.3 no la cambia.

## Lo aprendido que se aplica aquí

- **Se limpia la verdad antes de comparar**, con una regla fija: un pluviómetro atascado marca 0 mientras a sus vecinos les llueve.
- **La unidad es la estación**, no la estación-año (auditoría estadística). El *bootstrap* remuestrea estaciones enteras; en palabras sencillas, pregunta qué habría salido con otras estaciones parecidas.
- **La regla decide sin tensiones:** en el 05.2 quedaron dos por resolver a mano.

## Lo que ya se sabe

- **Comprobado (2026-12-28), solo recuento de días:** los 126 ficheros SIAR existen; 124 tienen lluvia en al menos el 90 % de los días de 2020–2025, y 122 en enero–octubre de 2026. No se ha mirado ningún error.
- **Por comprobar en la fase 0:** cuántos pluviómetros AEMET hay y con qué huecos, y el límite de días por petición.
- **Expectativa, no resultado:** SIAR + AEMET debería ganar a Open-Meteo, con menos ventaja lejos de los pluviómetros.

## Coste

- AEMET: gratis, con el secreto `AEMET_API_KEY`. **La clave caduca hacia el 12 de enero.**
- Open-Meteo: la lluvia de 126 puntos, **unas 22.500 llamadas ponderadas** (3–4 días con un tope de 7.000 diarias). Empieza cuando acabe la descarga del 06.4 (hacia el 31-12) y respeta el tope de 9.000 diarias entre todos.
- Cálculo: local, sin Kaggle.

## Riesgos

- El pluviómetro SIAR es verdad y también fuente: R2 y R4 comparten con él el tipo de aparato y el día civil, y eso puede favorecerlas.
- Las estaciones están en zonas regables y llanas: en la montaña no se sabe.

Fuentes de datos: SiAR (MAPA), AEMET y Open-Meteo.
