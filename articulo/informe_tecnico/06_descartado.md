# 6. Lo descartado y por qué

Lo que se probó y no se lleva adelante, con la cifra que lo decide. «Descartado» quiere decir «para este proyecto y con estos datos», no que no funcione en otro sitio.

| Qué | Estudio | Cifra | Por qué se descarta |
|---|---|---|---|
| **Modelos de pocos *inputs* de V2 donde no hay estación** (la idea original) | 03.1 | +0,10 mm/día frente al modelo local (termómetro y termohigrómetro); con solo temperatura, peor que todas las alternativas gratuitas (+0,149 frente a la estación más cercana) | Donde no hay estación pierden frente a opciones que no cuestan nada. Regla del 03.1 cumplida: cambio de rumbo |
| **Redes neuronales (MLP)** | 03.1, 03.2, 03.3 | ANN-M en S0: 1,020 (IB01: 2,77, sesgo −2,52); sin altitud, 0,452 frente a 0,433 de HGB; con red de vecinas, desviación entre semillas de hasta 0,22 | Extrapolan los *inputs* estáticos (altitud, coordenadas) fuera del rango de entrenamiento y fallan en silencio; arregladas, siguen sin mejorar a HGB. El objetivo residual no lo arregla (0,996). Aparcadas; quizá con contexto espacial en Andalucía (L13) |
| Coordenadas o identificadores de estación como *input* | 03.2 | +0,046 [+0,025; +0,067] con HGB | Con 8 estaciones de entrenamiento memorizan la estación |
| **La red SIAR como *input* del modelo** | 03.1.2, 03.3 | S0+R1: 0,444 frente a 0,433; fuera de isla +0,12 a +0,17; con sensor en Ibiza, +0,076 | No mejora cerca de la red y empeora lejos. Tres variantes en dos estudios fallan igual (HGB, Ridge, con sensor). Lo que funciona es promediar |
| Un modelo de ML con la red sola, frente a la IDW | 03.1.2 | −0,006 [−0,023; +0,011], equivalentes | El ML no saca más de la red que la interpolación simple |
| **Termohigrómetro barato como mejora importante** | 03.2, 03.1.2, 03.5 | −0,037 sobre HGB-S0; sesgo +0,09; con la media, −0,026 (bajo el umbral); cerca de la red, sensor + red = IDW | Aporta poco, mete sesgo y empeora en Mallorca central. Queda como opción, no como recomendación |
| Termómetro solo | 03.1, 03.1.2 | 0,633; con la red, 0,455 frente a 0,434 de la IDW | No compensa en ningún escenario |
| Distancia a la costa como *input* | 03.1.2 | +0,006 a +0,025 | Diagnóstico previo plano; en F2 cambia de signo según la isla: se comporta como etiqueta de estación |
| Previsión a D+1 solo con sensor y red, sin modelo meteorológico | 03.1.2 | Gana a la persistencia por −0,04 a −0,06; el sensor no aporta | El horizonte cuesta +0,23 a +0,31; hace falta una previsión meteorológica (04) |
| **AgERA5 como fuente con licencia** | 03.4, 03.4.1 | +0,083; con los mismos *inputs*, +0,086 | La diferencia es de la fuente (su humedad, su malla), no de las variables. Publica con 8 días de retraso |
| **ERA5-Land del CDS** | 03.4.2 | +0,050 [+0,022; +0,076], no equivalente | Peor que ERA5, contra lo esperado por su malla más fina |
| Humedades horarias como *inputs* | 03.4.1, 03.4.2 | −0,002 a +0,003 | El modelo ya saca lo que necesita de los resúmenes diarios |
| Objetivo residual con HGB | 03.3 | −0,002, equivalente | Inocuo, pero no aporta |
| `residuo_IDW` (regresión-kriging sencilla) | 03.3, 03.5 | F1 0,400; fuera Mallorca +0,102 | Peor que la media e inestable lejos de la red; interesa solo por su sesgo casi nulo en el balance |
| La media con la red **de ayer** (en diario) | 03.5 (O3) | +0,139 frente a la media del día | Sin la red del día, peor que HGB-S0 solo. En la suma semanal, en cambio, sigue mejorando (05.1): lo decide el 03.6 |
| Modelo del reanálisis aplicado a la previsión más allá de D+3–4 | 04 fase A | +0,3 en D+7 frente al modelo entrenado con previsiones | El modelo de reanálisis no sabe que la previsión empeora con el horizonte |
| **Corregir la lluvia de Open-Meteo con su propio histórico** | 05.1 | Mapeo de cuantiles: 0 de 6 cultivos; sube la lluvia un 30 % | La lluvia de Open-Meteo cambió de régimen hacia 2017–2018 |
| Kc dual como explicación del sesgo de la lluvia | 05.1 | Reduce el efecto a la mitad solo en 1 de 6 cultivos | Explica una parte (suelo desnudo), no todo |
| Medias del 03.3 para cambiar el riego | 05 (B5.4) | < 2,1 puntos frente a HGB-S0 | La mejora de RMSE diario no se nota en litros |
| Random Forest | 03.1, 03.2 | +0,01 a +0,03 sobre HGB con Open-Meteo | Mismas conclusiones, algo peor y más caro |

**También se deja de lado** (`docs/IDEAS_Y_MEJORAS.md`, «No recomendado»): más estudios en Baleares sobre el contexto del sitio (costa, terreno, peso según la distancia), porque con 8 estaciones de entrenamiento no se separan de la identidad de la estación, y partir en subestudios diferencias de 0,02–0,04 mm/día que no cambian ninguna decisión de riego.
