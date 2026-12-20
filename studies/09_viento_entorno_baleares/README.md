# Estudio 09: viento SiAR frente a AEMET y entorno regado (Baleares)

Estado: **EJECUTADO (2026-12-10)**. Fase 0 el 2026-12-09 (antes de comparar); informe abajo. **Regla aplicada: 3 (las dos cosas).** Criterios en [`config/thresholds_v9.json`](../../config/thresholds_v9.json), congelados antes de comparar el viento de AEMET y de calcular el SIGPAC. Responde a E10 y E14 de la revisión externa 2. Prompt en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

**Pregunta.** Open-Meteo da el doble de viento que SiAR, y corregir solo el viento casi iguala al modelo (08). ¿Es un error de Open-Meteo o es que las estaciones SiAR, en parcelas de regadío, miden menos viento que una estación estándar? AEMET hace de árbitro independiente.

| Análisis | Qué |
|---|---|
| A1 | Cociente de viento SiAR/AEMET y Open-Meteo/AEMET en pares a ≤ 15 km (y aeropuertos, como informativo) |
| A2 | Tendencias del viento y del cociente: deriva de sensor o de entorno |
| A3 | Fracción regada SIGPAC a 500 m, 1 km y 5 km de cada estación, frente al cociente y al sesgo de HGB-S0 (descriptivo, 9 puntos) |
| A4 | Qué parte de la superficie regada queda a qué distancia de una estación SiAR (cobertura del servicio) |

**Regla:**
- SiAR abrigada y Open-Meteo bien → la corrección aprende la referencia agraria, que es la que interesa al regante.
- Open-Meteo excesivo → error del producto.
- Las dos cosas → se cuantifica cada parte.


## Fase 0: inventario, pares y SIGPAC (2026-12-09, antes de comparar nada)

Solo se ha mirado **disponibilidad** (fechas con dato), nunca un valor de viento. Código: `run.py fase0` (tablas en `results/fase0_inventario_aemet.csv` y `results/fase0_pares.csv`); descargas: `tools/download_09.py` y el workflow `estudio09` (logs en `data/raw_09/logs/`).

### Datos de AEMET

- **Fuente:** AEMET OpenData, valores climatológicos diarios, `velmedia` (velocidad media diaria del viento, m/s). Reutilización libre citando a AEMET. 2020-01-01 a 2026-10-31: los ficheros del 05.2 (`data/raw_052/aemet/`). **2004-01-01 a 2019-12-31: descargados ahora** para las 44 estaciones de Baleares (`data/raw_09/aemet/`, 5,4 MB en git, `manifest_2004_2019.json` con el SHA256 de cada serie). Ventana del estudio: 2004–2025.
- **Las 44 son automáticas o principales** (OpenData no publica las manuales de colaboradores, como vio el 05.2). **38 tienen viento** en 2004–2025; 6 no (B334X (Llucmajor), B526X (Artà), B603X (Artà-Colònia De Sant Pere), B684A (Escorca, Son Torrella), B860X (Ciutadella), B908X (Sant Joan De Labritja)).
- **Altura del anemómetro.** El inventario de AEMET OpenData no la da. La única ficha pública con alturas es la de la OMM (OSCAR/Surface, formato WMDR), y solo existe para 6 de las 13 sinópticas de Baleares: da **10 m** para la velocidad del viento en B228, B278, B893 y B954; B275E y B301 tienen ficha sin altura. El resto, **10 m por defecto**, como dice el JSON (`alturas_anemometro.json`; fichas en `data/raw_09/fichas/`). Por eso la conversión a 2 m es la misma para todas: × 0,748 (FAO-56 ec. 47, `WIND_10M_TO_2M` de `src/openmeteo_et0/pm.py`). No está verificado in situ, y no se sabe si alguna estación cambió de altura o de emplazamiento en 2004–2025 (B346X → B341X en Porreres es un traslado documentado por el cambio de indicativo).

| Indicativo | Nombre | Alt. (m) | Anemómetro (m) | Con viento | Años (≥ 80 %) | Hueco máx. (días) | Huecos ≥ 30 d |
|---|---|---:|---|---|---:|---:|---:|
| B013X | Escorca, Lluc | 490 | 10 (defecto) | 2004-01-01 → 2025-12-31 | 22 (20) | 153 | 3 |
| B051A | Sóller, Puerto | 5 | 10 (defecto) | 2020-07-28 → 2025-12-31 | 6 (5) | 1 | 0 |
| B087X | Banyalbufar | 60 | 10 (defecto) | 2017-03-16 → 2025-12-31 | 9 (8) | 5 | 0 |
| B103B | Andratx - Sant Elm | 52 | 10 (defecto) | 2018-05-25 → 2025-12-29 | 8 (7) | 12 | 0 |
| B158X | Calvià, Es Capdellà | 50 | 10 (defecto) | 2008-11-01 → 2025-12-31 | 18 (17) | 17 | 0 |
| B228 | Palma, Puerto | 3 | **10** (OSCAR) | 2004-01-01 → 2025-12-31 | 22 (22) | 2 | 0 |
| B236C | Palma, Universitat | 95 | 10 (defecto) | 2008-11-01 → 2025-12-31 | 18 (17) | 4 | 0 |
| B248 | Sierra De Alfabia, Bunyola | 1030 | 10 (defecto) | 2004-01-01 → 2025-12-31 | 22 (15) | 214 | 9 |
| B275E | Son Bonet, Aeropuerto | 47 | 10 (defecto) | 2021-07-10 → 2025-12-31 | 5 (4) | 9 | 0 |
| B278 | Palma De Mallorca, Aeropuerto | 5 | **10** (OSCAR) | 2004-01-01 → 2025-12-31 | 22 (22) | 1 | 0 |
| B301 | Llucmajor, Radar | 113 | 10 (defecto) | 2008-11-01 → 2025-12-31 | 18 (17) | 28 | 0 |
| B341X | Porreres | 149 | 10 (defecto) | 2022-07-27 → 2025-12-31 | 4 (3) | 1 | 0 |
| B346X | Porreres | 120 | 10 (defecto) | 2004-01-01 → 2022-07-25 | 19 (13) | 351 | 8 |
| B362X | Campos, Can Sion | 40 | 10 (defecto) | 2009-02-06 → 2025-12-31 | 17 (16) | 36 | 2 |
| B373X | Campos, Salines Llevant | 3 | 10 (defecto) | 2008-10-22 → 2025-12-31 | 18 (17) | 12 | 0 |
| B398A | Cabrera, Parque Nacional De Cabrera | 165 | 10 (defecto) | 2011-05-30 → 2025-12-31 | 13 (6) | 1126 | 8 |
| B410B | Santanyí | 45 | 10 (defecto) | 2017-06-22 → 2025-12-31 | 9 (8) | 31 | 1 |
| B434X | Portocolom   | 17 | 10 (defecto) | 2004-01-01 → 2025-12-31 | 22 (18) | 153 | 4 |
| B496X | Son Servera | 25 | 10 (defecto) | 2008-10-24 → 2025-12-31 | 18 (17) | 8 | 0 |
| B569X | Capdepera | 57 | 10 (defecto) | 2004-01-01 → 2025-12-31 | 22 (20) | 153 | 2 |
| B605X | Muro, S'Albufera | 2 | 10 (defecto) | 2021-10-08 → 2025-12-31 | 5 (4) | 2 | 0 |
| B614E | Manacor | 100 | 10 (defecto) | 2008-11-01 → 2025-12-31 | 18 (17) | 40 | 1 |
| B640X | Petra | 95 | 10 (defecto) | 2021-02-13 → 2025-12-31 | 5 (4) | 28 | 0 |
| B644B | Sineu | 120 | 10 (defecto) | 2008-11-01 → 2025-12-31 | 18 (17) | 14 | 0 |
| B656A | Santa María Del Camí | 121 | 10 (defecto) | 2015-05-01 → 2025-12-31 | 11 (10) | 68 | 1 |
| B662X | Binissalem | 105 | 10 (defecto) | 2008-11-01 → 2025-12-31 | 18 (17) | 12 | 0 |
| B691 | La Puebla (Sa Canova) | 40 | 10 (defecto) | 2004-01-01 → 2005-12-31 | 2 (2) | 3 | 0 |
| B691Y | Sa Pobla | 32 | 10 (defecto) | 2011-04-19 → 2025-12-31 | 15 (13) | 32 | 1 |
| B760X | Pollença | 45 | 10 (defecto) | 2009-03-20 → 2025-12-31 | 17 (16) | 11 | 0 |
| B780X | Port De Pollença | 2 | 10 (defecto) | 2004-01-01 → 2025-12-21 | 22 (20) | 153 | 3 |
| B800X | La Mola, Maó | 78 | 10 (defecto) | 2011-09-19 → 2024-10-08 | 13 (0) | 481 | 21 |
| B825B | Es Mercadal | 80 | 10 (defecto) | 2009-05-21 → 2025-12-31 | 17 (16) | 63 | 2 |
| B870C | Ciutadella, Cala Galdana | 43 | 10 (defecto) | 2017-01-05 → 2025-12-31 | 9 (8) | 180 | 1 |
| B893 | Menorca, Aeropuerto | 91 | **10** (OSCAR) | 2004-01-01 → 2025-12-31 | 22 (22) | 1 | 0 |
| B925 | Sant Antoni De Portmany | 32 | 10 (defecto) | 2018-07-20 → 2025-12-31 | 8 (7) | 10 | 0 |
| B954 | Ibiza, Aeropuerto | 6 | **10** (OSCAR) | 2004-01-01 → 2025-12-31 | 22 (22) | 3 | 0 |
| B957 | Eivissa | 3 | 10 (defecto) | 2018-04-06 → 2025-12-31 | 8 (7) | 52 | 1 |
| B986 | Formentera | 24 | 10 (defecto) | 2016-10-29 → 2025-12-31 | 10 (9) | 17 | 0 |

«Años (≥ 80 %)»: años con algún dato (y con al menos 292 días, los que entran en A2). Huecos: días seguidos sin `velmedia` entre la primera y la última fecha.

### Pares con las 9 SiAR

Regla del JSON: para cada SiAR, la AEMET más cercana con viento y **≥ 5 años de días comunes** (días con viento en las dos, 2004–2025, contados como días / 365,25). Aeropuertos (informativo): cada uno con su SiAR más cercana.

| SiAR | AEMET | km | Años comunes | Tipo |
|---|---|---:|---:|---|
| IB01 | B957 Eivissa | 9.7 | 7.5 | principal |
| IB01 | B954 Ibiza, Aeropuerto | 15.6 | 21.0 | aeropuerto (Ibiza), informativo |
| IB02 | B662X Binissalem | 5.5 | 16.3 | principal |
| IB03 | B614E Manacor | 4.2 | 16.8 | principal |
| IB04 | B278 Palma De Mallorca, Aeropuerto | 0.9 | 21.1 | principal; aeropuerto (Palma) |
| IB05 | B346X Porreres | 7.7 | 14.1 | principal |
| IB06 | B691Y Sa Pobla | 6.3 | 14.1 | principal |
| IB08 | B825B Es Mercadal | 1.8 | 15.5 | principal |
| IB08 | B893 Menorca, Aeropuerto | 19.4 | 19.4 | aeropuerto (Menorca), informativo |
| IB10 | B158X Calvià, Es Capdellà | 0.2 | 15.9 | principal |
| IB11 | B986 Formentera | 6.8 | 9.1 | principal |

- **Los 9 pares principales están a ≤ 15 km** (0,2–9,7 km): todos entran en H9.1 y H9.2.
- **Saltos por la regla de los 5 años:** IB05 no se empareja con B341X Porreres (3,4 años; es la continuación de B346X en el mismo sitio, pero son indicativos distintos y el JSON no prevé unirlos), sino con B346X (2004–2022). IB06 no se empareja con B605X Muro (5,4 km, 4,2 años), sino con B691Y Sa Pobla (6,3 km). IB01 se queda con B957 Eivissa (7,5 años); el aeropuerto de Ibiza está a 15,6 km.
- **IB04 y IB10 están prácticamente junto a su AEMET** (0,9 y 0,2 km): son los pares que mejor separan «sensor y entorno» de «clima».

### SIGPAC

- **Fuente usada:** capa «Recintes SIGPAC màxima actualitat Illes Balears» del FOGAIBA en la IDE de les Illes Balears (IDEIB), servicio `GOIB_SIGPAC_IB`, capa 1 (`https://ideib.caib.es/geoserveis/rest/services/public/GOIB_SIGPAC_IB/MapServer/1`). Campos: `COEF_REGAD` (coeficiente de regadío, %), `USO_SIGPAC`, municipio, polígono, parcela, recinto; geometría en ETRS89 UTM 31N.
- **Fecha:** la de la descarga (se anota en `data/raw_09/sigpac/manifest.json`); es la campaña vigente (el servicio histórico del IDEIB tiene las de febrero de 2022 a 2025). *Añadido al descargar (2026-12-10):* el campo `Catxe` de la capa dice «Agost2026», es decir, cartografía de agosto de 2026.
- **Licencia:** CC BY-SA (Reconeixement-Compartir Igual), propiedad intelectual de la Administració de la Comunitat Autònoma de les Illes Balears, según la ficha del servicio (`iteminfo`). **Compartir igual:** los agregados derivados que se publiquen aquí (`results/sigpac_*`) van con CC BY-SA y atribución al FOGAIBA; se anota en `LICENCIAS.md` al cerrar.
- **No se usa el SIGPAC nacional del FEGA** (CC BY 4.0): su servicio ATOM no respondió desde Actions (tiempo agotado, 2 intentos) y su OGC API (`sigpac-hubcloud.es/ogcapi`, colección `recintos`) no tiene ni el coeficiente de regadío ni el uso (sondeo en `data/raw_09/sigpac_probe/`).
- **Volumen:** todos los recintos de Baleares en páginas GeoJSON de 2.000; las páginas van fuera de git (release `datos-09`) y en git queda el manifiesto con el SHA256 de cada página y del paquete.

### Detalles operativos fijados antes de comparar

El JSON no los concreta; se fijan aquí y no se cambian después.

1. **Viento.** SiAR: `VelViento` de `data/reference/siar_inputs_*` (2 m por convención, E1). Open-Meteo: `wind10_mean_ms` del producto `archive` en el punto de la SiAR, × 0,748 (la misma variable del 01 y del 03.2; `wind10_max_ms` no entra en H9.2). AEMET: `velmedia` × 0,748.
2. **Cociente diario** = u2 de SiAR (u Open-Meteo) / u2 de AEMET, solo en días con las dos series y **viento AEMET > 0** (los días con 0 se cuentan y se excluyen). Se publican mediana, media y cociente de sumas.
3. **H9.1 y H9.2:** estadístico = **mediana de los 9 pares principales** de la mediana diaria de cada par. IC 95 %: bootstrap de bloques par-año **estratificado por par** (cada par conserva su número de años; 2.000 réplicas, semilla del 03.2). Sensibilidad: jackknife por par. Estaciones del año: DJF, MAM, JJA, SON por mes natural.
4. **A2:** media anual de viento (y mediana anual del cociente) en años con ≥ 292 días; pendiente de Sen con su IC 95 % y Mann-Kendall (τ de Kendall). Deriva en %/año = Sen / mediana de los valores anuales × 100; «deriva > 2 %/año» se juzga con la pendiente de Sen (en valor absoluto), con su p como información.
5. **A3:** fracción regada = superficie de recintos con `COEF_REGAD` > 0 dentro del círculo / superficie de todos los recintos dentro del círculo (SIGPAC cubre todo el territorio, así que es la tierra del círculo; el mar no cuenta). Sensibilidades: ponderada por el coeficiente, y sobre el área del círculo. Puntos: las 9 SiAR y las 44 AEMET. Relación descriptiva con ρ de Spearman (9 puntos; el p es solo orientativo).
6. **A4:** hectáreas regadas = superficie del recinto × `COEF_REGAD` / 100 (sensibilidad: superficie entera de los recintos con coeficiente > 0); distancia del punto representativo del recinto a la SiAR más cercana de las 9; islas por coordenadas (Ibiza y Formentera: lon < 1,75°; Menorca: lon > 3,75° y lat > 39,75°; el resto, Mallorca con Cabrera).

### Diferencias con el plan

- **Altura de los anemómetros:** no hay ficha de AEMET con ese dato; solo OSCAR para 4 estaciones. Queda como salvedad (ya estaba en el JSON).
- **SIGPAC del FOGAIBA (CC BY-SA) en vez del FEGA (CC BY 4.0)**, por acceso. Mismo contenido (el FOGAIBA mantiene el SIGPAC de Baleares), licencia más restrictiva para los derivados.
- **B341X y B346X no se unen** (ver pares).


## Resultados (2026-12-10)

`python studies/09_viento_entorno_baleares/run.py report` (cifras en `results/`, figura en `figures/a1_cocientes.png`). SIGPAC: `sigpac.py` en el workflow `estudio09` (modo `sigpac`); 737.524 recintos (498.162 ha, toda la superficie de Baleares), 34.107 con coeficiente de regadío > 0 (20.086 ha de recinto; 19.796 ha ponderadas por el coeficiente; el 77 % en tierra arable). Páginas crudas en la release `datos-09` (`sigpac_ib_paginas.tar.gz`, SHA256 en `data/raw_09/sigpac/paginas_tar.sha256`).

### Regla aplicada

| Hipótesis | Criterio (JSON) | Resultado | ¿Se cumple? |
|---|---|---|---|
| H9.1 SiAR abrigada | mediana de pares SiAR/AEMET < 0,85 e IC 95 % < 1 | **0,613** [0,567; 0,656]; *jackknife* por par [0,393; 0,833]; 8 de 9 pares < 1 | **Sí** (también con el *jackknife*) |
| H9.2 Open-Meteo excesivo | mediana de pares Open-Meteo/AEMET > 1,15 e IC 95 % > 1 | **1,310** [1,271; 1,355]; *jackknife* por par [0,867; 1,753]; 7 de 9 pares > 1 | **Sí** con el IC del JSON; **no** con el *jackknife* |

**Regla 3: las dos cosas, y se cuantifica cada parte.** En los días comunes de los 9 pares, el viento medio a 2 m es 1,25 m/s en SiAR, 2,16 en AEMET y 2,72 en Open-Meteo. Open-Meteo da **2,14 veces** el viento de SiAR (mediana de pares), y en escala logarítmica **el 64 % de esa diferencia está en SiAR (mide poco) y el 36 % en Open-Meteo (da de más)** (`reparto_regla3.csv`). El reparto cambia mucho por par: en IB02, IB04, IB06 e IB08 casi todo está en SiAR; en IB11 todo está en Open-Meteo (allí SiAR mide como AEMET).

![Cocientes por par](figures/a1_cocientes.png)

### A1: cocientes

| Par | km | SiAR/AEMET | Open-Meteo/AEMET |
|---|---:|---:|---:|
| IB08–B825B Es Mercadal | 1,8 | 0,29 | 1,17 |
| IB04–B278 Palma aeropuerto | 0,9 | 0,39 | 0,83 |
| IB06–B691Y Sa Pobla | 6,3 | 0,51 | 0,97 |
| IB10–B158X Es Capdellà | 0,2 | 0,51 | 1,77 |
| IB05–B346X Porreres | 7,7 | 0,61 | 1,58 |
| IB01–B957 Eivissa | 9,7 | 0,65 | 1,46 |
| IB02–B662X Binissalem | 5,5 | 0,75 | 1,03 |
| IB03–B614E Manacor | 4,2 | 0,83 | 1,31 |
| IB11–B986 Formentera | 6,8 | 1,07 | 1,87 |
| **Mediana de pares** | | **0,61** | **1,31** |

Mediana de los cocientes diarios; IC por par en `a1_cocientes_por_par.csv` (con la media y el cociente de sumas, que no cambian la lectura). 41 de 47.620 días de pares tenían viento AEMET 0 y no entran.

- **El cociente SiAR/AEMET apenas cambia con la estación del año** (0,59–0,62). **El de Open-Meteo sí:** 1,70 en invierno, 1,54 en otoño, 1,27 en primavera y **1,05 en verano** (`a1_mediana_de_pares.csv`). En los meses de riego, el exceso de viento de Open-Meteo es pequeño; lo que queda es que SiAR mide menos.
- **Aeropuertos (informativo; anemómetro a 10 m según OSCAR, emplazamiento OMM):** Open-Meteo/AEMET 0,99 en Ibiza (frente a IB01, 15,6 km), 1,05 en Menorca (frente a IB08, 19,4 km) y 0,83 en Palma (IB04, 0,9 km); SiAR/AEMET 0,46, 0,26 y 0,39. **Frente a un anemómetro bien expuesto, Open-Meteo acierta y SiAR mide la mitad o menos.**
- El *jackknife* por par de H9.2 incluye 1: el exceso de Open-Meteo depende de qué pares entren (IB04 e IB06 por debajo de 1; IB10 e IB11 muy por encima). El de H9.1 queda entero por debajo de 0,85.

### A2: tendencias (Sen y Mann-Kendall, años con ≥ 292 días)

- **El viento de SiAR baja en 7 de las 9 estaciones** (p < 0,05): IB10 −4,5 %/año, IB08 −3,6, IB05 −2,0, IB06 −1,8, IB11 −1,2, IB04 −1,2, IB01 −1,1. IB02 e IB03 están planas. En las AEMET del par las tendencias son menores (de −1,3 a +1,1 %/año; B278 sube un 0,8 %/año).
- **Deriva del cociente SiAR/AEMET > 2 %/año** (criterio del JSON) en **IB10–B158X (−4,9 %/año), IB08–B825B (−2,9) e IB04–B278 (−2,1)**; también en el par informativo IB08–B893 (−4,3). IB05–B346X se queda en −1,97. En los demás pares principales, |deriva| ≤ 1,3 %/año.
- **Limitación:** en IB04, IB08 e IB10 la referencia SiAR no es homogénea en el tiempo: su viento (y con él la ET0 de PM que usamos como verdad) baja frente a una estación vecina estable, por el sensor o por el entorno (setos, árboles, edificios). No se puede separar sin visitar las estaciones. *Solo descriptivo, post hoc:* IB08 e IB10 son las dos estaciones de las que sale la ventaja de HGB-S0 sobre la PM con viento corregido (08.1).

### A3: entorno regado (descriptivo, 9 puntos)

| SiAR | Fracción regada 500 m | 1 km | 5 km | AEMET del par, 500 m |
|---|---:|---:|---:|---:|
| IB06 | 0,68 | 0,47 | 0,26 | 0,68 |
| IB04 | 0,63 | 0,46 | 0,22 | 0,11 |
| IB10 | 0,43 | 0,16 | 0,02 | 0,35 |
| IB05 | 0,34 | 0,38 | 0,11 | 0,09 |
| IB01 | 0,14 | 0,15 | 0,07 | 0,06 |
| IB03 | 0,10 | 0,09 | 0,11 | 0,02 |
| IB02 | 0,05 | 0,07 | 0,06 | 0,12 |
| IB08 | 0,00 | 0,00 | 0,01 | 0,02 |
| IB11 | 0,00 | 0,00 | 0,00 | 0,01 |

- **El entorno regado no explica el viento bajo de SiAR.** Spearman entre la fracción regada a 500 m y el cociente SiAR/AEMET: ρ = −0,50 (p orientativo 0,17); a 1 km −0,48; a 5 km −0,30. El signo es el esperado (más regadío, menos viento), pero el par más abrigado, **IB08 (0,29), no tiene regadío alrededor**, e IB06 y su AEMET tienen la misma fracción (0,68) y aun así SiAR mide la mitad. La diferencia de fracción SiAR − AEMET tampoco ordena el cociente (ρ de −0,22 a +0,18).
- **Ni el sesgo de HGB-S0 por estación** (03.2): ρ de +0,20 a +0,33 con la fracción de la SiAR y de +0,27 a +0,48 con la diferencia; nada con 9 puntos. Ponderar por el coeficiente o dividir por el área del círculo no cambia las fracciones (diferencias ≤ 0,03 en los 18 puntos de los pares; `sigpac_fracciones.csv`).
- Para L22 (efecto oasis): **en Baleares, la fracción regada SIGPAC no es lo que distingue a las estaciones con más sesgo.** El abrigo parece más local (obstáculos junto al mástil) de lo que mide un círculo de 500 m. Con 9 puntos es una ausencia de señal, no una prueba de que no exista.

### A4: cobertura de la superficie regada

| Isla | < 5 km | 5–10 km | 10–20 km | 20–30 km | > 30 km |
|---|---:|---:|---:|---:|---:|
| **Baleares** (19.796 ha) | 32 % | 39 % | 24 % | 5 % | 0 % |
| Mallorca (16.540 ha) | 35 % | 39 % | 22 % | 4 % | 0 % |
| Ibiza y Formentera (1.990 ha) | 25 % | 49 % | 25 % | 0 % | 0 % |
| Menorca (1.266 ha) | 8 % | 19 % | 45 % | 28 % | 0 % |

Porcentaje de las hectáreas regadas (superficie × coeficiente) según la distancia a la SiAR más cercana de las 9. **El 71 % del regadío de Baleares está a menos de 10 km de una SiAR y el 95 % a menos de 20 km. Menorca es la excepción:** solo el 27 % a menos de 10 km (una estación, IB08, en el centro de la isla). Sin ponderar por el coeficiente, igual (diferencias ≤ 1,5 puntos).

### Salvedades

- **Altura del anemómetro de AEMET no verificada** (10 m: OSCAR en 4 estaciones, por defecto en el resto). Si alguna estuviera más baja, su viento a 2 m estaría infravalorado y los cocientes SiAR/AEMET serían aún menores. La altura de SiAR (2 m) es la convención de E1.
- AEMET no es una verdad absoluta: sus estaciones también tienen emplazamientos y cambios propios (B346X → B341X). Por eso se usan 9 pares y los aeropuertos como contraste; la conclusión se apoya en que 8 de 9 pares van en el mismo sentido.
- Los pares están a 0,2–9,7 km: parte de la diferencia puede ser clima local (Eivissa y Formentera, costeras). Los dos pares más cercanos (IB10 a 0,2 km, IB04 a 0,9 km) dan 0,51 y 0,39.
- B957 (Eivissa) y B986 (Formentera) solo tienen 7,5 y 9,1 años comunes.
- El IC de bloques estratificado por par no recoge la variación entre pares; el *jackknife* sí, y por eso se da al lado.

### Qué cambia

- **El «viento doble» de Open-Meteo es sobre todo un viento bajo de SiAR.** Frente a AEMET, SiAR mide 0,61 y Open-Meteo 1,31; dos tercios de la diferencia están en las estaciones. En verano, Open-Meteo apenas se pasa (1,05).
- **La corrección del 03.2 y el 08.1 aprende la referencia agraria de SiAR**, con su abrigo incluido: es la que interesa al regante que sigue las recomendaciones de SiAR, pero no es la ET0 de un emplazamiento estándar de la FAO-56. Eso hay que decirlo en el artículo.
- **IB04, IB08 e IB10 tienen deriva de viento > 2 %/año**: la verdad de referencia cambia con el tiempo en esas tres estaciones.
- **El entorno regado (SIGPAC) no explica ni el viento bajo ni el sesgo** en estas 9 estaciones (L22 sin apoyo en Baleares).
- **Cobertura:** el 71 % del regadío está a < 10 km de una SiAR (Menorca, 27 %).

**Nota:** toca una línea de trabajo del grupo de investigación (representatividad de las redes). Se hace a escala de Baleares como introducción, por decisión de Josep.
