#!/usr/bin/env bash
# EV4 · ALTERNATIVA (no disponible en el Learner Lab, ver crear_cloudfront.sh; allí se usa configurar_https.sh).
# Deja la instancia lista para trabajar detrás de Amazon CloudFront (HTTPS).
# Uso (en la instancia, como root):  sudo bash /opt/sgr/app/deploy/configurar_cloudfront.sh dXXXXXXXXXXXX.cloudfront.net
#
# - Agrega el dominio a SGR_HOSTS y https://dominio a SGR_CSRF_ORIGENES en /opt/sgr/.env
# - Activa SGR_HTTPS=1 (cookies Secure, redirección a HTTPS y HSTS) y SGR_CLOUDFRONT=1 (IP real del visitante)
# - Instala la configuración de Nginx con el dominio y reinicia los servicios
# Es idempotente: se puede ejecutar de nuevo con el mismo dominio.
set -euo pipefail

DOMINIO="${1:-}"
if ! [[ "$DOMINIO" =~ ^[a-z0-9]+\.cloudfront\.net$ ]]; then
  echo "Indique el dominio de la distribución, por ejemplo: d1abcdefghijkl.cloudfront.net" >&2
  exit 1
fi
ENV=/opt/sgr/.env
APP=/opt/sgr/app
[ -f "$ENV" ] || { echo "No existe $ENV (¿instancia instalada con deploy/instalar_ec2.sh?)" >&2; exit 1; }
cp -p "$ENV" "$ENV.antes-cloudfront"

# Agrega un valor a una lista separada por comas sin repetirlo
agregar() {
  local clave="$1" valor="$2" actual
  actual="$(grep -E "^${clave}=" "$ENV" | tail -n1 | cut -d= -f2- || true)"
  if [ -z "$actual" ]; then
    echo "${clave}=${valor}" >> "$ENV"
  elif ! tr ',' '\n' <<< "$actual" | grep -qxF "$valor"; then
    sed -i "s|^${clave}=.*|${clave}=${actual},${valor}|" "$ENV"
  fi
}
fijar() {
  local clave="$1" valor="$2"
  if grep -qE "^${clave}=" "$ENV"; then sed -i "s|^${clave}=.*|${clave}=${valor}|" "$ENV"; else echo "${clave}=${valor}" >> "$ENV"; fi
}

agregar SGR_HOSTS "$DOMINIO"
agregar SGR_CSRF_ORIGENES "https://$DOMINIO"
fijar SGR_HTTPS 1
fijar SGR_CLOUDFRONT 1
fijar SGR_DOMINIO_PUBLICO "$DOMINIO"
grep -q '^SGR_HSTS_SEGUNDOS=' "$ENV" || echo 'SGR_HSTS_SEGUNDOS=3600' >> "$ENV"
chown sgr:sgr "$ENV" && chmod 600 "$ENV"

sed "s/__DOMINIO__/${DOMINIO}/g" "$APP/deploy/nginx-sgr-cloudfront.conf" > /etc/nginx/sites-available/sgr
ln -sf /etc/nginx/sites-available/sgr /etc/nginx/sites-enabled/sgr
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx
systemctl restart sgr

for _ in $(seq 1 20); do
  if curl -fsS http://127.0.0.1/salud/ >/dev/null 2>&1; then break; fi
  sleep 1
done
echo "Salud por la IP: $(curl -fsS http://127.0.0.1/salud/)"
echo "Redirección por la IP: $(curl -s -o /dev/null -w '%{http_code} -> %{redirect_url}' http://127.0.0.1/)"
echo "Como lo verá CloudFront: $(curl -s -o /dev/null -w '%{http_code}' -H "Host: $DOMINIO" \
      -H 'CloudFront-Forwarded-Proto: https' http://127.0.0.1/)"
echo "Listo: https://$DOMINIO/"
