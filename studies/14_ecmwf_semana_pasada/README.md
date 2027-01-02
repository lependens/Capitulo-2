# Estudio 14: la semana pasada con ECMWF en lugar de Open-Meteo (Baleares)

Estado: **CRITERIOS CONGELADOS (2027-01-02), antes de que empiece el examen.** Especificación: [`config/thresholds_v14.json`](../../config/thresholds_v14.json); si algo no coincide, manda el JSON. Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## La pregunta

La web calcula la ET0 de la semana pasada con Open-Meteo y las estaciones SIAR. ¿Cuánto se pierde si usamos nuestras capturas de ECMWF? Sus datos son abiertos (CC BY 4.0), también para uso comercial.

## Qué se compara

| Método | Qué es |
|---|---|
| **Actual** | Modelo con Open-Meteo + red SIAR, lo que enseñó la web cada lunes |
| **Con ECMWF** | Modelo con ECMWF + la misma red. El modelo ya estaba entrenado y no se toca |
| **Red sola** | Solo la interpolación de las estaciones |

Cada estación se evalúa como si no existiera, para imitar una finca sin estación.

## El examen

- **39 semanas:** del 4 de enero al 3 de octubre de 2027. Incluye toda la temporada de riego.
- Se ejecuta **a partir del 11 de octubre de 2027**. Hasta entonces nadie mira los errores; solo se cuenta si faltan capturas.

| | Pregunta | Se cumple si |
|---|---|---|
| H14.1 | ¿ECMWF pierde poco? | con un 95 % de confianza, no falla más de 2 puntos por encima del actual |
| H14.2 | ¿El error es aceptable? | 10 % o menos por semana |
| H14.3 | ¿Llegan las capturas? | al menos el 95 % de los días, antes del lunes a las 06:00 |
| H14.4 | ¿Y la red sola? | el mismo límite que H14.1 |

**Regla:** si se cumplen las tres primeras, ECMWF puede sustituir a Open-Meteo en la semana pasada. Si no, seguimos igual. El cambio lo decide Josep.

## Por qué 2 puntos

Es el margen que ya usa el estudio 04 para ECMWF. Además, el director hizo antes un cálculo con predicciones ya publicadas de 2024–2025: 7,3 % con ECMWF, 6,8 % con Open-Meteo y 7,8 % con la red sola. Con una sola temporada, un margen más pequeño no se podría demostrar.

## Un detalle técnico

La pasada de ECMWF de las 00 h no cubre entero el mismo día, porque en España el día empieza una o dos horas antes. Se usa la de las 12 h del día anterior.

## Límites

- Solo Baleares, 9 estaciones y una temporada.
- No dice nada de Andalucía y Extremadura: haría falta una adenda con su propio modelo.
- No trata la previsión: eso lo responde el [04](../04_prevision_et0/README.md) en noviembre.

## Coste

Nada de Open-Meteo ni del servidor: las capturas ya se guardan solas.

## Fuentes

ECMWF (datos abiertos, CC BY 4.0), Open-Meteo (CC BY 4.0) y Sistema de Información Agroclimática para el Regadío (SiAR), Ministerio de Agricultura, Pesca y Alimentación.
