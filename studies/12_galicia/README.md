# Estudio 12: Galicia con modelo propio

Estado: **FASE 0 HECHA (2026-12-31): 79 estaciones útiles, se sigue** ([inventario](INVENTARIO.md)). Fase 0 (preparada el 2026-12-29, a petición de Josep). Todavía no hay criterios congelados: se escriben con el inventario en la mano y **antes de calcular ninguna ET0** de MeteoGalicia. Prompt: [`PROMPT_INVENTARIO.md`](PROMPT_INVENTARIO.md).

## Por qué

El modelo de la península no sirve en Galicia: falla un 16,6 % solo y un 21,8 % combinado con la red (07). Un modelo entrenado allí bajó al 8,4 % (07.1), pero no basta para ofrecerlo:

- Solo hay **4 estaciones SIAR** (A Capela, Boimorto, Castro de Rei y Monforte de Lemos). Cada prueba entrenó con 3.
- Todas están **entre 331 y 412 m**. No hay ninguna en Pontevedra ni en Ourense.
- Ya se han mirado: no queda ninguna para un examen a ciegas.
- Están a 47 km o más unas de otras: la red no ayuda.

Hace falta otra red. La candidata es **MeteoGalicia** (Xunta de Galicia).

## Fases

| Fase | Qué | Quién decide si se sigue |
|---|---|---|
| **0. Inventario** | qué estaciones miden todo lo necesario, desde cuándo y con qué licencia. **Sin calcular ET0** | Josep, con el informe |
| [1. ¿Son comparables?](FASE_1.md) | temperatura, humedad, radiación y viento de MeteoGalicia frente a las 4 de SIAR | la regla congelada |
| 2. Criterios | estaciones para aprender y estaciones apartadas para el examen, por sorteo; se congelan | Josep (fusiona) |
| 3. Modelo y examen | la receta de M\* (sin altitud, 2017–2019), entrenada en Galicia; examen a ciegas 2020–2025 | la regla congelada |
| 4. Web | rejilla, captura diaria y entrada en el contrato v1 | Josep |

## Fase 0: qué hay que averiguar

1. **Licencia.** Si permite usar los datos y publicar lo que se calcule con ellos, cómo hay que citar y si obliga a compartir con la misma licencia. En el portal de datos abiertos de la Xunta, otro servicio de MeteoGalicia (las cámaras) figura como CC BY-SA 4.0; el de las estaciones está sin comprobar.
2. **Estaciones con todo lo que pide la PM:** temperatura máxima y mínima, humedad (también máxima y mínima, o los datos horarios), radiación solar y viento.
3. **Altura del viento** en cada estación. En Santiago-EOAS es de 10 m; SIAR mide a 2 m. De 10 a 2 m se pasa con la ecuación 47 de FAO-56, y eso añade error.
4. **Años con datos** de 2017 a 2026 y códigos de validación.
5. **Dónde están:** altitud, distancia a la costa, provincia y entorno (cultivo, monte, puerto, ciudad). Una estación en una cima no representa una finca.
6. **Si serviría a diario:** cuánto tarda en publicar el día anterior.

## Cuándo se sigue (fijado antes de ver el inventario)

Una estación es **útil** si mide las cuatro variables, está por debajo de 800 m y tiene datos en al menos 2 años de 2017–2019 y en 3 de 2020–2025.

| Estaciones útiles | Qué se hace |
|---|---|
| **40 o más** | se sigue: la mitad para aprender y la mitad para el examen a ciegas |
| de 25 a 39 | se puede hacer dejando una fuera cada vez, sin examen a ciegas; decide Josep |
| menos de 25 | no se sigue por esta vía |

Además, tiene que haber al menos 5 útiles en cada una de las cuatro provincias. Si una no llega, se dice y esa zona saldría sin error conocido. Si la licencia no permite publicar los resultados, se para aunque sobren estaciones.

**Precisión del director (2026-12-29, sin que haya llegado ningún dato de qué mide cada estación).** El inventario tuvo que fijar qué es «tener datos en un año», porque esta regla no lo decía. Con un solo día completo de los cuatro de la muestra bastaba, y eso es demasiado generoso: contaría como buena una estación que casi no funcionó. **Para decidir se usa la cuenta de 3 días completos de 4** (códigos 1 y 5), la variante `util_3de4` de `situar.py`. Las otras se informan al lado. La lista definitiva, si se sigue, exigirá además 300 días válidos por año, como en los demás estudios.

Las estaciones que se usen en la fase 1 para comparar con SIAR **no entran en el examen a ciegas**.

## Coste

- **Fase 0:** unas decenas de peticiones a MeteoGalicia. Nada de Open-Meteo ni del servidor.
- **Fase 3:** unas 260 llamadas de Open-Meteo por estación (2017–2026). Con 100 estaciones, ~26.000: 4 o 5 días, detrás de Aragón (estudio 11).

## Fuentes

MeteoGalicia (Xunta de Galicia); Sistema de Información Agroclimática para el Regadío (SiAR), Ministerio de Agricultura, Pesca y Alimentación.
