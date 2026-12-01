# Estudio 03.4.1: AgERA5 frente a Open-Meteo con los mismos inputs

Estado: **PLAN, criterios CONGELADOS** en `config/thresholds_v3_4_1.json` (aprobados por Josep el 2026-12-01, antes de descargar las variables nuevas de AgERA5 o de ajustar ningún modelo).

**Decisiones de Josep (2026-12-01), registradas en el bloque `decisions` del JSON:**
1. La HR media de AgERA5 se calcula con la presión de vapor media y la temperatura media: HR = 100 × e_a / e0(T media), con e0 de la ecuación 11 de FAO-56. Se descarta promediar las 5 HR a horas fijas (06–18 h) porque solo cubren el día.
2. P2 decide: AgERA5 con 8 variables frente al HGB-S0 de Open-Meteo con 9. Es lo que hay, porque AgERA5 no publica viento máximo.
3. Se acepta la advertencia post hoc: los conjuntos quedan fijados por la regla de paridad y no se prueba ninguno más.

Fuente: AgERA5 v2.0, Copernicus Climate Change Service (C3S), CC-BY 4.0, DOI [10.24381/f9c1f09d](https://doi.org/10.24381/f9c1f09d).

## Por qué

En el 03.4, HGB con AgERA5 salió peor que con Open-Meteo (+0,083 mm/día), aunque AgERA5 crudo fuera algo mejor. Pero **la comparación no era en igualdad de inputs**:

| | Open-Meteo (S0 del 03.2) | AgERA5 (S0_AG del 03.4) |
|---|---|---|
| ET0, Tmax, Tmin, radiación, viento medio | sí | sí |
| Viento máximo | sí | no (AgERA5 no lo publica) |
| HR máxima, mínima y media | sí | **no** (sí la presión de vapor) |
| Total de variables meteorológicas | 9 | 6 |

AgERA5 sí publica la HR máxima y mínima derivadas, la temperatura media, el punto de rocío y el déficit de presión de vapor. Este estudio repite la comparación **con los mismos inputs en las dos fuentes**.

## Diseño

Idéntico al 03.4 (protocolo del 03.2, confirmación en 2026 con los modelos de 2004–2019), con conjuntos de variables por **paridad**: cada variable de Open-Meteo con su equivalente de AgERA5; la que no tiene equivalente (viento máximo) sale de los dos lados.

| Conjunto | Variables (+ sin/cos del día del año, Ra y altitud) |
|---|---|
| S0P_OM | ET0, Tmax, Tmin, radiación, viento medio, HR máx., HR mín., HR media de Open-Meteo |
| S0P_AG | las mismas de AgERA5 (HR media = 100·ea/e°(T media), porque AgERA5 no la publica) |
| S2P_OM, S2P_AG | + Tmax, Tmin y HR media del sensor |
| S0X_AG (informativo) | S0P_AG + presión de vapor, punto de rocío y déficit de presión de vapor |

| | Pregunta | Se cumple si |
|---|---|---|
| **P1** | Con los mismos inputs, ¿da AgERA5 lo mismo que Open-Meteo? | HGB-S0P_AG equivalente (±0,05) a HGB-S0P_OM, o mejor |
| **P2** | ¿Puede AgERA5 sustituir al modelo actual (HGB-S0, 9 variables)? | HGB-S0P_AG equivalente (±0,05) a HGB-S0, o mejor |
| P3 | ¿Se mantiene en 2026? | P2 sin que AgERA5 salga significativamente peor |

**Regla (fijada antes):**
1. **P2 se cumple y P3 no la contradice:** AgERA5 pasa a ser la fuente del servicio y del 06 (sustituye la conclusión del 03.4).
2. **Solo P1:** las fuentes son equivalentes con los mismos inputs; la ventaja de Open-Meteo es el viento máximo. AgERA5 no se adopta y se cuantifica el coste de pasar a una fuente con licencia.
3. **Ni P1:** AgERA5 es peor incluso en igualdad; el 03.4 se mantiene.

## Ejecución

1. Ampliar `tools/fetch_agera5.py` con un producto `agera5_hr` (las 5 variables nuevas) sin tocar el crudo del 03.4; descarga con `agera5_backfill`.
2. Ajustar S0P_OM, S0P_AG, S2P_OM, S2P_AG y S0X_AG (HGB y Ridge, F1 y F2): unos 30 minutos en local.
3. Informe, `interpretation.json` y cierre según `docs/COMO_ACTUALIZAR.md`.

## Salvedades

- **Es post hoc respecto al 03.4:** 2020–2025 y 2026 ya se miraron con S0_AG. Para que no sea una búsqueda hasta que salga, los conjuntos se fijan por la regla de paridad y no se prueba ninguno más.
- La HR media no es idéntica en las dos fuentes (derivada en AgERA5; media horaria en Open-Meteo).
- Referencia calculada.
