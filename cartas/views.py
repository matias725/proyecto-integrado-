"""
TUBO de cartas (hoja «TUBO CARTAS» de la matriz): registro y seguimiento de la correspondencia de la delegación.

Igual que el TUBO de trabajo, se ve en tarjetas por estado (arrastrables) o en tabla con filtros, y
cada cambio de estado queda en el historial de la carta y en la auditoría. Todo se limita a la
delegación activa (control de acceso por objeto).
"""

from datetime import date, timedelta
from functools import reduce
from operator import or_

from django.contrib import messages
from django.db import transaction
from django.db.models import Case, Count, F, IntegerField, Q, Value, When
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from core.excel import respuesta_excel
from core.models import registrar
from core.paginacion import paginar
from cuentas.models import Usuario
from cuentas.permisos import denegar, permiso_requerido
from gestion.models import Periodo
from gestion.reglas import hoy
from gestion.views import equipo, periodo_elegido

from .forms import UNIDADES_SUGERIDAS, CartaForm, EstadoCartaForm
from .models import Carta, HistorialCarta

BUSQUEDA = ['tema', 'remitente', 'observacion', 'derivada_a', 'contacto', 'organizacion__nombre',
            'encargado__nombre']
PLAZOS = [('vencidas', 'Vencidas (actividad ya pasó)'), ('semana', 'Actividad en los próximos 7 días'),
          ('sin_fecha', 'Sin fecha de actividad')]
VISTAS = ('tubo', 'tabla')
ESTADOS = dict(Carta.ESTADOS)


def _fecha_get(request, clave):
    try:
        return date.fromisoformat(request.GET.get(clave, ''))
    except ValueError:
        return None


def cartas_visibles(request):
    if not request.delegacion_activa:
        return Carta.objects.none()
    return (Carta.objects.filter(delegacion=request.delegacion_activa)
            .select_related('encargado', 'organizacion', 'delegacion', 'registrada_por'))


def obtener_carta(request, pk):
    """La carta, None si es de una delegación ajena (ruta alterada a mano) o 404 si no existe."""
    carta = Carta.objects.select_related('encargado', 'organizacion', 'delegacion', 'registrada_por') \
        .filter(pk=pk).first()
    if carta is None:
        raise Http404
    return carta if carta.delegacion in request.delegaciones_autorizadas else None


def puede_mover(usuario):
    return usuario.tiene_permiso('cartas', 'editar')


def cambiar_estado(request, carta, estado, observacion, **otros):
    """Cambio de estado común a la ficha y al tablero: fecha de cierre, historial y auditoría."""
    anterior = carta.estado
    carta.estado = estado
    if estado != anterior:
        carta.fecha_cierre = hoy() if estado in Carta.CERRADOS else None
    for campo, valor in otros.items():
        setattr(carta, campo, valor)
    carta.save()
    HistorialCarta.objects.create(carta=carta, usuario=request.user, estado_anterior=anterior, estado_nuevo=estado,
                                  observacion=observacion)
    registrar(request, 'CAMBIO_ESTADO', 'cartas', carta.pk, f'{anterior} → {estado}')


def _filtrar(request):
    """Cartas de la delegación activa según los filtros de la página (también los usa la exportación)."""
    consulta = cartas_visibles(request)
    filtros = [('Delegación', request.delegacion_activa)]
    elegidos = {}
    if request.GET.get('periodo') == 'todos':
        periodo = None
        elegidos['todos_los_periodos'] = True
        filtros.append(('Período', 'Todos'))
    else:
        periodo = periodo_elegido(request)
        if periodo:
            consulta = consulta.filter(fecha__range=(periodo.inicio, periodo.termino))
            filtros.append(('Período', periodo))
    texto = request.GET.get('q', '').strip()
    for palabra in texto.split()[:5]:
        condicion = reduce(or_, (Q(**{f'{c}__icontains': palabra}) for c in BUSQUEDA))
        numero = palabra.upper().split('-')[-1]
        if numero.isdigit():
            condicion |= Q(numero=int(numero)) | Q(pk=int(numero))
        consulta = consulta.filter(condicion)
    if texto:
        filtros.append(('Búsqueda', texto))
    for clave, opciones, etiqueta in (('estado', Carta.ESTADOS, 'Estado'), ('para', Carta.DESTINATARIOS, 'Para')):
        valor = request.GET.get(clave, '')
        if valor in dict(opciones):
            consulta = consulta.filter(**{clave: valor})
            filtros.append((etiqueta, dict(opciones)[valor]))
            elegidos[clave] = valor
    pronunciamiento = request.GET.get('pronunciamiento', '')
    if pronunciamiento == 'sin':
        consulta = consulta.filter(pronunciamiento='')
        filtros.append(('Pronunciamiento', 'Sin pronunciamiento'))
        elegidos['pronunciamiento'] = pronunciamiento
    elif pronunciamiento in dict(Carta.PRONUNCIAMIENTOS):
        consulta = consulta.filter(pronunciamiento=pronunciamiento)
        filtros.append(('Pronunciamiento', dict(Carta.PRONUNCIAMIENTOS)[pronunciamiento]))
        elegidos['pronunciamiento'] = pronunciamiento
    encargado = request.GET.get('encargado', '')
    if encargado == 'ninguno':
        consulta = consulta.filter(encargado__isnull=True)
        filtros.append(('Encargado', 'Sin asignar'))
        elegidos['encargado'] = encargado
    elif encargado.isdigit():
        consulta = consulta.filter(encargado_id=int(encargado))
        filtros.append(('Encargado', Usuario.objects.filter(pk=encargado).first()))
        elegidos['encargado'] = encargado
    plazo, dia = request.GET.get('plazo', ''), hoy()
    if plazo == 'vencidas':
        consulta = consulta.filter(Carta.filtro_vencidas(dia))
    elif plazo == 'semana':
        consulta = consulta.filter(estado=Carta.EN_PROCESO, fecha_actividad__gte=dia,
                                   fecha_actividad__lte=dia + timedelta(days=7))
    elif plazo == 'sin_fecha':
        consulta = consulta.filter(fecha_actividad__isnull=True)
    if plazo in dict(PLAZOS):
        filtros.append(('Plazo', dict(PLAZOS)[plazo]))
        elegidos['plazo'] = plazo
    desde, hasta = _fecha_get(request, 'desde'), _fecha_get(request, 'hasta')
    if desde:
        consulta = consulta.filter(fecha__gte=desde)
        filtros.append(('Recibidas desde', desde))
    if hasta:
        consulta = consulta.filter(fecha__lte=hasta)
        filtros.append(('Recibidas hasta', hasta))
    # Lo abierto primero, lo más urgente arriba (actividad más próxima o ya pasada); al final lo cerrado
    consulta = consulta.annotate(
        cerrada_orden=Case(When(estado__in=Carta.ABIERTOS, then=Value(0)), default=Value(1),
                           output_field=IntegerField())
    ).order_by('cerrada_orden', F('fecha_actividad').asc(nulls_last=True), '-fecha', '-id')
    return consulta, periodo, texto, elegidos, desde, hasta, filtros


def resumen(consulta):
    """Mismo resumen que la hoja: cantidad por estado y porcentaje sobre las cartas que aplican."""
    por_estado = dict(consulta.order_by().values_list('estado').annotate(n=Count('id')))
    total = sum(por_estado.values())
    no_aplica = por_estado.get(Carta.NO_APLICA, 0)
    aplican = total - no_aplica

    def porcentaje(*estados):
        return sum(por_estado.get(e, 0) for e in estados) / aplican * 100 if aplican else 0

    return {
        'total': total, 'aplican': aplican, 'no_aplica': no_aplica, 'por_estado': por_estado,
        'en_proceso': por_estado.get(Carta.EN_PROCESO, 0), 'aprobadas': por_estado.get(Carta.APROBADA, 0),
        'en_vencida': por_estado.get(Carta.VENCIDA, 0),
        'finalizadas': por_estado.get(Carta.FINALIZADA, 0),
        'pct_en_proceso': porcentaje(Carta.EN_PROCESO), 'pct_aprobadas': porcentaje(Carta.APROBADA),
        'pct_finalizadas': porcentaje(Carta.FINALIZADA),
        'pct_resueltas': porcentaje(Carta.APROBADA, Carta.FINALIZADA),
        'vencidas': consulta.filter(Carta.filtro_vencidas()).count(),
    }


def sin_delegacion(request):
    messages.error(request, 'Su cuenta no tiene una delegación asignada. Pida a la coordinación que la asigne.')
    return redirect('inicio')


@permiso_requerido('cartas', 'ver')
def cartas(request):
    if not request.delegacion_activa:
        return sin_delegacion(request)
    consulta, periodo, texto, elegidos, desde, hasta, _filtros = _filtrar(request)
    vista = request.GET.get('vista', 'tubo')
    vista = vista if vista in VISTAS else 'tubo'
    datos = resumen(consulta)
    contexto = {
        'periodo': periodo, 'periodos': Periodo.objects.all(), 'hoy': hoy(), 'vista': vista, 'texto': texto,
        'estados': Carta.ESTADOS, 'destinatarios': Carta.DESTINATARIOS,
        'pronunciamientos': Carta.PRONUNCIAMIENTOS, 'plazos': PLAZOS, 'desde': desde, 'hasta': hasta,
        **elegidos, 'integrantes': equipo(request),
        'hay_filtros': bool(texto or elegidos or desde or hasta),
        'puede_crear': request.user.tiene_permiso('cartas', 'crear'),
        **datos,
    }
    if vista == 'tubo':
        movible = puede_mover(request.user)
        contexto['columnas'] = [{'codigo': codigo, 'nombre': nombre, 'total': datos['por_estado'].get(codigo, 0),
                                 'filas': list(consulta.filter(estado=codigo)[:30])}
                                for codigo, nombre in Carta.ESTADOS]
        contexto['hay_movibles'] = movible and any(c['filas'] for c in contexto['columnas'])
    else:
        contexto['pagina'] = paginar(request, consulta)
    return render(request, 'cartas/tubo.html', contexto)


@permiso_requerido('cartas', 'ver')
def cartas_exportar(request):
    if not request.delegacion_activa:
        return sin_delegacion(request)
    consulta, _periodo, _texto, _elegidos, _desde, _hasta, filtros = _filtrar(request)
    filas = [[c.folio, c.fecha, c.numero or '', c.get_para_display(), c.remitente,
              c.organizacion.nombre if c.organizacion else '', c.contacto, c.tema, c.fecha_actividad_texto,
              c.encargado.nombre if c.encargado else '', c.get_estado_display(),
              c.get_pronunciamiento_display() or '', c.derivada_a, c.observacion, c.fecha_cierre,
              'Sí' if c.vencida else 'No'] for c in consulta]
    registrar(request, 'EXPORTACION', 'cartas', detalle=f'{len(filas)} cartas · '
              + ('; '.join(f'{k}: {v}' for k, v in filtros[1:]) or 'sin filtros'))
    return respuesta_excel('tubo-cartas', 'TUBO de seguimiento de cartas · Oficina de Partes',
                           ['Folio', 'Fecha', 'N.º', 'Para', 'Remite', 'Organización', 'Fono o correo de contacto',
                            'Actividad o tema', 'Fecha de la actividad', 'Encargado de seguimiento', 'Estado',
                            'Pronunciamiento', 'Derivada a', 'Observación', 'Fecha de cierre', 'Vencida'],
                           filas, filtros, request.user)


def _contexto_formulario(request, form, carta=None):
    return {'form': form, 'carta': carta, 'unidades': UNIDADES_SUGERIDAS}


@permiso_requerido('cartas', 'crear')
def carta_nueva(request):
    if not request.delegacion_activa:
        return sin_delegacion(request)
    form = CartaForm(request.POST or None, delegacion=request.delegacion_activa)
    if request.method == 'POST':
        if form.is_valid():
            with transaction.atomic():
                carta = form.save(commit=False)
                carta.delegacion = request.delegacion_activa
                carta.registrada_por = request.user
                if carta.estado in Carta.CERRADOS:
                    carta.fecha_cierre = hoy()
                carta.save()
                HistorialCarta.objects.create(carta=carta, usuario=request.user, estado_nuevo=carta.estado,
                                              observacion='Carta registrada en el TUBO de cartas')
                registrar(request, 'ALTA', 'cartas', carta.pk, f'{carta.folio} · {carta.tema[:80]}')
            messages.success(request, f'{carta.folio} quedó registrada en el TUBO de cartas.')
            return redirect('carta_ver', pk=carta.pk)
        messages.error(request, 'No se guardó. Revise los campos marcados en el formulario.')
    return render(request, 'cartas/formulario.html', _contexto_formulario(request, form))


@permiso_requerido('cartas', 'editar')
def carta_editar(request, pk):
    carta = obtener_carta(request, pk)
    if carta is None:
        return denegar(request, f'carta {pk} fuera de alcance')
    anterior = carta.estado
    form = CartaForm(request.POST or None, instance=carta, delegacion=carta.delegacion)
    if request.method == 'POST':
        if form.is_valid():
            with transaction.atomic():
                carta = form.save(commit=False)
                if carta.estado != anterior:
                    carta.fecha_cierre = hoy() if carta.estado in Carta.CERRADOS else None
                    HistorialCarta.objects.create(carta=carta, usuario=request.user, estado_anterior=anterior,
                                                  estado_nuevo=carta.estado,
                                                  observacion='Estado cambiado al editar la carta')
                carta.save()
                registrar(request, 'MODIFICACION', 'cartas', carta.pk,
                          'Campos: ' + ', '.join(form.changed_data or ['sin cambios']))
            messages.success(request, f'{carta.folio} actualizada.')
            return redirect('carta_ver', pk=carta.pk)
        messages.error(request, 'No se guardó. Revise los campos marcados en el formulario.')
    return render(request, 'cartas/formulario.html', _contexto_formulario(request, form, carta))


@permiso_requerido('cartas', 'ver')
def carta_ver(request, pk):
    carta = obtener_carta(request, pk)
    if carta is None:
        return denegar(request, f'carta {pk} fuera de alcance')
    return render(request, 'cartas/ver.html', {
        'c': carta, 'historial': carta.historial.select_related('usuario'),
        'form_estado': EstadoCartaForm(carta=carta) if puede_mover(request.user) else None,
        'puede_editar': request.user.tiene_permiso('cartas', 'editar'),
        'puede_eliminar': request.user.tiene_permiso('cartas', 'eliminar'),
        'unidades': UNIDADES_SUGERIDAS,
    })


@require_POST
@permiso_requerido('cartas', 'editar')
def carta_estado(request, pk):
    carta = obtener_carta(request, pk)
    if carta is None:
        return denegar(request, f'carta {pk} fuera de alcance')
    form = EstadoCartaForm(request.POST, carta=carta)
    if form.is_valid():
        datos = form.cleaned_data
        cambiar_estado(request, carta, datos['estado'], datos['observacion'],
                       pronunciamiento=datos['pronunciamiento'], derivada_a=datos['derivada_a'])
        messages.success(request, f'{carta.folio} quedó «{carta.get_estado_display()}».')
    else:
        messages.error(request, ' '.join(e for errores in form.errors.values() for e in errores))
    return redirect('carta_ver', pk=pk)


@require_POST
def carta_mover(request, pk):
    """TUBO de cartas en tarjetas: mover una carta a otra columna (arrastrar o «Mover a…»). Responde JSON."""
    def error(texto, estado_http):
        return JsonResponse({'ok': False, 'error': texto}, status=estado_http)

    if not request.user.is_authenticated:
        return error('Su sesión terminó. Vuelva a ingresar.', 401)
    carta = Carta.objects.select_related('delegacion').filter(pk=pk).first()
    if carta is None:
        return error('La carta ya no existe.', 404)
    if carta.delegacion not in request.delegaciones_autorizadas or not puede_mover(request.user):
        registrar(request, 'ACCESO_DENEGADO', request.path[:60], detalle=f'carta {pk}: mover en el TUBO de cartas')
        return error('Su perfil no puede cambiar el estado de las cartas de esta delegación.', 403)
    estado = request.POST.get('estado', '')
    if estado not in ESTADOS:
        return error('Estado no válido.', 400)
    if estado == carta.estado:
        return error(f'{carta.folio} ya está en «{ESTADOS[estado]}».', 400)
    if motivo := carta.error_al_pasar_a(estado):
        return error(motivo, 400)
    observacion = ' '.join(request.POST.get('observacion', '').split())[:500] or (
        f'Movida en el TUBO de cartas de «{ESTADOS[carta.estado]}» a «{ESTADOS[estado]}».')
    cambiar_estado(request, carta, estado, observacion)
    return JsonResponse({'ok': True, 'folio': carta.folio, 'estado': estado, 'nombre': ESTADOS[estado],
                         'vencida': carta.vencida, 'plazo': carta.plazo,
                         'mensaje': f'{carta.folio} quedó «{ESTADOS[estado]}».'})


@require_POST
@permiso_requerido('cartas', 'eliminar')
def carta_eliminar(request, pk):
    carta = obtener_carta(request, pk)
    if carta is None:
        return denegar(request, f'carta {pk} fuera de alcance')
    folio, tema = carta.folio, carta.tema
    carta.delete()
    registrar(request, 'ELIMINACION', 'cartas', pk, f'{folio} · {tema[:80]}')
    messages.success(request, f'{folio} eliminada del TUBO de cartas.')
    return redirect('cartas')
