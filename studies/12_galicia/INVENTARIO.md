# Inventario de MeteoGalicia (estudio 12, fase 0)

Estado: **EN CURSO (2026-12-29)**. Licencia leída y definiciones fijadas; falta recoger los datos.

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
- **Al lado, siempre, para ver si cambia la decisión:** la misma cuenta pidiendo 3 de 4 y 4 de 4 días, y admitiendo también los códigos 0 y 2.
- **Altitud:** la de MeteoGalicia. Tramos: menos de 200, 200–399, 400–599, 600–799 y 800 m o más.
- **Costa:** distancia a Natural Earth 1:10 m, como en los estudios 06 y 07. Cerca: menos de 10 km; intermedia: de 10 a 30; lejos: más de 30.
- **Concello:** la coordenada tiene que caer en el concello que dice MeteoGalicia (límites del IGN), con 1 km de margen por la resolución del mapa.

Cuatro fechas por año son una muestra: no prueban que el año esté completo.
