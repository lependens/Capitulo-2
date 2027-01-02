# Estudio 15: ¿un modelo por zona o uno para todos?

Estado: **CRITERIOS ESCRITOS (2027-01-02), sin calcular nada.** Se congelan cuando se fusione el PR que crea este archivo. Especificación: [`config/thresholds_v15.json`](../../config/thresholds_v15.json); si algo no coincide, manda el JSON. Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## La idea (Josep)

Hoy la península usa un solo modelo, M\*, hecho con Andalucía y Extremadura. ¿Sería mejor uno de cada comunidad? ¿O uno por clima, por altura o con todas las estaciones?

## Qué se compara

Todos con la misma receta. Solo cambia con qué estaciones aprenden.

| Modelo | Aprende con | ¿Vale para una región nueva? |
|---|---|---|
| **M\*** (el actual) | Andalucía y Extremadura | sí |
| Propio | solo su comunidad | no |
| Gran zona | sur, este o centro | no |
| Nacional | las 251 | sí |
| Por clima | tres grupos de clima parecido | sí |
| Por altura | menos de 200 m, 200–500 m, 500 m o más | sí |
| Parecidas | las 60 de clima más parecido | sí |

## Dos fases

**1. Elegir (ya hay datos).** Andalucía, Extremadura, Murcia, Castilla-La Mancha y C. Valenciana. Se esconden grupos enteros de estaciones vecinas y se mira quién acierta más, solo con 2017–2019. Sale un **finalista** entre los que valen para una región nueva, y se guarda cerrado.

**2. Examen a ciegas.** El finalista contra M\* en **Aragón, Navarra y Castilla y León**, que nadie ha mirado. Gana si mejora 0,5 puntos o más y la diferencia no se explica por qué estaciones tocaron.

**Ojo con el orden:** el finalista tiene que estar en `main` antes de que el estudio 11 abra la ET0 de Aragón. Si no llega, Aragón no cuenta en el examen.

## Lo que ya sabíamos

- En Castilla-La Mancha y Murcia, el modelo propio **empata** con M\* (07.1).
- En la C. Valenciana, añadir Murcia y Castilla-La Mancha **empeora**: 11,6 % frente a 10,5 % (10). Más datos no siempre ayudan.
- **La altura no manda igual en todas partes.** En la C. Valenciana falla más la costa baja que el interior alto. Por eso se prueban grupos de clima además de grupos de altura.

## Qué no cambia

Ni la web, ni las cifras publicadas, ni las reglas de los estudios 11 y 13.

## Límites

- Cerca de las estaciones, lo que se sirve es la mezcla con la red, y ahí la diferencia entre modelos se nota menos.
- Las estaciones están en zonas de riego: no se comprueba la montaña.

## Fuentes

Sistema de Información Agroclimática para el Regadío (SiAR), Ministerio de Agricultura, Pesca y Alimentación; Open-Meteo.com (CC BY 4.0).
