# Inventario de MeteoGalicia (estudio 12, fase 0)

Estado: **A MEDIAS (2026-12-29)**. Hechos la licencia y el mapa de las 167 estaciones. **Falta comprobar con datos diarios qué mide cada una** (los boletines mensuales, punto 6, orientan a unas 67 útiles)**:** esa tarde el servicio de datos diarios de MeteoGalicia no hacía caso a las consultas (punto 4). Por eso **todavía no se puede aplicar la regla de las 40 estaciones**.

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

Para la fase 1, según los boletines (punto 6): **Castro R. de Lea no mide viento**, así que no sirve para comparar la ET0 completa. La única pareja cercana con las cuatro variables es **Monforte** (desde 2019). En A Coruña, la más cercana está a 11,6 km.

## 4. Qué mide cada una: pendiente

- El 29-12, de 18:32 a 18:43 (hora peninsular), el servicio de datos diarios respondió siempre con el día en curso y **una sola estación** (Xesteiras o Cangas-Porto), fuera cual fuera la fecha o la estación pedida. Pasó también con su propio enlace de ejemplo.
- Se hicieron 48 peticiones en total. Las 46 al servicio de datos diarios se descartan: no son datos del inventario. Las 2 de la lista son válidas. Pruebas en [`diagnostico.json`](data/diagnostico.json).
- **No se sabe la causa:** puede ser una avería o una forma de limitar las consultas. No hubo ninguna respuesta de bloqueo (401, 403 o 429).
- No se ha probado a entrar por otra vía. El workflow lo reintenta solo el 30 y el 31 de diciembre, cada 3,5 horas como mínimo, con 3 peticiones por intento.
- **30-12, 7:53 (hora peninsular):** primer reintento, 3 peticiones y el mismo fallo ([`intentos.csv`](data/intentos.csv)). Sigue sin haber bloqueo.
- **Existe, según la lista oficial de parámetros diarios:** temperatura y humedad máximas y mínimas, irradiación global y viento medio a 2 m y a 10 m. Qué estaciones lo tienen no está comprobado.

## 5. A diario: pendiente

Se medirá el 30 y el 31 por la mañana, si el servicio vuelve a responder bien.

## 6. Orientación con los boletines mensuales (29-12, a petición del director)

**No decide nada:** la regla de las 40 se aplica con los datos diarios.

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
- **Viento:** de las 80, 20 llevan el asterisco de «mide por debajo de» cierta altura y 60 no. Se supone que esa altura es 10 m, pero **no está comprobado**: el programa tapó también ese número. La altura real de cada una se verá con los datos diarios. SIAR mide a 2 m.

**Límites.** Un valor mensual no dice cuántos días faltan ni su código de validación, y solo se han mirado 4 meses por año. Los nombres se cruzaron con la lista actual: 13 estaciones de los boletines ya no están en ella y no se cuentan. Detalle: [`boletines_estaciones.csv`](data/boletines_estaciones.csv) y [`boletines.csv`](data/boletines.csv).
