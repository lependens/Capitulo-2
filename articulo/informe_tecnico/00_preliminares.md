# 0. Preliminares

**Título:** La ET0 de una parcela sin estación en Baleares: Open-Meteo corregido con aprendizaje automático frente a la red SiAR. Informe técnico completo de los estudios 01 a 05.1, 08, 08.1 y 09 (Capitulo-2).

**Autor:** Josep Maria Iglesias Franco, graduado en Ingeniería Agroalimentaria y del Medio Rural (UIB, 2018) y máster en Ingeniería Agronómica (UIB, 2021). Sin afiliación institucional por ahora [PENDIENTE: decidir con el tutor la afiliación que se pone en los envíos]. **Revisión y posible coautoría:** el tutor [PENDIENTE: nombre y conformidad del tutor antes de publicarlo].

**Versión:** borrador 0.3.3, 2026-12-31 (añade el 08.4 en 4.17; la 0.3.2, del mismo día, versiones exactas del software y DOI comprobados; la 0.3.1, 2026-12-17, tras la revisión externa 5: sin atribuciones físicas no demostradas, IC con la estación como referencia para generalizar, ruta de reproducción hasta el 08.3; la 0.3 añade el 08.2 y el 08.3 en 4.15–4.16, la ruta de reproducción en 3.7 y la cronología de 2026 en 3.7.4; la 0.2 es del 2026-12-12 y la 0.1, del 2026-12-08). Repositorio: [`lependens/Capitulo-2`](https://github.com/lependens/Capitulo-2). Cifras tomadas del repositorio a fecha de 2026-12-17.

**Cómo citarlo:** Iglesias Franco, J. M. (2026). *La ET0 de una parcela sin estación en Baleares: Open-Meteo corregido con aprendizaje automático frente a la red SiAR. Informe técnico.* Repositorio Capitulo-2. Zenodo. doi:10.5281/zenodo.25024994 (todas las versiones; versión 10.5281/zenodo.25065552).

---

## Resumen ejecutivo

**Pregunta.** En una parcela de Baleares sin estación meteorológica, ¿de dónde conviene sacar la evapotranspiración de referencia (ET0) para programar el riego: de la estación SIAR más cercana, interpolando la red SIAR, de una rejilla meteorológica abierta (Open-Meteo) o de esa rejilla corregida con aprendizaje automático (ML) entrenado con la red SIAR?

**Cómo se ha respondido.** Con 13 estudios encadenados (01 a 05.1) dos de robustez (08 y 08.1) y uno sobre el viento de SiAR frente a AEMET (09). Doce tienen sus criterios de éxito fijados por escrito antes de ver los resultados; la fase A del 04 es exploratoria, y el 08 es *post hoc*: responde a una revisión externa y no cambia ningún veredicto. Referencia: la ET0 Penman-Monteith FAO-56 calculada con los datos de las 9 estaciones SIAR activas de Baleares (PM_FAO56_V1). Validación en la estación que el modelo no ha visto: se entrena con 2004–2019 en las otras 8 estaciones y se evalúa en 2020–2025 en la dejada fuera; después, confirmación en 2026 (enero-octubre), que ningún estudio anterior había mirado.

**Lo que sale (cada cifra, con su estudio):**

1. **Open-Meteo sin corregir sobreestima la ET0 en las 9 estaciones:** RMSE 0,752 mm/día y sesgo +0,542 mm/día. Entre las sustituciones de una en una, la mayor contribución al sesgo es la del viento de la rejilla (2,60 m/s a 2 m frente a 1,25 medidos; estudio 01); el rango diurno de temperatura es 5 °C más estrecho, pero su efecto no se ha aislado. En la PM con las entradas de Open-Meteo, calibrar solo el viento con un cociente mensual baja el sesgo de +0,521 a +0,128 mm/día (−75 %; estudio 08) y **consigue casi lo mismo que HGB-S0** (0,463 frente a 0,433 mm/día; sin diferencia concluyente con la estación como unidad; estudio 08.1). Frente a AEMET, la mayor parte de la diferencia de viento está en que SiAR mide poco (SiAR/AEMET 0,61; Open-Meteo/AEMET 1,31; estudio 09), por causas no identificadas: la referencia es la ET0 agraria de SiAR.
2. **En el riego eso es mucho:** con el balance hídrico FAO-56, Open-Meteo crudo riega entre un 10 % y un 29 % de más según el cultivo (sesgo de +10,2 % en el tomate a +29,2 % en los cítricos, suelo franco-arenoso; estudio 05).
3. **Corregirlo con un coeficiente mensual por estación (AHC) quita casi todo el error** en la propia estación (RMSE 0,427), pero ese coeficiente no existe donde no hay estación (estudio 02).
4. **Los modelos de pocos inputs de la versión anterior del proyecto (ET0 V2) empeoran al salir de su estación** (+0,10 mm/día frente al mejor local en las familias de temperatura y de temperatura y humedad; estudio 03.1). Por eso el proyecto cambió de rumbo hacia la rejilla corregida.
5. **Open-Meteo corregido con HGB (HGB-S0), sin ningún sensor, en una estación no vista:** RMSE 0,433 mm/día, frente a 0,483 del coeficiente mensual transferido y 0,484 de la estación más cercana (ganancias de −0,0498 y −0,051, IC 95 % por debajo de 0; H1 se queda 0,0002 por debajo del umbral práctico de 0,05 y es «significativa pero pequeña»). Empata con la interpolación (IDW) de la red del mismo día (0,434) (estudio 03.2). **Con la estación como unidad, esas dos ventajas quedan en el límite** (*jackknife* hasta +0,002 y +0,013; gana en 7 de 9 estaciones): valen para estos 9 sitios, pero no se pueden generalizar. En el riego, HGB-S0 no se distingue del coeficiente mensual en ningún cultivo (estudio 08).
6. **Lejos de la red, hay indicios de que el modelo gana** (3 estaciones): sin entrenar con ninguna estación de la isla, 0,509 en Ibiza (IDW 0,612; estación más cercana 0,745) y 0,458 en Menorca (IDW 0,568; más cercana 0,561) (estudio 03.2).
7. **Promediar el modelo y la IDW del día mejora a los dos, y se confirma en 2026:** 0,388 frente a 0,439 (HGB-S0) y 0,457 (IDW) (estudio 03.5). Meter la red como *input* del modelo, en cambio, no ayuda (0,444) y empeora fuera de la isla (estudio 03.3).
8. **Error de la ET0 semanal**, la cifra útil para el regante: con HGB-S0, MAE de la suma semanal del 7,9 % (6,9 % en 2026), frente al 10,4 % (8,6 %) de la estación más cercana y el 20,3 % (12,0 %) de Open-Meteo crudo (estudio 05.1 y su añadido *post hoc* del 2026-12-08). En RMSE de la suma: 10,6 % (8,7 % en 2026). De abril a septiembre, cuando se riega, el MAE semanal de HGB-S0 es del 7,0 % (8,3 % con la estación más cercana). Casi la mitad del error semanal es sesgo propio de cada sitio, y en 1 de cada 10 estación-años el riego anual se desvía un 15–26 % según el cultivo (estudio 08).
9. **Fuente con licencia comercial:** AgERA5 (Copernicus) no sustituye a Open-Meteo (+0,083 mm/día); ERA5 horario del CDS agregado como Open-Meteo sí, por poco (+0,026, equivalente por TOST) (estudios 03.4, 03.4.1 y 03.4.2).
10. **Previsión a 1–7 días (exploratorio, sin veredicto):** un HGB por horizonte entrenado con previsiones de Open-Meteo da un MAE de la suma semanal del 8,1 % (estudio 04, fase A); se confirma con capturas reales en la fase B (veredicto en noviembre de 2027).

**Lo descartado, en una línea cada uno** (detalle en el capítulo 6): redes neuronales (extrapolan la altitud y no mejoran a HGB), la red SIAR como *input* del modelo, AgERA5 y ERA5-Land como sustitutos de Open-Meteo, corregir la lluvia de Open-Meteo con su propio histórico, y el termohigrómetro barato como mejora importante (aporta −0,037 mm/día).

**Limitaciones principales.** La referencia es PM FAO-56 calculada, no ET0 medida con lisímetro; son 9 estaciones, bajas, costeras y en zonas de regadío; Open-Meteo solo puede usarse gratis con fines no comerciales; la validación en estación no vista dentro de la misma isla es optimista frente a una parcela cualquiera; con 9 estaciones, las ventajas pequeñas no se pueden generalizar a otros sitios (estudio 08).

---

**Añadido en el 08.1:** en 2026, H1 y H2 se sostienen con la estación como unidad (−0,064 y −0,083; 8 de 9 estaciones). El sesgo de HGB-S0 cambia de signo en 2026 (−0,07 mm/día), así que un servicio tendría que recalibrar.

## Declaración de uso de inteligencia artificial

Este trabajo se ha hecho con ayuda de modelos de lenguaje: **ChatGPT (OpenAI)** en Capitulo-1, donde se construyeron la referencia PM y los modelos ET0 V2, y **Claude (Anthropic)** en Capitulo-2, que reúne todos los estudios de este informe y el propio informe. La IA ha intervenido en:

- **Código:** descarga y procesado de datos, entrenamiento y evaluación de modelos, bootstrap y figuras.
- **Diseño de los estudios:** propuesta de hipótesis, criterios y regla de interpretación, que Josep aprobó antes de cada ejecución.
- **Análisis y redacción:** lectura de resultados, README de cada estudio y este informe.

Josep decidió las preguntas, aprobó cada protocolo antes de ejecutarlo, revisó los resultados en GitHub y es responsable del contenido. Todas las cifras salen de ficheros del repositorio generados por código versionado, que cualquiera puede volver a ejecutar. Los criterios se fijaron por escrito antes de ver los datos para que ni las personas ni la IA pudieran ajustar la conclusión a los resultados.

## Créditos de los datos

Fuente de la referencia: **SiAR, Sistema de Información Agroclimática para el Regadío, Ministerio de Agricultura, Pesca y Alimentación**. Datos de rejilla: **Open-Meteo.com** (CC BY 4.0; Zippenfenig, 2023), **ECMWF** (datos abiertos en tiempo real, CC BY 4.0) y **Copernicus Climate Change Service** (ERA5, ERA5-Land y AgERA5, CC BY 4.0). Los resultados derivados incluyen modificaciones de los datos originales (agregación diaria, cálculo de la ET0 y corrección con modelos). Detalle de licencias en el capítulo 9.
