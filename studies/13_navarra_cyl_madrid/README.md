# Estudio 13: Navarra, Castilla y León y Madrid a ciegas

Estado: **CRITERIOS CONGELADOS** (2026-12-30, con permiso de Josep), sin ejecutar: [`config/thresholds_v13.json`](../../config/thresholds_v13.json). Prompt: [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

Con estas tres regiones quedaría probada toda la península que tiene estaciones SIAR, salvo Galicia (estudio 12). M\* no ha visto ninguna de sus estaciones.

## Qué se hace

Lo mismo que en [Aragón](../11_aragon/README.md): M\* sin reentrenar, solo y combinado con la red, frente a la ET0 calculada en cada estación, 2020–2025. **Cada región se decide por separado.**

| | Navarra | Castilla y León | Madrid |
|---|---|---|---|
| Estaciones candidatas | 27 | 56 | 7 |
| Altitud | 267–484 m | 472–1.131 m | 466–553 m |
| A 800 m o más | 0 | **26** | 0 |
| Distancia a la más cercana (mediana) | 10 km | 21 km | 11 km |
| Papel | confirmatoria | confirmatoria | solo descriptiva |

**La duda está en Castilla y León.** Es alta y M\* aprendió con solo 7 estaciones por encima de 800 m. En Castilla-La Mancha, a esa altura el error subió al 13,7 %. Aquí hay 26 para medirlo bien.

## Cómo se decide

Navarra y Castilla y León, con la regla de Aragón:

| Si… | Entonces |
|---|---|
| M\* corrige la rejilla **y** su error semanal es ≤ 11 % | se puede servir como «comprobada», con su error |
| corrige, pero queda entre el 11 y el 15 % | como «experimental» |
| no corrige, o pasa del 15 % | no se sirve con este modelo |

Una franja de altitud o de viento con menos de 5 estaciones, sin mejora o con más del 15 % de error sale «sin error conocido».

**Madrid**, con 7 estaciones, no puede salir «comprobada». Como mucho, «experimental», diciendo con cuántas estaciones se midió.

## Datos que faltan

- **Navarra y Castilla y León:** las baja el recolector después de Aragón. **LE08 (Sahagún)**, de baja en octubre de 2026, hay que pedirla aparte.
- **Madrid:** en Capitulo-1 solo están M01 (hasta 2025), M02 (hasta noviembre de 2023) y M03 (hasta 2007). Faltan M04, M05, M06 y M102, y completar las otras.

## Orden y cupo

- **Después de cerrar el 11**, porque la red usa la ET0 de Aragón.
- Unas **16.000 llamadas** de Open-Meteo (90 estaciones): 3 días. La cola queda: 05.3 → 10 A y B → 10 C → 11 → **13** → `ecmwf_ifs025` del 06.4.
- Resultado estimado: finales de enero o primeros de febrero.

## Lo que no hace

No comprueba la previsión, la lluvia ni la montaña. No activa nada en la web.

## Fuentes

Sistema de Información Agroclimática para el Regadío (SiAR), Ministerio de Agricultura, Pesca y Alimentación. Open-Meteo.com (CC BY 4.0).
