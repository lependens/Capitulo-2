# Estudio 09: viento SiAR frente a AEMET y entorno regado (Baleares)

Estado: **PLAN**. Criterios en [`config/thresholds_v9.json`](../../config/thresholds_v9.json), congelados antes de comparar el viento de AEMET y de calcular el SIGPAC. Responde a E10 y E14 de la revisión externa 2. Prompt en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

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

**Nota:** toca la línea de tesis del grupo (representatividad de las redes). Se hace a escala de Baleares como introducción, por decisión de Josep.
