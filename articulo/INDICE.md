# Índices del informe técnico y de la comunicación

Estado: **APROBADO** por Josep el 2026-12-08 (PR #129), con las decisiones de la sección C. Se redacta el informe por capítulos (un PR por bloque) y después la comunicación. Comentarios con `>> JOSEP:` en este mismo fichero.

Regla para todo lo que sigue: solo cifras que están en el repo, con su estudio de origen. Si falta una cifra, se dice; no se recalcula.

---

## A. Informe técnico completo (`articulo/informe_tecnico/`, en español)

Objetivo: enseñar al tutor **todo** lo hecho en Baleares, salga bien o mal, con lo descartado y por qué. Publicable en Zenodo con DOI para citarlo desde la comunicación.

**0. Preliminares**
- Portada, autoría provisional, versión y fecha; cómo citarlo.
- Resumen ejecutivo (1 página): pregunta, respuesta y 8–10 cifras clave, cada una con su estudio.
- Declaración de uso de IA (qué hizo la IA: código, análisis y redacción; qué revisó y decidió Josep).

**1. Introducción**
- 1.1 El problema: la ET0 de una finca sin estación (opciones reales del usuario: estación más cercana, interpolar la red, rejilla meteorológica, sensor barato).
- 1.2 Origen: TFG, TFM y Capitulo-1 (ET0 V2, ANN de pocos inputs).
- 1.3 Cambio de rumbo (01–03.1): de «ANN con pocos inputs locales» a «rejilla abierta corregida con la referencia SIAR».
- 1.4 Preguntas y hoja de ruta (tabla de los 13 estudios cerrados o con fase cerrada).

**2. Datos e inventario**
- 2.1 Estaciones: las 9 SIAR activas de Baleares (código, nombre, isla, altitud, coordenadas, entorno de regadío). Mapa.
- 2.2 Referencia PM_FAO56_V1 (calculada, no medida): 78.232 filas diarias (56.224 de 2004–2019, 19.272 de 2020–2025 y 2.736 de 2026 hasta octubre); cohorte común del protocolo, 19.251 pares estación-día.
- 2.3 Fuentes contrastadas: Open-Meteo (`archive`, `historical_forecast`, *previous runs*, `best_match`, IFS), ERA5 horario, ERA5-Land, AgERA5, previsión abierta ECMWF, previsiones oficiales SIAR y AEMET. Tabla: variable, resolución, cobertura, latencia y licencia.
- 2.4 Lluvia: SIAR, Open-Meteo, AgERA5.
- 2.5 Tabla de envergadura: estudios, filas por estudio, modelos entrenados, número de comparaciones planificadas, ficheros de criterios congelados (23 en `config/`, 17 de Baleares) y PR (128 a 2026-12-08).
- 2.6 Trazabilidad: crudos inmutables, manifiestos SHA256, captura en GitHub Actions, entrenamiento en Kaggle.

**3. Métodos comunes**
- 3.1 Prerregistro: criterios congelados antes de ver datos; separación entre planificado y *post hoc*; desviaciones declaradas.
- 3.2 Validación: estación no vista (F1, LOSO), isla no vista (F2) y confirmación temporal en 2026.
- 3.3 Métodos: Open-Meteo crudo, AHC (anual, estacional, mensual), estación más cercana, IDW de la red del día, Ridge, HGB, RF, ANN; conjuntos de inputs (S0, S1, S2, sensores); medias modelo + red.
- 3.4 Métricas: RMSE, MAE, sesgo y R² diarios; error de la suma semanal y mensual; balance hídrico FAO-56 (6 cultivos, 2 suelos, Kc simple y dual).
- 3.5 Estadística: bootstrap por bloques, IC 95 %, TOST y su margen, multiplicidad.

**4. Resultados, estudio a estudio** (cada uno: pregunta, criterio congelado, resultado, veredicto literal de la regla, lo *post hoc* y salvedades)
- 4.1 Estudio 01: Open-Meteo frente a la PM; diagnóstico de inputs (viento y rango diurno).
- 4.2 Estudio 02: Open-Meteo + AHC frente a ET0 V2.
- 4.3 Estudio 03.1: modelos de pocos inputs SIAR en estación no vista.
- 4.4 Estudio 03.2: Open-Meteo + ML en estación no vista (HGB-S0).
- 4.5 Estudio 03.1.2: sensor local + red SIAR, y previsión a D+1.
- 4.6 Estudio 03.3: red como input y objetivo residual.
- 4.7 Estudio 03.5: confirmación en 2026 y comprobaciones para el servicio (O1 en curso).
- 4.8 Estudios 03.4, 03.4.1 y 03.4.2: fuentes con licencia comercial (AgERA5, ERA5-Land, ERA5 horario).
- 4.9 Estudio 04, fase A (exploratoria): previsión a 1–7 días.
- 4.10 Estudio 05: balance hídrico por fuente de ET0.
- 4.11 Estudio 05.1: lluvia corregida, Kc dual y error semanal.

**5. Síntesis**
- 5.1 Ranking de opciones para una finca sin estación: diario, semanal y en riego.
- 5.2 Distancia a la red: islas como experimento natural (F2).
- 5.3 El error que queda es sesgo local persistente, no ruido (05.1).

**6. Lo descartado y por qué** (tabla: qué, estudio, cifra, motivo)
- ANN (extrapolan altitud; no mejoran a HGB), red SIAR como input del modelo, modelos de pocos inputs V2 fuera de su estación, AgERA5 y ERA5-Land como sustitutos, termohigrómetro (aporta poco y sesga), corrección de lluvia por cuantiles, media con la red de ayer (en diario), modelo de reanálisis aplicado a previsión más allá de D+3–4.

**7. Limitaciones**
- Referencia calculada (no lisímetro); 9 estaciones bajas, costeras y en regadío; 6 años de test; F1 optimista frente a una finca real; Open-Meteo de uso no comercial; lluvia SIAR como verdad; Kc tabulados.

**8. En curso y siguiente** (sin resultados): 03.6 (semana operativa, espera a O1), 04 fase B (veredicto el 2027-11-30), 05.2 (lluvia sin pluviómetro), 06 y 07 (península), prototipo web.

**9. Licencias, créditos y agradecimientos**: SiAR (MAPA), Open-Meteo, ECMWF, Copernicus (ERA5, ERA5-Land, AgERA5), AEMET.

**Referencias** (bibliografía de los README) y **anexos**: A) tabla de los criterios congelados (fichero, fecha, PR, hipótesis, veredicto); B) todas las comparaciones planificadas con su IC; C) glosario; D) cómo reproducir.

**Figuras:** las de cada estudio (ya generadas por sus scripts) y unas pocas de síntesis (mapa, envergadura, ranking semanal) con un script nuevo en `articulo/informe_tecnico/figuras/` que **solo lee** los CSV de resultados; no recalcula métricas.

**PR previstos:** (1) caps. 0–3; (2) 4.1–4.6; (3) 4.7–4.11; (4) caps. 5–9, referencias y anexos.

---

## B. Comunicación al 41 Congreso Nacional de Riegos (`articulo/articulo/`)

Decidido por Josep el 2026-12-08 (sustituye al Tribunal de las Aguas, cuyo tema es el regadío tradicional y el patrimonio).

Condiciones según el anuncio de AERYD y el MAPA (consultado el 2026-12-08): Pamplona, 23–25 de junio de 2027. **Resumen hasta el 12 de marzo de 2027**, aceptación el 2 de abril y **trabajo completo hasta el 21 de mayo**, con justificante de inscripción de al menos un autor. En castellano, con resumen en inglés obligatorio. Publicación en un repositorio digital con identificador permanente (DOI o *handle*). Una comunicación por congresista (dos si es socio de AERYD). Extensión, plantilla, forma de envío y cuotas: en el tercer anuncio, antes del 15 de enero de 2027. Áreas que encajan: **1** (necesidades hídricas y programación del riego) y **3** (IA, análisis de datos, sistemas de apoyo a la decisión).

**Pregunta:** en una parcela sin estación, ¿qué fuente de ET0 conviene: la estación SIAR más cercana, interpolar la red o una rejilla meteorológica abierta corregida con aprendizaje automático?

**Respuesta (cifras del 05, 05.1 y del añadido post hoc del 05.1):** en estación no vista, Open-Meteo corregido con HGB (HGB-S0) se equivoca en la ET0 semanal un 7,9 % de MAE (2020–2025; 6,9 % en 2026), frente al 10,4 % (8,6 %) de la estación más cercana y el 20,3 % (12,0 %) de Open-Meteo sin corregir, que en el balance FAO-56 riega un 10–29 % de más.

**Métricas:** principal, MAE de la suma semanal en % (con su IC; post hoc, declarado como tal); al lado, el RMSE relativo de la suma semanal (descriptivo del 05.1 y métrica principal congelada del 07); secundaria, el RMSE diario (con IC, de los estudios 03.2 y 03.5).

**Título provisional:** «¿De dónde sacar la ET0 de una parcela sin estación? Una rejilla meteorológica abierta corregida con aprendizaje automático frente a la red SiAR en Baleares».

| Sección | Contenido |
|---|---|
| Título, resumen y *abstract* | Título, autores y afiliación, resumen en castellano y en inglés, palabras clave |
| 1. Introducción | ET0 y programación del riego; parcelas sin estación; las tres opciones; qué falta en la literatura (validación en estación no vista, prerregistro, traducción a riego); la pregunta |
| 2. Material y métodos | 9 estaciones SIAR y PM FAO-56 calculada; Open-Meteo; HGB-S0 y comparadores (Open-Meteo crudo, estación más cercana, IDW, AHC mensual); validación sin la estación evaluada (LOSO, 2020–2025) y confirmación en 2026; métricas; balance FAO-56 (6 cultivos, 2 suelos); criterios congelados antes de ejecutar |
| 3. Resultados | Tabla 1: error semanal (MAE y RMSE) y RMSE diario por fuente, 2020–2025 y 2026. Figura 1: error semanal por fuente. Riego: Open-Meteo crudo riega un 10–29 % de más (05). Lejos de la red, F2 (03.2) |
| 4. Discusión | El error es sesgo local persistente; qué significa para regantes y comunidades; vía con licencia abierta (ERA5, 03.4.2); comparación con la literatura |
| 5. Limitaciones y conclusiones | Referencia calculada, 9 estaciones en regadío, Open-Meteo no comercial, F1 optimista |
| Declaraciones | Uso de IA, datos y código abiertos (repo y DOI del informe), agradecimientos y créditos de datos |
| Referencias | 12–15 |

La extensión por sección se fija cuando salga el tercer anuncio. Lo descartado (ANN, red como input, AgERA5…) va en una frase con remisión al informe técnico.

**Entregas:** borrador completo para el tutor antes del resumen; resumen (castellano e inglés) para el 12 de marzo; texto final para el 21 de mayo.

---

## C. Decisiones de Josep (2026-12-08)

1. **Idioma:** español (con el resumen en inglés que exige el congreso).
2. **Métrica:** calcular el MAE de la suma semanal en % → hecho como añadido *post hoc* del 05.1 (`studies/05_1_lluvia_kc_dual/semanal_mae.py`, con IC por bootstrap). En la comunicación, MAE y RMSE semanales y RMSE diario como secundario.
3. **Congreso:** el 41 Congreso Nacional de Riegos, que encaja mejor que el Tribunal de las Aguas.
4. **Originalidad:** la comunicación, solo Baleares; el artículo de revista posterior añadirá Andalucía y Extremadura (06 y 07), por el volumen de regadío y de regantes. Lo confirma el tutor.
