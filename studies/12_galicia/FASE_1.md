# Estudio 12, fase 1: ¿se parecen MeteoGalicia y SIAR?

Estado: **CRITERIOS ESCRITOS (2026-12-31), sin calcular nada.** Se congelan cuando Josep fusione el PR que crea este archivo. La especificación es [`config/thresholds_v12_1.json`](../../config/thresholds_v12_1.json); si algo no coincide, manda el JSON. Prompt: [`PROMPT_FASE_1.md`](PROMPT_FASE_1.md).

**Código listo y probado con datos inventados (2027-01-01). Sin descargar ni mirar ningún valor.** Descarga: [`fase1_bajar.py`](fase1_bajar.py). Cálculo: [`fase1.py`](fase1.py), con lo que el JSON no fija escrito arriba del archivo. Segunda cuenta: [`fase1_segunda.py`](fase1_segunda.py). La descarga no pide nada antes del 8 de enero de 2027, para no mezclarse con la medida de 7 días del servicio.

## La pregunta

En Galicia aprenderíamos con los datos de MeteoGalicia. Antes hay que saber si sus aparatos dan una ET0 parecida a la de SIAR, y qué pasa con el viento: 60 de las 79 estaciones lo miden a 10 m y SIAR a 2 m.

## Con qué estaciones

Solo siete, y **ninguna es de las 79**: no se gasta nada del examen.

| MeteoGalicia | Frente a | Para qué |
|---|---|---|
| 19061 a 19064 | C01, C02, LU01 y LU02 | **Control.** Son casi seguro las mismas estaciones: si leemos bien los datos, tienen que coincidir |
| **Monforte (10171)** | LU02, a 1,9 km | **La que decide.** Tiene las cuatro variables, con viento a 10 m |
| Castro R. de Lea (10146) | LU01, a 0,2 km | Temperatura, humedad y radiación. No mide viento |
| Rozas (10505) | LU01, a 5 km | Informativa: solo 2017–2020 |

## Cómo se hace

1. **Control.** Las cuatro repetidas tienen que coincidir con SIAR en al menos el 90 % de los días. Así se comprueban las unidades y que el día empieza a la misma hora. Si no coinciden, se para ahí.
2. **Referencia.** Cuánto se diferencian dos estaciones SIAR vecinas. Ayuda a leer el resultado, no lo cambia.
3. **Monforte y Castro R. de Lea.** El viento de 10 m se pasa a 2 m con la fórmula de FAO-56 (se multiplica por 0,748). No se ajusta mirando el resultado.

## Adenda 1 (2027-01-01): los valores interpolados

[`config/thresholds_v12_1_1.json`](../../config/thresholds_v12_1_1.json). En Boimorto, MeteoGalicia da de 2020 a enero de 2023 temperaturas **interpoladas** (código 5), no las del aparato. El control habría fallado por eso, no por leer mal los datos.

- **El control usa solo días con código 1**, el de los datos medidos, en las cuatro estaciones. Hacen falta 300 días así por estación. Los límites y el 90 % no cambian.
- **Monforte y Castro R. de Lea se calculan dos veces:** con y sin los valores interpolados. Si el veredicto cambia, vale el peor.
- **Qué se sabía al escribirla:** 62 días de las cuatro de control. De Monforte, Castro R. de Lea y Rozas, ningún valor.

## Qué se decide

Con la suma de ET0 de cada semana, de 2020 a 2025:

| Resultado | Monforte frente a SIAR | Qué se hace |
|---|---|---|
| **Sigue** | sesgo de 5 % o menos y error de 8 % o menos, y además Castro R. de Lea cumple sus límites | fase 2 |
| **Sigue con aviso** | sesgo de 10 % o menos y error de 12 % o menos | decide Josep; el error se anunciaría «frente a MeteoGalicia» |
| **Para** | peor que eso | no se sigue sin saber la causa |

Límites de Castro R. de Lea: 0,5 °C en las temperaturas, 5 puntos en las humedades y 5 % en la radiación.

## Lo que esta fase no puede decir

- Con **una sola pareja completa** se descubre un problema grande, pero no se demuestra que las 79 sean buenas.
- Si difieren, puede fallar cualquiera de las dos redes. O pueden ser distintos los sitios: están a 1,9 km.
- La fórmula del viento supone hierba baja y terreno abierto. No sabemos si se cumple en las 60. Por eso la fase 2 separará los resultados de las estaciones de 10 m y de 2 m.

## Coste

Nada de Open-Meteo ni del servidor. El número de peticiones a MeteoGalicia depende de si el servicio admite pedir varios días de una vez; se prueba primero.

## Fuentes

MeteoGalicia (Xunta de Galicia), CC BY-SA 4.0; Sistema de Información Agroclimática para el Regadío (SiAR), Ministerio de Agricultura, Pesca y Alimentación; FAO-56, ecuación 47.
