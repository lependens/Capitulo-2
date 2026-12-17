# O1: medición de la latencia de SIAR (diseño prospectivo)

Lo fijé el 30-11-2026, antes de tener ninguna captura. Josep aprobó el cambio de plan ese mismo día.

## Por qué cambia el plan

El plan del 03.5 medía O1 «con las capturas de SIAR Sync del servidor». Al revisarlas vi que no sirven:

- SIAR Sync no consulta cada día el dato más reciente. Descarga hasta una fecha objetivo (`SIAR_TARGET_DATE`, por defecto 2025-12-31) y vuelve a pedir los últimos días para recoger correcciones.
- En `datos_siar_v3` el último día es el 31-10-2026 y se guardó el 24-11-2026, más de tres semanas después. Esa captura dice cuándo lo descargó el servidor, no cuándo lo publicó SIAR.
- Lo único aprovechable es esto: entre el 16 y el 30 de noviembre ninguna fila de octubre de las 9 estaciones cambió en los 164 commits. Se cita en el informe como indicio, no como medida.

La pregunta no cambia. Cambia de dónde salen los datos: ahora de una consulta propia, hecha a propósito.

## Pregunta (la de `config/thresholds_v3_5.json`, sin cambios)

¿A qué hora local aparece por primera vez el dato diario del día d y cambia después? Distribución por estación. No da veredicto: decide si la media puede servir «la ET0 de ayer» a primera hora.

## Captura

- **Quién la hace.** El workflow `.github/workflows/siar_latencia.yml` de Capitulo-2 ejecuta `tools/siar_latency_probe.py capture`. El cliente de la API se importa del `siar_worker.py` de Capitulo-1, fijado en el commit `cfb43bf6`, sin copiarlo. Así se usan la autenticación (token con NIF y contraseña cifrados), la espera por cuota, los reintentos y las comprobaciones de fecha que ya funcionan en SIAR Sync.
- **Estaciones.** IB01, IB02, IB03, IB04, IB05, IB06, IB08, IB10 e IB11, las 9 de F1.
- **Consulta horaria.** El workflow se lanza cada hora, en el minuto 41. Para cada estación pide `Datos/Diarios/ESTACION` desde hoy−2 hasta hoy (hoy en hora peninsular) con `DatosCalculados=true`. Incluir hoy permite ver si SIAR publica un dato parcial del día en curso. Si SIAR rechaza la ventana con hoy, se repite hasta hoy−1 y queda anotado.
- **Barrido diario de revisiones.** La primera ejecución de cada día con hora local ≥ 01 pide también desde hoy−35 hasta hoy−3, para ver si un dato cambia semanas después. Si la cuota no da para el barrido, se aplaza a la ejecución siguiente y la consulta horaria se hace igual. (Hasta el 01-12-2026 era a partir de las 12; ver «Cambio del 01-12-2026».)
- **Qué se guarda.** Todo, sin filtrar:
  - `data/raw/siar_latencia/capturas/AAAA-MM-DD.csv`, por fecha UTC de la captura. Una fila por captura, estación y fecha, con la marca UTC real de la consulta, la fecha tal como la devuelve SIAR, la fecha civil (Europe/Madrid) y todas las variables tal como llegan.
  - `data/raw/siar_latencia/estado.csv`: una fila por ejecución, con el resultado y la cuota de SIAR (peticiones y registros del día y sus máximos).
  - `data/raw/siar_latencia/estado_estaciones.csv`: una fila por consulta y estación, con la ventana pedida, si salió bien y cuántas filas devolvió. Es lo que permite afirmar que el dato «aún no estaba».
- **Coste.** Unas 21 peticiones y 27 registros por ejecución, más el barrido una vez al día (unos 300 registros): en total, unos 730 registros diarios. La cuota de la cuenta es de 7.200 peticiones y 10.000 registros al día, y SIAR Sync usa la misma. **Prioridad a la sonda** (decisión de Josep, 01-12-2026, al ver en la primera captura que a las 10:25 ya se había gastado el 83 % de los registros): antes de consultar se mira la cuota y solo se salta la hora (`cuota_reservada`) si no quedan peticiones o registros para esa ejecución. Una hora sin medir no se puede recuperar; la descarga de SIAR Sync puede seguir al día siguiente. Este cambio sustituye la reserva del 20 % que había en la versión inicial y no afecta al análisis.
- **Errores.**
  - Sin credenciales: no se consulta ni se escribe nada, y la salida es sin error.
  - Cuota diaria agotada: `cuota_agotada` y salida sin error.
  - Fallo de autenticación o respuesta inesperada: el workflow falla y GitHub avisa por correo.
- **Duración.** Al menos 28 días d válidos desde la primera captura (ver abajo). Después se analiza y se apaga el workflow.

## Análisis (fijado ahora; `tools/siar_latency_probe.py analyze`)

- **Dato completo.** La fila de d tiene TempMax, TempMin, TempMedia, HumedadMedia, HumedadMax, HumedadMin, VelViento, Radiacion y EtPMon no vacías. Son las entradas de la PM y la ET0 de SIAR. Se anota aparte la primera aparición de cualquier fila, aunque esté incompleta.
- **Latencia.** Va desde las 00:00 locales de d+1 hasta la primera consulta en la que d está completo. Se da como intervalo: el límite inferior es la última consulta sin error que cubría d y no lo tenía completo. Si el dato aparece antes de acabar el día d, la latencia es negativa: es un dato parcial y se estudia si después cambia.
- **Días válidos.** Un día d entra en el análisis si hubo alguna consulta correcta de su estación antes de las 00:00 locales de d+1 y la última captura es posterior a las 12:00 locales de d+1. Así no entran días que ya estaban publicados al empezar.
- **Disponible a las HH.** Para HH = 06, 08, 10 y 12 de d+1, es «sí» si la primera consulta completa es anterior a esa hora. Es «no» si alguna consulta posterior a esa hora aún no lo tenía. Es «sin determinar» si no hubo consulta entre medias. Los días sin determinar cuentan como «no» y se informa cuántos hay.
- **Revisiones.** Desde la primera aparición completa se cuenta cuántas veces cambia algún valor, qué variables cambian y el máximo |ΔEtPMon|. El seguimiento llega hasta el día 35 gracias al barrido.
- **Resultados.**
  - `studies/03_5_confirmacion_2026/results/o1/latencia_por_dia.csv` (una fila por estación y día).
  - `o1_resumen.json`, con mediana, P90 y máximo de la latencia por estación y global, el % disponible a las 06, 08, 10 y 12, los días parciales y las revisiones.
- **Lectura fijada antes de ver datos.** Si al menos el 90 % de los estación-días válidos están completos a las 08:00 de d+1, la media puede servir «la ET0 de ayer» a primera hora. Si no, se informa la primera hora de d+1 a la que se llega al 90 %. Si hay revisiones con |ΔEtPMon| > 0,05 mm/día, el servicio debe recalcular los días ya servidos.

## Cambio del 01-12-2026: convivencia con SIAR Sync

Decidido con Josep el 01-12-2026, con un solo día de capturas y **sin haber mirado ninguna latencia**. Revisé SIAR Sync V3 en el servidor, solo leyendo:

- Cuando agota la cuota, se para hasta las **02:00 de Madrid** del día siguiente (`scheduler_v3.py`). Desde esa hora consulta sin pausa, a unos 800 registros por hora, y no deja reserva: `esperar_cuota` solo lo detiene cuando la siguiente consulta ya no cabe.
- Según su registro de consultas, agota la cuota entre las 10 y las 12 locales. El 01-12 hizo su última consulta a las 12:10, y a las 13:13 SIAR marcaba 10.632 registros de 10.000.

Consecuencias para la sonda y cómo quedan:

- **Barrido.** A partir de las 12 ya no quedaba cuota, así que el barrido no se habría hecho nunca. Pasa a la primera ejecución con hora local ≥ 01, que es hacia las 01:41. A esa hora la cuota ya se ha reiniciado y SIAR Sync sigue parado. Si aun así no cabe, se aplaza sin quitar la consulta horaria. El momento del día no cambia lo que mide el barrido: revisiones de hoy−35 a hoy−3.
- **Consultas horarias.** No cambian. Las de la madrugada y la mañana (hasta las ~11:41) suelen entrar, y son las que deciden la lectura fijada de las 08:00. Desde que SIAR Sync agota la cuota hasta la medianoche, la sonda devuelve `cuota_reservada`, y esas horas quedan sin medir.
- **Qué afecta al análisis.** Las reglas no cambian, pero hay que leerlas con esto en mente:
  - **Las 12:00** quedan mal cubiertas. Si a las 11:41 el dato aún no estaba, suele no haber otra consulta hasta la madrugada siguiente. El día queda «sin determinar» y cuenta como «no», así que el % a las 12 está sesgado a la baja. Se informará junto con el número de días sin determinar, y no se usará para decidir.
  - **El mismo día d por la tarde** no se ve. Un dato publicado esa tarde aparece en la consulta de las 00:41 de d+1 y cuenta como disponible a esa hora. Esto no cambia la lectura de las 08:00.
  - **El cron de GitHub no es puntual.** La ejecución programada a las 12:41 del 01-12 salió a las 13:13. Las latencias son intervalos y se informan así.
- **SIAR Sync no se toca.** Josep prefiere no modificarlo. Si hiciera falta medir bien las 12:00 o la tarde, la alternativa sería que SIAR Sync parase con unos 1.000 registros libres. Queda anotada, no aplicada.

## Cambio del 01-12-2026 (noche): la sonda pasa al cron del servidor

El cron de GitHub Actions no es fiable: el 01-12-2026 hubo una sola ejecución programada (la de las 13:13) en todo el día, de las ~8 que tocaban desde entonces. Medir la latencia con precisión de horas exige consultas a su hora, así que la captura pasa a `tools/siar_latency_server.py`, lanzado por cron en el servidor de Josep, minuto 41. Lo decidió Josep ese mismo día, sin haber mirado ninguna latencia. No cambia ni la pregunta, ni las consultas, ni el análisis, ni la lectura fijada.

- **Credenciales.** Las de SIAR Sync, del mismo `.env`, leídas con `docker compose config --environment` (como hace SIAR Sync). Solo `SIAR_NIF` y `SIAR_PASSWORD`; nunca el `GITHUB_TOKEN` de SIAR Sync ni se imprime ningún valor.
- **Directorio de compose.** `docker compose` se ejecuta en la carpeta del `.env` (donde está el `docker-compose.yml` de SIAR Sync), como hace SIAR Sync. La primera ejecución del cron (01-12-2026, 22:41) falló por lanzarlo desde otro directorio; no se hizo ninguna consulta a SIAR.
- **Cliente SIAR.** El `siar_worker.py` de SIAR Sync V3, que es byte a byte el del commit fijado de Capitulo-1. Se comprueba el md5 en cada ejecución y, si no coincide, no se consulta.
- **Subida de datos.** `git push` por SSH con una **deploy key** propia de Capitulo-2 con permiso de escritura, no un token: solo sirve para ese repo y la clave privada no sale del servidor. El lanzador hace `pull --rebase` antes y después de capturar.
- **Cuota.** Sigue la prioridad a la sonda y el margen de 1.000 registros diarios que Josep dejó en SIAR Sync ese día. El barrido sigue en la madrugada.
- **Workflow de GitHub.** Solo con `workflow_dispatch` (manual) desde el 01-12-2026, tras la primera subida correcta del servidor (22:53, `cuota_reservada` porque ese día SIAR Sync ya había agotado la cuota), para que dos ejecuciones a la vez no choquen al subir los CSV.

Puesta en marcha en el servidor (la hace Josep). La parte pública de la clave (`.pub`) va a GitHub, en Capitulo-2 > Settings > Deploy keys, con «Allow write access»:

```bash
ssh-keygen -t ed25519 -N "" -C "siar-latencia-servidor" -f ~/.ssh/capitulo2_deploy
printf 'Host github-capitulo2\n  HostName github.com\n  User git\n  IdentityFile ~/.ssh/capitulo2_deploy\n  IdentitiesOnly yes\n' >> ~/.ssh/config
cat ~/.ssh/capitulo2_deploy.pub
git clone git@github-capitulo2:lependens/Capitulo-2.git ~/capitulo-2-sonda
python3 ~/capitulo-2-sonda/tools/siar_latency_server.py
( crontab -l; echo '41 * * * * /usr/bin/flock -n /tmp/siar-latencia.lock /usr/bin/python3 /home/josep/capitulo-2-sonda/tools/siar_latency_server.py >> /home/josep/siar-latencia.log 2>&1 # O1_SONDA' ) | crontab -
```

## Incidencia del 14-12-2026: contador por minuto congelado

- **Qué pasó.** La última ejecución correcta es la de las 16:41 (hora local) del 14-12. Desde entonces `Info/ACCESOS` de SIAR no baja el contador por minuto mientras no llega otra consulta de datos. Comprobado el 16-12 con tres lecturas en dos minutos: siempre 4 peticiones de 5 y 36 registros. El cliente de SIAR Sync espera a que baje, sin límite, así que la sonda se quedó colgada con el cerrojo cogido y el cron no pudo lanzar las siguientes. Tras unas 1.000 esperas caía con `RecursionError`, sin anotar nada en `estado.csv`.
- **Horas perdidas.** Desde las 17:41 del 14-12 hasta que se reinicie. No se recuperan. No se ha mirado ninguna latencia.
- **Arreglo.** Solo dentro de la sonda y de `siar_peninsula.py` (`espera_acotada`): si al cambiar de minuto los contadores son idénticos, se sigue; si cambian, se espera 5 minutos como mucho y la consulta queda como error. SIAR Sync y `siar_worker.py` no se tocan.
- **Qué no cambia.** La pregunta, las consultas, el análisis y la lectura fijada.

## Qué necesita Josep para activarlo

1. **Credenciales.** Crear en Capitulo-2 los secrets `SIAR_NIF` y `SIAR_PASSWORD`, los de la cuenta REGEUS que usa SIAR Sync. Sin ellos el workflow no consulta ni escribe nada.
2. **Acceso a Capitulo-1.** Si Capitulo-1 es privado, crear el secret `CAPITULO1_TOKEN`: un token de solo lectura de ese repo. Si es público, no hace falta.
