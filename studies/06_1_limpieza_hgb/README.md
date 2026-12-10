# Estudio 06.1: limpieza de la referencia y HGB renovado (Andalucía y Extremadura)

Estado: **EN EJECUCIÓN** (fase 1 hecha: sale J01). Criterios en [`config/thresholds_estudio_06_1.json`](../../config/thresholds_estudio_06_1.json), congelados al fusionar el PR que los crea (2026-12-10). El nombre del fichero es distinto de `thresholds_v6_1.json`, que es la adenda 1 del 06. Prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

La [revisión del director del 06](../06_andalucia_extremadura/README.md#revisión-del-director-2026-12-10) dejó tres cosas:

- **HGB-S0 falla mucho en AL12, GR10 y J04** (740–800 m). Sospecha: J01 (Huesa, 779 m), con una PM muy por encima de Open-Meteo, entra en el entrenamiento y, a través de la altitud, el modelo copia su error a las estaciones de altura parecida.
- **Sin la altitud, HGB-S0 mejora** de 0,627 a 0,569 mm/día y empata con la IDW. Con 2017–2019, su sesgo baja de +0,12 a +0,03.
- **El coeficiente mensual (Open-Meteo × AHC) gana a HGB-S0** en el conjunto.

El objetivo es un **método sin red del día que gane a Open-Meteo × AHC** y, si se puede, una media mejor.

## Lo importante del diseño

- **Los datos de 2020–2025 de estas regiones ya se han mirado en el 06.** Si se probaran 7 modelos y se eligiera el que mejor sale en ese mismo test, la cifra saldría optimista. Por eso **el modelo se elige solo con 2004–2019**; 2020–2025 es una segunda lectura, y **la prueba de verdad es el 07** (regiones sin mirar; adenda 7.3).
- **Primero se limpia, después se entrena.** La lista de estaciones excluidas se publica antes de ajustar ningún modelo.
- **Lección del 06:** un resultado cuenta como **sólido** solo si también aguanta con la estación como unidad (bootstrap jerárquico). El modelo mixto no se usa.

## Fase 1: limpieza

Con los datos de 2004–2019, cada estación se compara con las demás en cuatro detectores. Se marca la que se sale mucho («z robusto» > 4: muy por encima de lo normal en la red).

| | Detector | Qué detecta |
|---|---|---|
| Q1 | PM frente a la IDW de sus vecinas | una referencia que no cuadra con su entorno |
| Q2 | PM frente a Open-Meteo | un sesgo raro respecto a la rejilla |
| Q3 | PM frente a `EtPMon` de SIAR | un cálculo que no cuadra con el de SIAR |
| Q4 | días con PM > 12 mm/día (> 0,2 %) | valores imposibles |
| Q5 | deriva de PM / IDW > 2 % al año | sensor que se degrada (solo informativo) |

**Regla:** fuera del entrenamiento y de la red (IDW, vecina y AHC) si la marcan **dos o más** de Q1–Q4. J01 sale en todo caso, y se dice si la regla la habría marcado. Si salen más de 15, se para y se consulta.

## Fase 2: modelos

Siete candidatos, todos HGB con los hiperparámetros del 06:

| | Candidato | Qué prueba |
|---|---|---|
| B0 | S0 con altitud, datos limpios | ¿basta con limpiar? |
| B1 | S0 sin altitud | quitar la etiqueta |
| B2 | B1 + terreno relativo (pendiente, TPI, costa…; sin altitud absoluta) | ¿el terreno ayuda sin hacer de etiqueta? |
| B3 | B1 + ventana (medias de 3 y 7 días de Open-Meteo, solo días pasados) | contexto temporal |
| B4 | B1 + terreno relativo + ventana | todo junto |
| B5 | B4 entrenado con 2017–2019 | datos homogéneos (IFS) |
| B6 | B1 entrenado con 2017–2019 | ídem, sin extras |

**Selección:** 5 grupos de estaciones por zona. Cada candidato se entrena con 4 grupos y predice el quinto en 2017–2019. Gana el de menor error semanal (MAE de la suma semanal en %); si uno más sencillo queda a menos de 0,2 puntos, gana el sencillo. El ganador es **M\***.

**Evaluación:** dejando fuera una estación cada vez (LOSO), en 2020–2025, para M\*, B0, B1 y B2. Rivales: Open-Meteo × AHC, IDW, la media del 06 y PM_VIENTO.

## Hipótesis

| | Pregunta | Se cumple si |
|---|---|---|
| H61.1 | ¿Sin red, gana al coeficiente mensual? | error semanal de M\* < el de Open-Meteo × AHC (IC < 0) |
| H61.2 | ¿Es alternativa a la red? | M\* equivalente a la IDW (margen del 5 % de la ET0 semanal) o mejor |
| H61.3 | ¿Mejora la media? | 0,5 M\* + 0,5 IDW gana a la media del 06 |

**Regla, fijada antes:**
1. **H61.1 sólida:** M\* es el método sin red candidato del servicio peninsular, pendiente del 07. Solo con el IC principal: indicio. **No:** sin red se queda Open-Meteo × AHC (o el mapa del 06.2).
2. **H61.2 sí:** M\* sirve donde no hay estación; si no, cerca de la red mandan la IDW o la media.
3. **H61.3 sólida:** la media del servicio pasa a usar M\*.
4. **Siempre:** M\* y su media van al 07 como prueba ciega (adenda 7.3) y se aplican, sin reentrenar, a Baleares (informativo).

**Informativos:** todos los candidatos entre sí (terreno sin altitud, ventana, periodo); por banda de altitud y por región; AL12, GR10, J04 y J01 por separado; curva de radio de M\* a 50 y 100 km; B7 con Open-Meteo + AgERA5 (no es candidato: AgERA5 llega con ~8 días de retraso); 2026.

## Ejecución prevista

| Paso | Qué | Dónde |
|---|---|---|
| 0 | PM de las 127 con `referencia.py` del 06 (fuera del repo), como en el 06 | chat |
| 1 | Detectores y lista de excluidas, en un PR **antes** de entrenar | local |
| 2 | Selección (35 ajustes) | local o Kaggle |
| 3 | LOSO de M\*, B0, B1 y B2 + radio (~600 ajustes) | Kaggle CPU, 2–4 h |
| 4 | Informe, regla y cierre | chat |

## Ejecución

### Paso 0: PM (2026-12-10)

No se recalcula desde los crudos: se usa **la misma PM del 06** (assets `reference_ae.csv.gz` y `siar_inputs_ae.csv.gz` de la release `datos-06`), comprobada contra los SHA256 de [`lista.manifest.json`](../06_andalucia_extremadura/data/lista.manifest.json) (iguales). Es lo que pide el universo de los criterios («la misma PM_FAO56_V1 … y la misma cohorte que el 06»); recalcularla con SIAR Sync de hoy podría cambiarla. Fuera del repo, como en el 06. Para la fase 1 y la selección se trabaja con una copia **recortada a 2004–2019** (referencia, entradas SIAR y Open-Meteo): ningún dato de 2020 en adelante entra en memoria hasta que M\* esté escrito aquí.

### Fase 1: limpieza (2026-12-10, antes de ajustar ningún modelo)

Código: [`limpieza.py`](limpieza.py) (importa `run.py` del 06 y la red del 03.1.2 sin copiarlos). Decisiones de implementación (el JSON no las fija), fijadas antes de mirar ningún detector: L1 pool de la IDW = las 127 sin la propia estación; L2 filas con PM válida y la entrada de cada detector finita; L3 z robusto entre las 127; L4 Q5 = suma anual de PM / suma de IDW en días comunes, años con ≥ 300 días, pendiente en puntos porcentuales por año; L5 Q4 sobre los días con PM válida.

Datos: 685.730 días con PM válida en 127 estaciones (2004–2019; las mismas filas que el entrenamiento del 06).

**Resultado: sale 1 estación, J01** (Huesa). **La regla la habría marcado sola**: la marcan los cuatro detectores (Q1 z = 4,1; Q2 z = 4,7; Q3 z = 4,3; Q4 39 días > 12 mm/día, 0,68 %). Ninguna otra llega a dos marcas.

| Detector | Estaciones marcadas |
|---|---|
| Q1 vecinas | J01 |
| Q2 rejilla | J01 |
| Q3 `EtPMon` de SIAR | 18: J01 y 17 más (AL05, AL12, CC103, CO101, GR01, GR02, GR05, GR06, GR07, GR08, GR10, GR101, J02, J04, J06, J102, J14) |
| Q4 extremos | J01, MA06 (12 días, 0,21 %) |
| Q5 deriva (informativo) | ninguna (máximo 1,2 pp/año, GR101) |

Lectura: Q3 marca mucho porque casi todas las estaciones reproducen `EtPMon` de SIAR con mucha precisión (la dispersión entre estaciones es muy pequeña y el z robusto se dispara con poco); casi la mitad de las marcas (8 de 18) son de Granada, que puede calcular `EtPMon` de otra forma. Con una sola marca no excluyen. AL12, GR10 y J04, las de los fallos del 06, solo tienen la marca de Q3.

Ficheros: [`data/limpieza.csv`](data/limpieza.csv) (tabla de detectores), [`data/excluidas.csv`](data/excluidas.csv) (la lista, que usa también el 06.2) y [`data/limpieza.manifest.json`](data/limpieza.manifest.json) (SHA256: `limpieza.csv` `0c0831fa…2699`, `excluidas.csv` `8e5dd9d2…af5`).

## Riesgos

- El test ya se ha mirado: la conclusión fuerte la da el 07.
- La regla de limpieza se fija sabiendo que J01 era rara: por eso J01 sale explícitamente y se declara.
- Con hiperparámetros fijos, B3–B5 (más columnas) pueden estar algo en desventaja.
