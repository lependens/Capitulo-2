# Auditoría previa del código del 03.6 (director, 2026-12-27)

**Se puede ejecutar tal cual el 2 de enero.** Hecha solo con lectura del código y datos sintéticos, **sin abrir las latencias de O1**. Cubre lo esencial del encargo 11 de ChatGPT, que no se había hecho; si se hace, sirve de segunda opinión. No cambia criterios ni código.

## Comprobado

- El código aplica las reglas del JSON: retraso hasta el lunes, umbral del 90 %, hora de Madrid, respaldo en HGB-S0, márgenes e intervalos. La estación evaluada no entra en su propia IDW. Tests en verde.
- Casos con respuesta conocida, 2020–2025, MAE semanal:

| Caso sintético | Media operativa a las 08 h |
|---|---|
| Todo publicado a las 05 h | 7,44 %, igual que la media ideal |
| Nada publicado | 7,91 %, igual que HGB-S0 |
| IB08 nunca disponible | 7,45 % |
| El domingo nunca llega a tiempo | 7,33 % |

- Un registro que llega vacío **no** cuenta como publicado.

## A tener en cuenta al leer el resultado (informativo, no cambia la regla)

1. **El corte de la sonda del 14 al 17 de diciembre cuenta como un «no» del día 14** en los retrasos de 1 a 3 días, para todas las estaciones. Con 28 días, el 90 % solo permite dos «no»: el corte gasta uno. Con dos retrasos reales más, una estación pasa de disponible a no disponible (0,89 frente a 0,93 sin el corte). Conviene dar también la proporción sin los «sin determinar».
2. **IB08 está sin datos en SIAR desde el 10 de diciembre, salvo el 12.** Es una avería o una baja, no un retraso, pero la regla la dará como no disponible en todos los años simulados. El efecto es pequeño (7,45 frente a 7,44 %).
3. **SIAR estuvo caído (HTTP 503) la noche del 27 de diciembre.** Lo publicado durante la caída puede quedar «sin determinar» a alguna hora.
4. En estos casos, la decisión de usar la media o HGB-S0 apenas depende de los puntos 1 y 2. La **hora** de cálculo sí puede depender.
5. Conviene añadir, como información, el *jackknife* de estación (auditoría estadística, encargo 8).

Fuentes: SiAR (MAPA) y Open-Meteo.
