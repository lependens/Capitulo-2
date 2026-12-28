# Estudio 06.4, fase A: informe (2026-12-28)

Previsión de la ET0 de la semana que viene (D+1 a D+7) en 126 estaciones de Andalucía y Extremadura. Criterios: [`thresholds_estudio_06_4.json`](../../config/thresholds_estudio_06_4.json) y su [adenda 1](../../config/thresholds_estudio_06_4_adenda1.json), congelados antes de calcular. Código fijado en `main` antes del cálculo (commit `3f00bc88`).

Fuentes: SiAR (MAPA); Open-Meteo y ECMWF (CC BY 4.0).

## Resultado

**Ninguno de los dos métodos gana a la climatología con solidez.** Según la regla (adenda 1, punto 4), la web enseña la climatología como referencia y la previsión sigue «experimental». Con la regla original habría salido lo mismo.

| Pregunta | Respuesta |
|---|---|
| H64.1 ¿El modelo gana a la climatología? | **Sí con el IC principal, pero no es sólida.** 9,7 % frente a 10,4 % (−0,7 puntos). El IC por semanas de red [−1,54; +0,09] y el jerárquico [−1,36; +0,01] tocan el cero por muy poco |
| H64.2 ¿La corrección sencilla gana a la climatología? | **No.** 10,5 % frente a 10,4 % |
| H64.3 ¿Valen lo mismo, con ±5 puntos? | **Sí, equivalentes.** El modelo falla 0,8 puntos menos, con solidez, pero no llega a los 1,5 de la adenda |

Test: 80.042 semanas (una por estación y día de emisión, así que se solapan), enero de 2025 a octubre de 2026. Modelos entrenados con fechas hasta 2024 y sin el grupo de la estación. Faltan 11.501 de 587.930 filas (2 %) por no tener PM válida.

## Tablas

| | a − b (puntos de %) | IC95 estación-mes | IC95 semana de red | IC95 jerárquico | Se cumple | Sólida |
|---|---|---|---|---|---|---|
| H64.1 HGB_PL − CLIMA | -0,7 | [-0,9; -0,4] | [-1,5; 0,1] | [-1,4; 0,0] | sí | no |
| H64.2 RAW_AHC − CLIMA | 0,1 | [-0,2; 0,4] | [-0,8; 1,0] | [-0,6; 0,8] | no | no |
| H64.3 HGB_PL − RAW_AHC (IC90, margen ±5) | -0,8 | [-0,9; -0,7] | [-1,1; -0,5] | [-1,0; -0,6] | sí | sí |

**Qué se sirve (adenda 1, punto 4): CLIMA.** Ninguno gana a la climatologia con solidez: climatologia como referencia y prevision «experimental».

Con la regla original (parte 3) habría salido CLIMA.

| Método | MAE semanal (mm) | MAE semanal (%) | Sesgo (%) | Baleares 04 (%) |
|---|---|---|---|---|
| CLIMA | 2,72 | 10,4 | 1,0 | 12,5 |
| PERS_Dm1 | 4,14 | 15,8 | -0,6 | 17,7 |
| RAW | 3,68 | 14,1 | 10,9 | 17,6 |
| RAW_AHC | 2,76 | 10,5 | 0,1 | 8,6 |
| HGB_PL | 2,54 | 9,7 | 1,1 | 8,1 |
| MSTAR_PREV | 2,48 | 9,5 | 0,7 | — |
| MSTAR_COMPLETO | 2,46 | 9,4 | 0,6 | — |

| MAE semanal (%) | CLIMA | PERS_Dm1 | RAW | RAW_AHC | HGB_PL | MSTAR_PREV |
|---|---|---|---|---|---|---|
| estacion_anio: invierno | 16,0 | 22,6 | 19,8 | 17,5 | 14,4 | 13,8 |
| estacion_anio: otono | 9,9 | 18,4 | 18,0 | 12,7 | 11,2 | 11,3 |
| estacion_anio: primavera | 13,7 | 18,9 | 11,2 | 9,3 | 9,3 | 8,6 |
| estacion_anio: verano | 7,5 | 11,7 | 13,4 | 9,2 | 8,6 | 8,6 |
| banda: 0-200 m | 10,2 | 15,5 | 13,3 | 9,8 | 8,8 | 8,8 |
| banda: 200-400 m | 10,3 | 16,0 | 15,2 | 11,3 | 10,4 | 10,0 |
| banda: 400-800 m | 10,9 | 16,5 | 14,7 | 11,2 | 10,7 | 10,3 |
| banda: mas de 800 m | 10,4 | 14,7 | 12,7 | 9,9 | 9,6 | 9,2 |
| region: Andalucia | 10,3 | 15,9 | 14,8 | 10,8 | 9,8 | 9,8 |
| region: Extremadura | 10,6 | 15,6 | 12,2 | 9,9 | 9,5 | 8,8 |

| MAE diario (mm) | CLIMA | PERS_Dm1 | RAW | RAW_AHC | HGB_PL | MSTAR_PREV |
|---|---|---|---|---|---|---|
| D+1 | 0,55 | 0,65 | 0,59 | 0,46 | 0,42 | 0,42 |
| D+2 | 0,55 | 0,68 | 0,62 | 0,48 | 0,44 | 0,44 |
| D+3 | 0,55 | 0,70 | 0,64 | 0,50 | 0,46 | 0,46 |
| D+4 | 0,55 | 0,72 | 0,65 | 0,53 | 0,49 | 0,48 |
| D+5 | 0,55 | 0,74 | 0,68 | 0,56 | 0,52 | 0,51 |
| D+6 | 0,55 | 0,74 | 0,72 | 0,60 | 0,56 | 0,55 |
| D+7 | 0,55 | 0,75 | 0,85 | 0,68 | 0,59 | 0,60 |

MSTAR_PREV es M\* sin el grupo de la estación; MSTAR_COMPLETO, el de la rejilla de la web, que sí entrenó con ella (otros años). HGB_PL_IFS está pendiente de descargar `ecmwf_ifs025` (segunda mitad de enero); no cambia ningún veredicto.

**Ojo con la columna de Baleares:** allí la climatología era la de las *otras* estaciones; aquí es la de la propia. No son comparables en esa fila.

## Lectura

1. **La climatología es aquí un rival muy fuerte porque conoce el sitio:** usa 16 años de la propia estación. Los otros métodos no la ven, y su error es sobre todo un sesgo fijo del lugar: 50 de las 126 estaciones tienen un sesgo del modelo de más del 8 % (15 con la climatología).
2. **Depende de la época.** El modelo gana en primavera (9,3 frente a 13,7 %) e invierno (14,4 frente a 16,0 %) y pierde en verano (8,6 frente a 7,5 %) y otoño (11,2 frente a 9,9 %).
3. **Día a día, el modelo es mejor los primeros días:** 0,42 frente a 0,55 mm en D+1; se igualan hacia D+6 y en D+7 pierde.
4. **M\* del 06.1, sin reentrenar, iguala o mejora un poco al modelo entrenado con previsiones** (9,5 frente a 9,7 %). Al revés que en Baleares, donde entrenar con previsiones ayudaba.
5. **La persistencia no es rival** (15,8 %).

### Post hoc: ¿y en una finca sin estación?

> Exploratorio, hecho **después** de ver el veredicto ([`post_hoc.py`](post_hoc.py)). No cambia nada de lo anterior.

En una finca sin estación, esa climatología propia no existe. La que sí habría es la interpolada de otras estaciones; aquí, de los otros nueve grupos, la misma información que tienen los modelos:

| | Error semanal | Modelo menos esta | IC95 estación-mes | IC95 semana de red | IC95 jerárquico |
|---|---|---|---|---|---|
| Climatología de la propia estación (la prerregistrada) | 10,4 % | −0,7 | [−0,9; −0,4] | [−1,5; +0,1] | [−1,4; +0,0] |
| Climatología interpolada de otras estaciones | 12,4 % | **−2,7** | [−2,9; −2,5] | [−3,4; −2,0] | [−3,0; −2,3] |

Frente a ella ganan los dos: el modelo por 2,7 puntos y la corrección sencilla por 1,9, con los tres intervalos lejos de cero. Es un indicio fuerte de que la previsión sí aporta donde no hay estación, pero se ha visto después: para usarlo hace falta fijarlo como criterio y comprobarlo con datos nuevos, por ejemplo en la fase B. Además, los nueve grupos dejan lejos a las vecinas; con una estación cerca, la climatología interpolada sería mejor.

## Qué error se puede anunciar

La regla no permite quitar «experimental». El error medido, para cuando se decida, es:

| | Media | IC95 | Invierno | Primavera | Verano | Otoño | Semanas con error < 20 % |
|---|---|---|---|---|---|---|---|
| Corrección sencilla (lo que sirve hoy la web) | 10,5 % (2,8 mm) | 10,3–10,8 | 17,5 | 9,3 | 9,2 | 12,7 | 81 % |
| Modelo | 9,7 % (2,5 mm) | 9,5–10,0 | 14,4 | 9,3 | 8,6 | 11,2 | 85 % |
| Climatología de la estación | 10,4 % (2,7 mm) | 10,2–10,6 | 16,0 | 13,7 | 7,5 | 9,9 | 81 % |

Son medias: según la estación, el modelo falla entre el 5 y el 32 %.

## Por estación

De mejor a peor con el modelo, en % de la suma semanal real. El modelo gana a la climatología en 85 de 126 y a la corrección sencilla en 98; falla menos del 10 % en 76 y más del 15 % en 12. En las peores (CO02, J08, J06, CC101) el error es casi todo sesgo: el modelo da siempre de más. Esas cuatro están también por debajo de su propia climatología de 2004–2019 (entre un 9 y un 17 % menos de ET0), lo que apunta a un cambio en la estación o en su entorno; no se ha investigado.

| Estación | Nombre | Altitud (m) | Semanas | Climatología (%) | Corrección sencilla (%) | **Modelo (%)** | Modelo (mm/semana) | Sesgo del modelo (%) |
|---|---|---|---|---|---|---|---|---|
| H09 | La Palma del Condado | 171 | 621 | 8,2 | 6,2 | **5,0** | 1,30 | 1,6 |
| SE15 | Lora del Río | 44 | 656 | 8,6 | 8,2 | **5,4** | 1,42 | 2,5 |
| BA103 | Puebla de Alcocer | 506 | 649 | 9,5 | 5,9 | **5,4** | 1,36 | -1,2 |
| SE16 | Los Molares | 77 | 663 | 16,5 | 6,8 | **5,5** | 1,45 | 2,2 |
| H101 | IFAPA Centro Huelva. Finca El Cebollar | 63 | 656 | 9,0 | 5,5 | **5,6** | 1,41 | 2,9 |
| BA02 | Monterrubio de la Serena | 496 | 635 | 7,8 | 7,1 | **5,7** | 1,40 | 1,7 |
| CO08 | Baena | 310 | 642 | 7,6 | 8,1 | **5,7** | 1,49 | 2,7 |
| BA203 | Bercial | 188 | 655 | 8,7 | 7,7 | **5,8** | 1,51 | 1,4 |
| GR05 | Iznalloz | 921 | 656 | 9,7 | 7,2 | **5,9** | 1,56 | -2,0 |
| MA10 | Antequera | 440 | 644 | 9,6 | 6,9 | **6,0** | 1,63 | -0,1 |
| CO09 | Palma del Rio | 58 | 663 | 8,7 | 7,1 | **6,0** | 1,55 | 3,6 |
| H03 | Gibraleón | 147 | 656 | 9,0 | 7,1 | **6,0** | 1,54 | 2,2 |
| MA09 | Cártama | 78 | 654 | 9,0 | 6,1 | **6,1** | 1,50 | 3,2 |
| GR101 | IFAPA Centro Camino del Purchil | 630 | 595 | 8,1 | 7,2 | **6,1** | 1,52 | 4,5 |
| AL02 | Almería | 5 | 640 | 7,4 | 7,1 | **6,2** | 1,65 | 1,7 |
| SE02 | Las Cabezas de San Juan | 13 | 618 | 9,0 | 7,3 | **6,2** | 1,77 | -3,6 |
| MA06 | Sierra Yeguas | 467 | 639 | 11,6 | 7,4 | **6,2** | 1,66 | 1,7 |
| BA06 | Olivenza | 202 | 649 | 8,9 | 6,5 | **6,2** | 1,63 | -0,6 |
| BA206 | Arroyo | 219 | 648 | 9,7 | 7,3 | **6,2** | 1,65 | -1,7 |
| CO01 | Belmez | 503 | 631 | 13,7 | 8,5 | **6,2** | 1,56 | 2,6 |
| CA101 | IFAPA Centro de Chipiona | 7 | 602 | 10,2 | 7,9 | **6,3** | 1,73 | -3,4 |
| CO07 | Santaella | 196 | 618 | 9,6 | 6,8 | **6,3** | 1,82 | -2,2 |
| AL11 | Níjar | 169 | 656 | 7,8 | 7,4 | **6,4** | 1,77 | -1,6 |
| J02 | Pozo Alcón | 881 | 640 | 10,4 | 6,9 | **6,4** | 1,74 | 1,5 |
| BA04 | Villagonzalo | 259 | 635 | 7,7 | 8,5 | **6,4** | 1,65 | 3,0 |
| BA09 | Villafranca de los Barros | 403 | 649 | 9,6 | 7,3 | **6,4** | 1,71 | -3,1 |
| CA01 | Basurta-Jerez de la Frontera | 39 | 573 | 9,2 | 8,2 | **6,5** | 1,75 | -1,6 |
| J16 | Marmolejo | 240 | 663 | 9,9 | 8,6 | **6,5** | 1,70 | 3,4 |
| CO06 | Córdoba | 94 | 663 | 7,6 | 6,8 | **6,7** | 1,83 | -3,6 |
| CC07 | Madrigalejo | 293 | 663 | 8,6 | 6,9 | **6,7** | 1,67 | 1,1 |
| J11 | Chiclana de Segura | 571 | 610 | 8,9 | 7,7 | **6,7** | 1,68 | 3,1 |
| SE18 | Puebla Cazalla | 193 | 649 | 8,4 | 10,4 | **6,9** | 1,83 | 4,2 |
| AL08 | Cuevas de Almanzora | 28 | 656 | 11,1 | 7,6 | **6,9** | 1,77 | 0,2 |
| SE13 | Sanlúcar La Mayor | 63 | 663 | 7,6 | 7,9 | **6,9** | 1,82 | 0,9 |
| CC01 | Casatejada | 267 | 663 | 10,3 | 6,5 | **7,0** | 1,84 | -1,1 |
| GR07 | Cádiar | 928 | 656 | 9,2 | 8,2 | **7,0** | 1,76 | 2,7 |
| BA204 | Rueda Chica | 185 | 656 | 9,1 | 8,8 | **7,1** | 1,78 | 4,3 |
| CC14 | Coria-Puebla de Argeme | 238 | 656 | 13,4 | 7,8 | **7,1** | 1,82 | 1,1 |
| CA02 | Jerez de la Frontera | 17 | 595 | 11,1 | 6,9 | **7,1** | 1,96 | 0,7 |
| CC04 | Aldehuela del Jerte | 269 | 656 | 11,6 | 7,5 | **7,2** | 1,87 | -0,6 |
| BA205 | La Orden | 185 | 663 | 9,2 | 7,6 | **7,3** | 1,99 | -4,5 |
| CC11 | Jarandilla de la Vera | 493 | 656 | 11,9 | 6,8 | **7,3** | 1,83 | 2,7 |
| AL10 | Adra | 2 | 642 | 8,6 | 8,0 | **7,4** | 1,92 | -1,0 |
| AL04 | Tabernas | 502 | 649 | 9,4 | 8,2 | **7,4** | 2,07 | -4,6 |
| MA01 | Málaga | 55 | 663 | 9,3 | 6,8 | **7,4** | 1,84 | 5,4 |
| AL01 | La Mojonera | 137 | 639 | 8,8 | 7,7 | **7,5** | 1,93 | 0,8 |
| MA07 | IFAPA Churriana | 17 | 608 | 12,0 | 8,9 | **7,6** | 2,11 | -3,2 |
| SE17 | Guillena | 48 | 656 | 12,8 | 9,3 | **7,6** | 1,94 | 5,5 |
| CC104 | Alcantara | 333 | 649 | 11,1 | 7,2 | **7,6** | 2,02 | -2,3 |
| BA08 | Don Benito | 269 | 656 | 9,4 | 7,3 | **7,7** | 2,10 | -5,6 |
| GR03 | Loja | 463 | 656 | 10,1 | 8,8 | **7,7** | 2,12 | -3,5 |
| BA01 | Zalamea de la Serena | 455 | 649 | 10,1 | 7,0 | **7,8** | 2,12 | -5,9 |
| GR06 | Jerez del Marquesado | 1201 | 635 | 11,4 | 8,6 | **7,9** | 2,05 | 0,2 |
| AL07 | Huércal-Overa | 303 | 603 | 11,5 | 7,8 | **7,9** | 2,19 | -0,7 |
| CC12 | Gargantilla | 591 | 649 | 11,2 | 10,5 | **8,0** | 1,94 | 6,0 |
| BA105 | Don Benito-EFA | 255 | 656 | 8,3 | 8,5 | **8,0** | 2,20 | -5,8 |
| CC09 | Peraleda de la Mata | 322 | 663 | 10,1 | 6,4 | **8,0** | 2,19 | -2,2 |
| H08 | El Campillo | 383 | 642 | 12,2 | 8,7 | **8,0** | 2,19 | -4,3 |
| CA06 | Vejer de la Frontera | 13 | 656 | 11,8 | 10,0 | **8,1** | 2,28 | -6,8 |
| SE07 | La Puebla del Río | 3 | 598 | 8,9 | 9,6 | **8,2** | 2,20 | 2,8 |
| MA02 | Vélez-Málaga | 33 | 656 | 10,8 | 9,4 | **8,2** | 2,13 | -1,2 |
| H02 | Lepe | 47 | 635 | 10,7 | 9,2 | **8,3** | 2,29 | -5,9 |
| SE21 | IFAPA Centro de Los Palacios | 10 | 649 | 9,2 | 8,9 | **8,4** | 2,41 | -7,0 |
| CO04 | Hornachuelos | 130 | 663 | 8,7 | 10,7 | **8,6** | 2,13 | 7,8 |
| AL12 | Tíjola | 776 | 625 | 9,5 | 9,5 | **8,7** | 2,31 | 5,0 |
| GR01 | Baza | 718 | 663 | 11,3 | 10,2 | **8,7** | 2,23 | 4,5 |
| CA07 | Jimena de la Frontera | 50 | 617 | 11,5 | 8,2 | **9,1** | 2,11 | 7,5 |
| CO05 | El Carpio | 171 | 656 | 9,4 | 9,2 | **9,1** | 2,55 | -4,3 |
| SE11 | Osuna | 198 | 649 | 19,1 | 12,9 | **9,3** | 2,45 | 7,1 |
| H06 | Aroche | 293 | 663 | 9,0 | 10,9 | **9,6** | 2,29 | 9,1 |
| SE10 | La Luisiana | 173 | 628 | 9,0 | 13,1 | **9,6** | 2,51 | 9,1 |
| SE03 | Lebrija I | 1 | 651 | 10,1 | 11,2 | **9,8** | 2,78 | -8,3 |
| BA106 | Santa Amalia | 252 | 649 | 9,9 | 10,9 | **9,8** | 2,77 | -8,1 |
| AL06 | Virgen de Fátima-Cuevas de Almanzora | 173 | 649 | 11,6 | 10,7 | **9,9** | 2,81 | -7,1 |
| CC16 | Moraleja | 270 | 629 | 12,8 | 11,1 | **9,9** | 2,77 | -6,5 |
| CO102 | IFAPA Centro de Hinojosa del Duque | 543 | 644 | 8,3 | 12,8 | **9,9** | 2,39 | 8,9 |
| BA210 | Palazuelo | 270 | 663 | 10,0 | 10,3 | **10,1** | 2,38 | 7,7 |
| CC17 | Valdastillas | 586 | 655 | 12,3 | 11,6 | **10,1** | 2,43 | 8,7 |
| SE12 | La Rinconada | 25 | 663 | 11,2 | 11,9 | **10,1** | 2,79 | -2,7 |
| CC18 | Valdesalor | 375 | 613 | 8,8 | 10,3 | **10,3** | 2,85 | -8,5 |
| SE22 | Villanueva del Río y Minas | 31 | 635 | 9,2 | 13,1 | **10,5** | 2,64 | 9,6 |
| SE05 | Aznalcázar | 2 | 645 | 9,3 | 12,2 | **10,6** | 3,17 | -9,5 |
| CA05 | Conil de la Frontera | 22 | 655 | 12,1 | 9,6 | **10,7** | 2,52 | 10,1 |
| MA08 | Pizarra | 71 | 656 | 11,1 | 12,5 | **10,8** | 3,13 | -9,3 |
| H10 | Almonte | 13 | 643 | 9,6 | 11,7 | **10,9** | 3,06 | -4,7 |
| BA102 | Azuaga | 546 | 663 | 11,1 | 10,7 | **11,1** | 3,15 | -9,7 |
| SE08 | La Puebla del Río II | 2 | 649 | 10,9 | 12,1 | **11,1** | 2,86 | 4,1 |
| SE09 | Ecija | 109 | 642 | 13,6 | 14,3 | **11,2** | 2,80 | 10,4 |
| CA04 | Villamartín | 146 | 663 | 11,0 | 11,5 | **11,3** | 3,28 | -9,2 |
| MA04 | Estepona | 185 | 656 | 15,0 | 12,0 | **11,3** | 2,73 | 8,4 |
| AL05 | Fiñana | 958 | 641 | 11,2 | 11,4 | **11,3** | 3,21 | -10,1 |
| SE20 | Isla Mayor | 2 | 654 | 11,9 | 12,5 | **11,6** | 3,04 | 0,7 |
| BA05 | Jerez de los Caballeros | 264 | 649 | 9,2 | 14,4 | **11,8** | 2,78 | 9,7 |
| J15 | Jaén | 299 | 645 | 7,2 | 15,5 | **11,8** | 2,88 | 11,5 |
| J07 | Mancha Real | 407 | 642 | 8,8 | 11,0 | **11,9** | 3,53 | -11,0 |
| J101 | Torreperogil | 535 | 580 | 9,4 | 11,3 | **12,0** | 3,70 | -10,8 |
| H05 | Niebla | 28 | 656 | 7,9 | 12,4 | **12,1** | 2,88 | 11,7 |
| SE19 | IFAPA  Centro Las Torres-Tomejil | 12 | 663 | 9,9 | 13,6 | **12,1** | 2,91 | 11,3 |
| GR11 | Almuñecar | 29 | 634 | 9,6 | 10,1 | **12,1** | 2,73 | 10,2 |
| CC105 | Mirabel | 538 | 626 | 12,1 | 12,6 | **12,2** | 3,58 | -9,0 |
| BA104 | Fuente de Cantos | 607 | 656 | 12,2 | 12,8 | **12,3** | 3,48 | -10,9 |
| J12 | La Higuera de Arjona | 257 | 651 | 6,8 | 16,6 | **12,8** | 3,12 | 10,5 |
| J102 | Villacarrillo | 649 | 589 | 15,9 | 12,6 | **12,8** | 3,05 | 11,9 |
| CC103 | Guadalupe | 740 | 635 | 13,2 | 11,9 | **12,9** | 3,52 | -10,6 |
| H07 | La Puebla de Guzmán | 248 | 659 | 15,3 | 14,2 | **12,9** | 3,86 | -12,1 |
| J05 | Torreblascopedro | 275 | 656 | 6,6 | 15,0 | **13,0** | 3,13 | 12,7 |
| CC106 | Aliseda | 325 | 16 | 8,7 | 8,6 | **13,1** | 0,78 | 11,9 |
| GR02 | Puebla de Don Fadrique | 1017 | 649 | 11,3 | 13,6 | **13,7** | 3,95 | -11,6 |
| BA101 | Mérida | 265 | 663 | 17,3 | 13,9 | **13,7** | 4,07 | -12,4 |
| J04 | Sabiote | 791 | 634 | 13,7 | 14,2 | **14,2** | 4,24 | -12,4 |
| J03 | San José de los Propios | 494 | 646 | 11,9 | 12,3 | **14,3** | 4,47 | -13,5 |
| CO101 | IFAPA Centro de Cabra | 543 | 625 | 8,8 | 15,7 | **14,3** | 3,30 | 13,7 |
| GR10 | Padul | 747 | 663 | 7,8 | 16,1 | **14,3** | 3,35 | 13,3 |
| CC13 | Talayuela | 273 | 631 | 11,1 | 13,6 | **14,9** | 3,50 | 14,4 |
| GR08 | Zafarraya | 892 | 656 | 8,8 | 13,6 | **15,0** | 3,31 | 14,1 |
| SE101 | IFAPA Centro Las Torres-Tomejil. Finca Tomejil | 75 | 646 | 10,9 | 15,0 | **15,9** | 5,16 | -15,3 |
| J103 | Jódar | 486 | 621 | 13,1 | 19,4 | **16,3** | 4,07 | 13,8 |
| CC10 | Valdeiñigos-Tejeda de Tíetar | 236 | 656 | 9,2 | 19,3 | **18,4** | 4,16 | 18,2 |
| CC19 | Zarza de Granadilla | 376 | 630 | 10,5 | 18,1 | **18,5** | 4,20 | 18,0 |
| MA101 | IFAPA Centro de Campanillas | 63 | 598 | 9,0 | 16,7 | **19,3** | 4,44 | 18,5 |
| J14 | Santo Tomé | 537 | 656 | 7,7 | 19,0 | **19,8** | 4,33 | 19,7 |
| J104 | IFAPA Centro Mengibar | 293 | 663 | 6,9 | 21,9 | **19,9** | 4,51 | 19,8 |
| CC101 | Hurdes-Azabal | 482 | 633 | 14,0 | 19,2 | **21,0** | 4,47 | 20,6 |
| J06 | Alcaudete | 640 | 656 | 15,1 | 22,8 | **22,4** | 4,79 | 22,3 |
| J08 | Ubeda | 343 | 663 | 15,3 | 28,0 | **26,1** | 5,60 | 26,0 |
| CO02 | Adamuz | 145 | 194 | 20,6 | 35,1 | **31,9** | 8,76 | 31,9 |

## Salvedades

- Un solo año de entrenamiento (2024) y 22 meses de test; de noviembre y diciembre solo hay una vez.
- *Previous runs* es algo optimista: no cuenta el retraso de publicación.
- El veredicto operativo lo da la fase B (2027-11-30).

## Comprobaciones

Segunda cuenta sin el código del estudio: coinciden la PM, la climatología, la persistencia, dos celdas del modelo reentrenadas, las sumas semanales y los intervalos de los bloques (con otra semilla). Ficheros en [`results/fase_a/`](results/fase_a/); también `predictions.csv.gz` (13 MB, como en el 04), con su SHA256 en `interpretation.json`.

## Revisión del director (2026-12-28)

- **Cifras recalculadas** desde `predictions.csv.gz` con código propio: coinciden (HGB_PL 9,72 %, climatología 10,41 %, corrección sencilla 10,54 %; 85 de 126 estaciones).
- **El veredicto se mantiene.** Quitar las seis peores estaciones baja el modelo a 9,2 % y la climatología a 10,3 %: no depende de unas pocas.
- **Post hoc, con un rival más duro:** si la climatología se interpola también con las vecinas (125 estaciones, la más cercana a 17 km de mediana), sigue en 12,4 %. El modelo le gana por 2,6 puntos [−3,1; −2,1] y la corrección sencilla por 1,8 [−2,4; −1,3] (IC por estaciones). La salvedad de las vecinas lejanas no cambia la lectura.
- **La «Media histórica» de la web** es la de la estación más cercana. Medida así (sin la propia, con la vecina a 17 km de mediana) da **13,5 %**, exploratorio. Cuenta en [`revision_director.py`](revision_director.py) y [`revision_director.json`](results/fase_a/revision_director.json).
- **Post hoc, idea nueva:** la media de la corrección sencilla y la climatología interpolada da 9,7 %, lo mismo que el modelo, sin aprendizaje automático. Hay que confirmarla con otros datos.
- **Siguiente:** adenda 1 del estudio 10 (otras regiones, enero) y [adenda 2](../../config/thresholds_estudio_06_4_adenda2.json) de este (fase B).
