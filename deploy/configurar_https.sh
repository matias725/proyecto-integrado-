#!/usr/bin/env bash
# EV4 · HTTPS en la propia instancia con un certificado gratuito de Let's Encrypt (Nginx atiende el TLS).
#
# Uso (en la instancia, como root):
#   sudo bash /opt/sgr/app/deploy/configurar_https.sh 3.211.71.204     # IP elástica (Learner Lab, sin dominio)
#   sudo bash /opt/sgr/app/deploy/configurar_https.sh sgr.ejemplo.cl   # o un dominio propio
#
# Ejecutarlo implica aceptar el Acuerdo de Suscriptor de Let's Encrypt (https://letsencrypt.org/repository/).
# No se registra ningún correo. El certificado es gratuito.
#
# - Para una IP, Let's Encrypt entrega solo certificados de 6 días (perfil «shortlived»); para un dominio, de 90.
#   La renovación queda automática: sgr-certificado.timer revisa al encender la instancia y cada 4 horas, y
#   Nginx se recarga solo cuando llega un certificado nuevo.
# - Requiere los puertos 80 (validación de Let's Encrypt y redirección) y 443 abiertos en el grupo de seguridad.
# - Certbot 5.4 o superior (el de apt no emite certificados para una IP) se instala aparte, en /opt/certbot.
# Es idempotente: se puede ejecutar de nuevo; no pide otro certificado si el vigente no está por vencer.
set -euo pipefail

HOST="${1:-}"
if [[ "$HOST" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]; then
  IDENTIFICADOR=(--ip-address "$HOST" --preferred-profile shortlived)
elif [[ "$HOST" =~ ^([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$ ]]; then
  IDENTIFICADOR=(-d "$HOST")
else
  echo "Indique la IP elástica o el dominio, por ejemplo: 3.211.71.204" >&2
  exit 1
fi
ENV=/opt/sgr/.env
APP=/opt/sgr/app
WEBROOT=/var/www/certbot
CERTBOT=/opt/certbot/bin/certbot
CERT="/etc/letsencrypt/live/$HOST/fullchain.pem"
[ -f "$ENV" ] || { echo "No existe $ENV (¿instancia instalada con deploy/instalar_ec2.sh?)" >&2; exit 1; }

# 1. Certbot 5.4 o superior, en un entorno virtual propio
version_ok() { "$CERTBOT" --version 2>/dev/null | awk '{split($2, v, "."); exit !(v[1] > 5 || (v[1] == 5 && v[2] >= 4))}'; }
if ! version_ok; then
  python3 -m venv /opt/certbot
  /opt/certbot/bin/pip install --quiet --upgrade pip
  /opt/certbot/bin/pip install --quiet 'certbot>=5.4'
fi
echo "Certbot: $("$CERTBOT" --version 2>&1)"

# 2. Mientras no hay certificado, Nginx sigue sirviendo el sitio por HTTP y atiende la validación de Let's Encrypt
install -d -m 755 "$WEBROOT"
if [ ! -f "$CERT" ]; then
  cat > /etc/nginx/sites-available/sgr <<'NGINX'
# Provisoria (deploy/configurar_https.sh): el sitio por HTTP más la ruta de validación de Let's Encrypt
server {
    listen 80 default_server;
    server_name _;
    client_max_body_size 10M;

    location ^~ /.well-known/acme-challenge/ {
        root /var/www/certbot;
        default_type text/plain;
    }
    location /static/ {
        alias /opt/sgr/app/staticfiles/;
        expires 30d;
        access_log off;
    }
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }
}
NGINX
  ln -sf /etc/nginx/sites-available/sgr /etc/nginx/sites-enabled/sgr
  rm -f /etc/nginx/sites-enabled/default
  nginx -t
  systemctl reload nginx
fi

# 3. Certificado (no se pide otro si el vigente no está por vencer)
"$CERTBOT" certonly --webroot --webroot-path "$WEBROOT" "${IDENTIFICADOR[@]}" --cert-name "$HOST" \
  --agree-tos --register-unsafely-without-email --non-interactive --keep-until-expiring \
  --deploy-hook 'systemctl reload nginx'

# 4. Nginx con HTTPS
sed "s/__HOST__/${HOST}/g" "$APP/deploy/nginx-sgr-https.conf" > /etc/nginx/sites-available/sgr
ln -sf /etc/nginx/sites-available/sgr /etc/nginx/sites-enabled/sgr
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

# 5. Renovación automática: al encender la instancia (el Learner Lab la apaga entre sesiones) y cada 4 horas
cat > /etc/systemd/system/sgr-certificado.service <<UNIT
[Unit]
Description=SGR La Serena: renueva el certificado HTTPS de Let's Encrypt si corresponde
After=network-online.target nginx.service
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=$CERTBOT renew --quiet --no-random-sleep-on-renew
UNIT
cat > /etc/systemd/system/sgr-certificado.timer <<'UNIT'
[Unit]
Description=SGR La Serena: revisa el certificado HTTPS al encender la instancia y cada 4 horas

[Timer]
OnBootSec=1min
OnUnitActiveSec=4h

[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now sgr-certificado.timer

# 6. Django: cookies Secure, redirección a HTTPS, HSTS y el origen https para CSRF
[ -f "$ENV.antes-https" ] || cp -p "$ENV" "$ENV.antes-https"
agregar() {          # agrega un valor a una lista separada por comas sin repetirlo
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
agregar SGR_HOSTS "$HOST"
agregar SGR_HOSTS localhost
agregar SGR_CSRF_ORIGENES "https://$HOST"
fijar SGR_HTTPS 1
fijar SGR_CLOUDFRONT 0
grep -q '^SGR_HSTS_SEGUNDOS=' "$ENV" || echo 'SGR_HSTS_SEGUNDOS=3600' >> "$ENV"
chown sgr:sgr "$ENV" && chmod 600 "$ENV"
systemctl restart sgr

# 7. Comprobación desde la propia instancia, verificando el certificado como lo hará un navegador
for _ in $(seq 1 20); do
  curl -fsS --connect-to "$HOST:443:127.0.0.1:443" "https://$HOST/salud/" >/dev/null 2>&1 && break
  sleep 1
done
echo "Salud por HTTPS: $(curl -fsS --connect-to "$HOST:443:127.0.0.1:443" "https://$HOST/salud/")"
echo "HTTP redirige a: $(curl -s -o /dev/null -w '%{http_code} -> %{redirect_url}' http://127.0.0.1/)"
echo "Certificado: $(openssl x509 -in "$CERT" -noout -ext subjectAltName -enddate | tr -s '\n ' ' ')"
echo "Renovación automática: $(systemctl is-enabled sgr-certificado.timer) · $(systemctl is-active sgr-certificado.timer)"
echo "Listo: https://$HOST/"
