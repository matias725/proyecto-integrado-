from django.conf import settings
from django.core.management.base import BaseCommand

from cuentas.inicial import CLAVE_DEMO, USUARIOS, cargar_base, cargar_demo
from cuentas.models import Usuario


class Command(BaseCommand):
    help = 'Carga permisos, roles y catálogos del SGR. Con --demo agrega cuentas y atenciones ficticias.'

    def add_arguments(self, parser):
        parser.add_argument('--demo', action='store_true', help='Crear cuentas y atenciones de demostración.')
        parser.add_argument('--clave', default=None,
                            help='Contraseña de las cuentas de demostración (por defecto SGR_CLAVE_DEMO del .env).')
        parser.add_argument('--renovar-claves-demo', action='store_true',
                            help='Asigna esa contraseña también a las cuentas de demostración que ya existen.')

    def handle(self, *args, **opciones):
        cargar_base()
        self.stdout.write(self.style.SUCCESS('Permisos, roles y catálogos cargados.'))
        clave = opciones['clave'] or settings.SGR_CLAVE_DEMO or CLAVE_DEMO
        if opciones['demo']:
            cargar_demo(clave)
            self.stdout.write(self.style.SUCCESS('Cuentas y atenciones de demostración cargadas.'))
        if opciones['renovar_claves_demo']:
            nombres = [fila[0] for fila in USUARIOS]
            cuentas = list(Usuario.objects.filter(nombre_usuario__in=nombres))
            for cuenta in cuentas:
                cuenta.set_password(clave)
                cuenta.intentos_fallidos, cuenta.bloqueado_hasta = 0, None
                cuenta.save(update_fields=['password', 'intentos_fallidos', 'bloqueado_hasta'])
            from api.models import TokenApp
            for cuenta in cuentas:
                TokenApp.cerrar_de(cuenta)
            self.stdout.write(self.style.SUCCESS(f'Contraseña renovada en {len(cuentas)} cuentas de demostración '
                                                 '(sesiones de la app cerradas).'))
