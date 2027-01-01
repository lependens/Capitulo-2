| Fuente | Error medio (mm/semana) | RMSE | Sesgo |
|---|---|---|---|
| Open-Meteo (R0) | 4,48 | 9,90 | +1,38 (+15 %) |
| SIAR (R2) | 2,95 | 7,71 | −0,06 (−1 %) |
| SIAR + AEMET (R4) | 2,64 | 6,74 | +0,24 (+3 %) |
| Lo que se vería el lunes | 2,76 | 7,10 | +0,16 (+2 %) |

| Hipótesis | Diferencia (mm/semana) | IC estaciones | IC jerárquico | Años con el mismo signo | ¿Se cumple? |
|---|---|---|---|---|---|
| H53.1: R4 − R0 | −1,84 | [−2,00; −1,69] | [−2,00; −1,68] | 6 de 6 | sí |
| H53.2: R4 − R2 | −0,31 | [−0,46; −0,18] | [−0,46; −0,17] | 6 de 6 | sí |
| H53.2b: R2 − R0 | −1,54 | [−1,71; −1,37] | [−1,72; −1,35] | 6 de 6 | sí |

| Cultivo | Error de riego con Open-Meteo | Con SIAR + AEMET | Mejora (puntos) | IC 95 % |
|---|---|---|---|---|
| almendro | 4,2 % | 2,6 % | +1,66 | [1,35; 2,01] |
| cesped | 5,3 % | 2,8 % | +2,45 | [2,12; 2,80] |
| citricos | 7,4 % | 4,3 % | +3,10 | [2,49; 3,73] |
| olivo | 7,2 % | 4,1 % | +3,17 | [2,50; 3,91] |
| tomate_verano | 2,5 % | 1,4 % | +1,12 | [0,97; 1,28] |
| vina | 5,6 % | 3,1 % | +2,45 | [1,94; 2,97] |

H53.3: 4 de 6 cultivos con 2 puntos o más; se cumple: sí.

**Regla, punto 1. H53_1 y H53_2 se cumplen: la web de la peninsula usa R4, con R2 los dias sin AEMET y Open-Meteo cuando no haya pluviometros, y publica su error semanal.**

- Andalucia: SIAR + AEMET (R4)
- Extremadura: SIAR + AEMET (R4)

Sin limpiar la lluvia SIAR, la regla no cambia.

| Comunidad | Estaciones | Semanas | Open-Meteo (R0) | SIAR (R2) | SIAR + AEMET (R4) |
|---|---|---|---|---|---|
| Andalucia | 90 | 27742 | 4,26 | 2,61 | 2,34 |
| Extremadura | 36 | 11191 | 5,04 | 3,80 | 3,39 |

| Año | Estaciones | Semanas | Open-Meteo (R0) | SIAR (R2) | SIAR + AEMET (R4) |
|---|---|---|---|---|---|
| 2020 | 126 | 6506 | 3,79 | 2,76 | 2,38 |
| 2021 | 126 | 6481 | 4,24 | 2,93 | 2,52 |
| 2022 | 126 | 6496 | 4,37 | 2,78 | 2,51 |
| 2023 | 126 | 6518 | 3,46 | 2,33 | 2,08 |
| 2024 | 125 | 6603 | 4,95 | 2,99 | 2,79 |
| 2025 | 125 | 6329 | 6,11 | 3,89 | 3,59 |

| Pluviómetro más cercano | Estaciones | Semanas | Open-Meteo (R0) | SIAR (R2) | SIAR + AEMET (R4) |
|---|---|---|---|---|---|
| <10 km | 64 | 19827 | 4,49 | 2,72 | 2,32 |
| 10-20 km | 57 | 17566 | 4,55 | 3,20 | 3,00 |
| >20 km | 5 | 1540 | 3,64 | 2,98 | 2,68 |

| Lluvia de la semana | Estaciones | Semanas | Open-Meteo (R0) | SIAR (R2) | SIAR + AEMET (R4) |
|---|---|---|---|---|---|
| <= 30 mm | 126 | 35297 | 3,07 | 1,73 | 1,62 |
| > 30 mm | 126 | 3636 | 17,66 | 13,74 | 12,20 |
