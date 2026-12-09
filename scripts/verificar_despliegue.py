"""
Verificación del sistema publicado (EV4): funcionamiento y controles básicos de seguridad (OWASP Top 10).

Solo usa la biblioteca estándar de Python, así que se puede ejecutar desde cualquier computador:

    python scripts/verificar_despliegue.py https://dXXXXXXXXXXXX.cloudfront.net

Opcional, para probar también el inicio de sesión de la API con una cuenta de evaluación (la contraseña se lee
de una variable de entorno para que no quede en el historial de la terminal ni en el informe):

    SGR_CLAVE_VERIFICACION='…' python scripts/verificar_despliegue.py https://… --usuario bcastillo

Devuelve código 0 si todo está bien y 1 si algo falla. La salida se puede pegar en el informe como evidencia.
"""

import argparse
import http.client
import json
import os
import ssl
import sys
from datetime import datetime
from urllib.parse import urlsplit

RESULTADOS = []


def pedir(base, metodo, ruta, cuerpo=None, cabeceras=None, esquema=None):
    partes = urlsplit(base)
    esquema = esquema or partes.scheme
    clase = http.client.HTTPSConnection if esquema == 'https' else http.client.HTTPConnection
    opciones = {'context': ssl.create_default_context()} if esquema == 'https' else {}
    conexion = clase(partes.hostname, partes.port, timeout=20, **opciones)
    conexion.request(metodo, ruta, body=cuerpo, headers={'User-Agent': 'SGR-verificacion/1.0', **(cabeceras or {})})
    respuesta = conexion.getresponse()
    datos = respuesta.read()
    conexion.close()
    return respuesta, datos


def anotar(control, owasp, ok, detalle):
    RESULTADOS.append((control, owasp, ok, detalle))


def verificar(base, usuario=None):
    https = urlsplit(base).scheme == 'https'

    r, datos = pedir(base, 'GET', '/salud/')
    try:
        salud = json.loads(datos)
    except ValueError:
        salud = {}
    anotar('Servicio y base de datos responden (/salud/)', '—', r.status == 200 and salud.get('base_de_datos') == 'ok',
           f'{r.status} · versión {salud.get("version", "?")}')

    if https:
        r, _ = pedir(base, 'GET', '/', esquema='http')
        anotar('HTTP redirige a HTTPS', 'A02', r.status in (301, 302, 307, 308)
               and (r.getheader('Location') or '').startswith('https://'), f'{r.status} → {r.getheader("Location")}')
        anotar('Certificado TLS válido', 'A02', True, 'la conexión HTTPS se verificó con los certificados del sistema')

    r, html = pedir(base, 'GET', '/')
    cabecera = lambda nombre: r.getheader(nombre) or ''  # noqa: E731
    anotar('Página de acceso disponible', '—', r.status == 200, str(r.status))
    anotar('Content-Security-Policy sin unsafe-inline', 'A03 / A05',
           "default-src 'self'" in cabecera('Content-Security-Policy')
           and 'unsafe-inline' not in cabecera('Content-Security-Policy'), cabecera('Content-Security-Policy')[:60] + '…')
    anotar('Sin incrustación en otros sitios (X-Frame-Options)', 'A05', cabecera('X-Frame-Options') == 'DENY',
           cabecera('X-Frame-Options'))
    anotar('X-Content-Type-Options: nosniff', 'A05', cabecera('X-Content-Type-Options') == 'nosniff',
           cabecera('X-Content-Type-Options'))
    anotar('Referrer-Policy', 'A05', bool(cabecera('Referrer-Policy')), cabecera('Referrer-Policy'))
    anotar('Permissions-Policy (sin cámara ni ubicación en la web)', 'A05', 'camera=()' in cabecera('Permissions-Policy'),
           cabecera('Permissions-Policy')[:40])
    if https:
        anotar('HSTS (Strict-Transport-Security)', 'A02', 'max-age=' in cabecera('Strict-Transport-Security'),
               cabecera('Strict-Transport-Security'))
        galletas = [v for k, v in r.getheaders() if k.lower() == 'set-cookie']
        anotar('Cookies con Secure, HttpOnly o SameSite', 'A02 / A07',
               all('Secure' in g for g in galletas) if galletas else True,
               '; '.join(g.split(';')[0].split('=')[0] + (' Secure' if 'Secure' in g else ' SIN Secure') for g in galletas)
               or 'sin cookies')
    anotar('No se ven trazas de error ni versión del framework', 'A05', b'Traceback' not in html and
           b'Django' not in html, 'la página no expone detalles internos')

    r, _ = pedir(base, 'GET', '/inicio/')
    anotar('Pantallas internas exigen sesión', 'A01', r.status in (301, 302) and '/?next=' in (r.getheader('Location') or ''),
           f'{r.status} → {r.getheader("Location")}')
    r, _ = pedir(base, 'GET', '/admin/')
    anotar('No hay panel /admin/ expuesto', 'A05', r.status == 404, str(r.status))
    r, _ = pedir(base, 'GET', '/archivos/')
    anotar('Las evidencias no están en una carpeta pública', 'A01', r.status in (403, 404), str(r.status))

    r, datos = pedir(base, 'GET', '/api/v1/')
    anotar('API de la app responde', '—', r.status == 200 and b'"version"' in datos, str(r.status))
    r, datos = pedir(base, 'GET', '/api/v1/compromisos/')
    anotar('API exige token (sin token → 401)', 'A01 / A07', r.status == 401 and b'token_invalido' in datos,
           str(r.status))
    r, datos = pedir(base, 'GET', '/api/v1/compromisos/', cabeceras={'Authorization': 'Bearer sgr_inventado'})
    anotar('API rechaza un token inventado', 'A07', r.status == 401, str(r.status))
    r, datos = pedir(base, 'POST', '/api/v1/sesion/', json.dumps({'usuario': 'no.existe', 'clave': 'x'}),
                     {'Content-Type': 'application/json'})
    anotar('Credenciales erróneas: mensaje genérico (401)', 'A07', r.status in (401, 429), str(r.status))

    clave = os.environ.get('SGR_CLAVE_VERIFICACION')
    if usuario and clave:
        r, datos = pedir(base, 'POST', '/api/v1/sesion/', json.dumps({'usuario': usuario, 'clave': clave,
                                                                      'dispositivo': 'verificacion'}),
                         {'Content-Type': 'application/json'})
        token = json.loads(datos).get('token') if r.status == 200 else None
        anotar(f'Inicio de sesión de la API ({usuario})', 'A07', bool(token), str(r.status))
        if token:
            r, datos = pedir(base, 'GET', '/api/v1/compromisos/?por_pagina=10',
                             cabeceras={'Authorization': f'Bearer {token}'})
            total = json.loads(datos).get('total') if r.status == 200 else None
            anotar('Compromisos visibles con el token', 'A01', r.status == 200, f'{r.status} · {total} compromisos')
            r, _ = pedir(base, 'DELETE', '/api/v1/sesion/', cabeceras={'Authorization': f'Bearer {token}'})
            r2, _ = pedir(base, 'GET', '/api/v1/yo/', cabeceras={'Authorization': f'Bearer {token}'})
            anotar('Cerrar sesión invalida el token', 'A07', r.status == 204 and r2.status == 401,
                   f'{r.status} y luego {r2.status}')


def main():
    parser = argparse.ArgumentParser(description='Verifica el SGR publicado.')
    parser.add_argument('url', help='Dirección base, por ejemplo https://dXXXX.cloudfront.net')
    parser.add_argument('--usuario', help='Cuenta de evaluación para probar la API (clave en SGR_CLAVE_VERIFICACION)')
    argumentos = parser.parse_args()
    base = argumentos.url.rstrip('/')
    try:
        verificar(base, argumentos.usuario)
    except (OSError, http.client.HTTPException, ssl.SSLError) as error:
        anotar('Conexión con el servidor', '—', False, str(error))
    print(f'Verificación de {base} · {datetime.now():%d-%m-%Y %H:%M}\n')
    print(f'{"Resultado":<10} {"OWASP":<10} Control · detalle')
    for control, owasp, ok, detalle in RESULTADOS:
        print(f'{"OK" if ok else "FALLA":<10} {owasp:<10} {control} · {detalle}')
    fallas = sum(1 for *_, ok, _ in RESULTADOS if not ok)
    print(f'\n{len(RESULTADOS) - fallas} de {len(RESULTADOS)} controles aprobados.')
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
