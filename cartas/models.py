"""
TUBO de cartas: hoja «TUBO CARTAS» de la matriz SGR («TUBO de seguimiento de cartas · Oficina de Partes»).

Cada fila de la hoja es una Carta: la correspondencia que llega a la delegación (por Oficina de Partes,
dirigida a la alcaldesa o al delegado) y su seguimiento hasta que se aprueba, se finaliza o queda
«no aplica» (solo para conocimiento). Las columnas de la hoja se conservan con el mismo nombre:

    Fecha · N.º · Para · Remite · Fono contacto · Actividad o tema · Fecha de la actividad ·
    Encargado de seguimiento · Estado · Pronunciamiento · Derivada a · Observación

El resumen de la hoja (cantidad por estado y porcentaje sobre las cartas que aplican) se calcula
en cartas/views.py con la misma regla: «No aplica» no cuenta para el porcentaje.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q

from catalogos.models import Delegacion
from gestion.models import Organizacion


class Carta(models.Model):
    EN_PROCESO = 'EN_PROCESO'
    VENCIDA = 'VENCIDA'
    APROBADA = 'APROBADA'
    FINALIZADA = 'FINALIZADA'
    NO_APLICA = 'NO_APLICA'
    # Mismos textos que la lista desplegable ESTADO de la hoja, más la columna «Vencida» (EV3, igual que en
    # el TUBO de compromisos): ahí se mueve la carta cuya actividad ya pasó sin respuesta
    ESTADOS = [(EN_PROCESO, 'En proceso'), (VENCIDA, 'Vencida'), (APROBADA, 'Aprobada'),
               (FINALIZADA, 'Finalizada'), (NO_APLICA, 'No aplica')]
    ABIERTOS = (EN_PROCESO, VENCIDA)
    CERRADOS = (APROBADA, FINALIZADA, NO_APLICA)

    ALCALDESA = 'ALCALDESA'
    DELEGADO = 'DELEGADO'
    OTRO = 'OTRO'
    GABINETE = 'GABINETE'
    DESTINATARIOS = [(ALCALDESA, 'Alcaldesa'), (DELEGADO, 'Delegado'), (OTRO, 'Otro')]
    PRONUNCIAMIENTOS = [(GABINETE, 'Gabinete'), (DELEGADO, 'Delegado'), (ALCALDESA, 'Alcaldesa'),
                        (NO_APLICA, 'No aplica')]

    delegacion = models.ForeignKey(Delegacion, on_delete=models.PROTECT, related_name='cartas',
                                   verbose_name='delegación')
    fecha = models.DateField('fecha de recepción')
    numero = models.PositiveIntegerField('N.º Oficina de Partes', null=True, blank=True,
                                         help_text='Número con que la Oficina de Partes ingresó la carta, si lo tiene.')
    para = models.CharField('dirigida a', max_length=9, choices=DESTINATARIOS, default=ALCALDESA)
    remitente = models.CharField('remite', max_length=150,
                                 help_text='Persona u organización que envía la carta.')
    organizacion = models.ForeignKey(Organizacion, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='cartas', verbose_name='organización que remite')
    contacto = models.CharField('fono o correo de contacto', max_length=120, blank=True)
    tema = models.CharField('actividad o tema', max_length=250)
    fecha_actividad = models.DateField('fecha de la actividad', null=True, blank=True,
                                       help_text='Si la carta pide apoyo para una actividad, su fecha (o la '
                                                 'de inicio). Con la carta en proceso, pasada esta fecha '
                                                 'queda vencida.')
    fecha_actividad_hasta = models.DateField('la actividad termina el', null=True, blank=True)
    encargado = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='cartas_a_cargo', verbose_name='encargado de seguimiento')
    estado = models.CharField('estado', max_length=10, choices=ESTADOS, default=EN_PROCESO)
    pronunciamiento = models.CharField('pronunciamiento', max_length=9, choices=PRONUNCIAMIENTOS, blank=True,
                                       help_text='Quién resuelve la solicitud.')
    derivada_a = models.CharField('derivada a', max_length=120, blank=True,
                                  help_text='Unidad municipal o persona a la que se derivó (Patrocinios, '
                                            'Fomento, DOM…).')
    observacion = models.TextField('observación', max_length=1000, blank=True)
    fecha_cierre = models.DateField('fecha de cierre', null=True, blank=True, editable=False)
    registrada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                       related_name='cartas_registradas', editable=False,
                                       verbose_name='registrada por')
    creada = models.DateTimeField('registrada el', auto_now_add=True)
    actualizada = models.DateTimeField('última modificación', auto_now=True)

    class Meta:
        verbose_name = 'carta'
        verbose_name_plural = 'cartas'
        ordering = ['-fecha', '-id']
        indexes = [
            # TUBO de cartas de la delegación activa, más recientes primero
            models.Index(fields=['delegacion', '-fecha', '-id'], name='carta_delegacion_fecha'),
            # Resumen por estado y cartas vencidas (en proceso con la actividad ya pasada)
            models.Index(fields=['delegacion', 'estado', 'fecha_actividad'], name='carta_estado_plazo'),
        ]

    def __str__(self):
        return f'{self.folio} · {self.tema}'

    @property
    def folio(self):
        anio = self.fecha.year if self.fecha else ''
        return f'CA-{anio}-{self.pk:06d}' if self.pk else 'CA-nueva'

    @property
    def numero_texto(self):
        return f'N.º {self.numero}' if self.numero else 'Sin N.º'

    @property
    def cerrada(self):
        return self.estado in self.CERRADOS

    @property
    def dias_para_actividad(self):
        """Días que faltan (positivo) o que pasaron (negativo) desde la actividad, mientras está en proceso."""
        from gestion.reglas import hoy
        if self.cerrada or not self.fecha_actividad:
            return None
        return (self.fecha_actividad - hoy()).days

    @classmethod
    def filtro_vencidas(cls, dia=None):
        """Q de las cartas vencidas: las de la columna «Vencida» y las que siguen en proceso con la actividad
        ya pasada (todavía por mover)."""
        from gestion.reglas import hoy
        return Q(estado=cls.VENCIDA) | Q(estado=cls.EN_PROCESO, fecha_actividad__lt=dia or hoy())

    @property
    def vencida(self):
        """En la columna «Vencida», o abierta y la actividad por la que escribieron ya ocurrió."""
        dias = self.dias_para_actividad
        return self.estado == self.VENCIDA or (dias is not None and dias < 0)

    def error_al_pasar_a(self, estado):
        """Motivo por el que la carta no puede pasar a ese estado, o '' si puede.
        Solo va a «Vencida» una carta cuya fecha de actividad ya pasó."""
        from gestion.reglas import hoy
        if estado == self.VENCIDA and not (self.fecha_actividad and self.fecha_actividad < hoy()):
            if not self.fecha_actividad:
                return f'{self.folio} no tiene fecha de actividad: no puede quedar vencida.'
            return (f'{self.folio} todavía está a tiempo (actividad el {self.fecha_actividad:%d-%m-%Y}): '
                    'solo va a «Vencida» cuando la fecha de la actividad ya pasó.')
        return ''

    @property
    def dias_vencida(self):
        dias = self.dias_para_actividad
        return -dias if dias is not None and dias < 0 else 0

    @property
    def plazo(self):
        """Marca para la tarjeta del TUBO: {'texto', 'clase'} o None si no hay urgencia."""
        dias = self.dias_para_actividad
        if dias is None or dias > 7:
            return None
        if dias < 0:
            return {'texto': f'Vencida · actividad hace {-dias} día{"s" if dias != -1 else ""}', 'clase': 'vencido'}
        if dias == 0:
            return {'texto': 'Actividad hoy', 'clase': 'hoy'}
        return {'texto': f'Actividad en {dias} día{"s" if dias != 1 else ""}', 'clase': 'proximo'}

    @property
    def fecha_actividad_texto(self):
        if not self.fecha_actividad:
            return ''
        if self.fecha_actividad_hasta and self.fecha_actividad_hasta != self.fecha_actividad:
            return f'{self.fecha_actividad:%d-%m-%Y} al {self.fecha_actividad_hasta:%d-%m-%Y}'
        return f'{self.fecha_actividad:%d-%m-%Y}'


class HistorialCarta(models.Model):
    """Seguimiento de la carta: cada cambio de estado con su observación (igual que el historial del TUBO)."""
    carta = models.ForeignKey(Carta, on_delete=models.CASCADE, related_name='historial')
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    estado_anterior = models.CharField(max_length=10, blank=True)
    estado_nuevo = models.CharField(max_length=10)
    observacion = models.CharField('observación', max_length=500)

    class Meta:
        ordering = ['-fecha', '-id']
        verbose_name = 'seguimiento de carta'
        verbose_name_plural = 'seguimiento de cartas'
