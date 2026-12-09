"""
Sesiones de la app móvil (EV4).

La app no usa la cookie de sesión de la web: al iniciar sesión recibe un token que envía en cada
petición (cabecera «Authorization: Bearer …»). En la base queda solo la huella SHA-256 del token,
nunca el token: si alguien copiara la base no podría usarlos. Cada token vence, se revoca al cerrar
sesión o al cambiar la contraseña, y deja de servir si la cuenta o su rol se desactivan.
"""

import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

PREFIJO = 'sgr_'
MAX_ACTIVOS = 5          # sesiones abiertas por cuenta (teléfono, tablet…); al pasar el tope se cierra la más antigua


def huella(token):
    return hashlib.sha256(token.encode()).hexdigest()


class TokenApp(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tokens_app')
    huella = models.CharField('huella SHA-256', max_length=64, unique=True, editable=False)
    dispositivo = models.CharField('dispositivo', max_length=80, blank=True)
    creado = models.DateTimeField('creado', auto_now_add=True)
    usado = models.DateTimeField('último uso', null=True, blank=True)
    vence = models.DateTimeField('vence')
    revocado = models.DateTimeField('cerrado', null=True, blank=True)

    class Meta:
        verbose_name = 'sesión de la app móvil'
        verbose_name_plural = 'sesiones de la app móvil'
        ordering = ['-creado']
        indexes = [models.Index(fields=['usuario', 'revocado'], name='token_usuario_abierto')]

    def __str__(self):
        return f'{self.usuario} · {self.dispositivo or "app"}'

    @classmethod
    def emitir(cls, usuario, dispositivo=''):
        """Crea la sesión y devuelve (token, registro). El token en claro solo existe en esta respuesta."""
        ahora = timezone.now()
        abiertas = list(cls.objects.filter(usuario=usuario, revocado__isnull=True, vence__gt=ahora)
                        .order_by('-creado').values_list('pk', flat=True))
        if len(abiertas) >= MAX_ACTIVOS:
            cls.objects.filter(pk__in=abiertas[MAX_ACTIVOS - 1:]).update(revocado=ahora)
        # Limpieza: sesiones vencidas o cerradas hace más de 30 días
        cls.objects.filter(usuario=usuario, vence__lt=ahora - timedelta(days=30)).delete()
        token = PREFIJO + secrets.token_urlsafe(32)
        registro = cls.objects.create(usuario=usuario, huella=huella(token), dispositivo=dispositivo[:80],
                                      vence=ahora + timedelta(hours=settings.SGR_API_TOKEN_HORAS))
        return token, registro

    @classmethod
    def vigente(cls, token):
        """Sesión válida para el token, o None si no existe, venció, se cerró o la cuenta ya no está activa."""
        if not token or not token.startswith(PREFIJO) or len(token) > 100:
            return None
        registro = (cls.objects.select_related('usuario', 'usuario__rol')
                    .filter(huella=huella(token), revocado__isnull=True, vence__gt=timezone.now()).first())
        if registro is None or not registro.usuario.is_active or not registro.usuario.rol.activo:
            return None
        return registro

    @classmethod
    def cerrar_de(cls, usuario):
        """Cierra todas las sesiones de la app de una cuenta (por ejemplo, al cambiar la contraseña)."""
        return cls.objects.filter(usuario=usuario, revocado__isnull=True).update(revocado=timezone.now())
