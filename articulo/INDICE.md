# Índices del informe técnico y de la comunicación (PROPUESTA, pendiente de aprobar)

Estado: **PROPUESTA** (2026-12-08, chat del artículo). Cuando Josep los apruebe, se empieza el informe por capítulos (un PR por bloque) y después la comunicación. Comentarios con `>> JOSEP:` en este mismo fichero.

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

## B. Comunicación al III Congreso Internacional Tribunal de las Aguas (`articulo/articulo/`)

Condiciones de la web del congreso (consultada el 2026-12-08): artículo completo de **6 páginas como máximo**, incluida la página de título (título, resumen y palabras clave), referencias, figuras y tablas; en español, inglés o francés; trabajo original no enviado a otra revista o congreso; revisión por pares; actas en acceso abierto con DOI e ISBN (Editorial UPV). Plantilla: aún no publicada. Envío: hasta el 15 de enero de 2027 (el cuerpo de la página dice 2026 en un punto: confirmar con irriconf@upv.es).

**Pregunta:** en una finca sin estación, ¿qué fuente de ET0 conviene: la estación SIAR más cercana, interpolar la red o una rejilla meteorológica abierta corregida con aprendizaje automático?

**Respuesta (a ajustar con las cifras del repo, ver «Decisiones»):** la rejilla corregida (HGB-S0) es la opción con menos error semanal en estación no vista, mejor que la estación más cercana, y sin corregir la rejilla se riega un 10–29 % de más.

**Título provisional:** «¿De dónde sacar la ET0 de una parcela sin estación? Una rejilla meteorológica abierta corregida con aprendizaje automático frente a la red SiAR en Baleares».

| Sección | Contenido | Extensión |
|---|---|---|
| Página de título | Título, autores y afiliación, resumen (≤ 250 palabras), 4–5 palabras clave | 1 p |
| 1. Introducción | ET0 y programación del riego; parcelas y regadíos sin estación; las tres opciones; qué falta en la literatura (validación en estación no vista, prerregistro, traducción a riego); la pregunta | 0,6 p |
| 2. Material y métodos | 9 estaciones SIAR y PM FAO-56 calculada; Open-Meteo; HGB-S0 y comparadores (Open-Meteo crudo, estación más cercana, IDW, AHC mensual); validación sin la estación evaluada (LOSO, 2020–2025) y confirmación en 2026; métrica principal semanal y RMSE diario secundario; balance FAO-56; criterios congelados antes de ejecutar | 1,2 p |
| 3. Resultados | Tabla 1: error semanal y RMSE diario por fuente (2020–2025 y 2026). Figura 1: error semanal por fuente. Riego: Open-Meteo crudo riega un 10–29 % de más (05). Lejos de la red, F2 (03.2) | 1,4 p |
| 4. Discusión | El error es sesgo local persistente; qué significa para regantes y comunidades; vía con licencia abierta (ERA5, 03.4.2); comparación con la literatura | 0,7 p |
| 5. Limitaciones y conclusiones | Referencia calculada, 9 estaciones en regadío, Open-Meteo no comercial, F1 optimista | 0,4 p |
| Declaraciones | Uso de IA, datos y código abiertos (repo y DOI del informe), agradecimientos y créditos de datos | 0,2 p |
| Referencias | 12–15 | 0,5 p |

Lo descartado (ANN, red como input, AgERA5…) no cabe en 6 páginas: una frase y remisión al informe técnico.

---

## C. Decisiones pendientes de Josep (antes de redactar)

1. **Idioma de la comunicación:** español o inglés.
2. **Métrica principal y cifra del titular.** El repo no tiene «MAE de la suma semanal en %». Tiene, en `studies/05_1_lluvia_kc_dual/results/error_semanal_mensual.csv`: RMSE relativo de la suma semanal (la métrica del 05.1 y la principal congelada del 07), MAE de la suma semanal en mm y error relativo absoluto medio por semana (%). Con HGB-S0, F1, 2020–2025: RMSE relativo 10,6 %, MAE 1,60 mm, error relativo absoluto medio 9,4 %; en 2026, RMSE relativo 8,7 %. La frase del plan («error semanal de ~8 %») no sale tal cual de ninguna de estas columnas en 2020–2025.
3. **Encaje temático.** El congreso trata del regadío tradicional; el tema más cercano es «Tradinnovación» (innovaciones técnicas para sistemas tradicionales). Hay que enfocar la comunicación hacia regantes y comunidades sin estación, o valorar el Congreso Nacional de Riegos.
4. **Originalidad.** Las actas llevan DOI: lo que se publique ahí no podrá enviarse igual a una revista. La propuesta del plan (después, revista con la península: 06 y 07) es compatible si el artículo de revista aporta datos nuevos; lo confirma el tutor.
