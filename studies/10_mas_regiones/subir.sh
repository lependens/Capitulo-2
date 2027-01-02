#!/usr/bin/env bash
# Guarda en main lo que haya cambiado en data/ (lo usa estudio10_openmeteo.yml).   subir.sh "mensaje" [carpeta]
# El estudio 11 lo reutiliza con su carpeta como segundo argumento.
# Los CSV llevan merge=union: si otro workflow anadio lineas, se conservan. Si no se consigue subir, sale con error.
set -u
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add "${2:-studies/10_mas_regiones/data}"
if git diff --cached --quiet; then echo "nada nuevo"; exit 0; fi
git commit -m "$1" || exit 1
for i in 1 2 3 4 5; do
  if git pull --rebase origin main && git push origin HEAD:main; then exit 0; fi
  git rebase --abort 2>/dev/null || true
  sleep "${ESPERA:-15}"
done
echo "::error::no se ha podido subir a main: $1"
exit 1
