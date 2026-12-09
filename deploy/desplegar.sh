#!/usr/bin/env bash
# Sube a Especia lo que ya está en un commit, desde el Mac, en un solo paso:
#   bash deploy/desplegar.sh
#
# 1. Revisa que todo esté guardado en un commit en la rama main (no hace commits por ti).
# 2. Corre las pruebas en el Mac.
# 3. Sube los commits a GitHub.
# 4. Actualiza el servidor (baja el código, vuelve a correr las pruebas y reinicia Especia).
# 5. Comprueba que el servidor quedó en la misma versión y que Especia responde.
#
# El .env del servidor no se toca: las llaves se cambian allá, como explica docs/despliegue/.
set -euo pipefail

SERVIDOR="${ESPECIA_SERVIDOR:-portfolio-vps}"
DOMINIO="${ESPECIA_DOMINIO:-https://especia.mariomora.tech}"
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
cd "$RAIZ"

paso() { printf '\n▶ %s\n' "$1"; }
alto() { printf '\n✋ %s\n' "$1" >&2; exit 1; }

paso "Revisando que todo esté en un commit"
rama="$(git rev-parse --abbrev-ref HEAD)"
[ "$rama" = "main" ] || alto "Estás en la rama «$rama». Especia se despliega desde main."
if [ -n "$(git status --porcelain)" ]; then
  git status --short
  alto "Hay cambios sin commit (arriba). Haz commit en VS Code (Control de código fuente) o descártalos, y vuelve a correr esto."
fi
git fetch -q origin main
[ -z "$(git log --oneline HEAD..origin/main)" ] || alto "GitHub tiene commits que tu Mac no tiene. Corre «git pull» y vuelve a intentarlo."

paso "Corriendo las pruebas en el Mac"
.venv/bin/python -m pytest -q -p no:cacheprovider || alto "Hay pruebas que fallan: no se subió nada."

paso "Subiendo a GitHub"
if [ -n "$(git log --oneline origin/main..HEAD)" ]; then
  git log --oneline origin/main..HEAD
  git push -q origin main
else
  echo "GitHub ya tenía esta versión."
fi

paso "Actualizando el servidor ($SERVIDOR)"
ssh "$SERVIDOR" "sudo bash /opt/especia/deploy/instalar.sh actualizar"

paso "Comprobando"
local_sha="$(git rev-parse --short HEAD)"
remoto_sha="$(ssh "$SERVIDOR" "sudo -u especia git -C /opt/especia rev-parse --short HEAD")"
[ "$local_sha" = "$remoto_sha" ] || alto "El servidor quedó en $remoto_sha y tu Mac está en $local_sha. Revisa los mensajes de arriba."
ssh "$SERVIDOR" "systemctl is-active --quiet especia" || alto "Especia no quedó corriendo en el servidor. Revisa: ssh $SERVIDOR 'sudo journalctl -u especia -n 50'"
codigo="$(curl -s -o /dev/null -w '%{http_code}' "$DOMINIO/privacidad.html")"
[ "$codigo" = "200" ] || alto "Especia no responde en $DOMINIO (código $codigo)."

printf '\n✅ Especia quedó en %s: %s\n' "$local_sha" "$(git log -1 --format=%s)"
