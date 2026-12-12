# Recortes de la comunicación: qué se quitaría primero

Preparado el 2026-12-12 sobre el borrador 0.6.1, a petición del director. **No se recorta todavía**: se espera a que el tercer anuncio del 41 Congreso Nacional de Riegos dé la extensión y la plantilla. El orden va de lo que menos daña el mensaje a lo que más. Nada de lo que se quita se pierde, porque todo está en el informe técnico (Iglesias Franco, 2026; Zenodo doi:10.5281/zenodo.25024994).

**Tamaño actual** (palabras, contando tablas): unas 9.900 en total. De ellas, 206 son la nota y la cabecera, unas 1.000 las referencias y unas 730 el material suplementario. El cuerpo tiene unas 6.600: introducción 500, métodos 1.800, resultados 3.400, discusión 1.100 y conclusiones 330. El resumen tiene unas 310 y el *abstract* unas 280.

## Siempre, antes de enviar

1. La nota del borrador, los [PENDIENTE] ya resueltos, los comentarios `>>`, las marcas `<!-- 09 -->` y la tabla «Origen de cada cifra».

## Por orden, según haga falta

| # | Qué se quita o se acorta | Palabras aprox. | Adónde va | Coste para el mensaje |
|---|---|---|---|---|
| 1 | **Material suplementario (tablas S1 y S2)**, si el congreso no lo admite | 730 | Informe técnico (capítulo 4 y anexo); en el texto, «véase el informe técnico» | Bajo |
| 2 | **3.6, el estudio 09**, si el tutor no lo aprueba. Va marcado: se quita todo lo que hay entre `<!-- 09 -->` y `<!-- /09 -->`, y el texto queda coherente | 950 | Informe técnico, 4.14; o un trabajo con el grupo | Bajo para la comunicación; se pierde la explicación de por qué la referencia es la ET0 agraria de SiAR |
| 3 | **Párrafo de la extensión en curso** (06 y 06.1): queda en una frase | 197 → 40 | Informe técnico, capítulo 8; artículo de revista | Bajo: no es resultado central |
| 4 | **Robustez de 3.2**: se quedan la altitud, el sesgo que cambia de signo y `best_match`, en una línea cada uno. Salen a S2 o al informe sin IB01, los comparadores sin red, los datos del mismo día y la lectura por estación (la figura lo enseña) | 490 → 200 | Informe técnico, 4.12 y 4.13 | Medio-bajo |
| 5 | **Tabla 3** (diferencias semanales): se queda solo la frase de la corrección física y de la IDW | 150 | Informe técnico | Bajo: la tabla 1 ya da el MAE semanal |
| 6 | **3.4, lejos de la red**: queda en una frase, con «indicio» | 115 → 35 | Informe técnico, 4.4 | Bajo |
| 7 | **Descomposición del error semanal y *skill***: se queda una frase de cada uno | 190 → 60 | Informe técnico | Bajo |
| 8 | **Licencia comercial**: una frase en Declaraciones | 36 → 15 | — | Nulo |
| 9 | **Introducción**: se quedan Martins/Paredes, Vanella, Garcia-Prats 2023 y una cita de aprendizaje automático. Salen Pelosi, Ippolito, Tomas-Burguera, Wang, Fan, Tunca y Garcia-Prats 2025 (y sus referencias) | 500 → 300; referencias −250 | — | Bajo-medio: la novedad sigue situada frente a Paredes y Garcia-Prats |
| 10 | **Métodos**: el control de calidad y la PM, en dos frases; el balance de riego, en una con remisión a la tabla S1 o al informe; la tabla de fuentes, compactada | 1.800 → 1.200 | Informe técnico, capítulos 2 y 3 | Medio: un revisor pedirá detalles de reproducción |
| 11 | **Tabla 4**: sin la fila del percentil 90 (queda en el texto) y sin Ridge ni las variantes | 60 | — | Bajo |
| 12 | **Resumen**: se quita la enumeración de fuentes («seis fuentes de ET0») y se deja una cifra por idea | 310 → 200 | — | Bajo |

## Lo que no se recorta

- H1 y H2 con su IC prerregistrado, y su lectura honesta: H1 es significativa pero pequeña, queda 0,0002 por debajo del umbral, y la relevancia no está demostrada.
- HGB frente a la corrección física (el mensaje central) y la media frente a HGB confirmada en 2026.
- La altitud como identificador del sitio, el sesgo que cambia de signo (hay que recalibrar) y que la referencia es la ET0 agraria de SiAR.
- Que solo 2026 es confirmatorio, el 03.5.1 prerregistrado, las hipótesis de riego no cumplidas y la declaración de uso de IA.
