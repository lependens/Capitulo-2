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

## Fase 1b (todavía no)

El servidor aportará los datos SIAR de la semana para mostrarlos en las estaciones y, cuando lo decidan O1 y L25, la
media modelo + red cerca de ellas. Hará falta que suba un JSON pequeño al repo (escritura), que se decidirá entonces.
