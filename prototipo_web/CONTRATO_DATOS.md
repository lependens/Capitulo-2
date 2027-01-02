# Datos estables para otras apps (contrato v1)

Desde el 2026-12-28. Cualquier app puede leer estos ficheros sin coordinarse con este repo. **Lo que está aquí no cambia; solo se añade.**

Base: `https://lependens.github.io/Capitulo-2/data/v1/`

| Fichero | Qué es |
|---|---|
| `indice.json` | Qué regiones se sirven, sus límites, si hay datos, qué error se puede publicar, avisos y atribución. **Se lee primero** |
| `baleares.json`, `peninsula.json` | Datos de la semana por punto. El nombre sale de `fichero` en el índice |

Se rehacen en cada despliegue (cada día) con [`publicar_v1.py`](publicar_v1.py). La página de este repo usa otros ficheros (`ultimo.json`), que **sí pueden cambiar**: no los leas desde fuera.

## Reglas

**Este repo se compromete a:**
1. No quitar ni renombrar campos de la v1, ni cambiar sus unidades o su significado. Si hace falta, se crea `v2/` y la v1 se sigue publicando.
2. Poner en el índice solo regiones comprobadas con sus propias estaciones, y solo cifras de error que salgan de un estudio.
3. Comprobar el contrato en los tests y, tras cada despliegue, sobre lo publicado. Una región que no cumple no se sirve: `disponible: false`.

**La app debe:**
1. Tomar del índice las regiones, los límites y los textos de error, **sin copiarlos en su código**. Así una región o una cifra nueva aparece sola. Enseñar **todos** los textos de `errores`: algunos valen solo para una parte de la región (por ejemplo, por encima de 800 m).
2. Ignorar los campos que no conozca y aceptar valores nuevos en las listas de abajo.
3. No dar dosis si `disponible` es `false`, si falta un día necesario (`null`) o si la semana ya no es la actual.
4. Enseñar `atribucion` y los `avisos`.

La app lleva su propio cálculo de riego (balance, Kc, copa, cultivos) y responde de él. `site/balance.js` es solo de la página y del boletín de este repo.

## `indice.json`

| Campo | Contenido |
|---|---|
| `contrato` | `1` |
| `generado_utc` | Hora del despliegue |
| `regiones[]` | Ver abajo |
| `avisos[]` | `id` y `texto` (`es`, `ca`) que se deben enseñar |
| `atribucion`, `licencia`, `documentacion` | Para el pie de la app |

Cada región:

| Campo | Contenido |
|---|---|
| `id`, `nombre` (`es`, `ca`), `fichero` | Identificación |
| `estado` | `comprobada` o `experimental` |
| `disponible` | Si hay fichero válido hoy |
| `fecha_calculo`, `lunes` | Día del último cálculo y lunes de su semana (`null` si no hay) |
| `bbox` (`oeste`, `sur`, `este`, `norte`) | Grados WGS84. **Sirve para descartar, no para elegir:** si un sitio cae en varias cajas, se mira el punto más cercano de **todas** ellas y gana la región de ese punto, si está a menos de su `max_km`. Precisado el 2026-12-28, antes de publicar ninguna región con cajas solapadas: no cambia ningún resultado anterior |
| `max_km` | Distancia máxima al punto más cercano; más lejos, fuera de zona |
| `dominios_con_error` | Valores de `dominio` en los que valen los errores publicados |
| `lluvia_pasada` (`es`, `ca`) | De dónde sale la lluvia. Se lee cada vez: si falta AEMET en toda la semana pasada, dice solo SiAR |
| `errores[]` | `id`, `magnitud` (`et0_estimada`, `et0_solo_modelo`, `et0_prevista`, `lluvia`), `estado` (`medido`, `exploratorio`, `sin_medir`), `valor` (`null` si `sin_medir`), `unidad`, `metrica`, `periodo`, `estudio`, `enlace` y `texto` listo para enseñar. `et0_solo_modelo` (añadida el 2027-01-02; puede faltar) es el error de una **semana entera** solo con el modelo: sirve de referencia para los días con origen `M`, pero no es el error de un día suelto ni el de una semana que mezcla `E` y `M`, que no se ha medido. Se midió con Open-Meteo `archive`; con la del mismo día falla algo más (05.1, Baleares, 2026: 7,3 % frente a 6,9 %) |

## Fichero de una región

Todas las series tienen 7 valores, de lunes a domingo, salvo `et0_despues`. `null` significa **sin dato**, nunca cero.

| Campo | Unidad | Contenido |
|---|---|---|
| `contrato`, `region`, `generado_utc`, `fecha_calculo`, `lunes` | | Cabecera |
| `dias_pasada`, `dias_semana` | fecha ISO | Semana anterior y semana en curso |
| `dias_despues` | fecha ISO | Añadido el 2027-01-01. Días posteriores al domingo que ya cubre la previsión, hasta `fecha_calculo` + 6: ninguno el lunes, seis el domingo. Puede faltar o venir vacío |
| `et0_pasada_origen`, `semana_hoy_origen` | | Añadido el 2027-01-01. De qué sale la ET0 de cada día, igual para todos los puntos: `E` media del modelo y las estaciones, `M` solo el modelo (ninguna estación tenía dato al calcularla), `P` previsión. `null` si no se sabe; el campo entero puede faltar o ser `null`. Con `M`, el error publicado (`et0_estimada`) no aplica: es el de la media; para esos días está `et0_solo_modelo`. No dice cuántas estaciones había |
| `estaciones` | | Por código: `nombre`, `lat`, `lon`, `alt` |
| `cultivos` | | Seis cultivos: `Kc_ini`, `Kc_mid`, `Kc_end`, `fases_dias`, `inicio` (`MM-DD`), `Kc_fuera_temporada`, `Zr_m`, `p` |
| `suelos` | mm/m | `agua_disponible_mm_por_m` |
| `puntos[]` | | Rejilla y estaciones |

Cada punto:

| Campo | Unidad | Contenido |
|---|---|---|
| `id`, `lat`, `lon` | grados | Si `id` está en `estaciones`, es una estación SiAR |
| `alt` | m | Altitud |
| `dominio` | | `dentro`, `sobre_800`, `alto_cerca`, `fuera_alto`, `fuera_bajo` |
| `et0_pasada` | mm/día | ET0 estimada de la semana anterior |
| `lluvia_pasada` | mm/día | Lluvia de la semana anterior |
| `semana_hoy` | mm/día | ET0 de la semana en curso |
| `semana_hoy_tipo` | | `est` (día pasado, estimado) o `prev` (previsión) |
| `et0_despues` | mm/día | Añadido el 2027-01-01. Previsión de la ET0 de cada `dias_despues`, hecha igual que los días `prev` de `semana_hoy` (Open-Meteo × coeficiente mensual). Experimental: el error publicado (`et0_prevista`) es de la suma de una semana, no de cada día |
| `lluvia_semana` | mm/día | Lluvia ya caída esta semana; `null` en los días que faltan |
| `lluvia_pasada_fuente`, `lluvia_semana_fuente` | | Por día: `A` SiAR y AEMET, `E` solo AEMET, `S` solo SiAR, `O` Open-Meteo. Con `S` u `O`, la cifra puede cambiar cuando llegue AEMET. En la península se detalla desde el 05.3. `null` si no se detalla |
| `siar_pasada` | mm/día | Solo en estaciones: `et0`, `lluvia` y `completa`; si no, `null` |

## Licencias

Datos propios, CC BY 4.0 citando las fuentes: SiAR (MAPA), © AEMET y Open-Meteo.com. Open-Meteo se usa aquí con su API gratuita, que es **solo para uso no comercial**: una app que cobre o lleve anuncios tiene que resolver antes esa licencia.

## Cómo se actualiza (chats de este repo)

- **Cierra un estudio con una cifra nueva** (05.3, 06.4…): el director edita [`contrato_v1/regiones.json`](contrato_v1/regiones.json) por PR. No hay que avisar a nadie.
- **Región nueva:** una entrada más en ese fichero, después de comprobarla con sus estaciones.
- **Cambia `ultimo.json`:** se adapta `publicar_v1.py`; la salida sigue igual y `tests/test_contrato_v1.py` lo vigila.
