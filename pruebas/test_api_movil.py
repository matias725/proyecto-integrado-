"""
EV4 · API de la app móvil (AM) y aprobación por la coordinación (AC).

Flujo de la demostración: el funcionario inicia sesión en la app, ve sus compromisos, sube la
fotografía de evidencia y lo marca realizado; la coordinación (o el delegado) revisa la foto y
aprueba o rechaza, desde la app o desde la web. Las reglas son las mismas que en la web.
"""

import hashlib
import json
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from api.models import MAX_ACTIVOS, TokenApp
from core.models import Auditoria
from cuentas.models import Usuario
from gestion import calculos
from gestion.models import Actividad, Evidencia, Periodo

from .test_matriz import HOY, BaseMatriz

JPG = b'\xff\xd8\xff\xe0\x00\x10JFIF\x00' + b'\x01' * 400
PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 200
PDF = b'%PDF-1.4\n' + b'0' * 200


def foto(nombre='terreno.jpg', contenido=JPG, tipo='image/jpeg'):
    return SimpleUploadedFile(nombre, contenido, tipo)


class BaseApi(BaseMatriz):

    def setUp(self):
        self.client.logout()

    def iniciar(self, usuario='ftest', clave=None, dispositivo='Android · prueba'):
        r = self.client.post('/api/v1/sesion/', json.dumps({'usuario': usuario, 'clave': clave or self.clave,
                                                             'dispositivo': dispositivo}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()['token']

    def get(self, ruta, token, **params):
        return self.client.get(ruta, params, HTTP_AUTHORIZATION=f'Bearer {token}')

    def post_json(self, ruta, token, datos):
        return self.client.post(ruta, json.dumps(datos), content_type='application/json',
                                HTTP_AUTHORIZATION=f'Bearer {token}')

    def subir(self, actividad, token, archivo=None, descripcion='Fotografía del trabajo terminado'):
        return self.client.post(f'/api/v1/compromisos/{actividad.pk}/evidencias/',
                                {'archivo': archivo or foto(), 'descripcion': descripcion},
                                HTTP_AUTHORIZATION=f'Bearer {token}')

    def compromiso(self, funcionario=None, **campos):
        valores = dict(estado=Actividad.EN_PROCESO, fecha_compromiso=HOY + timedelta(days=5),
                       titulo='Retiro de escombros en pasaje Los Olivos', validacion=Actividad.VALIDACION_PENDIENTE)
        valores.update(campos)
        return self.actividad(funcionario=funcionario, **valores)


# ---------------------------------------------------------------------------
# AM · Sesión de la app
# ---------------------------------------------------------------------------
class SesionApiTests(BaseApi):

    def test_indice_publico_y_cors(self):
        """AM-01 · /api/v1/ responde sin sesión (prueba de conexión) y las peticiones previas CORS reciben 204"""
        r = self.client.get('/api/v1/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['version'], 1)
        self.assertEqual(r['Access-Control-Allow-Origin'], '*')
        self.assertEqual(r['Cache-Control'], 'no-store')
        r = self.client.options('/api/v1/compromisos/')
        self.assertEqual(r.status_code, 204)
        self.assertIn('Authorization', r['Access-Control-Allow-Headers'])

    def test_inicio_de_sesion(self):
        """AM-02 · Inicio de sesión: entrega un token que vence; en la base queda solo su huella SHA-256; queda en la
        auditoría; el perfil no trae datos de vecinos"""
        r = self.client.post('/api/v1/sesion/', json.dumps({'usuario': 'ftest', 'clave': self.clave,
                                                             'dispositivo': 'Samsung A15'}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)
        datos = r.json()
        token = datos['token']
        self.assertTrue(token.startswith('sgr_'))
        self.assertEqual(datos['tipo'], 'Bearer')
        self.assertEqual(datos['usuario']['usuario'], 'ftest')
        self.assertEqual(datos['usuario']['delegaciones'], [{'codigo': 'DEL06', 'nombre': self.rural.nombre}])
        self.assertTrue(datos['usuario']['puede']['subir_evidencias'])
        self.assertFalse(datos['usuario']['puede']['aprobar'])
        registro = TokenApp.objects.get(usuario=self.nueva)
        self.assertEqual(registro.huella, hashlib.sha256(token.encode()).hexdigest())
        self.assertFalse(TokenApp.objects.filter(huella=token).exists())
        self.assertGreater(registro.vence, timezone.now() + timedelta(days=6))
        self.assertTrue(Auditoria.objects.filter(evento='ACCESO', usuario=self.nueva,
                                                 detalle='App móvil · Samsung A15').exists())
        # También con correo y con formulario en vez de JSON
        r = self.client.post('/api/v1/sesion', {'usuario': 'ftest@example.test', 'clave': self.clave})
        self.assertEqual(r.status_code, 200)

    def test_credenciales_y_bloqueo(self):
        """AM-03 · Mismo mensaje para usuario inexistente o clave errónea; 5 fallos bloquean la cuenta (423);
        una cuenta inactiva no entra (403)"""
        mal = lambda u: self.client.post('/api/v1/sesion/', json.dumps({'usuario': u, 'clave': 'Equivocada#1'}),  # noqa: E731
                                         content_type='application/json')
        r1, r2 = mal('ftest'), mal('nadie.existe')
        self.assertEqual((r1.status_code, r2.status_code), (401, 401))
        self.assertEqual(r1.json()['error'], r2.json()['error'])
        self.assertEqual(r1.json()['codigo'], 'credenciales')
        for _ in range(4):
            mal('ftest')
        r = self.client.post('/api/v1/sesion/', json.dumps({'usuario': 'ftest', 'clave': self.clave}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 423)
        self.assertEqual(r.json()['codigo'], 'bloqueada')
        r = self.client.post('/api/v1/sesion/', json.dumps({'usuario': 'dfuentes', 'clave': self.clave}),
                             content_type='application/json')
        self.assertEqual((r.status_code, r.json()['codigo']), (403, 'inactiva'))
        r = self.client.post('/api/v1/sesion/', json.dumps({'usuario': '', 'clave': ''}),
                             content_type='application/json')
        self.assertEqual((r.status_code, r.json()['codigo']), (400, 'campos'))

    def test_token_invalido_vencido_cerrado(self):
        """AM-04 · Sin token, con token inventado, vencido, cerrado o de una cuenta desactivada: 401"""
        self.assertEqual(self.client.get('/api/v1/yo/').status_code, 401)
        self.assertEqual(self.get('/api/v1/yo/', 'sgr_inventado').status_code, 401)
        token = self.iniciar()
        self.assertEqual(self.get('/api/v1/yo/', token).status_code, 200)
        # Cerrar sesión (DELETE) invalida el token
        r = self.client.delete('/api/v1/sesion/', HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(r.status_code, 204)
        r = self.get('/api/v1/yo/', token)
        self.assertEqual((r.status_code, r.json()['codigo']), (401, 'token_invalido'))
        # Vencido
        token = self.iniciar()
        TokenApp.objects.filter(usuario=self.nueva).update(vence=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self.get('/api/v1/yo/', token).status_code, 401)
        # Cuenta desactivada y cambio de contraseña
        token = self.iniciar()
        Usuario.objects.filter(pk=self.nueva.pk).update(is_active=False)
        self.assertEqual(self.get('/api/v1/yo/', token).status_code, 401)
        Usuario.objects.filter(pk=self.nueva.pk).update(is_active=True)
        self.assertEqual(self.get('/api/v1/yo/', token).status_code, 200)
        TokenApp.cerrar_de(self.nueva)
        self.assertEqual(self.get('/api/v1/yo/', token).status_code, 401)

    def test_cookie_web_no_sirve_en_la_api(self):
        """AM-05 · La sesión de la web (cookie) no autentica la API: sin token responde 401. Por eso la API no necesita
        token CSRF"""
        self.entrar('ftest')
        r = self.client.get('/api/v1/yo/')
        self.assertEqual(r.status_code, 401)
        r = self.client.post('/api/v1/compromisos/1/aprobacion/', json.dumps({'decision': 'aprobar'}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 401)

    def test_maximo_de_sesiones_abiertas(self):
        """AM-06 · Una cuenta tiene a lo más 5 sesiones de app abiertas: la sexta cierra la más antigua"""
        tokens = [self.iniciar(dispositivo=f'Teléfono {n}') for n in range(MAX_ACTIVOS + 1)]
        self.assertEqual(self.get('/api/v1/yo/', tokens[0]).status_code, 401)
        self.assertEqual(self.get('/api/v1/yo/', tokens[-1]).status_code, 200)
        self.assertEqual(TokenApp.objects.filter(usuario=self.nueva, revocado__isnull=True).count(), MAX_ACTIVOS)

    def test_limite_por_ip_y_cloudfront(self):
        """AM-07 · El inicio de sesión de la API cuenta para el límite por IP (429 en JSON). Detrás de CloudFront cada
        visitante tiene su propio conteo (CloudFront-Viewer-Address) y no el del borde compartido"""
        cuerpo = json.dumps({'usuario': 'nadie', 'clave': 'x'})
        with override_settings(SGR_IP_MAX_INTENTOS=3, SGR_DETRAS_DE_PROXY=True, SGR_CLOUDFRONT=True):
            borde = {'HTTP_X_FORWARDED_FOR': '203.0.113.9, 130.176.0.1', 'REMOTE_ADDR': '127.0.0.1'}
            for _ in range(3):
                self.client.post('/api/v1/sesion/', cuerpo, content_type='application/json',
                                 HTTP_CLOUDFRONT_VIEWER_ADDRESS='198.51.100.7:51234', **borde)
            r = self.client.post('/api/v1/sesion/', cuerpo, content_type='application/json',
                                 HTTP_CLOUDFRONT_VIEWER_ADDRESS='198.51.100.7:51240', **borde)
            self.assertEqual(r.status_code, 429)
            self.assertEqual(r.json()['codigo'], 'limite')
            # Otro visitante que llega por el mismo borde de CloudFront no queda bloqueado
            r = self.client.post('/api/v1/sesion/', cuerpo, content_type='application/json',
                                 HTTP_CLOUDFRONT_VIEWER_ADDRESS='192.0.2.44:40000', **borde)
            self.assertEqual(r.status_code, 401)

    def test_errores_de_forma(self):
        """AM-08 · JSON mal formado (400), método no permitido (405 con Allow) y dirección sin barra final"""
        r = self.client.post('/api/v1/sesion/', '{no es json', content_type='application/json')
        self.assertEqual((r.status_code, r.json()['codigo']), (400, 'json_invalido'))
        token = self.iniciar()
        r = self.client.post('/api/v1/yo/', HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(r.status_code, 405)
        self.assertEqual(r['Allow'], 'GET')
        self.assertEqual(self.get('/api/v1/yo', token).status_code, 200)


# ---------------------------------------------------------------------------
# AM · Compromisos, evidencias y aprobación
# ---------------------------------------------------------------------------
class CompromisosApiTests(BaseApi):

    def test_lista_con_alcance_filtros_y_orden(self):
        """AM-09 · El funcionario ve solo sus compromisos, el delegado los del equipo; filtros por estado, plazo y
        texto; primero los abiertos más urgentes; paginado; sin teléfonos ni nombres de vecinos"""
        urgente = self.compromiso(fecha_compromiso=HOY + timedelta(days=1), titulo='Poda de árbol en plaza')
        vencido = self.compromiso(fecha_compromiso=HOY - timedelta(days=3), titulo='Luminaria apagada')
        hecho = self.compromiso(estado=Actividad.REALIZADO, fecha_compromiso=HOY - timedelta(days=9),
                                titulo='Limpieza de canal')
        ajeno = self.compromiso(funcionario=self.usuario('bcastillo'), titulo='Compromiso de otro funcionario')
        self.actividad(titulo='Actividad sin compromiso')      # no es compromiso: no aparece
        token = self.iniciar()
        r = self.get('/api/v1/compromisos/', token)
        self.assertEqual(r.status_code, 200)
        ids = [c['id'] for c in r.json()['resultados']]
        self.assertEqual(ids, [vencido.pk, urgente.pk, hecho.pk])
        primero = r.json()['resultados'][0]
        self.assertTrue(primero['vencida'])
        self.assertEqual(primero['plazo']['clase'], 'vencido')
        self.assertNotIn('solicitante_telefono', json.dumps(r.json()))
        self.assertNotIn('Vecina', json.dumps(r.json()))
        self.assertEqual([c['id'] for c in self.get('/api/v1/compromisos/', token, plazo='vencidas')
                          .json()['resultados']], [vencido.pk])
        self.assertEqual([c['id'] for c in self.get('/api/v1/compromisos/', token, estado='REALIZADO')
                          .json()['resultados']], [hecho.pk])
        self.assertEqual([c['id'] for c in self.get('/api/v1/compromisos/', token, q='luminaria')
                          .json()['resultados']], [vencido.pk])
        pagina = self.get('/api/v1/compromisos/', token, por_pagina=10, pagina=1).json()
        self.assertEqual((pagina['total'], pagina['paginas'], pagina['por_pagina']), (3, 1, 10))
        # La delegada ve también el del otro funcionario
        token_delegada = self.iniciar('arojas')
        ids = [c['id'] for c in self.get('/api/v1/compromisos/', token_delegada, delegacion='DEL06',
                                         q='funcionario plaza', por_pagina=50).json()['resultados']]
        self.assertEqual(ids, [])          # todas las palabras deben estar
        ids = [c['id'] for c in self.get('/api/v1/compromisos/', token_delegada, delegacion='DEL06',
                                         q='otro funcionario').json()['resultados']]
        self.assertEqual(ids, [ajeno.pk])
        ids = [c['id'] for c in self.get('/api/v1/compromisos/', token_delegada, delegacion='DEL06',
                                         q='poda').json()['resultados']]
        self.assertEqual(ids, [urgente.pk])
        # Con mios=1 la delegada ve solo los suyos
        self.assertNotIn(ajeno.pk, [c['id'] for c in self.get('/api/v1/compromisos/', token_delegada, mios='1')
                                    .json()['resultados']])

    def test_detalle_y_alcance(self):
        """AM-10 · Ficha del compromiso con evidencias, historial y permisos; uno ajeno responde 404 y queda en la
        auditoría como acceso denegado"""
        propio = self.compromiso()
        ajeno = self.compromiso(funcionario=self.usuario('bcastillo'))
        token = self.iniciar()
        r = self.get(f'/api/v1/compromisos/{propio.pk}/', token)
        self.assertEqual(r.status_code, 200)
        ficha = r.json()
        self.assertEqual(ficha['folio'], propio.folio)
        self.assertEqual(ficha['evidencias'], [])
        self.assertTrue(ficha['permisos']['subir_evidencia'])
        self.assertFalse(ficha['permisos']['aprobar'])
        self.assertIn('REALIZADO', ficha['permisos']['estados_posibles'])
        self.assertNotIn('VENCIDO', ficha['permisos']['estados_posibles'])      # todavía está a tiempo
        r = self.get(f'/api/v1/compromisos/{ajeno.pk}/', token)
        self.assertEqual((r.status_code, r.json()['codigo']), (404, 'no_encontrado'))
        self.assertTrue(Auditoria.objects.filter(evento='ACCESO_DENEGADO', usuario=self.nueva,
                                                 detalle__contains='fuera de alcance').exists())
        self.assertEqual(self.get('/api/v1/compromisos/999999/', token).status_code, 404)

    def test_subir_evidencia(self):
        """AM-11 · El responsable sube la foto desde la app: se guarda con nombre aleatorio, queda en la auditoría y
        se puede ver con el token (la foto se muestra, no se descarga)"""
        a = self.compromiso()
        token = self.iniciar()
        r = self.subir(a, token)
        self.assertEqual(r.status_code, 201, r.content)
        datos = r.json()
        self.assertFalse(datos['volvio_a_revision'])
        self.assertEqual(datos['compromiso']['total_evidencias'], 1)
        evidencia = Evidencia.objects.get(actividad=a)
        self.assertEqual(evidencia.nombre_original, 'terreno.jpg')
        self.assertNotIn('terreno', evidencia.archivo.name)
        self.assertEqual(evidencia.descripcion, 'Fotografía del trabajo terminado')
        self.assertTrue(Auditoria.objects.filter(evento='ALTA', entidad='evidencias',
                                                 detalle__endswith='app móvil').exists())
        r = self.client.get(datos['evidencia']['url'].replace('http://testserver', ''),
                            HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'image/jpeg')
        self.assertIn('inline', r['Content-Disposition'])
        self.assertEqual(b''.join(r.streaming_content), JPG)
        # Sin token, la foto no se entrega
        self.assertEqual(self.client.get(f'/api/v1/evidencias/{evidencia.pk}/archivo/').status_code, 401)

    def test_evidencia_invalida(self):
        """AM-12 · Se rechaza otro formato, un contenido que no corresponde a la extensión, más de 2 MB, a quien no es
        el responsable y un período cerrado"""
        a = self.compromiso()
        token = self.iniciar()
        casos = [foto('virus.exe', b'MZ' + b'0' * 50, 'application/octet-stream'),
                 foto('falsa.png', b'esto no es una imagen', 'image/png'),
                 foto('grande.jpg', JPG + b'0' * (2 * 1024 * 1024), 'image/jpeg')]
        for archivo in casos:
            r = self.subir(a, token, archivo=archivo)
            self.assertEqual((r.status_code, r.json()['codigo']), (400, 'archivo_invalido'), archivo.name)
        self.assertFalse(Evidencia.objects.filter(actividad=a).exists())
        # La delegada ve el compromiso, pero la evidencia la sube el responsable
        r = self.subir(a, self.iniciar('arojas'))
        self.assertEqual((r.status_code, r.json()['codigo']), (403, 'no_responsable'))
        # Período cerrado
        Periodo.objects.filter(pk=self.periodo.pk).update(estado=Periodo.CERRADO)
        r = self.subir(a, token)
        self.assertEqual((r.status_code, r.json()['codigo']), (409, 'periodo_cerrado'))

    def test_coordinacion_aprueba(self):
        """AM-13 · La coordinación ve en su bandeja los compromisos con evidencia y los aprueba desde la app; queda quién
        y cuándo; una segunda decisión responde 409"""
        Actividad.objects.update(validacion=Actividad.VALIDADA)        # bandeja vacía al partir
        con_foto = self.compromiso(titulo='Reparación de escaño')
        sin_foto = self.compromiso(titulo='Señalética de pasaje')
        self.subir(con_foto, self.iniciar())
        token = self.iniciar('emunoz')
        bandeja = self.get('/api/v1/aprobaciones/', token, delegacion='DEL06').json()
        ids = [c['id'] for c in bandeja['resultados']]
        self.assertIn(con_foto.pk, ids)
        self.assertNotIn(sin_foto.pk, ids)
        self.assertIn(sin_foto.pk, [c['id'] for c in self.get('/api/v1/aprobaciones/', token, todas='1',
                                                             delegacion='DEL06').json()['resultados']])
        ficha = self.get(f'/api/v1/compromisos/{con_foto.pk}/', token).json()
        self.assertTrue(ficha['permisos']['aprobar'])
        self.assertTrue(ficha['evidencias'][0]['es_imagen'])
        r = self.post_json(f'/api/v1/compromisos/{con_foto.pk}/aprobacion/', token, {'decision': 'aprobar'})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['validacion'], Actividad.VALIDADA)
        con_foto.refresh_from_db()
        self.assertEqual((con_foto.validacion, con_foto.validada_por.nombre_usuario), (Actividad.VALIDADA, 'emunoz'))
        self.assertTrue(Auditoria.objects.filter(evento='MODIFICACION', entidad='validacion',
                                                 usuario__nombre_usuario='emunoz').exists())
        r = self.post_json(f'/api/v1/compromisos/{con_foto.pk}/aprobacion/', token, {'decision': 'rechazar',
                                                                                     'motivo': 'Cambio de opinión'})
        self.assertEqual((r.status_code, r.json()['codigo']), (409, 'ya_decidido'))
        self.assertEqual(self.get('/api/v1/resumen/', token).json()['por_aprobar'], 0)

    def test_rechazo_y_correccion(self):
        """AM-14 · Rechazo con motivo obligatorio; el funcionario sube una nueva foto y el compromiso vuelve a revisión
        marcado como corregido; después se aprueba"""
        a = self.compromiso()
        token_func = self.iniciar()
        self.subir(a, token_func)
        token = self.iniciar('arojas')
        r = self.post_json(f'/api/v1/compromisos/{a.pk}/aprobacion/', token, {'decision': 'rechazar'})
        self.assertEqual((r.status_code, r.json()['codigo']), (400, 'motivo'))
        r = self.post_json(f'/api/v1/compromisos/{a.pk}/aprobacion/', token,
                           {'decision': 'rechazar', 'motivo': 'La foto no muestra el pasaje despejado'})
        self.assertEqual(r.json()['validacion'], Actividad.RECHAZADA)
        self.assertEqual(self.get(f'/api/v1/compromisos/{a.pk}/', token_func).json()['motivo_rechazo'],
                         'La foto no muestra el pasaje despejado')
        r = self.subir(a, token_func, archivo=foto('pasaje-despejado.png', PNG, 'image/png'))
        self.assertTrue(r.json()['volvio_a_revision'])
        self.assertTrue(r.json()['compromiso']['corregida'])
        a.refresh_from_db()
        self.assertEqual((a.validacion, a.validada_por), (Actividad.VALIDACION_PENDIENTE, None))
        bandeja = self.get('/api/v1/aprobaciones/', token).json()['resultados']
        self.assertTrue(next(c for c in bandeja if c['id'] == a.pk)['corregida'])
        r = self.post_json(f'/api/v1/compromisos/{a.pk}/aprobacion/', token, {'decision': 'aprobar'})
        self.assertEqual(r.json()['validacion'], Actividad.VALIDADA)
        self.assertIsNone(r.json()['motivo_rechazo'])

    def test_nadie_aprueba_lo_propio_ni_sin_permiso(self):
        """AM-15 · La delegada no aprueba su propio compromiso (403); el funcionario no tiene la bandeja ni puede
        aprobar (403); período cerrado (409)"""
        propio = self.compromiso(funcionario=self.usuario('arojas'))
        token = self.iniciar('arojas')
        r = self.post_json(f'/api/v1/compromisos/{propio.pk}/aprobacion/', token, {'decision': 'aprobar'})
        self.assertEqual((r.status_code, r.json()['codigo']), (403, 'propio'))
        token_func = self.iniciar()
        self.assertEqual(self.get('/api/v1/aprobaciones/', token_func).status_code, 403)
        mio = self.compromiso()
        r = self.post_json(f'/api/v1/compromisos/{mio.pk}/aprobacion/', token_func, {'decision': 'aprobar'})
        self.assertEqual((r.status_code, r.json()['codigo']), (403, 'sin_permiso'))
        self.assertTrue(Auditoria.objects.filter(evento='ACCESO_DENEGADO', detalle='API · validacion.editar').exists())
        Periodo.objects.filter(pk=self.periodo.pk).update(estado=Periodo.CERRADO)
        r = self.post_json(f'/api/v1/compromisos/{mio.pk}/aprobacion/', token, {'decision': 'aprobar'})
        self.assertEqual((r.status_code, r.json()['codigo']), (409, 'periodo_cerrado'))

    def test_mover_compromiso_desde_la_app(self):
        """AM-16 · El responsable marca el compromiso realizado desde la app (historial y fecha de cierre); «Vencido»
        solo si la fecha pasó; la coordinación no mueve tarjetas"""
        a = self.compromiso()
        token = self.iniciar()
        r = self.post_json(f'/api/v1/compromisos/{a.pk}/estado/', token, {'estado': 'VENCIDO'})
        self.assertEqual((r.status_code, r.json()['codigo']), (400, 'estado'))
        r = self.post_json(f'/api/v1/compromisos/{a.pk}/estado/', token,
                           {'estado': 'realizado', 'observacion': 'Escombros retirados con la cuadrilla'})
        self.assertEqual(r.status_code, 200, r.content)
        a.refresh_from_db()
        self.assertEqual((a.estado, a.fecha_cierre), (Actividad.REALIZADO, HOY))
        self.assertEqual(a.historial.get().observacion, 'Escombros retirados con la cuadrilla')
        r = self.post_json(f'/api/v1/compromisos/{a.pk}/estado/', token, {'estado': 'REALIZADO'})
        self.assertEqual((r.status_code, r.json()['codigo']), (409, 'mismo_estado'))
        r = self.post_json(f'/api/v1/compromisos/{a.pk}/estado/', self.iniciar('emunoz'), {'estado': 'PENDIENTE'})
        self.assertEqual((r.status_code, r.json()['codigo']), (403, 'sin_permiso'))

    def test_resumen(self):
        """AM-17 · Resumen de la pantalla de inicio: conteo por estado, vencidas, sin evidencia y bandeja por aprobar
        (solo para quien aprueba)"""
        self.compromiso(estado=Actividad.PENDIENTE)
        vencido = self.compromiso(fecha_compromiso=HOY - timedelta(days=2))
        self.compromiso(estado=Actividad.REALIZADO)
        token = self.iniciar()
        self.subir(vencido, token)
        datos = self.get('/api/v1/resumen/', token).json()
        self.assertEqual(datos['compromisos']['total'], 3)
        self.assertEqual(datos['compromisos']['por_estado']['EN_PROCESO'], 1)
        self.assertEqual(datos['compromisos']['vencidas'], 1)
        self.assertEqual(datos['compromisos']['sin_evidencia'], 1)
        self.assertIsNone(datos['por_aprobar'])
        self.assertEqual(datos['periodo']['id'], self.periodo.pk)
        self.assertGreaterEqual(self.get('/api/v1/resumen/', self.iniciar('arojas')).json()['por_aprobar'], 1)

    def test_resumen_con_cumplimiento_como_el_tablero(self):
        """AM-18 · El resumen trae «Mi cumplimiento» con el mismo valor y color del tablero web, el mínimo, el tope y lo
        esperado al día; quien ve al equipo recibe además el «Resultado del equipo» (de una delegación con ?delegacion)"""
        for _ in range(4):
            self.actividad()                                    # atenciones realizadas que suman a su meta
        ficha = self.ficha()
        c = self.get('/api/v1/resumen/', self.iniciar()).json()['cumplimiento']
        self.assertEqual(c['porcentaje'], round(ficha['total'], 1))
        self.assertEqual(c['color'], ficha['color'])
        self.assertFalse(c['sin_metas'])
        self.assertEqual((c['minimo'], c['tope'], c['dias']),
                         (self.periodo.cumplimiento_minimo, self.periodo.tope_total, self.periodo.dias))
        self.assertGreater(c['esperado_al_dia'], 0)
        self.assertIsNone(c['equipo'])                         # el funcionario no ve al equipo
        # La delegada no tiene metas propias, pero ve el resultado de su equipo, igual que en la web
        token = self.iniciar('arojas')
        c = self.get('/api/v1/resumen/', token, delegacion='DEL06').json()['cumplimiento']
        self.assertTrue(c['sin_metas'])
        self.assertIsNone(c['porcentaje'])
        equipo_rural = list(Usuario.objects.filter(delegaciones=self.rural, is_active=True).select_related('cargo'))
        web = calculos.indicadores(self.periodo, equipo_rural)
        esperado = calculos.resultado_equipo(web['fichas'], web['esperado'], self.periodo)
        self.assertEqual(c['equipo']['promedio'], round(esperado['promedio'], 1))
        self.assertEqual(c['equipo']['integrantes'], esperado['integrantes'])
        self.assertEqual(c['equipo']['delegacion']['codigo'], 'DEL06')
        self.assertIsNone(self.get('/api/v1/resumen/', token).json()['cumplimiento']['equipo']['delegacion'])

    def test_puntaje_y_filtro_sin_foto(self):
        """AM-19 · Cada compromiso dice si suma puntaje (como la bandeja web) y la lista filtra «sin foto» (abiertos sin
        evidencia, el mismo conjunto que cuenta el resumen) o «con foto»"""
        sin_foto = self.compromiso(titulo='Poda de árboles en plaza Las Rojas')
        con_foto = self.compromiso(titulo='Reparación de luminaria en pasaje')
        self.compromiso(estado=Actividad.REALIZADO, titulo='Entrega de informe social')   # cerrado: no cuenta
        Actividad.objects.filter(pk=sin_foto.pk).update(puntua=False)
        token = self.iniciar()
        self.subir(con_foto, token)
        datos = self.get('/api/v1/compromisos/', token, evidencia='sin').json()
        self.assertEqual([c['id'] for c in datos['resultados']], [sin_foto.pk])
        self.assertIs(datos['resultados'][0]['puntua'], False)
        self.assertEqual(datos['total'], self.get('/api/v1/resumen/', token).json()['compromisos']['sin_evidencia'])
        datos = self.get('/api/v1/compromisos/', token, evidencia='con').json()
        self.assertEqual([c['id'] for c in datos['resultados']], [con_foto.pk])
        self.assertIs(self.get(f'/api/v1/compromisos/{con_foto.pk}/', token).json()['puntua'], True)
        self.assertEqual(self.get('/api/v1/compromisos/', token, evidencia='otra').json()['total'], 3)


# ---------------------------------------------------------------------------
# AC · Aprobación por la coordinación en la web
# ---------------------------------------------------------------------------
class AprobacionCoordinacionWebTests(BaseApi):

    def test_coordinacion_valida_en_la_web(self):
        """AC-01 · La coordinación (antes solo lectura) aprueba desde la bandeja web; la consulta sigue sin poder"""
        a = self.compromiso()
        self.entrar('emunoz')
        r = self.client.get(reverse('validacion'))
        self.assertTrue(r.context['puede_validar'])
        r = self.client.post(reverse('validar', args=[a.pk]), {'decision': Actividad.VALIDADA, 'volver': 'bandeja'})
        self.assertEqual(r.status_code, 302)
        a.refresh_from_db()
        self.assertEqual((a.validacion, a.validada_por.nombre_usuario), (Actividad.VALIDADA, 'emunoz'))
        self.entrar('lectura', delegacion='DEL01')
        self.assertEqual(self.client.post(reverse('validar', args=[a.pk]),
                                          {'decision': Actividad.VALIDADA}).status_code, 403)

    def test_bandeja_muestra_las_fotos(self):
        """AC-02 · La bandeja muestra la foto de cada evidencia; la vista previa sirve JPG/PNG en el navegador, manda a
        descargar los PDF y respeta el alcance"""
        Actividad.objects.update(validacion=Actividad.VALIDADA)        # bandeja con una sola actividad
        a = self.compromiso()
        imagen = Evidencia.objects.create(actividad=a, archivo=foto(), nombre_original='terreno.jpg',
                                          tipo_mime='image/jpeg', tamano=len(JPG), subida_por=self.nueva)
        documento = Evidencia.objects.create(actividad=a, archivo=foto('acta.pdf', PDF, 'application/pdf'),
                                             nombre_original='acta.pdf', tipo_mime='application/pdf',
                                             tamano=len(PDF), subida_por=self.nueva)
        self.entrar('emunoz')
        r = self.client.get(reverse('validacion'))
        self.assertContains(r, f'src="{reverse("evidencia_ver", args=[imagen.pk])}"')
        self.assertContains(r, f'href="{reverse("evidencia_descargar", args=[documento.pk])}"')
        r = self.client.get(reverse('evidencia_ver', args=[imagen.pk]))
        self.assertEqual((r.status_code, r['Content-Type']), (200, 'image/jpeg'))
        self.assertIn('inline', r['Content-Disposition'])
        r = self.client.get(reverse('evidencia_ver', args=[documento.pk]))
        self.assertRedirects(r, reverse('evidencia_descargar', args=[documento.pk]), fetch_redirect_response=False)
        self.entrar('jalvarez', delegacion='DEL01')
        self.assertEqual(self.client.get(reverse('evidencia_ver', args=[imagen.pk])).status_code, 403)

    def test_correccion_desde_la_web(self):
        """AC-03 · Una actividad rechazada vuelve a revisión cuando el responsable adjunta una nueva evidencia en la
        web; la ficha muestra qué se pidió corregir"""
        a = self.compromiso(validacion=Actividad.RECHAZADA, motivo_rechazo='Falta la foto del lugar')
        self.entrar('ftest')
        r = self.client.post(reverse('evidencia_subir', args=[a.pk]), {'archivo': foto()}, follow=True)
        self.assertIn('Evidencia adjuntada. La actividad volvió a revisión.', self.mensajes(r))
        a.refresh_from_db()
        self.assertEqual(a.validacion, Actividad.VALIDACION_PENDIENTE)
        self.assertContains(r, 'Corregida tras un rechazo · se pidió: Falta la foto del lugar')

    def test_coordinacion_no_mueve_y_periodo_cerrado(self):
        """AC-04 · La ficha no ofrece a la coordinación cambiar el estado del TUBO (no registra actividades) y en un
        período cerrado no se adjuntan evidencias desde la web"""
        a = self.compromiso()
        self.entrar('emunoz')
        r = self.client.get(reverse('actividad_ver', args=[a.pk]))
        self.assertIsNone(r.context['form_estado'])
        self.assertTrue(r.context['puede_validar'])
        Periodo.objects.filter(pk=self.periodo.pk).update(estado=Periodo.CERRADO)
        self.entrar('ftest')
        r = self.client.post(reverse('evidencia_subir', args=[a.pk]), {'archivo': foto()}, follow=True)
        self.assertIn('El período está cerrado: ya no se adjuntan evidencias.', self.mensajes(r))
        self.assertFalse(Evidencia.objects.filter(actividad=a).exists())

    def test_clave_demo_oculta_y_renovable(self):
        """AC-05 · En AWS la contraseña de las cuentas de demostración se define en el servidor: la pantalla de acceso
        puede ocultarla y el comando de inicialización la renueva (y cierra las sesiones de la app)"""
        from django.core.management import call_command

        from cuentas.inicial import CLAVE_DEMO
        with override_settings(SGR_CUENTAS_DEMO=True, SGR_CLAVE_DEMO_VISIBLE=False):
            r = self.client.get(reverse('acceso'))
            self.assertContains(r, 'la contraseña la entrega el equipo del proyecto')
            self.assertNotContains(r, CLAVE_DEMO)
            self.assertNotContains(r, 'data-clave-demo')      # los botones de las cuentas no completan la contraseña
        with override_settings(SGR_CUENTAS_DEMO=True, SGR_CLAVE_DEMO_VISIBLE=True, SGR_CLAVE_DEMO='Faro#Serena2026'):
            r = self.client.get(reverse('acceso'))
            self.assertContains(r, '<code>Faro#Serena2026</code>')
            self.assertContains(r, 'data-clave-demo="Faro#Serena2026"')
        # El script de la pantalla de acceso no trae ninguna contraseña fija (antes completaba la de desarrollo)
        from django.contrib.staticfiles import finders
        self.assertNotIn(CLAVE_DEMO, open(finders.find('js/sgr.js'), encoding='utf-8').read())
        token = self.iniciar('bcastillo')
        call_command('sgr_inicializar', '--renovar-claves-demo', '--clave', 'Faro#Serena2026', stdout=open('/dev/null', 'w'))
        self.assertEqual(self.get('/api/v1/yo/', token).status_code, 401)
        r = self.client.post('/api/v1/sesion/', json.dumps({'usuario': 'bcastillo', 'clave': CLAVE_DEMO}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 401)
        self.iniciar('bcastillo', clave='Faro#Serena2026')
