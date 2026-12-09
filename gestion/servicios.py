"""
Operaciones sobre actividades y compromisos que comparten la web y la API de la app móvil.

Las dos puertas de entrada aplican exactamente las mismas reglas: quién puede mover una solicitud
en el TUBO, quién adjunta evidencias, quién aprueba o rechaza y qué queda en el historial y en la
auditoría. Las vistas solo traducen la respuesta (página o JSON).
"""

from django.utils import timezone

from core.models import registrar

from .models import Actividad, Evidencia, HistorialActividad
from .reglas import hoy


def ve_equipo(usuario):
    """Delegado, coordinación y consulta ven a todo el equipo; el funcionario, lo suyo."""
    return usuario.alcance_global or usuario.tiene_permiso('validacion', 'ver')


def puede_mover(usuario, actividad):
    """Cambia el estado del TUBO el responsable de la solicitud o el delegado que la valida."""
    return usuario.tiene_permiso('actividades', 'crear') and (
        actividad.funcionario_id == usuario.pk or usuario.tiene_permiso('validacion', 'editar'))


def puede_subir_evidencia(usuario, actividad):
    """La evidencia la adjunta el responsable de la actividad (quien estuvo en terreno)."""
    return usuario.tiene_permiso('evidencias', 'crear') and actividad.funcionario_id == usuario.pk


def puede_validar(usuario, actividad):
    """Aprueba o rechaza el delegado o la coordinación (EV4), nunca sus propias actividades."""
    return usuario.tiene_permiso('validacion', 'editar') and actividad.funcionario_id != usuario.pk


def cambiar_estado(request, actividad, estado, observacion):
    """Cambio de estado común a la ficha, al TUBO en tarjetas y a la app: fecha de cierre, historial y auditoría."""
    anterior = actividad.estado
    actividad.estado = estado
    actividad.fecha_cierre = hoy() if estado == Actividad.REALIZADO else None
    actividad.save(update_fields=['estado', 'fecha_cierre'])
    HistorialActividad.objects.create(actividad=actividad, usuario=request.user, estado_anterior=anterior,
                                      estado_nuevo=estado, observacion=observacion)
    registrar(request, 'CAMBIO_ESTADO', 'actividades', actividad.pk, f'{anterior} → {estado}')


def adjuntar_evidencia(request, actividad, archivo, tipo_mime, descripcion='', origen='web'):
    """
    Guarda la evidencia con nombre aleatorio y la deja en la auditoría.

    Si la actividad estaba rechazada, la nueva evidencia es la corrección pedida: la actividad vuelve
    a «Por validar» para que el delegado o la coordinación la revisen otra vez (RF-013). El motivo del
    rechazo anterior se conserva para que quien revisa sepa qué se pidió corregir.
    Devuelve (evidencia, volvio_a_revision).
    """
    evidencia = Evidencia.objects.create(
        actividad=actividad, archivo=archivo, nombre_original=archivo.name[:150], tipo_mime=tipo_mime,
        tamano=archivo.size, descripcion=descripcion, subida_por=request.user)
    registrar(request, 'ALTA', 'evidencias', evidencia.pk,
              f'{actividad.folio} · {evidencia.nombre_original}' + (' · app móvil' if origen == 'app' else ''))
    volvio = False
    if actividad.validacion == Actividad.RECHAZADA:
        actividad.validacion = Actividad.VALIDACION_PENDIENTE
        actividad.validada_por, actividad.validada_en = None, None
        actividad.save(update_fields=['validacion', 'validada_por', 'validada_en'])
        registrar(request, 'MODIFICACION', 'validacion', actividad.pk,
                  f'{actividad.folio} vuelve a revisión: nueva evidencia tras el rechazo')
        volvio = True
    return evidencia, volvio


def decidir_validacion(request, actividad, decision, motivo=''):
    """Aprobación (VALIDADA) o rechazo con motivo: quién, cuándo y por qué quedan en la actividad y en la auditoría."""
    actividad.validacion = decision
    actividad.motivo_rechazo = motivo if decision == Actividad.RECHAZADA else ''
    actividad.validada_por, actividad.validada_en = request.user, timezone.now()
    actividad.save(update_fields=['validacion', 'motivo_rechazo', 'validada_por', 'validada_en'])
    registrar(request, 'MODIFICACION', 'validacion', actividad.pk,
              f'{actividad.folio} {actividad.validacion} {actividad.motivo_rechazo}'[:500])
