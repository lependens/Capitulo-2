# Plan: Andalucía y Extremadura en el prototipo web (fase experimental)

Estado: **PLAN** (2026-12-11), pendiente de revisión del chat director. No hay código todavía. Encargo del director del 2026-12-11.

## 1. Qué ve el usuario

- La misma web: el mapa abarca Baleares, Andalucía y Extremadura. En la península, una franja visible: **«Experimental: pendiente de confirmación a ciegas (estudio 07)»**.
- **Semana pasada:** ET0 = 0,5 × M* + 0,5 × IDW de la red SIAR, con la lluvia y el riego de la semana pasada. Error anunciado: **«≈ 9 % semanal (06.1, segunda lectura), también lejos de las estaciones»**, en MAE de la suma semanal, la misma métrica que en Baleares.
- **Sin error conocido** (mismo control de dominio que en Baleares): puntos por encima de 800 m o fuera del rango de altitud de las estaciones de entrenamiento de M*. Se muestran en amarillo, con el valor y el aviso, sin cifra de error.
- **Esta semana / previsión:** **no se ofrece** en la península. No hay nada validado y el AHC de Baleares no se transfiere. La ficha muestra solo «lo normal esta semana» (climatología de la estación SIAR más cercana), marcada como referencia. Alternativa si el director la prefiere: la previsión × AHC marcada «experimental, sin error conocido».
- **Estaciones SIAR:** como en Baleares, la ficha de una estación muestra sus datos de la semana pasada, con su atribución, en vez del modelo.
- **Marcador:** pestaña «¿Cómo acertamos?» con una sección «Península (experimental)». Puntúa la **estimación de la semana pasada** en las estaciones, con la misma métrica: MAE semanal %, verdad `EtPMon` y semana completa. Lo honesto es **dejar fuera de la IDW la propia estación** (leave-one-out), para que el marcador mida lo que verá un regante lejos de ella. Si no, a menos de 1 km de la estación la IDW es casi la propia verdad.
- **Boletín:** de momento solo Baleares. La península se abre al boletín cuando el 07 confirme el modelo.
- Citas: SiAR (MAPA), Open-Meteo (CC BY 4.0) y Copernicus DEM. Sin anuncios ni datos personales.

## 2. Modelo y cálculo

- **M\***: `studies/06_1_limpieza_hgb/modelo/m_estrella.joblib` (ficha y SHA256 en `ficha.json`). Es HGB sin altitud, con 12 entradas: S0 sin `altitude_m`. Entrenado con 2017–2019 en 125 estaciones sin J01, con scikit-learn 1.9.1, la misma versión que el modelo de Baleares. Se carga comprobando el SHA256, como `hgb_s0.joblib`. Se importa del 06.1, sin copiarlo ni tocarlo.
- **IDW**: ET0 diaria `EtPMon` de las estaciones SIAR de la red (127 menos J01, según `studies/06_1_limpieza_hgb/data/excluidas.csv`), con peso 1/d², las N más cercanas (propongo 4) y solo los días con dato. Si un día faltan estaciones, la IDW usa las que haya. Si no hay ninguna a menos de X km (propongo 60 km), ese día queda solo M\*, marcado como tal. **Los parámetros exactos de la IDW deben ser los del 06.1**, que es de donde sale el ≈ 9 %. Los leo de su código y no los invento.
- **Media**: 0,5 × M\* + 0,5 × IDW, por día. Semana = suma lunes–domingo.

## 3. Datos

### Open-Meteo (puntos de la península)
- **Rejilla de 0,1°** (~11 km), no de 0,05°. La península a 0,05° serían unos 5.400 puntos, que gastan más de la mitad de la cuota diaria gratuita de Open-Meteo (10.000), y Baleares y el 07 la comparten. A 0,1° son unos **1.350 puntos más 127 estaciones**: ~1.500 llamadas ponderadas al día.
- Altitud con el Copernicus DEM (`terreno.py` del 06, ya importado en `rejilla.py`) y control de dominio con el rango de M\*.
- **Arranque: no antes de que acabe la descarga del 07** (`estudio07_openmeteo`; la última ejecución, del 11-12 a las 18:51 UTC, salió bien). Antes de empezar, compruebo que ha terminado y la cuota que deja libre. Si va justa, la península se descarga **solo los lunes** (la semana pasada), no a diario.

### SIAR diario de las 127 estaciones
- Hoy Capitulo-1 solo tiene la península hasta finales de noviembre, con SIAR Sync manual.
- La cuota de la cuenta SIAR es de **10.000 registros y 7.200 peticiones al día** (O1_DISENO.md), y SIAR Sync la agota hacia las 10–12 h.
- **Propuesta:** un script nuevo en el servidor de casa, **sin tocar SIAR Sync**: `tools/siar_peninsula_diaria.py`, con el mismo cliente de API importado de `siar_worker.py`, como la sonda O1.
  - Una ejecución diaria **de madrugada (~02:30 local)**, antes de que SIAR Sync gaste la cuota.
  - Pide `hoy−3..hoy−1` de las 127 estaciones: unos 381 registros y 127 peticiones, porque la API devuelve un rango por estación.
  - Una vez por semana (domingo), un barrido `hoy−35..hoy−4` (~4.000 registros) para recoger las revisiones de SIAR. Si la cuota del día no da, se aplaza.
  - Sale en un CSV pequeño en Capitulo-2, `data/raw/siar_peninsula/AAAA-MM-DD.csv` (estación, fecha, `EtPMon`, lluvia, hora de captura), con el mismo formato y la misma regla de «última captura» que las capturas O1. `verdad.py` lo lee igual.
  - Consulta antes la cuota consumida (lo que ya hace la sonda) y no pide si quedan menos de 1.000 registros (el margen de Josep).
  - Coste total: ~400 registros al día y ~4.000 el domingo, dentro de la cuota y antes de SIAR Sync.
- Josep tendría que instalar un cron más en el servidor. Le paso los comandos y él pega la salida, como en la fase 1.

## 4. Orden de trabajo

1. Leer del 06.1 los parámetros exactos de la IDW y el rango de altitud de M\*, y confirmar con el director la regla de dominio (800 m y rango de entrenamiento).
2. Script SIAR del servidor y primera captura de las 127 estaciones, con Josep.
3. Rejilla de la península (0,1°, DEM y dominio) en Actions.
4. Descarga Open-Meteo (cuando acabe el 07), cálculo M\* + IDW y `ultimo_peninsula.json`, separado del de Baleares para que la página de Baleares no pese más.
5. Página: mapa, franja experimental, ficha, sección del marcador.
6. Tests: un caso a mano de la IDW y de la media, la exclusión de J01, el control de dominio y el marcador leave-one-out.
7. Cierre: captura, ESTADO.md y registro de cambios.

## 5. Preguntas para el director

1. **Previsión en la península:** ¿no ofrecerla (propuesta) o mostrarla como «experimental, sin error conocido»?
2. **Marcador leave-one-out:** ¿de acuerdo con que la IDW excluya la propia estación al puntuar?
3. **Rejilla de 0,1°** por la cuota: ¿de acuerdo, o 0,05° solo los lunes?
4. **Dominio:** ¿«por encima de 800 m» y además «fuera del rango de las estaciones de entrenamiento», o solo uno de los dos?
