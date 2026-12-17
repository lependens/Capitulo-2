# Artículo sobre Baleares: plan

Estado: **BORRADORES HECHOS** (2026-12-08): [informe técnico](informe_tecnico/README.md), [comunicación al Congreso de Riegos](articulo/comunicacion_riegos.md) (borrador 1.0, tras la revisión externa [5](REVISION_EXTERNA_5.md) (revisión menor) y la auditoría estadística; antes, borrador 0.9 con el estudio 08.3, tras las revisiones externas [1](REVISION_EXTERNA_1.md), [2](REVISION_EXTERNA_2.md), [3](REVISION_EXTERNA_3.md) y [4](REVISION_EXTERNA_4.md), con E25–E32 elevados al director; los estudios 08, 08.1 y 09 y las decisiones [E6–E7](DECISIONES_E6_E7.md) y [E8–E20](DECISIONES_E8_E20.md)) y [lista para el tutor](REVISION_TUTOR.md). Índices en [`INDICE.md`](INDICE.md). Objetivo: un texto para que Josep lo enseñe a su tutor y, si él lo ve bien, publicarlo con él como coautor. Prompt de redacción en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Dos documentos, no uno

| Documento | Para qué | Qué incluye |
|---|---|---|
| **Informe técnico completo** (`informe_tecnico/`) | Enseñar la envergadura y que el tutor saque sus conclusiones | **Todo** lo hecho en Baleares, salga bien o mal: estudios 01 a 05.1 y 03.6 cuando acabe, con hipótesis, resultados, lo descartado (ANN, AgERA5, red como input, termohigrómetro, ERA5-Land) y por qué. Inventario de datos, fuentes y parámetros. Metodología (prerregistro, LOSO, bootstrap, TOST). Se puede publicar en Zenodo con DOI (gratis) |
| **Artículo** (`articulo/`) | Publicar | Una sola historia, sin repetir el informe: «corregir una rejilla meteorológica abierta con ML entrenado en la red SIAR da la ET0 de una finca sin estación con un error semanal de ~8 %, mejor que la estación más cercana, y evita regar un 10–29 % de más». Lo descartado va en una tabla o en el material suplementario |

Un artículo no puede contarlo todo: los revisores piden una pregunta y una respuesta. Lo completo va en el informe, citado desde el artículo.

## Envergadura (datos del repo a 2026-12-08; el chat de redacción los actualiza)

- **Referencia SIAR de Baleares:** 9 estaciones y 78.232 filas diarias de PM FAO-56 calculada (2004–2026); cohorte común del protocolo, 19.251 filas.
- **Fuentes contrastadas:** Open-Meteo (`archive`, `historical_forecast`, *previous runs*, `best_match` e IFS), ERA5 horario, ERA5-Land, AgERA5, previsiones oficiales de SIAR y AEMET y captura ECMWF propia.
- **Trabajo hecho:** 17 carpetas de estudio, 22 ficheros de criterios congelados antes de ver datos y más de 120 PR revisados.
- **Métodos:** Ridge, HGB, ANN; AHC, IDW, media modelo + red; balance hídrico FAO-56 (6 cultivos y 2 suelos).

## Dónde publicar (comprobado el 2026-12-08)

| Opción | Coste | Plazo | Encaje |
|---|---|---|---|
| **III Congreso Internacional Tribunal de las Aguas** (UPV, Valencia, 15–17 de abril de 2027): actas en acceso abierto con DOI | inscripción 50 € general, 0 € agricultores | envío de comunicaciones **hasta el 15 de enero de 2027** | Lo organiza la UPV, cerca del grupo del tutor. Plazo justo pero posible |
| **41 Congreso Nacional de Riegos** (AERYD, Pamplona, 23–25 de junio de 2027) | inscripción (por confirmar en el tercer anuncio) | **resumen hasta el 12 de marzo de 2027**; trabajo completo hasta el 21 de mayo (anuncio de AERYD y MAPA, consultado el 2026-12-08) | El público natural: regantes, técnicos y administración. Castellano con resumen en inglés |
| **Spanish Journal of Agricultural Research** (CSIC-INIA): acceso abierto diamante, sin cobro por publicar, sección de gestión del agua | 0 € | revisión de varios meses | Exige innovación metodológica o interés fuera de la zona: mejor con Andalucía y Extremadura (06) |
| Revista internacional (por ejemplo *Agricultural Water Management*) | 0 € sin acceso abierto; miles de euros con él | 6–12 meses | Más prestigio; mejor con el 06 y el 07 |

**Decisión de Josep (2026-12-08):** comentarlo con el tutor; al menos inscribirse y presentar en el **Congreso Tribunal de las Aguas** (50 €, envío hasta el 15 de enero de 2027) para probar.

**Cambio (2026-12-08, chat del artículo):** el Tribunal de las Aguas trata del regadío tradicional y el patrimonio, y la comunicación encaja mal. Josep elige el **41 Congreso Nacional de Riegos** (en español; solo Baleares). El artículo de revista posterior añadirá Andalucía y Extremadura. Índices aprobados en [`INDICE.md`](INDICE.md).

**Propuesta:** comunicación a un congreso de 2027 con Baleares (rápido y barato) y, después, artículo en revista con la península (06 y 07).

## Si algún artículo tiene que contar para una tesis por compendio (UIB)

Según el reglamento de doctorado de la UIB de 2025 (art. 20.5, consultado el 2026-12-08; la comisión académica de cada programa puede añadir requisitos):

- Al menos **tres contribuciones publicadas o aceptadas**, con el doctorando **primer autor en dos y segundo en otra**.
- Publicadas o aceptadas **dentro del periodo de permanencia en el programa**: lo aceptado antes de matricularse no cuenta.
- En revistas de JCR, SCOPUS o las bases de la CNEAI, **una del primer cuartil y otra del segundo** (o la vía de los criterios de sexenios de ANECA).
- Las actas de congreso no se mencionan: la comunicación al Congreso de Riegos no contaría; el artículo de revista con la península, sí podría si se acepta después de la matrícula y encaja en el plan de la tesis.

Hay que confirmarlo con el tutor y con el programa antes de fijar fechas de envío.

## Tiempo y dinero (estimación)

- **Informe técnico:** 1–2 semanas de chat de redacción; 0 €.
- **Comunicación a congreso:** 2–3 semanas incluida la revisión del tutor. Coste: la inscripción y el viaje si se presenta en persona.
- **Revista:** 1–2 meses de redacción y revisiones del tutor; la revista tarda de 3 a 12 meses. 0 € en SJAR.

## Cuestiones que debe decidir el tutor

- **Autoría y afiliación:** Josep como primer autor; el tutor y quien él diga.
- **Uso de IA:** las revistas piden declarar el uso de herramientas de IA en la redacción y el análisis. Hay que decirlo con claridad.
- **Referencia calculada:** la PM es FAO-56 calculada con los datos SIAR, no lisímetro. El grupo del tutor tiene lisímetros: puede ser una colaboración natural.

## Revisión antes de enviar

Cuando el borrador esté hecho, revisión simulada en un chat **externo** al proyecto con [`PROMPT_REVISOR.md`](PROMPT_REVISOR.md): un revisor sin nuestro contexto ve mejor las debilidades. Sus críticas se responden en el texto (o se anotan como limitaciones) antes de enviarlo al tutor.
