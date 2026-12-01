# Estudio 06: Andalucía y Extremadura — distancia de cruce, media modelo + red, terreno y fuente con licencia

Estado: **PLAN**, criterios congelados en `config/thresholds_v6.json` al fusionar el PR que los crea (2026-12-01), **antes de que exista en el repo ningún dato de PM de estas regiones**. Prompt de ejecución en `PROMPT_CHAT.md`. **Adenda 1** (`config/thresholds_v6_1.json`, antes de ver ninguna PM): QA de estación automático y estructural (la auditoría forense de Capitulo-1 solo existe para Baleares), prefijos de provincia del catálogo SIAR y prefiltro de descarga por fechas de alta y baja.

## Por qué

Baleares ha dado todo lo que podía: con 8 estaciones de entrenamiento, cualquier dato que cambie por estación (altitud, coordenadas, costa, distancia a la red) actúa como identificador, y las distancias a la red solo son de 10–30 km o de más de 90 km. Andalucía y Extremadura tienen muchas más estaciones, relieve, interior y distancias intermedias. Aquí se responde lo que el servicio necesita:

1. **¿A partir de qué distancia a la red compensa el modelo?** (curva con exclusión por radio, L4)
2. **¿Se replica la media modelo + red** confirmada en Baleares en 2026 (03.5)?
3. **¿Debe bajar el peso de la red con la distancia?** (L21; Menorca lo sugiere)
4. **¿Ayuda el terreno?** (L17, por fin con estaciones suficientes)
5. **¿Da lo mismo AgERA5 (licencia CC-BY) que Open-Meteo?** (L14, en paralelo con el 03.4)

## Diseño (detalle en el JSON)

- **Estaciones:** todas las SIAR de Andalucía y Extremadura con al menos 8 años buenos en 2004–2019 y 3 en 2020–2025. La lista se publica con SHA256 **antes** de entrenar.
- **Referencia:** PM_FAO56_V1 con el mismo código que Baleares; control: debe reproducir Baleares.
- **Validación:** leave-one-station-out con todas (r = 0) y, en 40 estaciones elegidas al azar (semilla fija), exclusión por radio de 25, 50, 75 y 100 km: se quitan del modelo, de la IDW, de la vecina y del AHC todas las estaciones a menos de r km.
- **Modelos:** solo HGB, con hiperparámetros elegidos una vez en DESARROLLO. Sin ANN.
- **Fuentes:** Open-Meteo (investigación) y AgERA5 (con licencia) en paralelo.

### Métodos

| Método | Qué es |
|---|---|
| OM crudo, AgERA5 crudo | lo que da cualquiera gratis |
| OM + AHC | coeficiente mensual transferido |
| PM vecina, IDW | la red |
| HGB-S0, HGB-S0 con AgERA5 | el modelo del proyecto |
| **media** | 0,5 × HGB-S0 + 0,5 × IDW (confirmada en Baleares) |
| **media según distancia** | el peso del modelo sube de 0,5 a 1 al alejarse de la red; los dos cortes se eligen en DESARROLLO |
| HGB-S0 + terreno | altitud relativa a la celda, pendiente, orientación, posición en el relieve (TPI 1/5/20 km), distancia a la costa |
| HGB-S2, media S2 | con termohigrómetro (informativo) |

### Hipótesis

| | Pregunta | Se cumple si |
|---|---|---|
| H6.1 | ¿Se replica la media? | r = 0: gana a HGB-S0 y a la IDW (IC < 0) |
| H6.2 | ¿Gana el modelo lejos de la red? | r ≥ 50 km: HGB-S0 gana a la IDW; se publica la **distancia de cruce** |
| H6.3 | ¿Peso según distancia? | r ≥ 50 km: mejora a la media fija |
| H6.4 | ¿Ayuda el terreno? | mejora en el conjunto y en estaciones de más de 400 m |
| H6.5 | ¿AgERA5 sirve? | equivalente a Open-Meteo (± 0,05) o mejor |

La regla de interpretación convierte cada resultado en una fila de la tabla de decisión del servicio (JSON).

## Ejecución prevista

| Paso | Qué | Dónde |
|---|---|---|
| 0 | **Ya, sin esperar a la PM:** catálogo de estaciones (coordenadas, altitud) y descarga de Open-Meteo y AgERA5 para esos puntos. No rompe el prerregistro | servidor o Actions |
| 1 | PM de las estaciones con el código de Capitulo-1 y control con Baleares | servidor (Josep) + chat |
| 2 | Lista de estaciones incluidas (publicada con SHA256) y descriptores de terreno | chat |
| 3 | Hiperparámetros, LOSO r = 0, exclusión por radio | Kaggle (HGB con ~1 M de filas: varias horas) |
| 4 | Informe, regla, cierre | chat |

**Almacenamiento:** los crudos de cientos de estaciones no caben bien en git. Se guardan en el servidor (o como assets de una release) con su manifiesto y SHA256 en el repo; en el repo, solo tablas procesadas comprimidas.

## Riesgos

- Referencia calculada y estaciones en parcelas de regadío (como en Baleares).
- Hiperparámetros fijos para todos los ajustes: por coste; declarado.
- La curva de radio usa 40 estaciones; sus IC lo reflejan.
- Descargar Open-Meteo para cientos de puntos y 22 años lleva días con la API gratuita: hay que empezar ya.
