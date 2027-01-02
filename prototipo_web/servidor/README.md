# Servidor de casa (`iaserver`): respaldo del cálculo semanal

Opcional en la fase 1. Repite en casa el mismo cálculo del workflow `prototipo-web`, **solo si el de GitHub no ha
salido**, y deja el resultado en una carpeta local. Reglas:

- **Solo lectura y salida:** clona el repo público por HTTPS sin credenciales, no hace `push` y no escribe en GitHub.
- **Sin abrir puertos:** solo conexiones salientes (GitHub y Open-Meteo). No hay servidor web ni nada escuchando.
- **Cuota de Open-Meteo:** solo descarga si `ultimo.json` de GitHub no es de hoy, así que una semana normal no gasta nada.

## 1. Comprobaciones (pega la salida)

```bash
python3 --version
git --version
df -h ~ | tail -1
ss -tlnp 2>/dev/null | head -20      # puertos que ya escuchan; este respaldo no añade ninguno
```

## 2. Instalación (una vez)

```bash
mkdir -p ~/prototipo_web && cd ~/prototipo_web
git clone --depth 1 https://github.com/lependens/Capitulo-2.git repo
python3 -m venv venv
venv/bin/pip install --quiet scikit-learn==1.9.1 numpy==2.5.3 pandas==3.0.5 joblib==1.6.0
venv/bin/python -c "import sklearn; print(sklearn.__version__)"   # tiene que decir 1.9.1 (la del modelo)
```

## 3. Script de respaldo

Guardar como `~/prototipo_web/respaldo.sh` y `chmod +x ~/prototipo_web/respaldo.sh`:

```bash
#!/usr/bin/env bash
# Respaldo del calculo semanal del prototipo web. Solo lectura de GitHub, sin push, sin puertos.
set -euo pipefail
BASE=~/prototipo_web
cd "$BASE/repo"
git fetch --depth 1 origin main && git reset --hard origin/main      # copia local de solo lectura
HOY=$(TZ=Europe/Madrid date +%F)
if grep -q "\"fecha_calculo\":\"$HOY\"" prototipo_web/site/data/ultimo.json; then
  echo "$(date -u +%FT%TZ) GitHub ya tiene la semana de $HOY: nada que hacer"
  exit 0
fi
export PYTHONPATH=src
"$BASE/venv/bin/python" prototipo_web/semanal.py descargar
"$BASE/venv/bin/python" prototipo_web/semanal.py calcular
mkdir -p "$BASE/salida/$HOY"
cp -r prototipo_web/site "$BASE/salida/$HOY/site"
cp -r prototipo_web/datos/semanas "$BASE/salida/$HOY/semanas"
echo "$(date -u +%FT%TZ) respaldo hecho en $BASE/salida/$HOY"
```

El `git reset --hard` deja la copia local igual que GitHub en cada ejecución; lo calculado en casa queda en
`~/prototipo_web/salida/<fecha>/`, fuera del repo.

## 4. Prueba a mano (pega la salida)

```bash
~/prototipo_web/respaldo.sh
ls ~/prototipo_web/salida/ 2>/dev/null
```

## 5. Cron (lunes 07:30 hora local, dos horas después del workflow)

```bash
( crontab -l 2>/dev/null; echo '30 7 * * 1 TZ=Europe/Madrid $HOME/prototipo_web/respaldo.sh >> $HOME/prototipo_web/respaldo.log 2>&1' ) | crontab -
crontab -l
```

Si un lunes GitHub falla, la página se puede publicar a mano con lo de `salida/<fecha>/site` (copiando
`site/data/` en una rama y abriendo un PR), o relanzando el workflow (Actions → prototipo-web → Run workflow).

## Verdad del marcador cuando acabe O1 (no antes del 31-12-2026)

El marcador («¿Cómo acertamos?») y los datos SIAR de las estaciones en la página leen la `EtPMon` de la sonda O1
(`data/raw/siar_latencia/capturas/`), que ahora lanza cada hora en el minuto 41 el cron del servidor
(`tools/siar_latency_server.py`). Cuando O1 tenga sus 28 días y se apague, hace falta seguir con **una captura ligera
al día**. Es el mismo script, sin tocar nada, solo con otra frecuencia: cada ejecución pide `hoy−2..hoy` de las 9
estaciones (9 consultas) y, la primera del día, el barrido `hoy−35..hoy−3` (unos 300 registros), que recoge las
revisiones de SIAR. SIAR Sync no se modifica.

Comandos preparados (director, 16-12). **No ponerlos hasta que O1 tenga 28 días válidos:** el 31-12 a partir de las 12:00 como pronto, y más tarde si SIAR sigue caído (fila 4 de `ESTADO.md`). El servidor guarda
el repo en `/home/josep/capitulo-2-sonda` y la línea horaria de O1 lleva la marca `# O1_SONDA`. Lo único que cambia es
la frecuencia: el mismo script, el mismo bloqueo `flock` y las mismas credenciales.

```bash
timedatectl | grep "Time zone"                       # el cron va en UTC (visto el 22-12: 02:05 UTC = 03:05 en Madrid)
crontab -l > ~/crontab.antes-O1-$(date +%F)          # copia de seguridad
crontab -l | grep '# O1_SONDA$'                      # debe salir una sola línea, la horaria (minuto 41)
crontab -l | sed -E '/# O1_SONDA$/{s/^41 \* \* \* \*/41 8 * * */; s/# O1_SONDA$/# SIAR_DIARIA_BALEARES (antes O1_SONDA)/}' | crontab -
crontab -l                                           # comprobar: 41 8 * * * … siar_latency_server.py … # SIAR_DIARIA_BALEARES
```

Queda así (una captura al día a las 08:41 UTC, que son las 09:41 en Madrid en invierno y las 10:41 en verano, cuando SIAR ya tiene el día anterior; la primera del día hace también el
barrido de revisiones `hoy−35..hoy−3`). La línea de la península (`# SIAR_PENINSULA`, 02:05) no se toca y SIAR Sync
tampoco. Para volver atrás: `crontab ~/crontab.antes-O1-AAAA-MM-DD`.

Después, en el chat del prototipo: comprobar al día siguiente que `data/raw/siar_latencia/capturas/` tiene la captura
del día y que el marcador sigue leyendo la verdad.

## SIAR diario de Andalucía y Extremadura (península, 2026-12-12)

Para la IDW y el marcador de la península hace falta la ET0 de SIAR de las 126 estaciones (las de M\*, sin J01) cada día. Desde el 05.3 guarda también, solo por su lluvia, las otras 15 activas de las mismas provincias (J01 incluida), que SIAR ya devolvía. Lo hace `tools/siar_peninsula.py`, con el mismo cliente, las mismas credenciales y el mismo formato que la sonda O1. **SIAR Sync no se toca.**

- **Cuándo:** cada día a las 02:05 UTC (03:05 en Madrid en invierno, 04:05 en verano), antes de que SIAR Sync gaste la cuota (la agota hacia las 10–12 h). Se corta a los 34 minutos, para acabar antes del minuto 41 de O1. Tiene su propio bloqueo `flock`.
- **Qué pide:** por **provincia**, **una consulta por minuto** y 70 registros como máximo en cada una (la cuenta admite 100 por minuto y SIAR devuelve todas las estaciones de la provincia, no solo las del modelo). Primero los días `hoy−3..hoy−1` (10 consultas), luego la repesca de provincias y días sin ninguna fila (`hoy−12..hoy−4`) y al final el barrido de revisiones `hoy−35..hoy−4`, que toca a unas provincias distintas cada día de la semana. Lo que falla se repite una vez. Cada consulta queda en `consultas.csv` con su código HTTP.
- **Margen:** nunca pide si después quedarían menos de 1.000 registros (o 100 peticiones).
- **Salida:** `data/raw/siar_peninsula/capturas/AAAA-MM-DD.csv` y `estado.csv`, con commit y push como la sonda.

Instalado el 2026-12-12 desde Cockpit (repo del servidor: `/home/josep/capitulo-2-sonda`; prueba `--no-push`: «ok»,
369 registros de 123 estaciones, 10 peticiones, unos 5 minutos). La línea del cron:

```cron
5 2 * * * TZ=Europe/Madrid /usr/bin/flock -n /tmp/siar-peninsula.lock /usr/bin/python3 /home/josep/capitulo-2-sonda/tools/siar_peninsula.py >> /home/josep/siar-peninsula.log 2>&1 # SIAR_PENINSULA
```

## SIAR diario de Murcia y Castilla-La Mancha (instalado el 2026-12-31)

El mismo script con `--zona murcia_clm`: las 68 estaciones activas del estudio 07 (29 de Murcia y 39 de Castilla-La Mancha), en `data/raw/siar_murcia_clm/`. SIAR Sync, O1 y la captura de Andalucía y Extremadura no se tocan.

- **Cuándo:** a las 03:05 UTC, una hora después de la otra y antes del minuto 41 de O1. Bloqueo `flock` propio.
- **Cuánto:** 8 consultas diarias más el barrido, 13 o menos cada noche, y unos 770 registros como máximo. Murcia tiene 40 estaciones en SIAR: solo cabe un día por consulta y su barrido se reparte en siete noches. La primera noche recupera 12 días.
- **Comprobado el 31-12 (19:47 a 20:22):** SIAR acepta `MU`, `AB`, `CR`, `CU`, `GU` y `TO`: 36 consultas, todas HTTP 200, 1.216 registros. Primera noche del cron: 1-1 a las 04:05 de Madrid.

```bash
cd /home/josep/capitulo-2-sonda && git pull --rebase --autostash -q
/usr/bin/python3 tools/siar_peninsula.py --zona murcia_clm --no-push     # prueba, unos 30 minutos: lanzarla en el minuto 47
tail -40 data/raw/siar_murcia_clm/consultas.csv                          # todas con http 200 y filas > 0
crontab -l > ~/crontab.antes-murcia-clm-$(date +%F)
( crontab -l; echo '5 3 * * * TZ=Europe/Madrid /usr/bin/flock -n /tmp/siar-murcia-clm.lock /usr/bin/python3 /home/josep/capitulo-2-sonda/tools/siar_peninsula.py --zona murcia_clm >> /home/josep/siar-murcia-clm.log 2>&1 # SIAR_MURCIA_CLM' ) | crontab -
crontab -l
```

## SIAR diario de la C. Valenciana y Aragón (SIN instalar)

`--zona cv_aragon`: 99 estaciones, en `data/raw/siar_cv_aragon/`. **No se instala hasta que se decida encender alguna de las dos** ([`../ACTIVAR_CV_ARAGON.md`](../ACTIVAR_CV_ARAGON.md)) y con el permiso de Josep.

- **Cuándo:** propuesto a las 04:05 UTC, después de las otras dos. Bloqueo `flock` propio.
- **Cuánto:** de 9 a 20 consultas y unos 1.100 registros como máximo cada noche.
- **Sin comprobar:** que SIAR acepte `A`, `CS`, `V`, `HU`, `TE` y `Z`. Hacer antes la prueba.

```bash
/usr/bin/python3 tools/siar_peninsula.py --zona cv_aragon --no-push      # prueba: lanzarla en el minuto 47
tail -40 data/raw/siar_cv_aragon/consultas.csv                           # todas con http 200 y filas > 0
crontab -l > ~/crontab.antes-cv-aragon-$(date +%F)
( crontab -l; echo '5 4 * * * TZ=Europe/Madrid /usr/bin/flock -n /tmp/siar-cv-aragon.lock /usr/bin/python3 /home/josep/capitulo-2-sonda/tools/siar_peninsula.py --zona cv_aragon >> /home/josep/siar-cv-aragon.log 2>&1 # SIAR_CV_ARAGON' ) | crontab -
crontab -l
```

## Fase 1b (todavía no)

El servidor aportará los datos SIAR de la semana para mostrarlos en las estaciones y, cuando lo decidan O1 y L25, la
media modelo + red cerca de ellas. Hará falta que suba un JSON pequeño al repo (escritura), que se decidirá entonces.
