# Estudio 06.2: el sesgo del sitio (Andalucía y Extremadura)

Estado: **EJECUTADO** (2026-12-11). K\* = K4 (elegido en DESARROLLO antes del TEST, PR #205); **H62.1–H62.5 se cumplen, las cuatro primeras con solidez**. Ver [Resultados](#resultados-2026-12-11-segunda-lectura-del-test). Criterios en [`config/thresholds_estudio_06_2.json`](../../config/thresholds_estudio_06_2.json), congelados al fusionar el PR que los crea (2026-12-11). Prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

Una vez corregido Open-Meteo, el error que queda es sobre todo **un sesgo propio de cada sitio**: en una finca el modelo se pasa siempre un poco y en otra se queda siempre corto (05.1, 08). El modelo del 06.1 (M\*) da un 8,8 % de error semanal. Para el servicio interesan cuatro preguntas:

1. ¿Se puede **dibujar un mapa** de ese sesgo y corregir cualquier punto sin estación?
2. ¿Cuánto mejora un **sensor sencillo** en la finca?
3. ¿Cuánto mejoran **unas pocas semanas** de datos del sitio?
4. ¿Qué **margen honesto** («4,2 ± 0,4 mm») se puede dar?

## Diseño en pocas palabras

- **126 estaciones:** las del 06 sin J01, la lista limpia del 06.1.
- **Todo se ajusta y se elige con 2017–2019**, la época actual de Open-Meteo, dejando fuera cada vez la estación evaluada. 2020–2025 es una segunda lectura: ya se miró en el 06 y el 06.1 para otros métodos.
- **Rivales:** M\*, la media del 06, Open-Meteo × AHC y la IDW.
- Un resultado es **sólido** si también aguanta con la estación como unidad (bootstrap jerárquico).

## Parte 1: mapa de corrección

Para cada estación y mes se calcula **cuánto se equivoca Open-Meteo** (el coeficiente PM / Open-Meteo). Luego se interpola a la estación que se deja fuera de cuatro formas:

| | Candidato | En sencillo |
|---|---|---|
| K1 | IDW de los coeficientes | media de los vecinos, pesando más los cercanos |
| K2 | Kriging | lo mismo, pero aprende de los datos hasta qué distancia se parecen los sitios |
| K3 | Regresión + kriging | primero altitud, costa y relieve; después K2 con lo que falta |
| K4 | M\* + su sesgo interpolado | el modelo, corregido con el mapa de sus propios errores |

Gana el de menor error semanal; si uno más sencillo queda a menos de 0,2 puntos, gana el sencillo.

## Parte 2: sensor en la finca

La estación SIAR hace de sensor; lo que no mide sale de Open-Meteo.

| Nivel | Mide | Coste |
|---|---|---|
| N1 | temperatura | barato |
| **N2** | **temperatura + humedad** (una sonda) | **barato; el candidato principal** |
| N3 | + radiación solar (piranómetro) | caro; hay que nivelarlo, limpiarlo y vigilar su deriva |

Cada nivel se prueba con dos métodos: un HGB como M\* y la fórmula FAO-56 con las variables medidas y el viento de Open-Meteo corregido. Con N1 se informa también Hargreaves-Samani calibrado.

### Requisitos de instalación (las cifras valen solo si se cumplen)

Las estaciones SIAR son el mejor caso posible: **un sensor peor instalado dará más error**. El estudio lo dirá así y la web también.

- **Temperatura y humedad:** sonda a **2 m** del suelo (FAO-56; la OMM admite entre 1,25 y 2 m, nunca menos de 1,25 m), dentro de una **garita ventilada** que la proteja del sol directo.
- **Superficie:** sobre **césped o cultivo bajo, extenso y regado**, lejos de muros, árboles, edificios, asfalto y suelo desnudo.
- **Radiación:** piranómetro **nivelado**, sin sombras, **limpio** y calibrado periódicamente.
- **Mantenimiento:** limpiar la garita y revisar la sonda; las sondas de humedad pierden precisión con los años.

Referencias (comprobadas el 2026-12-11):
- **FAO-56**: Allen, R. G., Pereira, L. S., Raes, D. y Smith, M. (1998). *Crop evapotranspiration*. Estudio FAO Riego y Drenaje 56, Roma. **Capítulo 3** (temperatura y humedad medidas a 2 m en garitas según la OMM, sobre una superficie extensa de césped o cultivo bajo, regada si hace falta) y **anexo 6** (corrección de datos medidos en emplazamientos que no son de referencia, por ejemplo secos: dan temperatura más alta y humedad más baja, y sobrestiman la ET0).
- **OMM n.º 8**: *Guía de instrumentos y métodos de observación*, **edición de 2024** (la vigente; hay un borrador de 2026 en revisión). Volumen I: medida de variables meteorológicas; la clasificación de emplazamientos está en el anexo del capítulo 1 (anexo 1.D en la edición de 2018).
- **ISO 19289:2015** (*Air quality — Meteorology — Siting classifications for surface observing stations on land*), publicada en marzo de 2015 y confirmada en 2025. **Corrección:** el texto decía «ISO 19289:2014»; así la cita a veces la OMM, porque es una norma común ISO/OMM, pero la referencia de ISO es de 2015. Clase 1 = mejor emplazamiento; en temperatura, las clases 3, 4 y 5 añaden hasta 1, 2 y 5 °C de incertidumbre por el emplazamiento.

## Parte 3: calibrar la finca con pocas semanas

Escenario: **una estación completa prestada** durante k semanas desde el primer lunes de abril, que después se retira. Con esas semanas se calcula un factor de la finca (PM / M\*, recortado entre 0,7 y 1,3) y se aplica a M\* de **junio a septiembre** del mismo año, la época de riego. Se prueba con k = 2, 4 y 8 semanas, cada año de 2020 a 2025.

Informativo: calibrar con un sensor N2 en lugar de con una estación completa.

## Parte 4: margen honesto

Para cada mes se calcula el error relativo que M\* no supera 9 de cada 10 semanas (con 2017–2019 y estaciones no vistas). La web daría «ET0 de la semana ± ese margen». Se comprueba si en 2020–2025 de verdad acierta 9 de cada 10 veces: en total, por mes y por estación.

## Hipótesis

| | Pregunta | Se cumple si |
|---|---|---|
| H62.1 | ¿El mapa gana al coeficiente medio? | K\* mejor que Open-Meteo × AHC |
| H62.2 | ¿El mapa vale lo que el modelo? | K\* equivalente a M\* (margen del 5 %) o mejor |
| H62.3 | ¿Un sensor de T + HR ayuda? | HGB_N2 mejor que M\* |
| H62.4 | ¿Cuatro semanas de calibración ayudan? | f × M\* mejor que M\* en junio–septiembre |
| H62.5 | ¿El margen es honesto? | cobertura del intervalo del 90 % entre el 85 % y el 95 % |

**Regla, fijada antes:**
1. **H62.1 sólida:** el mapa es el método sin red para los puntos sin estación, junto a M\* o en su lugar.
2. **H62.2:** si son equivalentes, se sirve el más sencillo de explicar.
3. **H62.3 sólida:** la web puede ofrecer «con tu sensor de T y HR, error ≈ X %», con los requisitos de instalación. N1 y N3 dicen si basta el termómetro y si la radiación compensa.
4. **H62.4 sólida:** se puede ofrecer «calibra tu finca con 4 semanas».
5. **H62.5:** solo entonces la web muestra «± margen».

## Ejecución prevista

| Paso | Qué | Dónde |
|---|---|---|
| 0 | PM, inputs medidos SIAR y predicciones fuera de grupo de M\* en 2017–2019 (de la release `datos-06` y del 06.1) | chat |
| 1 | Parte 1: selección de K\* en 2017–2019, escrita en un commit propio antes del TEST | local |
| 2 | Parte 2: 3 niveles × 126 ajustes LOSO + PM_N | Kaggle CPU, ~1–2 h |
| 3 | Partes 3 y 4 | local |
| 4 | Informe, regla y cierre; figura del mapa por mes | chat |

## Ejecución

Código: [`run062.py`](run062.py) (`oog`, `mapa`, `fit`, `report`) e [`informe062.py`](informe062.py). Importan sin copiar `run061.py` e `informe.py` del 06.1 y, a través de ellos, `run.py` del 06 (grupos, red, `weekly_abs`, `hier_boot`, PM_VIENTO) y el 08 (PM FAO-56 con viento corregido). Tests: `tests/test_estudio_06_2.py`.

### Paso 0: datos (2026-12-11)

- **PM y variables medidas de SIAR**: assets `reference_ae.csv.gz` y `siar_inputs_ae.csv.gz` de la release `datos-06`, con los SHA256 de [`lista.manifest.json`](../06_andalucia_extremadura/data/lista.manifest.json) (**iguales**). Fuera del repo, como en el 06. Para la parte 1 se trabaja con una copia **recortada a 2004–2019** (referencia, entradas SIAR y Open-Meteo): `run062.py oog` y `mapa` se paran si ven una fecha posterior.
- **M\* sin reentrenar**: `modelo/m_estrella.joblib` del 06.1, SHA256 `16f46422…4568154`, igual al de `ficha.json`; scikit-learn 1.9.1, como la ficha.
- **M\* fuera de grupo en 2017–2019**: el 06.1 no guardó las predicciones de su selección, así que **se recalculan** con su misma partición (los 5 grupos de `seleccion_061.json`, comprobados), las mismas filas (136.933 días, 126 estaciones) y los mismos hiperparámetros. **Reproducen exactamente** su puntuación: 8,690 % (06.1: 8,690 %). Fichero: [`results/m_estrella_oog_2017_2019.csv.gz`](results/m_estrella_oog_2017_2019.csv.gz) (solo predicciones; la PM sigue fuera del repo).

### Decisiones de implementación (fijadas antes de mirar 2020 en adelante)

El JSON no las fija; detalle en los docstrings de `run062.py` (P1–P8) e `informe062.py` (P9–P15).

| | Decisión |
|---|---|
| P1 | Cohorte de DESARROLLO: la de la selección del 06.1 (2017–2019, PM válida, entradas de M\* finitas). c(s,m) y el sesgo de M\* salen de esas filas |
| P2 | Coordenadas planas en km (equirrectangular con la latitud media) |
| P3 | K1: IDW potencia 2 con todas las demás estaciones (como la IDW de la red) |
| P4 | K2: proceso gaussiano por mes, kernel exponencial (Matérn ν = 0,5) + ruido blanco, media y escala de las demás estaciones, hiperparámetros por máxima verosimilitud (3 arranques) |
| P5 | K3: regresión por mes sobre altitud, log1p(costa) y TPI 5 km (Copernicus DEM, `terreno.csv` del 06) + K2 sobre los residuos |
| P6 | K4: sesgo b(s,m) = suma PM / suma M\* fuera de grupo − 1; se interpola con K2 y se aplica M\* × (1 + b) |
| P7 | Selección: media por estación del MAE semanal en %; a menos de 0,2 puntos del mejor, el más sencillo |
| P8 | HGB_N: columnas de M\* con las de Open-Meteo cambiadas por las medidas (N1 Tmáx y Tmín, y se añade Tmedia; N2 + HR media, máxima y mínima; N3 + radiación); se mantienen la ET0 y el viento de Open-Meteo, el calendario y Ra |
| P9 | Mes de una semana: el de su jueves |
| P10 | **M\* en TEST = sus predicciones LOSO del 06.1** (`celdas_061.zip`; mismo modelo entrenado sin la estación evaluada, nada se reentrena). El `m_estrella.joblib` guardado se entrenó **con** las 126 en 2017–2019: en una estación ya vista arrastraría su propio sesgo de sitio, que es lo que mide este estudio. Se informa aparte, como brazo informativo |
| P11 | Hargreaves-Samani: el de la referencia (temperatura SIAR y Ra) por un coeficiente único de las demás estaciones en 2017–2019 |
| P12 | PM_N: la PM del 08 (`pm_viento`) con las columnas medidas del nivel y el viento de Open-Meteo por el cociente mensual de PM_VIENTO de las demás estaciones del pool limpio |
| P13 | Calibración: las k semanas desde el primer lunes de abril deben estar completas (si no, esa estación-año no entra); f se aplica a junio–septiembre; error en las semanas lunes–domingo enteras de junio–septiembre |
| P14 | Intervalos: q(m) = percentil 90 de \|(M − PM) / M\| semanal con M\* fuera de grupo en 2017–2019. H62.5 sólida si la cobertura y sus dos IC95 (bloques y jerárquico) quedan entre el 85 y el 95 % |
| P15 | Tabla web: MAE semanal en % y percentil 90 del error relativo semanal en TEST |

### Parte 1: selección del mapa (2026-12-11, solo 2017–2019)

LOSO dentro de 2017–2019 (126 estaciones, 136.933 días; las mismas filas para los cuatro): `run062.py mapa`, ~20 min en local.

| Candidato | **MAE semanal (%)**, media por estación | RMSE diario (mm/día) |
|---|---|---|
| K1 IDW de los coeficientes | 9,82 | 0,576 |
| K2 kriging | 9,47 | 0,559 |
| K3 regresión + kriging | 9,32 | 0,550 |
| **K4 M\* + su sesgo interpolado** | **8,70** | **0,520** |
| *M\* fuera de grupo (referencia, no candidato)* | *8,69* | *0,520* |
| *Open-Meteo crudo* | *13,89* | *0,709* |

**K\* = K4_MSTAR_RESIDUO.** Ningún candidato más sencillo queda a menos de 0,2 puntos (K3, a 0,62). Ficheros: [`results/seleccion_062.json`](results/seleccion_062.json), [`seleccion_062_por_estacion.csv`](results/seleccion_062_por_estacion.csv), los coeficientes c(s,m) y b(s,m) de 2017–2019 y las superficies LOSO de cada candidato (`results/superficie_loso_*.csv`).

Lectura (no cambia nada): los mapas del coeficiente de Open-Meteo (K1–K3) quedan **lejos de M\*** (9,3–9,8 % frente a 8,7 %), y el relieve ayuda algo (K3 mejor que K2). **Interpolar el sesgo de M\* no lo mejora** en DESARROLLO (8,70 frente a 8,69 %; mejor en 76 de 126 estaciones): el sesgo que le queda a M\* no se parece entre vecinas. Salvedad del diseño: las predicciones fuera de grupo de las estaciones de otros grupos salen de modelos que sí vieron la estación evaluada, una fuga pequeña que favorece a K4.

## Resultados (2026-12-11; segunda lectura del TEST)

`run062.py fit` (378 ajustes de HGB_N en local, ~15 min con 2 procesos; sin Kaggle) y `run062.py report`. **Cohorte: la del 06.1 sin perder ninguna fila**: 273.376 días de TEST 2020–2025 en 126 estaciones (38.242 semanas completas) y 37.508 de 2026. Ficheros: [`results/interpretation.json`](results/interpretation.json), [`metrics.csv`](results/metrics.csv), [`metrics_by_station.csv`](results/metrics_by_station.csv), [`tabla_web.csv`](results/tabla_web.csv), [`calibracion_factores.csv`](results/calibracion_factores.csv), [`cobertura_por_estacion.csv`](results/cobertura_por_estacion.csv), la figura y las celdas en [`results/celdas_062.zip`](results/celdas_062.zip) (SHA256 `70146a39…41ee`).

**Errores (TEST 2020–2025, 126 estaciones).** MAE de la suma semanal en % (métrica principal), RMSE diario y sesgo:

| Método | MAE semanal | RMSE (mm/día) | Sesgo |
|---|---|---|---|
| HGB_N3 (sensor T + HR + radiación) | **7,5 %** | 0,444 | +0,04 |
| HGB_N2 (sensor T + HR) | **8,2 %** | 0,499 | +0,04 |
| HGB_N1 (sensor de temperatura) | 8,6 % | 0,520 | +0,04 |
| **M\*** (sin sensor ni red) | **8,8 %** | 0,538 | +0,02 |
| media 0,5 K\* + 0,5 M\* | 8,8 % | 0,539 | +0,03 |
| **K\* = K4** (M\* + su sesgo interpolado) | **8,9 %** | 0,541 | +0,03 |
| media del 06 | 8,9 % | 0,522 | +0,07 |
| PM_N3 (FAO-56 con T, HR y Rs medidas) | 9,0 % | 0,508 | +0,16 |
| IDW (red del día) | 9,2 % | 0,545 | −0,01 |
| K3 regresión + kriging del coeficiente | 9,4 % | 0,567 | +0,03 |
| K2 kriging del coeficiente | 9,5 % | 0,575 | +0,04 |
| PM_N2 / PM_N1 | 9,7 / 9,9 % | 0,554 / 0,575 | +0,18 |
| Open-Meteo × AHC | 9,8 % | 0,589 | +0,10 |
| K1 IDW del coeficiente | 9,9 % | 0,595 | +0,01 |
| Hargreaves-Samani calibrado (solo T) | 12,7 % | 0,776 | +0,07 |
| Open-Meteo crudo | 14,1 % | 0,737 | +0,41 |

**Hipótesis** (Δ = A − B en puntos de MAE semanal; IC95 de bloques estación-año y, para la solidez, jerárquico de estaciones y años):

| | Δ semanal | IC95 principal | IC95 jerárquico | RMSE diario Δ [IC95] | Veredicto |
|---|---|---|---|---|---|
| H62.1 K\* − OM × AHC | −0,85 | [−1,02; −0,68] | [−1,23; −0,45] | −0,047 [−0,056; −0,038] | **Sí, sólida** |
| H62.2 K\* frente a M\* | +0,11 | [+0,06; +0,16] (IC90 [+0,07; +0,15], margen ±5) | [+0,01; +0,22] | +0,003 [+0,002; +0,004] | **Sí (equivalente)**, pero algo **peor**, no mejor |
| H62.3 HGB_N2 − M\* | −0,59 | [−0,76; −0,43] | [−0,95; −0,26] | −0,039 [−0,046; −0,033] | **Sí, sólida** |
| H62.4 f × M\* (k = 4) − M\*, junio–septiembre | −1,76 | [−2,09; −1,41] | [−2,45; −1,14] | −0,099 [−0,118; −0,078] | **Sí, sólida** (714 de 754 estaciones-año) |
| H62.5 cobertura del intervalo del 90 % | **89,8 %** | [88,8; 90,8] | [87,5; 91,9] | — | **Sí, sólida** (los dos IC dentro de 85–95 %) |

El `hier_boot` del 06 sobre el RMSE diario da lo mismo: H62.1 [−0,067; −0,026], H62.3 [−0,054; −0,025], H62.4 [−0,136; −0,063]; H62.2 [0,000; +0,006].

**Regla aplicada (literal, fijada antes):** (1) H62.1 sólida → **el mapa K\* es el método sin red para los puntos sin estación, como alternativa o complemento de M\***. (2) H62.2 se cumple → se puede servir el mapa en lugar de M\* o junto a él; **se elige el más sencillo si son equivalentes**. (3) H62.3 sólida → **la web puede ofrecer «con tu sensor de T y HR, error de X %»**, con los requisitos de instalación; se informan N1 y N3. (4) H62.4 sólida → **se puede ofrecer «calibra tu finca con 4 semanas»**; se informa k = 2 y 8. (5) H62.5 se cumple → **la web puede mostrar «ET0 ± margen»** con el q(m) del estudio.

### Qué error puede anunciar la web (TEST 2020–2025, sensor bien instalado)

| Caso | Error semanal típico (MAE) | 9 de cada 10 semanas, error menor que |
|---|---|---|
| Sin sensor (M\*) | 8,8 % (2,2 mm/semana) | 22 % |
| Sin sensor, mapa (K\*) | 8,9 % | 23 % |
| Con sensor N1 (temperatura) | 8,6 % | 22 % |
| **Con sensor N2 (temperatura + humedad)** | **8,2 %** (2,0 mm/semana) | **20 %** |
| Con sensor N3 (+ radiación) | 7,5 % (1,9 mm/semana) | 19 % |
| Sin calibrar, junio–septiembre | 8,2 % (3,3 mm/semana) | 18 % |
| **Calibrado 4 semanas (abril), junio–septiembre** | **6,5 %** (2,6 mm/semana) | **14 %** |

Las cifras con sensor valen para un sensor como los de SIAR: **uno peor instalado dará más error**. Margen «±» de la web (H62.5): q(m) = 32, 23, 18, 14, 14, 14, 15, 17, 18, 22, 29 y 34 % de enero a diciembre (ancho medio 8,7 mm/semana).

**Parte 4, cobertura por mes** (objetivo 90 %): 93, 92, 88, 89, 89, 89, 87, 87, 89, 91, 92 y 92 % de enero a diciembre; la más baja, en julio y agosto (87 %). **Por estación** la cobertura va del 30 % al 100 % (mediana 94 %): **21 de 126 estaciones quedan por debajo del 80 %**, las de sesgo de sitio grande. El margen es honesto en conjunto, pero no en cada finca.

### Informativos (no deciden nada; Δ semanal con IC95 de bloques)

- **Los mapas del coeficiente** (lo que el plan llamaba «mapa»): frente a OM × AHC, K1 +0,15 [−0,05; +0,35], K2 −0,25 [−0,35; −0,14], K3 −0,38 [−0,54; −0,23]; frente a M\*, los tres pierden (+0,6 a +1,1). Con coeficientes de 2004–2019, K3 empeora (+0,55 [+0,40; +0,70]): mejor el régimen actual de Open-Meteo, como en el 06.1.
- **media 0,5 K\* + 0,5 M\***: +0,03 [+0,01; +0,06] frente a M\* (jerárquico [−0,02; +0,09]); frente a la IDW −0,31. K\* frente a la IDW −0,23 [−0,45; +0,01].
- **Sensor, cada escalón** (todos frente a M\*, sólidos con el jerárquico): N1 −0,21 [−0,30; −0,12] (jerárquico [−0,43; −0,01]); N2 −0,38 más que N1; **N3 −0,68 más que N2** (Δ frente a M\* −1,27 [−1,48; −1,08]). **La radiación es lo que más aporta**, pero es el sensor caro y delicado.
- **PM_N** (FAO-56 directa con las medidas y el viento corregido): peor que M\* en N1 (+1,13) y N2 (+0,87); en N3 empata (+0,17 [−0,12; +0,46]). Su sesgo (+0,16 a +0,18 mm/día) viene del viento de Open-Meteo. El HGB con las mismas medidas gana a la PM en los tres niveles (−1,3 a −1,5).
- **Hargreaves-Samani calibrado** (coeficiente 0,94): 12,7 %, mucho peor que M\* (+3,8) y que HGB_N1 (+4,1). Con solo un termómetro, mejor el modelo.
- **Calibración, k semanas** (frente a M\* en junio–septiembre): k = 2 −1,17 [−1,55; −0,78]; **k = 4 −1,76**; k = 8 −2,50 [−2,84; −2,16]; los tres sólidos. El recorte a [0,7; 1,3] casi no actúa (0–0,1 %). **El sesgo de abril se parece al de verano**: Spearman entre f de abril y f real de junio–septiembre 0,59 / 0,66 / 0,77 (k = 2 / 4 / 8); diferencia mediana 0,04–0,05.
- **Calibrar con un sensor N2 en vez de con una estación completa** (k = 4): +0,35 [+0,15; +0,54] frente a M\*, **peor**: la «verdad» del sensor arrastra el error de M\* y añade el suyo.
- **M\* guardado** (entrenado con las 126, también la evaluada): 8,66 % frente a 8,81 % del LOSO (−0,15): la fuga de ver la estación es pequeña, pero existe (P10).
- **Por altitud** (MAE semanal M\* / K\* / OM × AHC / HGB_N2): 0–200 m 8,5 / 8,5 / 9,5 / 8,3 %; 200–400 m 8,8 / 8,9 / 10,4 / 7,8 %; 400–800 m 9,3 / 9,5 / 9,7 / 8,6 %; > 800 m 9,2 / 9,1 / 9,0 / 7,7 %. **Por región:** Andalucía 9,1 / 9,2 / 10,1 / 8,7 %; Extremadura 8,1 / 8,2 / 8,9 / 7,0 %. **Por distancia a la estación más cercana:** sin tendencia clara (M\* 10,2 % a 0–10 km, 8,1–8,7 % más lejos).
- **Estaciones donde pierde:** K\* es peor que OM × AHC en 42 de 126; HGB_N2 peor que M\* en 47; K\* peor que M\* en 57. **Sesgo:** M\* tiene 66 estaciones con |sesgo| > 0,2 mm/día, K\* 67, HGB_N2 67: el sensor y el mapa no quitan el sesgo del sitio; la calibración sí.
- **2026** (enero–octubre, ya mirado): H62.1 −1,35 [−1,76; −0,95]; H62.2 +0,07 [0,00; +0,14]; H62.3 −0,38 [−0,75; −0,01]; cobertura 88,7 % [85,9; 91,0] (con un solo año por estación, el IC jerárquico coincide con el de bloques).

### Figura: coeficiente PM / Open-Meteo por mes

![Coeficiente mensual PM / Open-Meteo, 2017–2019](results/mapa_coeficiente_mes.png)

Superficie: kriging (K2) de c(s,m) de 2017–2019, recortada a la envolvente de las estaciones; puntos: estaciones SIAR. Open-Meteo se pasa todo el año (c < 1), mucho más en invierno (mediana 0,73–0,76 en diciembre y enero) que en primavera y verano (0,92–0,95). En invierno el sesgo tiene forma regional (valle del Guadalquivir más bajo); en verano el mapa es casi plano y lo que queda es de cada sitio: por eso interpolarlo ayuda poco.

### Lectura (no cambia la regla)

- **El «mapa» que gana es M\* corregido, y no mejora a M\*.** K4 se eligió en DESARROLLO por 0,6 puntos sobre K3, y en TEST queda +0,11 peor que M\*. Los mapas del coeficiente de Open-Meteo (K1–K3) son sencillos y publicables y K3 gana algo al AHC (−0,38), pero pierden 0,6–1,1 puntos frente a M\*. H62.1 y H62.2 se cumplen porque **K\* es casi M\***: la regla dice «el más sencillo si son equivalentes», y aquí el más sencillo es M\* solo. **El sesgo del sitio no se puede mapear**: no se parece entre vecinas.
- **El sesgo del sitio sí se quita con datos del sitio.** Cuatro semanas de abril de una estación completa bajan el error de verano del 8,2 al 6,5 % (8 semanas: 5,8 %), porque el sesgo de cada finca cambia poco entre abril y verano. Un sensor T + HR baja del 8,8 al 8,2 %, y con radiación al 7,5 %, pero no quita el sesgo.
- **El margen es honesto en conjunto (89,8 %)**, pero en una de cada seis estaciones cubre menos del 80 %: conviene decirlo en la web («en 9 de cada 10 semanas, en una finca típica»).
- Cautelas: (a) **segunda lectura**: el TEST ya se miró en el 06 y el 06.1; (b) **el sensor SIAR es el mejor caso**; (c) la calibración usa la PM de una estación completa prestada; con el sensor N2 como verdad no funciona; (d) K4 usa predicciones fuera de grupo que vieron la estación evaluada (fuga pequeña, a su favor), y aun así no gana. La prueba ciega es el 07 u otra región.

**Fuentes:** PM de referencia y variables medidas de **SiAR (Ministerio de Agricultura, Pesca y Alimentación)**; entradas de **Open-Meteo** (Zippenfenig, P., Open-Meteo.com Weather API, doi:10.5281/zenodo.7970649; CC BY 4.0, uso no comercial); TPI de K3 con el **Copernicus DEM GLO-30** («produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved»).

## Riesgos

- El sensor SIAR es el mejor caso: en una finca real el error será mayor.
- Calibrar en abril y aplicar en verano supone que el sesgo de la finca cambia poco a lo largo del año. El estudio lo mide.
- El TEST ya se miró en el 06 y el 06.1: la confirmación ciega del mapa necesitaría otra región o 2027.
