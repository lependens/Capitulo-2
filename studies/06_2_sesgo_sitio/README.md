# Estudio 06.2: el sesgo del sitio (Andalucía y Extremadura)

Estado: **PLAN**. Criterios en [`config/thresholds_estudio_06_2.json`](../../config/thresholds_estudio_06_2.json), congelados al fusionar el PR que los crea (2026-12-11). Prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

## Por qué

Una vez corregido Open-Meteo, el error que queda es sobre todo **un sesgo propio de cada sitio**: en una finca el modelo se pasa siempre un poco y en otra se queda siempre corto (05.1, 08). El modelo del 06.1 (M\*) da un 8,8 % de error semanal. Para el servicio interesan cuatro preguntas:

1. ¿Se puede **dibujar un mapa** de ese sesgo y corregir cualquier punto sin estación?
2. ¿Cuánto mejora un **sensor sencillo** en la finca?
3. ¿Cuánto mejoran **unas pocas semanas** de datos del sitio?
4. ¿Qué **margen honesto** («4,2 ± 0,4 mm») se puede dar?

## Diseño en pocas palabras

- **126 estaciones:** las del 06 sin J01, la lista limpia del 06.1.
- **Todo se ajusta y se elige con 2017–2019**, la época actual de Open-Meteo, dejando fuera cada vez la estación evaluada. 2020–2025 es una segunda lectura: ya se miró en el 06 y el 06.1 para otros métodos.
- **Rivales:** M\*, la media del 06, Open-Meteo × AHC y la IDW.
- Un resultado es **sólido** si también aguanta con la estación como unidad (bootstrap jerárquico).

## Parte 1: mapa de corrección

Para cada estación y mes se calcula **cuánto se equivoca Open-Meteo** (el coeficiente PM / Open-Meteo). Luego se interpola a la estación que se deja fuera de cuatro formas:

| | Candidato | En sencillo |
|---|---|---|
| K1 | IDW de los coeficientes | media de los vecinos, pesando más los cercanos |
| K2 | Kriging | lo mismo, pero aprende de los datos hasta qué distancia se parecen los sitios |
| K3 | Regresión + kriging | primero altitud, costa y relieve; después K2 con lo que falta |
| K4 | M\* + su sesgo interpolado | el modelo, corregido con el mapa de sus propios errores |

Gana el de menor error semanal; si uno más sencillo queda a menos de 0,2 puntos, gana el sencillo.

## Parte 2: sensor en la finca

La estación SIAR hace de sensor; lo que no mide sale de Open-Meteo.

| Nivel | Mide | Coste |
|---|---|---|
| N1 | temperatura | barato |
| **N2** | **temperatura + humedad** (una sonda) | **barato; el candidato principal** |
| N3 | + radiación solar (piranómetro) | caro; hay que nivelarlo, limpiarlo y vigilar su deriva |

Cada nivel se prueba con dos métodos: un HGB como M\* y la fórmula FAO-56 con las variables medidas y el viento de Open-Meteo corregido. Con N1 se informa también Hargreaves-Samani calibrado.

### Requisitos de instalación (las cifras valen solo si se cumplen)

Las estaciones SIAR son el mejor caso posible: **un sensor peor instalado dará más error**. El estudio lo dirá así y la web también.

- **Temperatura y humedad:** sonda a **1,5–2 m** del suelo, dentro de una **garita ventilada** que la proteja del sol directo.
- **Superficie:** sobre **césped o cultivo bajo y regado**, lejos de muros, árboles, edificios, asfalto y suelo desnudo.
- **Radiación:** piranómetro **nivelado**, sin sombras, **limpio** y calibrado periódicamente.
- **Mantenimiento:** limpiar la garita y revisar la sonda; las sondas de humedad pierden precisión con los años.

Referencias: FAO-56 (Allen et al., 1998), capítulo 3 y anexo 6; OMM n.º 8 (*Guía de instrumentos y métodos de observación meteorológicos*); ISO 19289:2014 (clasificación de emplazamientos). El chat de ejecución comprobará las ediciones y páginas exactas.

## Parte 3: calibrar la finca con pocas semanas

Escenario: **una estación completa prestada** durante k semanas desde el primer lunes de abril, que después se retira. Con esas semanas se calcula un factor de la finca (PM / M\*, recortado entre 0,7 y 1,3) y se aplica a M\* de **junio a septiembre** del mismo año, la época de riego. Se prueba con k = 2, 4 y 8 semanas, cada año de 2020 a 2025.

Informativo: calibrar con un sensor N2 en lugar de con una estación completa.

## Parte 4: margen honesto

Para cada mes se calcula el error relativo que M\* no supera 9 de cada 10 semanas (con 2017–2019 y estaciones no vistas). La web daría «ET0 de la semana ± ese margen». Se comprueba si en 2020–2025 de verdad acierta 9 de cada 10 veces: en total, por mes y por estación.

## Hipótesis

| | Pregunta | Se cumple si |
|---|---|---|
| H62.1 | ¿El mapa gana al coeficiente medio? | K\* mejor que Open-Meteo × AHC |
| H62.2 | ¿El mapa vale lo que el modelo? | K\* equivalente a M\* (margen del 5 %) o mejor |
| H62.3 | ¿Un sensor de T + HR ayuda? | HGB_N2 mejor que M\* |
| H62.4 | ¿Cuatro semanas de calibración ayudan? | f × M\* mejor que M\* en junio–septiembre |
| H62.5 | ¿El margen es honesto? | cobertura del intervalo del 90 % entre el 85 % y el 95 % |

**Regla, fijada antes:**
1. **H62.1 sólida:** el mapa es el método sin red para los puntos sin estación, junto a M\* o en su lugar.
2. **H62.2:** si son equivalentes, se sirve el más sencillo de explicar.
3. **H62.3 sólida:** la web puede ofrecer «con tu sensor de T y HR, error ≈ X %», con los requisitos de instalación. N1 y N3 dicen si basta el termómetro y si la radiación compensa.
4. **H62.4 sólida:** se puede ofrecer «calibra tu finca con 4 semanas».
5. **H62.5:** solo entonces la web muestra «± margen».

## Ejecución prevista

| Paso | Qué | Dónde |
|---|---|---|
| 0 | PM, inputs medidos SIAR y predicciones fuera de grupo de M\* en 2017–2019 (de la release `datos-06` y del 06.1) | chat |
| 1 | Parte 1: selección de K\* en 2017–2019, escrita en un commit propio antes del TEST | local |
| 2 | Parte 2: 3 niveles × 126 ajustes LOSO + PM_N | Kaggle CPU, ~1–2 h |
| 3 | Partes 3 y 4 | local |
| 4 | Informe, regla y cierre; figura del mapa por mes | chat |

## Riesgos

- El sensor SIAR es el mejor caso: en una finca real el error será mayor.
- Calibrar en abril y aplicar en verano supone que el sesgo de la finca cambia poco a lo largo del año. El estudio lo mide.
- El TEST ya se miró en el 06 y el 06.1: la confirmación ciega del mapa necesitaría otra región o 2027.
