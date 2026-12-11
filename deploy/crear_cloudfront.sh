#!/usr/bin/env bash
# EV4 · ALTERNATIVA: crea (o encuentra) una distribución de Amazon CloudFront que entrega el SGR por HTTPS.
# No funciona en el AWS Academy Learner Lab: su rol no puede crear distribuciones (AccessDenied en
# CreateDistribution, comprobado el 10-12-2026). Allí se usa deploy/configurar_https.sh (Let's Encrypt).
# Con una cuenta AWS normal se ejecuta en CloudShell:  bash crear_cloudfront.sh [nombre-de-la-instancia]
#
#   Origen: la instancia EC2 por HTTP (puerto 80), con su nombre DNS público (IP elástica).
#   Comportamiento por defecto: sin caché, reenvía todos los encabezados (incluido Authorization para la API),
#   cookies y parámetros, más los encabezados de CloudFront (protocolo e IP del visitante). Redirige HTTP a HTTPS.
#   /static/*: con caché (los archivos llevan huella en el nombre).
# Certificado: el de *.cloudfront.net que entrega AWS (no requiere dominio propio).
set -euo pipefail

INSTANCIA="${1:-sgr-laserena-ev2}"
COMENTARIO="SGR La Serena - HTTPS"

existente="$(aws cloudfront list-distributions \
  --query "DistributionList.Items[?Comment=='${COMENTARIO}'].[Id,DomainName,Status]" --output text 2>/dev/null || true)"
if [ -n "$existente" ] && [ "$existente" != "None" ]; then
  echo "Ya existe: $existente"
  exit 0
fi

DNS="$(aws ec2 describe-instances --filters "Name=tag:Name,Values=${INSTANCIA}" "Name=instance-state-name,Values=running,stopped" \
  --query 'Reservations[0].Instances[0].PublicDnsName' --output text 2>/dev/null || true)"
if [ -z "$DNS" ] || [ "$DNS" = "None" ]; then
  echo "La instancia ${INSTANCIA} no tiene nombre DNS público (¿está detenida o sin IP elástica?)." >&2
  exit 1
fi

SIN_CACHE="$(aws cloudfront list-cache-policies --type managed \
  --query "CachePolicyList.Items[?CachePolicy.CachePolicyConfig.Name=='Managed-CachingDisabled'].CachePolicy.Id | [0]" --output text 2>/dev/null || true)"
CON_CACHE="$(aws cloudfront list-cache-policies --type managed \
  --query "CachePolicyList.Items[?CachePolicy.CachePolicyConfig.Name=='Managed-CachingOptimized'].CachePolicy.Id | [0]" --output text 2>/dev/null || true)"
TODO_VISOR="$(aws cloudfront list-origin-request-policies --type managed \
  --query "OriginRequestPolicyList.Items[?OriginRequestPolicy.OriginRequestPolicyConfig.Name=='Managed-AllViewerAndCloudFrontHeaders-2022-06'].OriginRequestPolicy.Id | [0]" --output text 2>/dev/null || true)"
# Si los nombres no se encuentran, se usan los identificadores documentados por AWS
[ "$SIN_CACHE" = "None" ] || [ -z "$SIN_CACHE" ] && SIN_CACHE=4135ea2d-6df8-44a3-9df3-4b5a84be39ad
[ "$CON_CACHE" = "None" ] || [ -z "$CON_CACHE" ] && CON_CACHE=658327ea-f89d-4fab-a63d-7e88639e58f6
[ "$TODO_VISOR" = "None" ] || [ -z "$TODO_VISOR" ] && TODO_VISOR=33f36d7e-f396-46d9-90e0-52428a34d9dc

cat > /tmp/sgr-cloudfront.json <<JSON
{
  "CallerReference": "sgr-laserena-$(date +%s)",
  "Comment": "${COMENTARIO}",
  "Enabled": true,
  "PriceClass": "PriceClass_100",
  "HttpVersion": "http2",
  "IsIPV6Enabled": true,
  "Origins": {"Quantity": 1, "Items": [{
    "Id": "ec2-sgr",
    "DomainName": "${DNS}",
    "CustomOriginConfig": {"HTTPPort": 80, "HTTPSPort": 443, "OriginProtocolPolicy": "http-only",
      "OriginSslProtocols": {"Quantity": 1, "Items": ["TLSv1.2"]},
      "OriginReadTimeout": 60, "OriginKeepaliveTimeout": 5}
  }]},
  "DefaultCacheBehavior": {
    "TargetOriginId": "ec2-sgr",
    "ViewerProtocolPolicy": "redirect-to-https",
    "AllowedMethods": {"Quantity": 7, "Items": ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"],
      "CachedMethods": {"Quantity": 2, "Items": ["GET", "HEAD"]}},
    "Compress": true,
    "CachePolicyId": "${SIN_CACHE}",
    "OriginRequestPolicyId": "${TODO_VISOR}"
  },
  "CacheBehaviors": {"Quantity": 1, "Items": [{
    "PathPattern": "/static/*",
    "TargetOriginId": "ec2-sgr",
    "ViewerProtocolPolicy": "redirect-to-https",
    "AllowedMethods": {"Quantity": 2, "Items": ["GET", "HEAD"],
      "CachedMethods": {"Quantity": 2, "Items": ["GET", "HEAD"]}},
    "Compress": true,
    "CachePolicyId": "${CON_CACHE}"
  }]},
  "ViewerCertificate": {"CloudFrontDefaultCertificate": true}
}
JSON

aws cloudfront create-distribution --distribution-config file:///tmp/sgr-cloudfront.json \
  --query 'Distribution.[Id,DomainName,Status]' --output text
echo "La distribución tarda unos minutos en quedar «Deployed»."
echo "Después, en la instancia: sudo bash /opt/sgr/app/deploy/configurar_cloudfront.sh <dominio>"
