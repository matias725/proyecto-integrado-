"""
Puerta de entrada de la API: método permitido, token, permiso y respuesta JSON uniforme.

- Solo acepta el token de la app (cabecera Authorization: Bearer). La cookie de sesión de la web no
  sirve aquí: por eso la API no necesita token CSRF (un sitio ajeno no puede agregar esa cabecera).
- Los errores siempre llegan como {"error": "mensaje para mostrar", "codigo": "clave"} con su código HTTP.
- CORS abierto solo en /api/: el token no viaja en cookies, así que otro origen no puede usarlo sin tenerlo.
"""

import json
from functools import wraps

from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from core.models import registrar

from .models import TokenApp

CORS = {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'Authorization, Content-Type, X-SGR-Token',
    'Access-Control-Allow-Methods': 'GET, POST, DELETE, OPTIONS',
    'Access-Control-Max-Age': '600',
}


def con_cabeceras(respuesta):
    for clave, valor in CORS.items():
        respuesta[clave] = valor
    respuesta['Cache-Control'] = 'no-store'
    return respuesta


def respuesta(datos, estado=200):
    return con_cabeceras(JsonResponse(datos, status=estado, json_dumps_params={'ensure_ascii': False}))


def error(mensaje, estado, codigo, **extra):
    return respuesta({'error': mensaje, 'codigo': codigo, **extra}, estado)


def sin_contenido():
    return con_cabeceras(HttpResponse(status=204))


def token_de(request):
    cabecera = request.META.get('HTTP_AUTHORIZATION', '')
    if cabecera[:7].lower() == 'bearer ':
        return cabecera[7:].strip()
    return request.META.get('HTTP_X_SGR_TOKEN', '').strip()


def cuerpo(request):
    """Datos enviados como JSON o como formulario (multipart para las fotos)."""
    if request.content_type == 'application/json':
        try:
            datos = json.loads(request.body or b'{}')
        except (ValueError, UnicodeDecodeError):
            return None
        return datos if isinstance(datos, dict) else None
    return request.POST


def preparar(request, registro):
    """Deja la petición como la ve el resto del sistema: usuario, sesión de la app y delegaciones autorizadas."""
    usuario = registro.usuario
    request.user = usuario
    request.token_app = registro
    request.delegaciones_autorizadas = list(usuario.delegaciones_autorizadas().order_by('codigo'))
    request.delegacion_activa = (request.delegaciones_autorizadas[0]
                                 if len(request.delegaciones_autorizadas) == 1 else None)
    ahora = timezone.now()
    if registro.usado is None or (ahora - registro.usado).total_seconds() > 300:
        TokenApp.objects.filter(pk=registro.pk).update(usado=ahora)


def api(*metodos, permiso=None, autenticada=True):
    """Decorador de las vistas de la API. permiso='modulo.accion', igual que en la web."""
    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if request.method == 'OPTIONS':
                return sin_contenido()
            if request.method not in metodos:
                r = error('Método no permitido en esta dirección.', 405, 'metodo')
                r['Allow'] = ', '.join(metodos)
                return r
            if autenticada:
                registro = TokenApp.vigente(token_de(request))
                if registro is None:
                    return error('Su sesión no es válida o ya venció. Vuelva a iniciar sesión.', 401,
                                 'token_invalido')
                preparar(request, registro)
                if permiso and not request.user.tiene_permiso(*permiso.split('.')):
                    registrar(request, 'ACCESO_DENEGADO', request.path[:60], detalle=f'API · {permiso}')
                    return error('Su perfil no tiene permiso para esta acción.', 403, 'sin_permiso')
            return vista(request, *args, **kwargs)
        return csrf_exempt(envoltura)
    return decorador
