# Estudio 04, fase A: análisis sencillo

Resumen en lenguaje llano del [informe exploratorio](README.md#fase-a-informe-exploratorio-2026-12-03). Las cifras son las mismas; si hay dudas, manda el informe.

## 1. Qué queríamos averiguar

La pregunta del estudio 04 es: **¿podemos decirle a alguien cuánta agua va a evaporar su finca los próximos 7 días, aunque no tenga estación meteorológica cerca?** Eso es lo que sirve para planificar el riego de la semana.

Para comprobarlo hacía falta un histórico de **previsiones del tiempo tal como se hicieron en su día**: por ejemplo, lo que el modelo meteorológico decía el lunes para el jueves. Después se compara con lo que de verdad pasó, que es la ET0 calculada con los datos de las estaciones SIAR.

La fase A es un **ensayo general**: montar la cadena, mirar qué sale y preparar las reglas del examen de verdad, que es la fase B. Por eso no da un veredicto.

## 2. Qué datos encontramos

- Open-Meteo guarda previsiones antiguas «a X días vista» **solo desde principios de 2024**. Hay dos versiones:
  - **`best_match`:** mezcla varios modelos meteorológicos. Es de uso no comercial.
  - **ECMWF IFS:** el modelo europeo. Se puede usar comercialmente y es el mismo que ya se captura cada día.
- El otro producto que pensábamos usar (`historical_forecast`) resultó no ser una previsión de verdad, sino casi lo que ya ha pasado. No sirve para esto.
- En resumen: **unos 2 años de datos, 9 estaciones de Baleares y 7 horizontes** (de mañana a dentro de 7 días).

## 3. Los «modelos» comparados, con lo que usa cada uno

Algunos son trucos sencillos que sirven de vara de medir y otros son modelos de aprendizaje automático.

| Nombre | Qué hace, en palabras sencillas | Qué datos usa |
|---|---|---|
| **Persistencia** | «Mañana será como ayer» | La ET0 medida ayer en las estaciones cercanas |
| **Climatología** | «Será lo normal para esta época del año» | La media histórica (2004–2019) de ese día del año |
| **Previsión cruda** | Fiarse tal cual de la ET0 que da Open-Meteo | Solo la ET0 prevista |
| **Previsión corregida (AHC)** | La previsión cruda multiplicada por un factor de corrección para cada mes | ET0 prevista + mes |
| **Modelo antiguo (03.2)** | El modelo que ya teníamos, entrenado con datos del pasado reciente (no con previsiones), aplicado ahora a la previsión | Temperatura máx. y mín., humedad, viento, radiación, ET0 prevista, época del año, altitud |
| **Modelo nuevo, uno por día** | El mismo tipo de modelo, pero **entrenado con previsiones**. Hay uno distinto para mañana, otro para pasado, y así hasta 7 | Las mismas variables, pero previstas |
| **Modelo nuevo, uno para todo** | Igual que el anterior, pero un solo modelo al que se le dice «esto es para dentro de X días» | Lo mismo + número de días vista |
| **Modelo nuevo + error reciente** | El anterior, añadiéndole cuánto se equivocó la previsión ayer | Lo mismo + error de ayer |

**Cómo se evaluó:** para simular una finca sin estación, se esconde una estación entera, se entrena con las otras 8 y se predice la escondida. Se repite con las 9.

## 4. Resultados

**Error diario** (en mm/día; una ET0 típica va de 1 mm en invierno a 6 mm en verano):

| | Mañana | Dentro de 4 días | Dentro de 7 días |
|---|---|---|---|
| Persistencia («como ayer») | 0,80 | 0,85 | 0,89 |
| Climatología («lo normal») | 0,68 | 0,68 | 0,68 |
| Previsión cruda | 0,64 | 0,68 | 1,16 |
| Previsión corregida (AHC) | 0,44 | 0,53 | 0,83 |
| Modelo antiguo (03.2) | 0,44 | 0,53 | 0,84 |
| **Modelo nuevo (uno por día)** | **0,39** | **0,45** | **0,52** |

**Error en el total de la semana**, que es lo que importa para regar:

| | Error medio | En verano |
|---|---|---|
| Persistencia | 18 % | 13 % |
| Climatología | 13 % | 10 % |
| Previsión corregida (AHC) | 9 % | 7 % |
| **Modelo nuevo** | **8 %** | **6,5 %** |

Con el modelo europeo ECMWF (el comercial), el modelo nuevo da un **9 %** semanal: algo peor, pero cerca.

## 5. Cómo interpretarlo

1. **«Como ayer» es una mala estrategia.** Falla más incluso que usar la media de la época. Para el riego, el tiempo cambia demasiado de un día a otro.
2. **La previsión cruda de Open-Meteo exagera la ET0**, igual que en estudios anteriores (sobre todo por el viento). Hay que corregirla siempre.
3. **Con una corrección sencilla por meses ya se consigue casi todo** para los primeros días. El modelo nuevo solo mejora un poco a la previsión corregida mañana y pasado. Donde de verdad gana es a 5–7 días vista.
4. **Conviene entrenar con previsiones, no con datos pasados.** El modelo antiguo funciona bien hasta 3–4 días, pero luego se estropea porque no sabe que la previsión lejana es menos fiable.
5. **Hay un salto a los 6–7 días:** a partir de ahí la previsión tiene menos detalle horario y la ET0 cruda se dispara. El modelo nuevo lo corrige solo.
6. Tener un modelo para cada día o uno para todos da prácticamente igual. Añadir «el error de ayer» no aporta nada.

## 6. Conclusión

- **Sí se puede prever la ET0 de la semana con un error de un 8–9 %**, aproximadamente la mitad que suponiendo «como la semana pasada». Eso es comparable a lo que publica la literatura científica.
- **La opción sencilla (previsión × factor mensual) es casi igual de buena para 1–3 días.** El modelo complejo solo merece la pena si se quiere llegar a 5–7 días.
- Todo esto es **provisional**. Los datos son de solo 2 años, y modelo y prueba comparten periodo; además, las previsiones históricas son algo más «frescas» que las reales. La confirmación llegará en la **fase B**, con un año entero de capturas reales (de diciembre de 2026 a noviembre de 2027).
- **Regla propuesta para la fase B** (PR #93, pendiente de aprobar): el modelo nuevo solo se adopta si le saca al menos 0,05 mm/día a la opción sencilla; si no, el servicio usará la sencilla.
