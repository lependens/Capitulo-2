#!/usr/bin/env bash
# Sube el commit de datos ya hecho a la rama, sin perderlo en silencio (fallo del 18 y 19-12-2026).
# Los CSV del 06.4 llevan merge=union en .gitattributes: si otro workflow anadio lineas, se conservan ambas.
# Si un rebase queda a medias se aborta antes de reintentar. Si no se consigue subir, sale con error.
#   subir_manifiesto.sh RAMA [ASSET]
set -u
RAMA="$1"; ASSET="${2:-}"
for i in 1 2 3 4 5; do
  if git pull --rebase origin "$RAMA" && git push origin "HEAD:$RAMA"; then exit 0; fi
  git rebase --abort 2>/dev/null || true
  sleep "${ESPERA:-15}"
done
echo "::error::no se ha podido subir el manifiesto${ASSET:+; el asset $ASSET queda huerfano en la release datos-06-4}"
exit 1
