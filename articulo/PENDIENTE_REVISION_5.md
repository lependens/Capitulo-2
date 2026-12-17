# Pendiente para el borrador 1.0: junto con la revisión externa 5 (ChatGPT)

**Aplicado el 2026-12-17 en el borrador 1.0.** Detalle en [`REVISION_EXTERNA_5.md`](REVISION_EXTERNA_5.md), sección 3. Se conserva como registro.

Anotado el 2026-12-17. No se toca el texto hasta que llegue el informe de la revisión externa 5: los dos se aplican juntos.

## 1. Lección de la auditoría estadística (director, 2026-12-17)

**Fuentes:**

- `docs/TRASPASO_DIRECTOR.md`, sección 4.3.
- Capitulo-1, `cierre_chatgpt/resultados/08_estadistica.md` (encargo 8, simulación de cobertura).

**Qué dice:** para generalizar a estaciones nuevas, el IC por bloques estación-año cubre solo el 60–65 %, no el 95 %. El *jackknife* de estación con t (8 g. l.) cubre el 94–96 %, y el *bootstrap* jerárquico, el 90–95 %. Con un solo año común a todas las estaciones, como 2026, ningún método cubre bien. Para 9 estaciones, la auditoría recomienda como principal el *jackknife* pareado con t, mostrar los 9 contrastes y la influencia de cada estación, y hacer la equivalencia con el IC90 de la misma unidad.

**Qué implica para la comunicación (a revisar; solo cifras que ya estén en el repositorio):**

| Dónde | Ahora | Qué cambiaría |
|---|---|---|
| Métodos 2.5 y notas de las tablas | El IC por bloques aparece como principal; el de estación, como sensibilidad | El *jackknife*-t de estación pasa a principal para todo lo que se generaliza a puntos sin estación. Los bloques quedan como variación dentro de las estaciones evaluadas. Se cita la auditoría |
| H1 y H2 (2020–2025, tabla 2) | H1 «significativa pero pequeña» | Con el *jackknife*, H1 [−0,101; +0,002] y H2 [−0,115; +0,013] incluyen 0 (08, E2): con la estación como unidad, la ventaja de HGB queda abierta. El veredicto prerregistrado no cambia (se fijó con bloques), pero la lectura sí |
| E25, mezclas (3.2 y Discusión) | «Con IC por bloques la media con HGB gana en los cuatro casos; con *jackknife*, no» | Con la unidad principal, la media con HGB no se distingue de las mezclas sencillas. Refuerza la lectura de E25 y el posible cambio de título (REVISION_TUTOR.md, punto 8) |
| C1 y C2 (2026) | Confirmadas con bloques; C2 también con estación (08.2); C1 aguanta 14 variantes (08.3) | El *jackknife* de C1 ya está en el repositorio: −0,052 [−0,089; −0,014] (08.1, `e17_media_ic_por_estacion.csv`); C2, [−0,114; −0,024] (08.2). Los dos quedan por debajo de 0 con la unidad principal. Añadir que con un solo año común la cobertura no está garantizada con ningún método: la confirmación de 2026 queda condicionada a ese año, y el 03.5.1 aporta el segundo |
| E27, diferencias en mm | Ya dice que con la estación como unidad solo se sostiene frente a la IDW en 2026 | Sin cambio, salvo pasar el *jackknife* a cifra principal |
| TOST (`best_match`, mezclas) | IC90 por bloques | Usar el IC90 de la misma unidad: el *jackknife*. En E25, la equivalencia con *jackknife* solo la cumple coeficiente mensual + IDW en 2020–2025 |
| Riego (tabla 4, B5) | IC por bloques y *jackknife* | Revisar qué se afirma con cada uno |
| Limitaciones | — | Añadir la frase de la auditoría: con 9 estaciones y un año de confirmación, la incertidumbre al generalizar es mayor que la que dan los IC por bloques |

**Lo que no cambia:** las hipótesis prerregistradas, sus reglas y veredictos (C1 y C2 se fijaron con bloques). Lo que cambia es cómo se cuentan y qué se concluye para puntos sin estación.

## 2. Revisión externa 5

Paquete enviado el 2026-12-17 (`Descargas\revision_externa_5`). Cuando llegue el informe, se aplica junto con el punto 1, con el procedimiento de siempre:

1. `REVISION_EXTERNA_5.md`.
2. Borrador 1.0.
3. Lo que necesite cálculos nuevos, al director.

## 3. Otras cosas en espera

- **Zenodo:** release `v2026.12.17`, que crea Josep en GitHub; luego se actualiza el DOI de la versión citada.
- **Tutor (enero):** coautoría, afiliación, correo, trabajos del grupo, Shiri et al. y título.
