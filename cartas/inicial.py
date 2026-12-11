"""
Cartas de demostración para el TUBO de cartas. Todo es ficticio: remitentes, números y teléfonos
inventados (los datos reales de la hoja «TUBO CARTAS» no se copian al sistema ni al repositorio).
"""

import random
from datetime import timedelta

from django.db import transaction

from catalogos.models import Delegacion
from gestion.models import Organizacion, Periodo
from gestion.reglas import hoy

from .models import Carta, HistorialCarta

# (tema, derivada a, ¿tiene fecha de actividad?, estado final sugerido)
TEMAS = [
    ('Solicita patrocinio para bingo solidario a beneficio de un vecino', 'Patrocinios', True, None),
    ('Invita al delegado al aniversario de la junta de vecinos', '', True, Carta.FINALIZADA),
    ('Solicita poda de árboles en el pasaje', 'Parques y Jardines', False, None),
    ('Solicita permiso para feria costumbrista en la plaza', 'Patentes', True, None),
    ('Informa corte programado de agua en el sector', '', True, Carta.NO_APLICA),
    ('Solicita escenario y sonido para actividad comunitaria', 'Patrocinios', True, None),
    ('Agradece el apoyo municipal en el operativo de limpieza', '', False, Carta.NO_APLICA),
    ('Solicita reunión por problemas de tránsito en la calle principal', 'Dirección de Tránsito', True, None),
    ('Solicita la sede vecinal para un taller de alfabetización digital', 'DIDECO', True, Carta.APROBADA),
    ('Solicita retiro de escombros en sitio eriazo', 'Aseo y Ornato', False, Carta.FINALIZADA),
    ('Pide audiencia con la alcaldesa por proyecto de luminarias', 'Gabinete', True, None),
    ('Solicita extensión de horario para evento cultural', 'Patentes', True, Carta.APROBADA),
    ('Informa programa de capacitación para emprendedores', 'Fomento Productivo', False, Carta.NO_APLICA),
    ('Solicita apoyo con transporte para paseo de adultos mayores', 'Departamento Social', True, None),
]
PERSONAS = ['Marta Fuentes Rivas', 'Hernán Castro Lillo', 'Paola Mena Araya', 'Ricardo Saavedra Pinto',
            'Gloria Tapia Núñez', 'Felipe Rojas Olivares']


MINUSCULAS = {'de', 'del', 'y', 'e', 'en'}


def _nombre_propio(texto):
    """«JUNTA DE VECINOS LA ANTENA» -> «Junta de Vecinos La Antena» (preposiciones y conjunciones en minúscula)."""
    palabras = texto.lower().split()
    return ' '.join(p if i and p in MINUSCULAS else p.capitalize() for i, p in enumerate(palabras))


def _telefono(azar):
    return f'+56 9 {azar.randint(1000, 9999)} {azar.randint(1000, 9999)}'


@transaction.atomic
def cargar_demo_cartas():
    """Entre 6 y 14 cartas por delegación en el período vigente, con algunas vencidas para el ejemplo."""
    from cuentas.models import Usuario

    if Carta.objects.exists():
        _demo_columna_vencida()
        return
    periodo = Periodo.objects.filter(estado=Periodo.ABIERTO).first() or Periodo.objects.first()
    if periodo is None:
        return
    dia_fin = min(hoy(), periodo.termino)
    if dia_fin < periodo.inicio:
        return
    azar = random.Random(1907)
    for delegacion in Delegacion.objects.filter(activo=True).order_by('codigo'):
        equipo = list(Usuario.objects.filter(delegaciones=delegacion, is_active=True).order_by('nombre_usuario'))
        if not equipo:
            continue
        organizaciones = list(Organizacion.objects.filter(delegacion=delegacion).order_by('nombre'))
        cantidad = 14 if delegacion.codigo in ('DEL06', 'DEL03', 'DEL01') else 6
        numero = azar.randint(20000, 30000)
        for n in range(cantidad):
            tema, derivada, con_fecha, final = TEMAS[(n + len(delegacion.codigo) * 3) % len(TEMAS)]
            dias_desde_inicio = (dia_fin - periodo.inicio).days
            fecha = periodo.inicio + timedelta(days=round(dias_desde_inicio * (n + 1) / (cantidad + 1)))
            org = organizaciones[n % len(organizaciones)] if organizaciones and n % 3 != 2 else None
            remitente = _nombre_propio(org.nombre) if org else PERSONAS[n % len(PERSONAS)]
            numero += azar.randint(3, 40)
            fecha_actividad = fecha + timedelta(days=azar.randint(4, 25)) if con_fecha else None
            # Las cartas viejas sin estado final quedan en proceso: si su actividad ya pasó, se ven vencidas
            estado = final or (Carta.EN_PROCESO if n % 2 == 0 or fecha > dia_fin - timedelta(days=20)
                               else Carta.FINALIZADA)
            carta = Carta.objects.create(
                delegacion=delegacion, fecha=fecha, numero=numero if n % 5 != 4 else None,
                para=Carta.DELEGADO if n % 4 == 1 else Carta.ALCALDESA, remitente=remitente, organizacion=org,
                contacto=_telefono(azar) if n % 3 != 1 else '', tema=tema, fecha_actividad=fecha_actividad,
                fecha_actividad_hasta=fecha_actividad + timedelta(days=2) if fecha_actividad and n % 6 == 0 else None,
                encargado=equipo[n % len(equipo)], estado=estado,
                pronunciamiento=({Carta.APROBADA: Carta.DELEGADO, Carta.FINALIZADA: Carta.GABINETE,
                                  Carta.NO_APLICA: Carta.NO_APLICA}.get(estado, '')),
                derivada_a=derivada,
                observacion='Para conocimiento de la delegación.' if estado == Carta.NO_APLICA else '',
                fecha_cierre=min(fecha + timedelta(days=azar.randint(1, 10)), dia_fin)
                if estado in Carta.CERRADOS else None,
                registrada_por=equipo[0])
            HistorialCarta.objects.create(carta=carta, usuario=equipo[0], estado_nuevo=Carta.EN_PROCESO,
                                          observacion='Carta registrada en el TUBO de cartas')
            if estado != Carta.EN_PROCESO:
                HistorialCarta.objects.create(carta=carta, usuario=carta.encargado,
                                              estado_anterior=Carta.EN_PROCESO, estado_nuevo=estado,
                                              observacion='Se respondió al remitente.'
                                              if estado != Carta.NO_APLICA else 'Solo para conocimiento.')
    _demo_columna_vencida()


def _demo_columna_vencida():
    """EV3, demostración: la mitad de las cartas vencidas (en proceso con la actividad ya pasada) queda en la
    columna «Vencida»; la otra mitad sigue en «En proceso», en rojo, para mostrar cómo se arrastran.
    Solo actúa si la columna está vacía, así no deshace lo que se haya movido a mano."""
    if Carta.objects.filter(estado=Carta.VENCIDA).exists():
        return
    elegidas = list(Carta.objects.filter(estado=Carta.EN_PROCESO, fecha_actividad__lt=hoy())
                    .select_related('encargado').order_by('id'))[::2]
    HistorialCarta.objects.bulk_create([
        HistorialCarta(carta=c, usuario=c.encargado or c.registrada_por, estado_anterior=Carta.EN_PROCESO,
                       estado_nuevo=Carta.VENCIDA,
                       observacion='Movida a «Vencida»: la actividad pasó sin respuesta.')
        for c in elegidas])
    Carta.objects.filter(pk__in=[c.pk for c in elegidas]).update(estado=Carta.VENCIDA)
