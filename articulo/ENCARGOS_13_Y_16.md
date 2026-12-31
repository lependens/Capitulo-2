# Encargos 13 (réplica) y 16 (revisión previa a revista): qué se ha hecho

Fecha: 2026-12-31. No se ha calculado nada nuevo. Informes originales en Capitulo-1, `cierre_chatgpt/resultados/`: `13_replica_baleares.md` (PR 117) y `16_revision_previa_revista.md` (PR 118).

## 1. Versiones del software (encargo 13)

| | Python | scikit-learn | NumPy | pandas | SciPy | H1 (mm/día) |
|---|---|---|---|---|---|---|
| Estudios publicados | 3.13.18 | 1.9.1 | 2.5.3 | 3.0.5 | no registrada | −0,049809 |
| Réplica con las mismas versiones | 3.12.16 | 1.9.1 | 2.5.3 | 3.0.5 | 1.18.1 | −0,049809 (21.915 predicciones idénticas) |
| Entorno alternativo | 3.12.16 | 1.8.0 | 2.3.5 | 2.2.3 | 1.17.0 | −0,052254 |

- El umbral puntual es 0,05: con el entorno alternativo, H1 lo cruza. Cambian cuatro bibliotecas a la vez, así que **no está demostrado que la causa sea scikit-learn**.
- H1 se sigue informando con el entorno original. En los dos, el IC por bloques excluye el 0 y el *jackknife* lo incluye (hasta +0,0017 y +0,0008).
- C1 (−0,0516 → −0,0507) y C2 (−0,0691 → −0,0685) se mantienen, con los dos tipos de IC.
- Dónde está: comunicación 2.2, 3.2 y «Datos y código»; informe técnico 3.6 y anexo D.

## 2. Mezcla con Open-Meteo sin corregir

Corregida la frase de 3.2 con el texto del aviso del 08.4, y con ella el pie de la tabla 2.2, la lista de análisis post hoc de 2.5 y el origen de las cifras. **El resto del aviso del 08.4 sigue pendiente:** 3.3 (mezclas en la semana y peso igual por estación), una frase en la Discusión, la fila de S2, la tabla de semanas por estación y el apartado 4.17 del informe técnico.

## 3. Las diez objeciones del encargo 16

El encargo revisa el futuro artículo de revista (Baleares, Andalucía y Extremadura, Castilla-La Mancha, Murcia y Galicia), no la comunicación. Por eso hay dos columnas. La clasificación es del chat del artículo.

- **Resuelta:** hecho y escrito.
- **Texto:** se arregla al redactar, con cifras que ya están en el repositorio.
- **Cálculo:** necesita cuentas nuevas con los datos actuales.

| # | Objeción | Comunicación de Baleares | Artículo de revista | Qué falta |
|---|---|---|---|---|
| 1 | Presentar como confirmación lo elegido después de ver los datos | **Resuelta** (2.5; informe 3.7.4) | **Texto** | Etiquetar cada resultado (tabla de la sección 3 del encargo) y contar la secuencia entera, con el fallo de Castilla-La Mancha. M\* es exploratorio |
| 2 | «Fuera de estación» no garantiza independencia en toda la cadena | **Resuelta**: hiperparámetros elegidos dentro de cada partición; el encargo 13 lo reproduce | **Cálculo** | Repetir la selección dentro de cada partición (06 y 06.1). Si se publican, también K4 sin fuga y los intervalos del 06.2 calibrados fuera |
| 3 | Pseudorreplicación: el IC cambia el veredicto | **Resuelta**: *jackknife* de estación como referencia, y limitaciones | **Cálculo** | Los IC jerárquicos ya están. Faltan el *jackknife* de estación en todos los contrastes principales y los bloques espaciales |
| 4 | La referencia no es una verdad sin error | **Resuelta** para su objetivo, la concordancia con SiAR (2.1, limitaciones) | **Texto** | Decir «concordancia con SiAR» y «estación anómala según estos criterios», y dar los resultados con y sin J01, que ya están en el 06.1. La exactitud física exigiría un lisímetro |
| 5 | Comparadores débiles o no igualados | **Resuelta**: corrección física, mezclas sencillas (08.3) y mezcla sin corregir (08.4) | **Cálculo** | Mezclas de la IDW con el viento calibrado y con el coeficiente en la península; coeficiente y HGB con la misma ventana; IDW ajustada en desarrollo |
| 6 | Castilla-La Mancha impide una conclusión nacional | No aplica: el alcance se limita a sitios como los de SiAR en Baleares | **Texto** | Dar los resultados por región, Galicia solo descriptiva, y nada de «España». Igualar el tamaño de entrenamiento sería cálculo; hablar de todo el país, regiones nuevas (estudios 10, 11 y 13) |
| 7 | El radio simulado no es una distancia de cruce | **Resuelta**: sin regla de distancia (3.4 y Discusión) | **Cálculo** | Curvas con la distancia real a la vecina, número de sitios y días por radio e IC por estación. Si se quita la curva, basta con texto |
| 8 | Prometer ahorro de riego que no se ha medido | **Resuelta**: «necesidad neta simulada» y resultados negativos en el resumen | **Texto** | No hablar de ahorro. No mezclar MAE % (06) con RMSE % (07): el 07 ya da los dos |
| 9 | El resultado medio no garantiza el de una finca | No aplica: no se dan intervalos por finca | **Texto**, si K4, sensores y calibración salen del artículo principal | Dar la cobertura como media (89,8 %) y decir que 21 de 126 estaciones no llegan al 80 %. Si se quieren como resultado, cálculo |
| 10 | Reproducibilidad y afirmaciones operativas | **Resuelta** con este cambio, salvo el DOI de Zenodo de la versión de envío | **Texto** | Manifiesto de versiones, producto de Open-Meteo por fecha, celdas y hashes; dejar fuera la previsión y la web. Conviene repetir para la península una réplica como la del encargo 13 |

**Recuento para la revista:** 0 resueltas del todo, 6 de texto (1, 4, 6, 8, 9 y 10) y 4 de cálculo (2, 3, 5 y 7). **Para la comunicación:** 8 resueltas y 2 que no aplican; ninguna pide cálculo.

## 4. DOI

Comprobados el 2026-12-31 contra el registro de Crossref (autores, título, revista, volumen y páginas).

**Los cinco del encargo 16:**

| Trabajo | Resultado |
|---|---|
| Bonsu et al. (2026), 10.1071/ES25064 | Correcto: *J. South. Hemisph. Earth Syst. Sci.*, 76(3), ES25064. **Añadido.** Es el antecedente más cercano: corrige NASA POWER y ERA5 en Ghana, los combina con 22 estaciones y valida dejando fuera cada estación |
| Nouri y Homaee (2022), 10.1016/j.agwat.2021.107319 | Correcto: *Agric. Water Manag.*, 262, 107319. **Añadido** |
| Garcia-Prats et al. (2023), 10.1016/j.agwat.2023.108415 | Correcto; ya se citaba |
| Garcia-Prats et al. (2025), 10.1016/j.ejrh.2025.102531 | Correcto; ya se citaba |
| Tunca et al. (2026), 10.3390/agronomy16020253 | Correcto; ya se citaba |

**Los demás de la comunicación y del informe técnico:** todos los registrados en Crossref existen y corresponden al trabajo citado. Completados: Raimondi et al. (178, 128132), Gao et al. (110892), Veysi et al. (04025021) y las dos referencias sin autores del informe (Kiafar et al., 2017, y Zouzou y Citakoglu, 2023).

**Fuera de Crossref:**
- Open-Meteo (10.5281/zenodo.7970649): coincide con la cita que pide su página de licencia.
- AgERA5 (10.24381/f9c1f09d): coincide con la ficha del catálogo de Copernicus (serie temporal), que es la que se descargó.
- **Sin comprobar hoy:** los dos DOI de Zenodo de este proyecto (25024994 y 25065552), porque la página no respondió. Los dio el director el 2026-12-12. Abrirlos antes del envío.

De Bonsu et al. se ha leído el resumen y parte del texto; de Nouri y Homaee, el resumen. Solo se cita lo que dicen esas partes.
