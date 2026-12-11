"""Formularios del TUBO de cartas. Las reglas se validan en el servidor aunque el navegador ya las revise."""

from datetime import date

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from cuentas.models import Usuario
from gestion.forms import FechaInput
from gestion.models import Organizacion
from gestion.reglas import hoy, normalizar_telefono

from .models import Carta

# Unidades a las que suelen derivarse las cartas (columnas ENCARGADO y DERIVADA A de la hoja).
# Son sugerencias: el campo acepta cualquier unidad o persona.
UNIDADES_SUGERIDAS = ['Alcaldía', 'Gabinete', 'Patrocinios', 'Fomento Productivo', 'Patentes', 'Turismo',
                      'Seguridad Ciudadana', 'Dirección de Obras (DOM)', 'Dirección de Tránsito', 'DIDECO',
                      'Departamento Social', 'DISERCO', 'Aseo y Ornato', 'Parques y Jardines',
                      'Asesoría Jurídica', 'Delegación']


def _espacios(valor):
    return ' '.join((valor or '').split())


class FuncionarioField(forms.ModelChoiceField):
    def label_from_instance(self, usuario):
        return f'{usuario.nombre} · {usuario.cargo.nombre}' if usuario.cargo_id else usuario.nombre


class CartaForm(forms.ModelForm):
    encargado = FuncionarioField(queryset=Usuario.objects.none(), required=False, label='Encargado de seguimiento',
                                 empty_label='Sin asignar',
                                 help_text='Funcionario de la delegación que hace el seguimiento.')

    class Meta:
        model = Carta
        fields = ['fecha', 'numero', 'para', 'remitente', 'organizacion', 'contacto', 'tema', 'fecha_actividad',
                  'fecha_actividad_hasta', 'encargado', 'derivada_a', 'estado', 'pronunciamiento', 'observacion']
        widgets = {
            'fecha': FechaInput(), 'fecha_actividad': FechaInput(), 'fecha_actividad_hasta': FechaInput(),
            'numero': forms.NumberInput(attrs={'min': 1, 'max': 9999999, 'inputmode': 'numeric'}),
            'remitente': forms.TextInput(attrs={'maxlength': 150, 'autocomplete': 'off'}),
            'contacto': forms.TextInput(attrs={'maxlength': 120, 'placeholder': '+56 9 1234 5678 o correo'}),
            'tema': forms.TextInput(attrs={'maxlength': 250}),
            'derivada_a': forms.TextInput(attrs={'list': 'unidades-municipales', 'maxlength': 120,
                                                 'autocomplete': 'off'}),
            'observacion': forms.Textarea(attrs={'rows': 3, 'maxlength': 1000}),
        }

    def __init__(self, *args, delegacion=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.delegacion = delegacion
        self.fields['fecha'].initial = hoy()
        self.fields['fecha'].widget.attrs['max'] = hoy().isoformat()
        self.fields['organizacion'].queryset = Organizacion.objects.filter(delegacion=delegacion, activo=True)
        self.fields['organizacion'].empty_label = 'Ninguna (persona natural u otra institución)'
        self.fields['organizacion'].help_text = 'Si la carta la envía una organización de la delegación.'
        equipo = Usuario.objects.filter(delegaciones=delegacion, is_active=True).select_related('cargo')
        if self.instance.pk and self.instance.encargado_id:
            # Conserva al encargado aunque ya no esté en la delegación, para no perder el dato al editar
            equipo = equipo | Usuario.objects.filter(pk=self.instance.encargado_id)
        self.fields['encargado'].queryset = equipo.distinct().order_by('nombre')
        self.fields['pronunciamiento'].choices = [('', 'Sin pronunciamiento')] + Carta.PRONUNCIAMIENTOS
        self.fields['para'].choices = Carta.DESTINATARIOS
        # Una carta nueva no nace vencida: a «Vencida» se pasa desde el TUBO cuando su actividad ya pasó
        self.fields['estado'].choices = (Carta.ESTADOS if self.instance.pk else
                                         [(c, n) for c, n in Carta.ESTADOS if c != Carta.VENCIDA])

    def clean_fecha(self):
        fecha = self.cleaned_data['fecha']
        if fecha > hoy():
            raise ValidationError('La fecha de recepción no puede ser futura.')
        if fecha < date(2020, 1, 1):
            raise ValidationError('Revise la fecha: es anterior a 2020.')
        return fecha

    def clean_remitente(self):
        remitente = _espacios(self.cleaned_data['remitente'])
        if len(remitente) < 3:
            raise ValidationError('Indique quién envía la carta (al menos 3 caracteres).')
        return remitente

    def clean_tema(self):
        tema = _espacios(self.cleaned_data['tema'])
        if len(tema) < 5:
            raise ValidationError('Describa la actividad o tema de la carta (al menos 5 caracteres).')
        return tema

    def clean_derivada_a(self):
        return _espacios(self.cleaned_data.get('derivada_a'))

    def clean_contacto(self):
        contacto = (self.cleaned_data.get('contacto') or '').strip()
        if not contacto:
            return ''
        if '@' in contacto:
            try:
                validate_email(contacto)
            except ValidationError:
                raise ValidationError('El correo no es válido.')
            return contacto.lower()
        telefono = normalizar_telefono(contacto)
        if not telefono:
            raise ValidationError('Ingrese un teléfono de 9 dígitos (+56 9 1234 5678) o un correo.')
        return telefono

    def clean(self):
        limpio = super().clean()
        desde, hasta = limpio.get('fecha_actividad'), limpio.get('fecha_actividad_hasta')
        if hasta and not desde:
            self.add_error('fecha_actividad', 'Indique cuándo empieza la actividad.')
        elif desde and hasta and hasta < desde:
            self.add_error('fecha_actividad_hasta', 'La actividad no puede terminar antes de empezar.')
        if limpio.get('estado') == Carta.VENCIDA and not (desde and desde < hoy()):
            self.add_error('estado', 'Solo queda «Vencida» una carta cuya fecha de actividad ya pasó.')
        return limpio


class EstadoCartaForm(forms.Form):
    """«Actualizar seguimiento» en la ficha de la carta: estado, pronunciamiento, derivación y observación."""
    estado = forms.ChoiceField(label='Estado', choices=Carta.ESTADOS)
    pronunciamiento = forms.ChoiceField(label='Pronunciamiento', required=False,
                                        choices=[('', 'Sin pronunciamiento')] + Carta.PRONUNCIAMIENTOS)
    derivada_a = forms.CharField(label='Derivada a', max_length=120, required=False,
                                 widget=forms.TextInput(attrs={'list': 'unidades-municipales', 'autocomplete': 'off'}))
    observacion = forms.CharField(label='Avance u observación', min_length=5, max_length=500,
                                  widget=forms.Textarea(attrs={'rows': 2}))

    def __init__(self, *args, carta=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.carta = carta
        if carta is not None and not self.is_bound:
            self.initial.update({'estado': carta.estado, 'pronunciamiento': carta.pronunciamiento,
                                 'derivada_a': carta.derivada_a})
        if carta is not None and carta.estado != Carta.VENCIDA and carta.error_al_pasar_a(Carta.VENCIDA):
            # «Vencida» solo se ofrece cuando la fecha de la actividad ya pasó
            self.fields['estado'].choices = [(c, n) for c, n in Carta.ESTADOS if c != Carta.VENCIDA]

    def clean_derivada_a(self):
        return _espacios(self.cleaned_data.get('derivada_a'))

    def clean(self):
        limpio = super().clean()
        carta = self.carta
        if carta is not None and limpio.get('estado') == carta.estado and \
                limpio.get('pronunciamiento', '') == carta.pronunciamiento and \
                limpio.get('derivada_a', '') == carta.derivada_a:
            raise ValidationError('No hay cambios: elija otro estado, pronunciamiento o derivación.')
        if carta is not None and limpio.get('estado') != carta.estado and \
                (motivo := carta.error_al_pasar_a(limpio.get('estado'))):
            raise ValidationError(motivo)
        return limpio
