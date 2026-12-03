# Estudio 05.2: la lluvia de una finca sin pluviómetro (Baleares)

Estado: **PLAN**. Los criterios se congelan al fusionar el PR que crea [`config/thresholds_v5_2.json`](../../config/thresholds_v5_2.json). Prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

Con la ET0 ya corregida, **lo que más desvía el riego es la lluvia** (05, 05.1). Una prueba exploratoria del 2026-12-03 en Baleares (2020–2025; de media llueven 9,4 mm/semana) dio estos errores de la lluvia semanal:

| Lluvia tomada de | RMSE | MAE |
|---|---|---|
| Open-Meteo | 11,6 mm | 5,8 mm |
| Pluviómetro SIAR más cercano (11–32 km) | 11,6 mm | 4,9 mm |
| IDW de los pluviómetros SIAR | 10,1 mm | 4,5 mm |

La lluvia es tan local que la estación de al lado apenas mejora a Open-Meteo. Si el servicio pudiera decir **«cuánto ha llovido en tu finca»** mejor que eso, el balance de riego daría un salto, y sería un diferencial frente a lo que hay.

## Qué se prueba

- **Red densa:** AEMET tiene muchos más pluviómetros que SIAR, incluidos los de colaboradores, con valores diarios en OpenData. ¿Mejora la IDW si se suman a los SIAR?
- **Radar:**
  - OPERA (composición europea, archivo abierto desde 2011), corregido cada semana con los pluviómetros cercanos;
  - EURADCLIM (radar ya ajustado con pluviómetros, CC-BY, solo hasta 2023), como techo de lo que da el radar.
- **Satélite:** IMERG Late, como informativo. La bibliografía en España lo da como mediocre en zonas costeras.
- **Efecto en el riego:** el mismo balance del 05, con la ET0 de HGB-S0, cambiando solo la lluvia.

Verdad: el pluviómetro SIAR de la estación evaluada, que nunca entra en ninguna fuente. También se excluyen los pluviómetros AEMET a menos de 2 km, para simular una finca sin pluviómetro.

## Hipótesis y regla (detalle en el JSON)

| | Pregunta | Se cumple si |
|---|---|---|
| H52.1 | ¿La red AEMET mejora a la SIAR sola? | SIAR + AEMET gana a SIAR sola en ≥ 1 mm/semana (IC 95 %) |
| H52.2 | ¿El radar aporta sobre los pluviómetros? | radar ajustado gana a SIAR + AEMET (IC 95 %) |
| H52.3 | ¿Cambia el riego? | la mejor fuente operativa mejora el error de riego en ≥ 2 puntos frente a Open-Meteo en 4 de 6 cultivos |

**Regla:**
- H52.3 sí: el servicio usa esa lluvia y publica su error.
- H52.1 sí: se incorpora la red AEMET y se extiende la prueba a la península.
- H52.2 sí: el radar entra en el servicio.
- Si nada supera a la IDW SIAR en más de 1 mm/semana: no se puede mejorar con datos abiertos, y se dice.

## Lo que ya se sabe y lo que no

- **Conocido** (no es hallazgo): la lluvia SIAR, la de Open-Meteo y la IDW SIAR de Baleares.
- **Nuevo** (se congela antes de compararlo): AEMET, radar y satélite.
- **Por verificar en la fase 0:** el acceso histórico y la licencia de cada fuente nueva. Si una no se puede usar, se omite y se dice.

## Ejecución prevista

| Paso | Qué |
|---|---|
| 0 | Inventario y licencias: pluviómetros AEMET de Baleares (cuántos, desde cuándo, huecos), acceso al archivo OPERA, EURADCLIM e IMERG |
| 1 | Descargas, solo en los puntos y los pluviómetros, con manifiesto y SHA256 |
| 2 | Cálculo (pequeño: 9 estaciones; local) e informe; cierre según `docs/COMO_ACTUALIZAR.md` y fila de `ESTADO.md` |

## Riesgos

- **Solo 9 estaciones de verdad:** intervalos anchos.
- **Distinto día pluviométrico:** AEMET mide de 07 h a 07 h. Por eso la comparación principal es semanal.
- **El pluviómetro SIAR no es perfecto** (infraestima en lluvias intensas).
- **Lo que vale aquí puede no valer en la península:** Baleares tiene el radar de Palma cerca.
