# Prompt del chat del inventario de MeteoGalicia (estudio 12, fase 0)

Pega esto en un chat nuevo del proyecto ET0:

---

Responde y escribe todo en español, corto y sencillo. Haz la **fase 0 del estudio 12**: el inventario de estaciones de MeteoGalicia. Añade con `add_repo` (acceso push) `lependens/Capitulo-2` y clónalo.

**Lee primero:** `studies/12_galicia/README.md` (es el encargo, con las reglas para seguir o parar), `studies/07_1_local_sin_altitud/README.md` (lo de Galicia), `docs/COMO_ACTUALIZAR.md` y `ESTADO.md`.

**Regla de oro:** es un inventario. **No calcules ninguna ET0, no entrenes nada y no mires ni resumas valores** de temperatura, humedad, radiación o viento. Si MeteoGalicia publica una evapotranspiración o un balance hídrico, tampoco. Guarda solo si el dato existe y su código de validación. Así, si se sigue, el examen será a ciegas.

**1. Licencia, antes de descargar nada**
- Lee el aviso legal de MeteoGalicia (`https://www.meteogalicia.gal/aviso-legal`) y la ficha de las estaciones en el portal de datos abiertos (`https://abertos.xunta.gal/catalogo/economia-empresa-emprego/-/dataset/0114/estaciones-meteorologicas-agrometeorologicas`). El 29-12 no respondían al lector automático: prueba otra vez o usa el navegador.
- Anota la frase exacta que lo permite o lo limita, la fecha y el enlace. Di si es CC BY o CC BY-SA, y qué supondría para nuestros datos, que se publican como CC BY 4.0.
- Si prohíbe la descarga automática o no queda claro que se pueda, **para y avisa a Josep**.

**2. Lista de estaciones y parámetros**
- Servicios documentados, sin clave: `https://servizos.meteogalicia.gal/mgrss/observacion/listaEstacionsMeteo.action` (lista) y `…/datosDiariosEstacionsMeteo.action` (diarios; admite `idEst`, `idParam`, `dataIni` y `dataFin`). Índice: `https://servizos.meteogalicia.gal/rss/inicio.action`. Los PDF explican los parámetros y los códigos de validación.
- La terminal no suele llegar a esas páginas: hazlo con un workflow de GitHub Actions lanzado a mano.
- **Con cuidado:** una petición cada vez y 5 segundos de pausa. Para a los 5 fallos seguidos, o a la primera respuesta 401, 403 o 429. No cambies de vía para seguir.

**3. Qué mide cada una y desde cuándo**
- No descargues las series enteras. Pide **cuatro fechas por año, de 2017 a 2026** (15 de enero, abril, julio y octubre) para todas las estaciones: unas 40 peticiones, si el servicio lo admite.
- Para cada estación y año: si hay temperatura máxima y mínima, humedad media, máxima y mínima, radiación solar y viento; a qué altura está el viento; y el código de validación. Si la humedad máxima y mínima no salen en los diarios, mira si están en los horarios.
- Di que es una muestra: cuatro fechas no prueban que el año esté completo.

**4. Dónde están**
- Coordenadas, altitud, provincia y distancia a la costa. Comprueba que cada una cae en su concello: en SIAR encontramos tres con el signo de la longitud cambiado.
- Entorno (cultivo, monte, puerto, ciudad), si MeteoGalicia lo dice. Si no, déjalo «sin dato»: no lo supongas.
- Las 3 más cercanas a cada una de las 4 estaciones SIAR (C01, C02, LU01 y LU02), con distancia y diferencia de altitud.

**5. A diario**
- En dos días distintos, a qué hora aparece el dato del día anterior y con qué código. Es orientativo.

**6. Informe**
- `studies/12_galicia/INVENTARIO.md`, `data/estaciones_meteogalicia.csv` y un manifiesto con SHA256 y fechas de consulta. Aplica la tabla «Cuándo se sigue» del README **tal cual**: cuántas útiles hay, por provincia, por tramos de altitud y cerca o lejos de la costa.
- Separa lo comprobado de lo supuesto. Si la regla no encaja con lo que encuentres, dilo; no la cambies.
- Actualiza la fila 1i de `ESTADO.md` y resume a Josep en pocas líneas, con un aviso corto para el director.

**Reglas:** tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). GitHub con `gh api` (GraphQL da 403). Comprueba la primera ejecución real del workflow. Puedes fusionar tus PR. No uses Open-Meteo, el servidor de Josep ni la web. Cita a MeteoGalicia (Xunta de Galicia) como pida su aviso legal.
