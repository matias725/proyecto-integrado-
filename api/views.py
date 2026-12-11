"""
API REST para la app móvil del SGR (EV4).

Pensada para el flujo de la demostración: el funcionario ve sus compromisos, sube la fotografía de
evidencia desde el teléfono y lo marca realizado; el coordinador (o el delegado) revisa la foto y aprueba
o rechaza. Todas las reglas son las mismas de la web (gestion/servicios.py): alcance por delegación,
nadie aprueba lo propio, archivos validados por contenido, período cerrado de solo lectura, auditoría.

La referencia para quien programa la app está en docs/movil/notas_app_movil.md.
"""

from datetime import timedelta
from functools import reduce
from operator import or_

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Case, Count, IntegerField, Q, Value, When
from django.http import FileResponse
from django.utils import timezone

from core.models import registrar
from cuentas.forms import AccesoForm
from cuentas.models import Usuario
from gestion import calculos
from gestion.forms import EvidenciaForm, ValidacionForm
from gestion.models import Actividad, Evidencia, Periodo
from gestion.reglas import hoy
from gestion.servicios import (adjuntar_evidencia, cambiar_estado, decidir_validacion, puede_mover,
                               puede_subir_evidencia, puede_validar, ve_equipo)

from . import serializacion as s
from .autenticacion import api, cuerpo, error, preparar, respuesta, sin_contenido, token_de
from .models import TokenApp

POR_PAGINA = (10, 20, 50)
DECISIONES = {'aprobar': Actividad.VALIDADA, 'rechazar': Actividad.RECHAZADA,
              Actividad.VALIDADA: Actividad.VALIDADA, Actividad.RECHAZADA: Actividad.RECHAZADA}
BUSQUEDA = ('titulo', 'descripcion', 'territorio', 'area_apoyo', 'organizacion__nombre')


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def _compromisos_visibles(request):
    """Compromisos (solicitudes del TUBO con fecha de compromiso) de las delegaciones autorizadas.
    El funcionario ve los suyos; el delegado y la coordinación, los de todo el equipo."""
    consulta = Actividad.objects.filter(delegacion__in=request.delegaciones_autorizadas,
                                        fecha_compromiso__isnull=False)
    if not ve_equipo(request.user):
        consulta = consulta.filter(funcionario=request.user)
    return consulta.select_related('funcionario', 'item', 'organizacion', 'periodo', 'sector', 'delegacion',
                                   'validada_por')


def _obtener(request, pk):
    """(compromiso, None) o (None, respuesta de error). Fuera de alcance responde 404, como si no existiera."""
    actividad = _compromisos_visibles(request).filter(pk=pk).first()
    if actividad is None:
        if Actividad.objects.filter(pk=pk).exists():
            registrar(request, 'ACCESO_DENEGADO', request.path[:60], detalle=f'API · compromiso {pk} fuera de alcance')
        return None, error('El compromiso no existe o no está a su alcance.', 404, 'no_encontrado')
    request.delegacion_activa = actividad.delegacion          # la auditoría registra la delegación correcta
    return actividad, None


def _paginar(request, consulta, serializar):
    por_pagina = request.GET.get('por_pagina', '')
    por_pagina = int(por_pagina) if por_pagina.isdigit() and int(por_pagina) in POR_PAGINA else 20
    pagina = Paginator(consulta, por_pagina).get_page(request.GET.get('pagina'))
    return {
        'total': pagina.paginator.count,
        'pagina': pagina.number,
        'paginas': pagina.paginator.num_pages,
        'por_pagina': por_pagina,
        'resultados': [serializar(a) for a in pagina.object_list],
    }


def _periodo(request):
    """Período pedido (?periodo=ID) o el vigente."""
    elegido = request.GET.get('periodo', '')
    if elegido.isdigit():
        return Periodo.objects.filter(pk=int(elegido)).first()
    return calculos.periodo_vigente()


def _errores(form):
    return {campo: [str(e) for e in errores] for campo, errores in form.errors.items()}


# ---------------------------------------------------------------------------
# Información pública y sesión
# ---------------------------------------------------------------------------
@api('GET', autenticada=False)
def indice(request):
    """Prueba de conexión desde la app: no requiere sesión ni entrega datos."""
    return respuesta({'api': 'SGR · Municipalidad de La Serena', 'version': 1, 'sistema': settings.SGR_VERSION,
                      'documentacion': 'docs/movil/notas_app_movil.md'})


@api('POST', 'DELETE', autenticada=False)
def sesion(request):
    """POST: inicia sesión con usuario (o correo) y contraseña. DELETE: cierra la sesión de este dispositivo."""
    if request.method == 'DELETE':
        registro = TokenApp.vigente(token_de(request))
        if registro is None:
            return error('Su sesión no es válida o ya venció.', 401, 'token_invalido')
        preparar(request, registro)
        TokenApp.objects.filter(pk=registro.pk).update(revocado=timezone.now())
        registrar(request, 'SALIDA', 'sesión', registro.usuario_id, 'App móvil')
        return sin_contenido()

    datos = cuerpo(request)
    if datos is None:
        return error('El cuerpo de la petición no es un JSON válido.', 400, 'json_invalido')
    form = AccesoForm(request, {'identificador': str(datos.get('usuario') or datos.get('identificador') or ''),
                                'clave': str(datos.get('clave') or '')})
    if not form.is_valid():
        if form.non_field_errors():
            falla = form.errors.as_data()['__all__'][0]
            estado = {'bloqueada': 423, 'inactiva': 403}.get(falla.code, 401)
            return error(falla.messages[0], estado, falla.code or 'credenciales')
        return error('Ingrese su usuario y su contraseña.', 400, 'campos', campos=_errores(form))
    usuario = form.usuario
    usuario.limpiar_fallos()
    token, registro = TokenApp.emitir(usuario, ' '.join(str(datos.get('dispositivo') or '').split()))
    request.user = usuario
    registrar(request, 'ACCESO', 'sesión', usuario.pk,
              f'App móvil · {registro.dispositivo or "dispositivo sin nombre"}', usuario=usuario)
    return respuesta({'token': token, 'tipo': 'Bearer', 'vence': registro.vence.isoformat(),
                      'usuario': s.usuario(usuario)})


@api('GET')
def yo(request):
    return respuesta({'usuario': s.usuario(request.user), 'periodo': s.periodo(calculos.periodo_vigente()),
                      'sesion_vence': request.token_app.vence.isoformat()})


@api('GET', permiso='agenda.ver')
def resumen(request):
    """Números para la pantalla de inicio de la app."""
    periodo = _periodo(request)
    base = _compromisos_visibles(request).filter(periodo=periodo) if periodo else Actividad.objects.none()
    por_estado = {f['estado']: f['n'] for f in base.order_by().values('estado').annotate(n=Count('id'))}
    datos = {
        'periodo': s.periodo(periodo),
        'compromisos': {
            'total': base.count(),
            'por_estado': {codigo: por_estado.get(codigo, 0) for codigo, _ in Actividad.ESTADOS},
            'vencidas': base.filter(Actividad.filtro_vencidas()).count(),
            'sin_evidencia': base.exclude(estado=Actividad.REALIZADO).filter(evidencias__isnull=True).count(),
            'rechazadas': base.filter(validacion=Actividad.RECHAZADA).count(),
        },
        'por_aprobar': None,
        'cumplimiento': _cumplimiento(request, periodo) if periodo else None,
    }
    if request.user.tiene_permiso('validacion', 'editar'):
        datos['por_aprobar'] = _pendientes(request, periodo, con_evidencia=True).count()
    return respuesta(datos)


def _cumplimiento(request, periodo):
    """Lo mismo que muestra el tablero de la web: «Mi cumplimiento» y, para quien ve al equipo, «Resultado del
    equipo» (de sus delegaciones, o de la elegida con ?delegacion=CODIGO), con lo esperado al día."""
    propia = calculos.indicadores(periodo, [request.user])
    ficha = propia['fichas'][0] if propia['fichas'] else None
    sin_metas = ficha is None or ficha['sin_metas']
    datos = {
        'porcentaje': None if sin_metas else round(ficha['total'], 1),
        'color': 'neutro' if sin_metas else ficha['color'],
        'sin_metas': sin_metas,
        'bajo_minimo': False if sin_metas else ficha['bajo_minimo'],
        'minimo': periodo.cumplimiento_minimo,
        'tope': periodo.tope_total,
        'esperado_al_dia': round(propia['esperado'], 1),
        'dia': propia['dias_transcurridos'],
        'dias': periodo.dias,
        'equipo': None,
    }
    if ve_equipo(request.user):
        delegaciones = request.delegaciones_autorizadas
        codigo = request.GET.get('delegacion', '').upper()
        if codigo:
            delegaciones = [d for d in delegaciones if d.codigo == codigo]
        integrantes = list(Usuario.objects.filter(delegaciones__in=delegaciones, is_active=True)
                           .select_related('cargo').distinct())
        resultado = calculos.indicadores(periodo, integrantes)
        equipo = calculos.resultado_equipo(resultado['fichas'], resultado['esperado'], periodo)
        if equipo:
            datos['equipo'] = {
                'promedio': round(equipo['promedio'], 1), 'color': equipo['color'],
                'integrantes': equipo['integrantes'], 'bajo_minimo': equipo['bajo_minimo'],
                'delegacion': s.delegacion(delegaciones[0]) if len(delegaciones) == 1 else None,
            }
    return datos


# ---------------------------------------------------------------------------
# Compromisos
# ---------------------------------------------------------------------------
@api('GET', permiso='agenda.ver')
def compromisos(request):
    """
    Lista paginada. Filtros: estado, validacion, plazo (vencidas | semana), q (texto o folio),
    delegacion (código), mios=1 (solo los propios), evidencia (sin: abiertos sin foto, el mismo conjunto que
    cuenta «sin_evidencia» del resumen | con: con al menos una), periodo (id; por defecto el vigente), pagina,
    por_pagina.
    Primero los abiertos más urgentes; al final los realizados.
    """
    periodo = _periodo(request)
    consulta = _compromisos_visibles(request).filter(periodo=periodo) if periodo else Actividad.objects.none()
    estado = request.GET.get('estado', '')
    if estado in dict(Actividad.ESTADOS):
        consulta = consulta.filter(estado=estado)
    validacion = request.GET.get('validacion', '')
    if validacion in dict(Actividad.VALIDACIONES):
        consulta = consulta.filter(validacion=validacion)
    plazo, dia = request.GET.get('plazo', ''), hoy()
    if plazo == 'vencidas':
        consulta = consulta.filter(Actividad.filtro_vencidas(dia))
    elif plazo == 'semana':
        consulta = consulta.exclude(estado__in=[Actividad.REALIZADO, Actividad.VENCIDO]).filter(
            fecha_compromiso__gte=dia, fecha_compromiso__lte=dia + timedelta(days=7))
    codigo = request.GET.get('delegacion', '').upper()
    if codigo:
        consulta = consulta.filter(delegacion__codigo=codigo)
    if request.GET.get('mios') == '1':
        consulta = consulta.filter(funcionario=request.user)
    for palabra in request.GET.get('q', '').split()[:5]:
        condicion = reduce(or_, (Q(**{f'{c}__icontains': palabra}) for c in BUSQUEDA))
        numero = palabra.upper().split('-')[-1]
        if numero.isdigit():
            condicion |= Q(pk=int(numero))
        consulta = consulta.filter(condicion)
    consulta = consulta.annotate(
        total_evidencias=Count('evidencias'),
        cerrada=Case(When(estado=Actividad.REALIZADO, then=Value(1)), default=Value(0), output_field=IntegerField()),
    ).order_by('cerrada', 'fecha_compromiso', 'id')
    evidencia = request.GET.get('evidencia', '')
    if evidencia == 'sin':
        consulta = consulta.exclude(estado=Actividad.REALIZADO).filter(total_evidencias=0)
    elif evidencia == 'con':
        consulta = consulta.filter(total_evidencias__gt=0)
    datos = _paginar(request, consulta, lambda a: s.compromiso(request, a))
    datos['periodo'] = s.periodo(periodo)
    return respuesta(datos)


@api('GET', permiso='agenda.ver')
def compromiso(request, pk):
    actividad, falla = _obtener(request, int(pk))
    if falla:
        return falla
    return respuesta(s.compromiso_detalle(request, actividad))


@api('POST', permiso='evidencias.crear')
def compromiso_evidencias(request, pk):
    """Sube una fotografía (JPG o PNG) o un PDF de hasta 2 MB como evidencia. Multipart: archivo, descripcion."""
    actividad, falla = _obtener(request, int(pk))
    if falla:
        return falla
    if not puede_subir_evidencia(request.user, actividad):
        registrar(request, 'ACCESO_DENEGADO', request.path[:60], detalle=f'API · evidencia para compromiso {pk} ajeno')
        return error('Solo el responsable del compromiso puede adjuntar evidencias.', 403, 'no_responsable')
    if not actividad.periodo.abierto:
        return error('El período está cerrado: ya no se adjuntan evidencias.', 409, 'periodo_cerrado')
    form = EvidenciaForm(request.POST, request.FILES)
    if not form.is_valid():
        campos = _errores(form)
        primero = next(iter(campos.values()))[0] if campos else 'Revise el archivo.'
        return error(primero, 400, 'archivo_invalido', campos=campos)
    evidencia, volvio = adjuntar_evidencia(request, actividad, form.cleaned_data['archivo'], form.tipo_mime,
                                           ' '.join(form.cleaned_data['descripcion'].split()), origen='app')
    actividad.refresh_from_db()
    return respuesta({
        'evidencia': s.evidencia(request, evidencia),
        'volvio_a_revision': volvio,
        'compromiso': s.compromiso(request, actividad, total_evidencias=actividad.evidencias.count()),
        'mensaje': ('Evidencia adjuntada. El compromiso volvió a revisión.' if volvio
                    else 'Evidencia adjuntada.'),
    }, 201)


@api('POST', permiso='validacion.editar')
def compromiso_aprobacion(request, pk):
    """Aprueba o rechaza el compromiso con sus evidencias. JSON: {"decision": "aprobar"|"rechazar", "motivo": "…"}."""
    actividad, falla = _obtener(request, int(pk))
    if falla:
        return falla
    if not puede_validar(request.user, actividad):
        registrar(request, 'ACCESO_DENEGADO', request.path[:60], detalle=f'API · aprobar compromiso propio {pk}')
        return error('Nadie aprueba sus propios compromisos.', 403, 'propio')
    if not actividad.periodo.abierto:
        return error('El período está cerrado.', 409, 'periodo_cerrado')
    if actividad.validacion != Actividad.VALIDACION_PENDIENTE:
        return error(f'{actividad.folio} ya fue {actividad.get_validacion_display().lower()}.', 409, 'ya_decidido')
    datos = cuerpo(request)
    if datos is None:
        return error('El cuerpo de la petición no es un JSON válido.', 400, 'json_invalido')
    decision = DECISIONES.get(str(datos.get('decision', '')).strip().lower()) or DECISIONES.get(
        str(datos.get('decision', '')).strip().upper())
    form = ValidacionForm({'decision': decision or '', 'motivo': ' '.join(str(datos.get('motivo') or '').split())})
    if not form.is_valid():
        campos = _errores(form)
        if 'decision' in campos:
            return error('Indique la decisión: «aprobar» o «rechazar».', 400, 'decision', campos=campos)
        return error(next(iter(campos.values()))[0], 400, 'motivo', campos=campos)
    decidir_validacion(request, actividad, form.cleaned_data['decision'], form.cleaned_data['motivo'])
    actividad.refresh_from_db()
    detalle = s.compromiso_detalle(request, actividad)
    detalle['mensaje'] = (f'{actividad.folio} aprobado.' if actividad.validacion == Actividad.VALIDADA
                          else f'{actividad.folio} rechazado: se pidió corregir la evidencia.')
    return respuesta(detalle)


@api('POST', permiso='actividades.crear')
def compromiso_estado(request, pk):
    """Mueve el compromiso en el TUBO, como arrastrar la tarjeta en la web. JSON: {"estado": "…", "observacion": "…"}."""
    actividad, falla = _obtener(request, int(pk))
    if falla:
        return falla
    if not puede_mover(request.user, actividad):
        registrar(request, 'ACCESO_DENEGADO', request.path[:60], detalle=f'API · mover compromiso {pk}')
        return error('Solo el responsable o el delegado pueden cambiar su estado.', 403, 'no_responsable')
    if not actividad.periodo.abierto:
        return error('El período está cerrado: sus solicitudes ya no se modifican.', 409, 'periodo_cerrado')
    datos = cuerpo(request)
    if datos is None:
        return error('El cuerpo de la petición no es un JSON válido.', 400, 'json_invalido')
    estados = dict(Actividad.ESTADOS)
    estado = str(datos.get('estado', '')).strip().upper()
    if estado not in estados:
        return error('Estado no válido.', 400, 'estado', permitidos=list(estados))
    if estado == actividad.estado:
        return error(f'{actividad.folio} ya está en «{estados[estado]}».', 409, 'mismo_estado')
    if motivo := actividad.error_al_pasar_a(estado):
        return error(motivo, 400, 'estado')
    observacion = ' '.join(str(datos.get('observacion') or '').split())[:500] or (
        f'Movida desde la app de «{estados[actividad.estado]}» a «{estados[estado]}».')
    cambiar_estado(request, actividad, estado, observacion)
    detalle = s.compromiso_detalle(request, actividad)
    detalle['mensaje'] = f'{actividad.folio} quedó «{estados[estado]}».'
    return respuesta(detalle)


# ---------------------------------------------------------------------------
# Aprobaciones y archivos
# ---------------------------------------------------------------------------
def _pendientes(request, periodo, con_evidencia):
    consulta = _compromisos_visibles(request).filter(
        validacion=Actividad.VALIDACION_PENDIENTE, periodo=periodo, periodo__estado=Periodo.ABIERTO,
    ).exclude(funcionario=request.user).annotate(total_evidencias=Count('evidencias'))
    if con_evidencia:
        consulta = consulta.filter(total_evidencias__gt=0)
    return consulta


@api('GET', permiso='validacion.editar')
def aprobaciones(request):
    """
    Bandeja del coordinador o del delegado: compromisos por aprobar del período abierto, los más antiguos primero.
    Por defecto solo los que ya tienen evidencia (todas=1 incluye los que aún no la tienen). Filtro: delegacion.
    """
    periodo = _periodo(request)
    if periodo is None:
        return respuesta({'total': 0, 'pagina': 1, 'paginas': 1, 'por_pagina': 20, 'resultados': [],
                          'periodo': None})
    consulta = _pendientes(request, periodo, con_evidencia=request.GET.get('todas') != '1')
    codigo = request.GET.get('delegacion', '').upper()
    if codigo:
        consulta = consulta.filter(delegacion__codigo=codigo)
    datos = _paginar(request, consulta.order_by('fecha', 'id'), lambda a: s.compromiso(request, a))
    datos['periodo'] = s.periodo(periodo)
    return respuesta(datos)


@api('GET', permiso='evidencias.ver')
def evidencia_archivo(request, pk):
    """El archivo de una evidencia (para mostrar la foto en la app). Mismo control de alcance que la web."""
    evidencia = Evidencia.objects.select_related('actividad').filter(pk=int(pk)).first()
    if evidencia is None or not _compromisos_visibles(request).filter(pk=evidencia.actividad_id).exists():
        if evidencia is not None:
            registrar(request, 'ACCESO_DENEGADO', request.path[:60], detalle=f'API · evidencia {pk} fuera de alcance')
        return error('La evidencia no existe o no está a su alcance.', 404, 'no_encontrado')
    archivo = FileResponse(evidencia.archivo.open('rb'), as_attachment=not evidencia.es_imagen,
                           filename=evidencia.nombre_original, content_type=evidencia.tipo_mime)
    archivo['Cache-Control'] = 'private, no-store'
    archivo['Access-Control-Allow-Origin'] = '*'
    return archivo
