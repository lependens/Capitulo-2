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

## Verdad del marcador cuando acabe O1 (~29 de diciembre)

El marcador («¿Cómo acertamos?») y los datos SIAR de las estaciones en la página leen la `EtPMon` de la sonda O1
(`data/raw/siar_latencia/capturas/`), que ahora lanza cada hora en el minuto 41 el cron del servidor
(`tools/siar_latency_server.py`). Cuando O1 tenga sus 28 días y se apague, hace falta seguir con **una captura ligera
al día**. Es el mismo script, sin tocar nada, solo con otra frecuencia: cada ejecución pide `hoy−2..hoy` de las 9
estaciones (9 consultas) y, la primera del día, el barrido `hoy−35..hoy−3` (unos 300 registros), que recoge las
revisiones de SIAR. SIAR Sync no se modifica.

Josep, al apagar O1:

```bash
crontab -l                                   # localiza la línea horaria de siar_latency_server.py (minuto 41)
crontab -e                                   # cámbiala por la diaria de abajo
```

```cron
# Verdad del marcador del prototipo web: una captura SIAR al día (09:41 hora local, cuando ya está el dato de ayer)
41 9 * * * TZ=Europe/Madrid cd $HOME/Capitulo-2 && /usr/bin/python3 tools/siar_latency_server.py >> $HOME/siar_diaria.log 2>&1
```

Ajusta la ruta del repo a la que use hoy el cron horario. Pega aquí la salida de `crontab -l` cuando esté.

## SIAR diario de Andalucía y Extremadura (península, 2026-12-12)

Para la IDW y el marcador de la península hace falta la ET0 de SIAR de las 126 estaciones (las de M\*, sin J01) cada día. Lo hace `tools/siar_peninsula.py`, con el mismo cliente, las mismas credenciales y el mismo formato que la sonda O1. **SIAR Sync no se toca.**

- **Cuándo:** cada día a las 02:30, antes de que SIAR Sync gaste la cuota (la agota hacia las 10–12 h).
- **Qué pide:** por **provincia** (10 peticiones; la cuenta admite 5 peticiones y 100 registros por minuto, compartidos con SIAR Sync), los días `hoy−3..hoy−1` de las 126 estaciones (~380 registros, unos 3 minutos). Los domingos, además, un barrido `hoy−35..hoy−4` (~4.000 registros) para las revisiones. Si no cabe, se aplaza.
- **Margen:** nunca pide si después quedarían menos de 1.000 registros (o 100 peticiones).
- **Salida:** `data/raw/siar_peninsula/capturas/AAAA-MM-DD.csv` y `estado.csv`, con commit y push como la sonda.

Josep, en el servidor (pega la salida):

```bash
cd ~/Capitulo-2 && git pull -q            # la ruta de tu copia del repo, la misma del cron de la sonda O1
python3 tools/siar_peninsula.py --no-push # prueba: no sube nada
tail -3 data/raw/siar_peninsula/estado.csv
wc -l data/raw/siar_peninsula/capturas/*.csv
git checkout -- data/raw/siar_peninsula 2>/dev/null; git clean -fdq data/raw/siar_peninsula   # deshace la prueba
```

Si sale `ok`, el cron:

```bash
( crontab -l; echo '30 2 * * * TZ=Europe/Madrid cd $HOME/Capitulo-2 && /usr/bin/python3 tools/siar_peninsula.py >> $HOME/siar_peninsula.log 2>&1' ) | crontab -
crontab -l
```

## Fase 1b (todavía no)

El servidor aportará los datos SIAR de la semana para mostrarlos en las estaciones y, cuando lo decidan O1 y L25, la
media modelo + red cerca de ellas. Hará falta que suba un JSON pequeño al repo (escritura), que se decidirá entonces.
