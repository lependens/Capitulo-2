# Inventario de MeteoGalicia (estudio 12, fase 0)

Estado: **HECHO (2026-12-31), salvo la hora de publicación (punto 5).** Con la cuenta para decidir (3 días completos de 4) hay **79 estaciones útiles**: más de 40, y más de 5 en cada provincia. Según la regla del README, **se sigue: la mitad para aprender y la mitad para el examen a ciegas**. La licencia lo permite (CC BY-SA 4.0).

**No se ha mirado ni guardado ningún valor** de temperatura, humedad, radiación, viento, ET0 ni balance hídrico: solo si el dato existe y su código de validación.

## 1. Licencia: se puede seguir

Leído el 2026-12-29. Las citas son fragmentos; el texto completo está en cada enlace.

| Dónde | Qué dice | Enlace |
|---|---|---|
| Aviso legal de MeteoGalicia | Uso libre: «utilizada libremente por eles, co único compromiso de mencionar expresamente a MeteoGalicia» y a la Consellería de Medio Ambiente e Cambio Climático de la Xunta | [aviso legal](https://www.meteogalicia.gal/web/aviso-legal) (la dirección antigua, `/aviso-legal`, da error 404) |
| Página de los servicios JSON | Son para usarlos «en páxinas web, programas ou sistemas de forma automática», gratis y citando la fuente | [RSS, GeoRSS e JSON](https://www.meteogalicia.gal/web/rss-georss-json) |
| Ficha de las estaciones en datos abiertos (0114) | Licencia **Creative Commons BY-SA 4.0** | [ficha](https://abertos.xunta.gal/catalogo/medio-abiente/-/dataset/0114/estacions-meteoroloxicas) |
| Condiciones del portal de datos abiertos | Permite copiar, difundir, hacer obras derivadas y el uso comercial. Lo derivado «deberá distribuírse bajo los términos de la misma licencia CC BY-SA 4.0» | [condiciones](https://abertos.xunta.gal/es/condicions-de-uso) |

**Qué supone:**
- **Es CC BY-SA, no CC BY.** El aviso de MeteoGalicia solo pide la cita, pero la ficha pide además compartir igual. Se aplica lo más estricto.
- Lo que salga de estos datos (tablas, errores, rejilla de Galicia y, por prudencia, el modelo) se publicaría con **CC BY-SA 4.0**, aparte de nuestra CC BY 4.0. Ya se hace así con el SIGPAC de Baleares (`LICENCIAS.md`).
- El uso comercial está permitido.
- **Cómo citar:** «Fuente de los datos: MeteoGalicia, Consellería de Medio Ambiente e Cambio Climático, Xunta de Galicia», con la fecha de actualización. Sin logotipos y sin dar a entender que la Xunta apoya el proyecto.

**Dos avisos sobre las consultas automáticas:**
- El `robots.txt` de `servizos.meteogalicia.gal` pide a los robots que no entren (`Disallow: /`). Choca con la página de los servicios, que los ofrece para programas. Se sigue la página, por ser la autorización expresa para estos servicios, con pocas peticiones y espaciadas.
- Desde el 16-9-2026 bloquean un tiempo las IP con demasiadas peticiones o poco eficientes, sin decir el límite. Por eso se pide toda la red en cada consulta, no estación por estación.

Esto es una lectura de las condiciones, no un consejo legal.

## 2. Definiciones, fijadas antes de recoger nada

La regla del README («útil»: las cuatro variables, por debajo de 800 m, datos en al menos 2 años de 2017–2019 y en 3 de 2020–2025) no dice qué es «tener datos» en un año. Se fija aquí:

- **Muestra:** 15 de enero, abril, julio y octubre de 2017 a 2026 (40 fechas).
- **Día completo:** temperatura máxima y mínima, humedad máxima y mínima, radiación (`IRD_SUM_1.5m`) y velocidad media del viento a 2 o a 10 m, todas en la misma fecha y con código **1 o 5** (válido).
- **Año con datos:** al menos **1** día completo de los 4. Es la lectura literal, y la más generosa.
- **Para decidir (director, 29-12, PR #351, antes de tener la muestra):** cuenta el año con **3 días completos de 4** (`util_3de4`). La de 1 día queda solo como referencia. Ver el [README](README.md).
- **Al lado, siempre, para ver si cambia la decisión:** la misma cuenta pidiendo 3 de 4 y 4 de 4 días, y admitiendo también los códigos 0 y 2.
- **Altitud:** la de MeteoGalicia. Tramos: menos de 200, 200–399, 400–599, 600–799 y 800 m o más.
- **Costa:** distancia a Natural Earth 1:10 m, como en los estudios 06 y 07. Cerca: menos de 10 km; intermedia: de 10 a 30; lejos: más de 30.
- **Concello:** la coordenada tiene que caer en el concello que dice MeteoGalicia (límites del IGN), con 1 km de margen por la resolución del mapa.

Cuatro fechas por año son una muestra: no prueban que el año esté completo.

## 3. Dónde están (comprobado)

Lista de MeteoGalicia consultada el 29-12: **167 estaciones en servicio**, 155 propias (`METEO`) y 12 colaboradoras (`COLAB`). Detalle: [`estaciones_meteogalicia.csv`](data/estaciones_meteogalicia.csv).

| Provincia | Todas | Por debajo de 800 m |
|---|---|---|
| A Coruña | 40 | 40 |
| Lugo | 44 | 36 |
| Ourense | 35 | 20 |
| Pontevedra | 48 | 47 |
| **Total** | **167** | **143** |

- **Altitud:** 59 por debajo de 200 m, 27 de 200 a 399, 33 de 400 a 599, 24 de 600 a 799 y 24 a 800 m o más.
- **Costa:** 55 a menos de 10 km, 36 de 10 a 30 km y 76 a más de 30. La línea de costa simplifica las rías: es orientativo.
- **Coordenadas bien:** los grados y las UTM coinciden en todas (menos de 0,2 km). Caen en su concello 147, y 18 más a 1 km o menos de él. Las otras 2 son muelles o costa (Coruña-Dique y Punta Langosteira, 1,1 y 1,3 km), fuera de la línea simplificada del mapa. Ningún signo cambiado.
- **Entorno: «sin dato» en todas.** La lista no lo dice. No se han abierto las fichas web de cada estación, porque pueden enseñar valores medidos.

**143 es el máximo posible, no el número de útiles:** falta saber cuáles miden las cuatro variables y desde cuándo.

Las 3 más cercanas a cada estación SIAR ([`vecinas_siar.csv`](data/vecinas_siar.csv)):

| SIAR | MeteoGalicia: distancia y diferencia de altitud |
|---|---|
| C01 A Capela | Vilanova-San Xoán 13,9 km (−269 m); Aldea Nova 14,2 (−96); CIS Ferrol 16,7 (−337) |
| C02 Boimorto | Arzúa 11,6 km (−50 m); Olas 15,1 (−11); Melide 19,1 (+65) |
| LU01 Castro de Rei | Castro R. de Lea **0,2 km** (+28 m); Rozas 5,0 (+43); Cospeito 11,0 (+8) |
| LU02 Monforte | Monforte **1,9 km** (−45 m); Marroxo 3,7 (+314); Ponte Boga 14,4 (+138) |

Para la fase 1 (punto 4): **Castro R. de Lea no mide viento**, así que no sirve para comparar la ET0 completa. La única pareja cercana con las cuatro variables es **Monforte** (desde 2019). En A Coruña, la más cercana está a 11,6 km.

## 4. Qué mide cada una y desde cuándo

Muestra recogida el 31-12 por la mañana. Detalle por estación: [`estaciones_meteogalicia.csv`](data/estaciones_meteogalicia.csv).

| Provincia | **Para decidir: 3 de 4 días** | 1 de 4 | 4 de 4 |
|---|---|---|---|
| A Coruña | **23** | 23 | 20 |
| Lugo | **20** | 20 | 15 |
| Ourense | **12** | 12 | 11 |
| Pontevedra | **24** | 26 | 19 |
| **Total** | **79** | 81 | 65 |

Admitir también los códigos 0 y 2 no cambia nada. El recuento se ha repetido con un cálculo aparte de `situar.py` y sale la misma lista.

**Regla del README:** 79 es 40 o más, y ninguna provincia baja de 5. **Se sigue, con examen a ciegas.** Con cualquiera de las tres cuentas saldría lo mismo.

**Cómo son las 79:**
- **Viento:** 60 lo miden a 10 m y 19 a 2 m (Pontevedra 7, Lugo 6, Ourense 4, A Coruña 2). SIAR mide a 2 m: en las 60 habrá que convertir, y eso añade error.
- **Altitud:** 28 por debajo de 200 m, 15 de 200 a 399, 23 de 400 a 599 y 13 de 600 a 799.
- **Costa:** 33 a menos de 10 km, 18 de 10 a 30 y 28 a más de 30.
- Todas son de la red propia (`METEO`); ninguna colaboradora.

**Las otras 64 por debajo de 800 m:** 29 no dan radiación (4 de ellas tampoco viento), 7 dan radiación pero no viento, 26 no llegan a los años y 2 fallan solo por pedir 3 días de 4.

**Faltan 7 de las 40 fechas:** 2018-10, 2023-07, 2023-10, 2024-01, 2024-04, 2024-07 y 2026-10. El servicio las devolvió vacías o con otro día, en los dos intentos. Por eso 2023 y 2024 no pueden sumar con 3 de 4, y 2018 exige los 3 días que hay. **Las fechas que faltan solo podrían subir el 79, nunca bajarlo.**

**Para la fase 1 (comparar con SIAR):**
- Castro R. de Lea (a 0,2 km de LU01) no da viento.
- Monforte (a 1,9 km de LU02) da las cuatro variables desde 2019. No está entre las 79, así que usarla no gasta ninguna del examen.
- Las demás vecinas con las cuatro variables: Marroxo a 3,7 km (314 m más alta que LU02), Rozas a 5,0 km de LU01 (solo de 2017 a 2020 en la muestra) y el resto a 11 km o más.
- **Aviso:** el servicio diario da también A Capela, Boimorto, Castro de Rei y Monforte-CFEA (19061 a 19064), con los mismos nombres que las 4 de SIAR. No están en la lista de MeteoGalicia y no se cuentan. Están a entre 20 y 190 m de ellas y miden el viento a 2 m: **son las mismas estaciones** (confirmado en el punto 7), no una medida independiente. No sirven para comparar los sensores de las dos redes.

**Qué pasó con el servicio.** El 29 y el 30 ignoraba las consultas y devolvía el día en curso de una sola estación ([`diagnostico.json`](data/diagnostico.json), [`intentos.csv`](data/intentos.csv)). El 31 respondió por fecha, pero de forma irregular: varias fechas llegaron vacías a la primera y bien a la segunda. No se sabe la causa. Nunca hubo respuesta de bloqueo. Ninguna fila vale si su fecha no es la pedida.

Esto es una muestra de 33 días. La lista definitiva exigirá 300 días válidos por año, y ahí puede caer alguna.

## 5. A diario: sin resolver

Solo hay dos consultas, las dos del 31-12 y sobre el dato del día 30 ([`latencia.csv`](data/latencia.csv)):

| Hora peninsular | Qué había |
|---|---|
| 8:23 | nada. **No prueba que no estuviera publicado:** esa mañana el servicio también devolvía vacías fechas antiguas |
| 16:30 | 171 estaciones, 122 con las cuatro variables, con código 1 (válido); en una, algún dato con código 2 (sospechoso) |

Lo único seguro es que **a las 16:30 del día siguiente ya estaba**. El prompt pedía dos días distintos y no se ha conseguido. El cron temporal se ha quitado. **Se está midiendo del 1 al 7 de enero de 2027** con [`publicacion.py`](publicacion.py): 8 consultas al día, y anteayer como control para distinguir «no publicado» de «el servicio falla».

## 6. Orientación con los boletines mensuales (29-12, a petición del director)

**Superada por el punto 4.** Se conserva como contraste: 66 de las 67 que salían con 3 boletines al año están también entre las 79 (la otra es Cariño).

**Qué hay.** Los boletines siguen publicándose: `https://www.meteogalicia.gal/datosred/infoweb/clima/informes/estacions/mensuais/AAAA/AAAAMM_es.pdf`. Se miraron los de enero, abril, julio y octubre de 2017 a 2026: existen los 40, y 34 traen la tabla por estación. No la traen los de 2017-10, 2018-10, 2019-01, 2019-10, 2020-10 y 2024-04. Fueron 40 peticiones, sin ningún bloqueo.

**Cómo se ha leído.** Un programa cambia cada número por una «N» antes de guardar nada; los PDF no se conservan. La tabla distingue «no se mide» de «no hay datos» y marca con un asterisco el viento medido a menor altura.

**Resultado.** Boletines en lugar de días. La columna que se parece a la regla para decidir es la de **3 boletines completos al año**. Es prudente: 2019 no puede contar, porque solo hay 2 boletines con tabla.

| Provincia | **3 boletines al año** | 1 boletín al año | Todos los del año |
|---|---|---|---|
| A Coruña | **22** | 23 | 22 |
| Lugo | **16** | 20 | 20 |
| Ourense | **12** | 12 | 11 |
| Pontevedra | **17** | 25 | 21 |
| **Total** | **67** | 80 | 74 |

- **Apunta a bastante más de 40, y a más de 5 por provincia.**
- **Las 63 por debajo de 800 m que no llegan ni con 1 boletín al año:** 12 no salen en los boletines (son las 12 colaboradoras: de ellas no se sabe nada), 27 nunca tienen las cuatro variables (en la mayoría falta la radiación) y 24 tienen pocos años (en 23, los datos completos empiezan en 2019 o después).
- **Viento:** de las 80, 20 llevan el asterisco de «mide por debajo de» cierta altura y 60 no. Se supone que esa altura es 10 m, pero **no está comprobado**: el programa tapó también ese número. La altura real de cada una está en el punto 4. SIAR mide a 2 m.

**Límites.** Un valor mensual no dice cuántos días faltan ni su código de validación, y solo se han mirado 4 meses por año. Los nombres se cruzaron con la lista actual: 13 estaciones de los boletines ya no están en ella y no se cuentan. Detalle: [`boletines_estaciones.csv`](data/boletines_estaciones.csv) y [`boletines.csv`](data/boletines.csv).

## 7. Las 19061 a 19064 son las 4 estaciones de SIAR (31-12)

Primero con coordenadas y metadatos; después, a petición de Josep (1-1-2027), con una muestra de valores (más abajo).

| MeteoGalicia | SIAR | Distancia | Instalación en SIAR | Primer día con datos en MeteoGalicia |
|---|---|---|---|---|
| 19061 A Capela | C01 A Capela | 44 m | 2005-07-05 | 2005-07-05 |
| 19062 Boimorto | C02 Boimorto | 23 m | 2005-07-06 | 2005-07-06 |
| 19063 Castro De Rei | LU01 Castro de Rei | **188 m** | 2005-07-05 | 2005-07-05 |
| 19064 Monforte-CFEA | LU02 Monforte de Lemos | 23 m | 2005-07-06 | 2005-07-06 |

- **La fecha es la prueba más fuerte:** coincide el día exacto en las cuatro. Se pidió del 25 de junio al 20 de julio de 2005 ([`origen_19061_19064.json`](data/origen_19061_19064.json)); una estación con datos anteriores a esa ventana habría salido desde el primer día.
- Coinciden también el concello y la altura del viento (2 m). Tienen las cuatro variables desde el primer día y las cuatro faltan en la lista oficial de MeteoGalicia.
- **Castro de Rei, un matiz:** MeteoGalicia le pone exactamente las coordenadas de su propia Castro R. de Lea (10146), a 188 m de las que da SIAR. No es la 10146, que no mide viento. Una de las dos fuentes tiene la posición aproximada; no se sabe cuál.
- **No comprobado:** ninguna de las dos redes lo dice por escrito en lo que se ha consultado.

**Con valores** (62 días: enero y julio de 2022; límites del control C1; [`muestra_mismas.json`](results/fase1/muestra_mismas.json)):

| Estación | Días comunes | Cumplen los seis límites a la vez | Detalle |
|---|---|---|---|
| 19061 A Capela | 62 | 100 % | iguales, salvo el redondeo |
| 19063 Castro de Rei | 52 | 100 % | iguales; en radiación, 0,36 MJ/m² como mucho |
| 19064 Monforte-CFEA | 62 | 98,4 % | iguales; un día, la humedad mínima difiere 9 puntos |
| 19062 Boimorto | 60 | **5 %** | humedad, radiación y viento, iguales. **Temperaturas, no** |

- Con las fechas corridas un día no coincide ningún día en ninguna de las cuatro.
- **Son las mismas estaciones, también Boimorto:** su humedad, radiación y viento son iguales los 60 días.
- **Boimorto:** en los 62 días, MeteoGalicia da las temperaturas con código 5 (interpolado), no las medidas. Difieren de SIAR hasta 2,8 °C en la máxima y 3,2 °C en la mínima.
- **Aviso para C1:** los criterios aceptan el código 5. En la muestra de la fase 0, Boimorto lleva ese código en las 13 fechas de enero de 2020 a enero de 2023. Con eso, **C1 casi seguro no se cumplirá en Boimorto** (pide el 90 % de los días) y la fase 1 se parará, aunque los datos se lean bien. Lo decide el director; aquí no se cambia nada.
- **En las 79 útiles el código 5 es raro:** menos del 1 % de las temperaturas de la muestra, y ninguna humedad, radiación ni viento.
- Unidades que trae la respuesta: °C, %, 10 kJ/(m²·día) y m/s. Son 2 peticiones; las dos respondieron a la primera.

**Para la fase 1:** no aportan una medida independiente ni pueden entrar en el examen a ciegas como estaciones de MeteoGalicia. La única pareja independiente y cercana con las cuatro variables desde 2019 es Monforte (10171), a 1,9 km de LU02.
