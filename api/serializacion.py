"""Cómo se ven en JSON los datos que usa la app. Sin teléfonos ni nombres de vecinos: la app no los necesita."""

from django.urls import reverse

from gestion.models import Actividad
from gestion.servicios import puede_mover, puede_subir_evidencia, puede_validar


def fecha(valor):
    return valor.isoformat() if valor else None


def delegacion(d):
    return {'codigo': d.codigo, 'nombre': d.nombre}


def usuario(u):
    return {
        'id': u.pk,
        'nombre': u.nombre,
        'usuario': u.nombre_usuario,
        'rol': {'codigo': u.rol.codigo, 'nombre': u.rol.nombre},
        'cargo': u.cargo.nombre if u.cargo_id else None,
        'delegaciones': [delegacion(d) for d in u.delegaciones_autorizadas().order_by('codigo')],
        'puede': {
            'ver_compromisos': u.tiene_permiso('agenda', 'ver'),
            'subir_evidencias': u.tiene_permiso('evidencias', 'crear'),
            'mover_compromisos': u.tiene_permiso('actividades', 'crear'),
            'aprobar': u.tiene_permiso('validacion', 'editar'),
        },
    }


def periodo(p):
    if p is None:
        return None
    return {'id': p.pk, 'nombre': p.nombre, 'inicio': fecha(p.inicio), 'termino': fecha(p.termino),
            'abierto': p.abierto}


def evidencia(request, e):
    return {
        'id': e.pk,
        'nombre': e.nombre_original,
        'descripcion': e.descripcion,
        'tipo': e.tipo_mime,
        'es_imagen': e.es_imagen,
        'tamano': e.tamano,
        'subida_por': e.subida_por.nombre,
        'subida_en': fecha(e.subida_en),
        'url': request.build_absolute_uri(reverse('api_evidencia_archivo', args=[e.pk])),
    }


def compromiso(request, a, total_evidencias=None):
    """Resumen para listas: lo que muestra una tarjeta del TUBO."""
    return {
        'id': a.pk,
        'folio': a.folio,
        'titulo': a.titulo,
        'estado': a.estado,
        'estado_nombre': a.get_estado_display(),
        'fecha': fecha(a.fecha),
        'fecha_compromiso': fecha(a.fecha_compromiso),
        'vencida': a.vencida,
        'plazo': a.plazo,
        'validacion': a.validacion,
        'validacion_nombre': a.get_validacion_display(),
        'puntua': a.puntua,
        'motivo_rechazo': a.motivo_rechazo or None,
        'corregida': bool(a.motivo_rechazo and a.validacion == Actividad.VALIDACION_PENDIENTE),
        'responsable': {'id': a.funcionario_id, 'nombre': a.funcionario.nombre},
        'delegacion': delegacion(a.delegacion),
        'item': {'codigo': a.item.codigo, 'nombre': a.item.nombre},
        'lugar': a.lugar,
        'organizacion': a.organizacion.nombre if a.organizacion_id else None,
        'total_evidencias': (total_evidencias if total_evidencias is not None
                             else getattr(a, 'total_evidencias', None)),
        'url_web': request.build_absolute_uri(reverse('actividad_ver', args=[a.pk])),
    }


def compromiso_detalle(request, a):
    """Ficha completa: evidencias, historial y lo que la persona conectada puede hacer con él."""
    evidencias = list(a.evidencias.select_related('subida_por'))
    abierto = a.periodo.abierto
    datos = compromiso(request, a, total_evidencias=len(evidencias))
    estados_posibles = [codigo for codigo, _ in Actividad.ESTADOS
                        if codigo != a.estado and not a.error_al_pasar_a(codigo)]
    datos.update({
        'descripcion': a.descripcion,
        'area_apoyo': a.area_apoyo or None,
        'origen': a.get_origen_display(),
        'fecha_cierre': fecha(a.fecha_cierre),
        'periodo': periodo(a.periodo),
        'validada_por': a.validada_por.nombre if a.validada_por_id else None,
        'validada_en': fecha(a.validada_en),
        'evidencias': [evidencia(request, e) for e in evidencias],
        'historial': [{
            'fecha': fecha(h.fecha),
            'usuario': h.usuario.nombre if h.usuario_id else None,
            'estado_anterior': h.estado_anterior or None,
            'estado_nuevo': h.estado_nuevo,
            'observacion': h.observacion,
        } for h in a.historial.select_related('usuario')[:20]],
        'permisos': {
            'subir_evidencia': abierto and puede_subir_evidencia(request.user, a),
            'aprobar': (abierto and puede_validar(request.user, a)
                        and a.validacion == Actividad.VALIDACION_PENDIENTE),
            'mover': abierto and puede_mover(request.user, a),
            'estados_posibles': estados_posibles if abierto and puede_mover(request.user, a) else [],
        },
    })
    return datos
