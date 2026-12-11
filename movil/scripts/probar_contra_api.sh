#!/usr/bin/env bash
# Pruebas de integración de la app contra la API real (Django) con una base nueva de demostración.
#
#   bash movil/scripts/probar_contra_api.sh            # desde la raíz del repositorio
#
# Usa el Python del proyecto (variable PYTHON, por defecto .venv/bin/python o python3), crea una base SQLite
# temporal con `sgr_inicializar --demo`, levanta `runserver` en el puerto 8765 y ejecuta
# `npm run test:integracion`. Al terminar apaga el servidor y borra la base temporal.
set -euo pipefail

MOVIL="$(cd "$(dirname "$0")/.." && pwd)"
RAIZ="$(cd "$MOVIL/.." && pwd)"
PUERTO="${PUERTO:-8765}"
if [[ -z "${PYTHON:-}" ]]; then
  if [[ -x "$RAIZ/.venv/bin/python" ]]; then PYTHON="$RAIZ/.venv/bin/python"; else PYTHON=python3; fi
fi
TEMPORAL="$(mktemp -d)"
# contraseña al azar para las cuentas ficticias de esta base temporal (no se guarda en ningún lado)
CLAVE="$("$PYTHON" -c 'import secrets; print(secrets.token_urlsafe(12))')"

export SGR_DEBUG=1
export SGR_DB_MOTOR=sqlite
export SGR_DB_NOMBRE="$TEMPORAL/sgr_pruebas_app.sqlite3"
export SGR_ARCHIVOS_DIR="$TEMPORAL/archivos"
export SGR_CACHE_DIR="$TEMPORAL/cache"
export SGR_CLAVE_DEMO="$CLAVE"
export SGR_IP_MAX_INTENTOS=200

cd "$RAIZ"
echo "› Base de demostración temporal en $TEMPORAL"
"$PYTHON" manage.py migrate -v0
"$PYTHON" manage.py sgr_inicializar --demo --clave "$CLAVE" >/dev/null

"$PYTHON" manage.py runserver "127.0.0.1:$PUERTO" --noreload >"$TEMPORAL/servidor.log" 2>&1 &
SERVIDOR=$!
trap 'kill $SERVIDOR 2>/dev/null || true; rm -rf "$TEMPORAL"' EXIT

for _ in $(seq 1 40); do
  curl -fs "http://127.0.0.1:$PUERTO/api/v1/" >/dev/null 2>&1 && break
  sleep 0.5
done
echo "› API local lista en http://127.0.0.1:$PUERTO/api/v1/"

cd "$MOVIL"
SGR_API_PRUEBAS="http://127.0.0.1:$PUERTO/api/v1" SGR_CLAVE_PRUEBAS="$CLAVE" npm run --silent test:integracion -- "$@"
