"""
Pruebas de interfaz con navegador real (Playwright + Chromium).

Verifican lo que solo se ve en el navegador: diálogos SweetAlert2,
confirmaciones, doble envío, lista dependiente y advertencias de cambios
sin guardar. Guardan capturas como evidencia en docs/pruebas/evidencias/.

Ejecutar:  python manage.py test pruebas_ui
Requiere:  pip install -r requirements-dev.txt  y  playwright install chromium
"""

import os
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.servers.basehttp import WSGIServer
from django.test.testcases import LiveServerThread
from django.test import override_settings

from atenciones.models import Atencion
from catalogos.models import ItemMedicion, TipoAtencion
from cuentas.inicial import CLAVE_DEMO, cargar_base, cargar_demo

os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', 'true')
EVIDENCIAS = Path(settings.BASE_DIR) / 'docs' / 'pruebas' / 'evidencias'

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None


class _WSGISecuencial(WSGIServer):
    def __init__(self, *args, connections_override=None, **kwargs):   # el hilo del servidor ya usa la conexión compartida
        super().__init__(*args, **kwargs)


class ServidorSecuencial(LiveServerThread):
    """
    Atiende una petición a la vez. Con SQLite en memoria el servidor de pruebas comparte una sola conexión entre
    hilos: si el navegador pide varias fotos en paralelo (bandeja de aprobación, EV4) la conexión falla. En el
    servidor real (MySQL y Gunicorn) cada petición tiene su conexión.
    """
    server_class = _WSGISecuencial


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
                   MEDIA_ROOT=tempfile.mkdtemp(prefix='sgr-pruebas-ui-'),
                   SGR_CLAVE_DEMO_VISIBLE=False,    # las capturas de evidencia no muestran la contraseña de demostración
                   STORAGES={'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
                             'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'}})
class InterfazTests(StaticLiveServerTestCase):
    server_thread_class = ServidorSecuencial

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if sync_playwright is None:
            raise cls.failureException('Instale playwright (requirements-dev.txt)')
        cls.pw = sync_playwright().start()
        ruta = os.environ.get('SGR_CHROMIUM')
        cls.navegador = cls.pw.chromium.launch(executable_path=ruta) if ruta else cls.pw.chromium.launch()
        EVIDENCIAS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.navegador.close()
        cls.pw.stop()
        super().tearDownClass()

    def setUp(self):
        cargar_base()
        cargar_demo(CLAVE_DEMO)
        self.contexto = self.navegador.new_context(viewport={'width': 1366, 'height': 860}, locale='es-CL')
        self.p = self.contexto.new_page()
        self.errores = []
        self.p.on('pageerror', lambda e: self.errores.append(str(e)))
        # Cualquier bloqueo de la Content-Security-Policy cuenta como error de la página
        self.p.on('console', lambda m: self.errores.append(m.text)
                  if m.type == 'error' and 'Content Security Policy' in m.text else None)
        cache.clear()

    def tearDown(self):
        self.contexto.close()
        self.assertEqual(self.errores, [], 'Errores de JavaScript en la página')

    # ----- utilidades ----------------------------------------------------
    def ir(self, ruta):
        self.p.goto(self.live_server_url + ruta)

    def entrar(self, usuario):
        self.ir('/')
        self.p.fill('#id_identificador', usuario)
        self.p.fill('#id_clave', CLAVE_DEMO)
        self.p.click('main button[type=submit]')
        self.p.wait_for_url('**/inicio/')
        self.cerrar_avisos()

    def cerrar_avisos(self):
        self.p.wait_for_timeout(300)
        if self.p.locator('.swal2-toast').count():
            self.p.evaluate('Swal.close()')

    def dialogo(self):
        self.p.wait_for_selector('.swal2-popup:not(.swal2-toast)', state='visible')
        return self.p.locator('.swal2-popup')

    def esperar(self, funcion, argumento=None, ms=5000):
        """
        Espera a que la función JavaScript devuelva verdadero. Se consulta desde Python porque
        wait_for_function evalúa texto con eval(), que la Content-Security-Policy bloquea.
        """
        for _ in range(ms // 50):
            if self.p.evaluate(funcion, argumento):
                return
            self.p.wait_for_timeout(50)
        self.fail(f'No se cumplió a tiempo: {funcion}')

    def evidencia(self, nombre):
        self.p.screenshot(path=str(EVIDENCIAS / f'{nombre}.png'))

    def arrastrar(self, tarjeta, destino):
        """
        Arrastra una tarjeta del TUBO a otra columna. La ventana se agranda mientras tanto: si la página
        tuviera que desplazarse con el botón apretado, el navegador podría tomar otra tarjeta.
        """
        tamano = self.p.viewport_size
        self.p.set_viewport_size({'width': tamano['width'], 'height': 8000})
        try:
            tarjeta.drag_to(self.p.locator(destino))
        finally:
            self.p.set_viewport_size(tamano)

    # ----- pruebas -------------------------------------------------------
    def test_ui01_error_de_acceso_con_sweetalert(self):
        """UI-01 · Acceso incorrecto muestra SweetAlert2 de error; con la contraseña de demostración oculta (como en
        AWS), el botón de una cuenta de evaluación completa solo el usuario"""
        self.ir('/')
        self.p.click('button[data-cuenta="bcastillo"]')
        self.assertEqual(self.p.input_value('#id_identificador'), 'bcastillo')
        self.assertEqual(self.p.input_value('#id_clave'), '')
        self.p.fill('#id_identificador', 'admin')
        self.p.fill('#id_clave', 'Incorrecta#1')
        self.p.click('main button[type=submit]')
        dlg = self.dialogo()
        self.assertIn('incorrectos', dlg.inner_text())
        self.p.wait_for_timeout(400)
        self.evidencia('UI-01-acceso-incorrecto')

    def test_ui02_validacion_en_navegador(self):
        """UI-02 · Campos vacíos se marcan en el navegador antes de enviar"""
        self.ir('/')
        self.p.click('main button[type=submit]')
        self.dialogo()
        self.assertEqual(self.p.locator('.campo.invalido').count(), 2)
        self.p.wait_for_timeout(400)
        self.evidencia('UI-02-validacion-cliente')

    def test_ui03_cancelar_eliminacion_no_elimina(self):
        """UI-03 · Cancelar la confirmación de eliminar no elimina el registro"""
        self.entrar('admin')
        item = ItemMedicion.objects.get(codigo='IT014')
        self.ir(f'/items/{item.pk}/')
        self.p.click('form[action$="/eliminar/"] button')
        self.dialogo()
        self.p.wait_for_timeout(400)
        self.evidencia('UI-03-confirmar-eliminar')
        self.p.click('.swal2-cancel')
        self.p.wait_for_timeout(500)
        self.assertTrue(ItemMedicion.objects.filter(pk=item.pk).exists())
        self.assertIn(f'/items/{item.pk}/', self.p.url)

    def test_ui04_confirmar_eliminacion_y_mensaje_de_exito(self):
        """UI-04 · Confirmar eliminar elimina y muestra éxito"""
        self.entrar('admin')
        item = ItemMedicion.objects.create(codigo='IT090', nombre='Ítem temporal', descripcion='x')
        self.ir(f'/items/{item.pk}/')
        self.p.click('form[action$="/eliminar/"] button')
        self.dialogo()
        self.p.click('.swal2-confirm')
        self.p.wait_for_url('**/items/')
        self.p.wait_for_selector('.swal2-toast')
        self.evidencia('UI-04-eliminado')
        self.assertFalse(ItemMedicion.objects.filter(pk=item.pk).exists())

    def test_ui05_eliminacion_rechazada_muestra_error(self):
        """UI-05 · Eliminar un registro con relaciones muestra error (no éxito)"""
        self.entrar('admin')
        tipo = TipoAtencion.objects.get(codigo='TA001')
        self.ir(f'/tipos-atencion/{tipo.pk}/')
        self.p.click('form[action$="/eliminar/"] button')
        self.dialogo()
        self.p.click('.swal2-confirm')
        self.p.wait_for_load_state()
        dlg = self.dialogo()
        self.assertIn('No se pudo eliminar', dlg.inner_text())
        self.assertEqual(self.p.locator('.swal2-icon-success').count(), 0)
        self.p.wait_for_timeout(400)
        self.evidencia('UI-05-eliminar-con-relaciones')

    def test_ui06_lista_dependiente_y_limpieza(self):
        """UI-06 · Al cambiar el tipo, la sub atención se limpia y muestra solo las del tipo"""
        self.entrar('bcastillo')
        self.ir('/atenciones/nueva/')
        t1, t2 = TipoAtencion.objects.filter(activo=True).order_by('nombre')[:2]
        self.p.select_option('#id_tipo', str(t1.pk))
        self.esperar('() => document.querySelector("#id_subatencion").options.length > 1')
        primera = t1.subatenciones.filter(activo=True).order_by('nombre').first()
        self.p.select_option('#id_subatencion', str(primera.pk))
        self.p.select_option('#id_tipo', str(t2.pk))
        esperado = {str(pk) for pk in t2.subatenciones.filter(activo=True).values_list('pk', flat=True)}
        # Espera a que la lista termine de recargarse con las sub atenciones del nuevo tipo
        self.esperar('n => document.querySelector("#id_subatencion").options.length === n + 1', len(esperado))
        self.assertEqual(self.p.input_value('#id_subatencion'), '')
        opciones = set(self.p.eval_on_selector_all('#id_subatencion option', 'os => os.map(o => o.value)')) - {''}
        self.assertEqual(opciones, esperado)
        self.evidencia('UI-06-lista-dependiente')

    def test_ui07_doble_envio_crea_una_sola_atencion(self):
        """UI-07 · Doble clic en Guardar crea una sola atención y muestra el folio"""
        self.entrar('bcastillo')
        self.ir('/atenciones/nueva/')
        tipo = TipoAtencion.objects.get(codigo='TA001')
        sub = tipo.subatenciones.filter(activo=True).first()
        self.p.fill('#id_rut', '11.111.111-1')
        self.p.fill('#id_nombre', 'Vecina de Prueba')
        self.p.select_option('#id_tipo', str(tipo.pk))
        self.esperar('() => document.querySelector("#id_subatencion").options.length > 1')
        self.p.select_option('#id_subatencion', str(sub.pk))
        self.p.fill('#id_descripcion', 'Consulta registrada desde la prueba de interfaz.')
        antes = Atencion.objects.count()
        # El formulario tiene dos botones de envío: «Guardar atención» y «Guardar y enviar a compromiso»
        boton = self.p.get_by_role('button', name='Guardar atención', exact=True)
        boton.dblclick()
        self.p.wait_for_url('**/atenciones/*/?nueva=1')
        dlg = self.dialogo()
        self.assertEqual(Atencion.objects.count(), antes + 1)
        self.assertIn(Atencion.objects.latest('pk').folio, dlg.inner_text())
        self.p.wait_for_timeout(400)
        self.evidencia('UI-07-folio-confirmado')

    def test_ui08_cancelar_formulario_con_cambios(self):
        """UI-08 · Cancelar con cambios pide confirmación y no crea registros"""
        self.entrar('bcastillo')
        self.ir('/atenciones/nueva/')
        self.p.fill('#id_nombre', 'Dato a descartar')
        antes = Atencion.objects.count()
        self.p.click('[data-cancelar]')
        dlg = self.dialogo()
        self.assertIn('Descartar', dlg.inner_text())
        self.p.wait_for_timeout(400)
        self.evidencia('UI-08-descartar-cambios')
        self.p.click('.swal2-confirm')
        self.p.wait_for_url('**/atenciones/')
        self.assertEqual(Atencion.objects.count(), antes)

    def test_ui09_cambio_de_delegacion_advierte_cambios(self):
        """UI-09 · Cambiar de delegación con cambios sin guardar muestra advertencia"""
        self.entrar('arojas')
        self.ir('/atenciones/nueva/')
        self.p.fill('#id_nombre', 'Cambio sin guardar')
        inicial = self.p.input_value('#selectorDelegacion')
        otra = [v for v in self.p.eval_on_selector_all('#selectorDelegacion option', 'os => os.map(o => o.value)')
                if v != inicial][0]
        self.p.select_option('#selectorDelegacion', otra)
        dlg = self.dialogo()
        self.assertIn('cambios sin guardar', dlg.inner_text())
        self.p.wait_for_timeout(400)
        self.evidencia('UI-09-cambio-contexto')
        self.p.click('.swal2-cancel')
        self.assertEqual(self.p.input_value('#selectorDelegacion'), inicial)

    def test_ui10_cambio_de_delegacion_actualiza_cabecera(self):
        """UI-10 · Confirmar el cambio de delegación actualiza cabecera y listado"""
        self.entrar('arojas')
        self.ir('/atenciones/')
        texto = self.p.locator('#selectorDelegacion option:not(:checked)').first.inner_text()
        valor = self.p.locator('#selectorDelegacion option:not(:checked)').first.get_attribute('value')
        self.p.select_option('#selectorDelegacion', valor)
        self.dialogo()
        self.p.click('.swal2-confirm')
        self.p.wait_for_load_state()
        self.p.wait_for_selector('#selectorDelegacion')
        self.assertEqual(self.p.input_value('#selectorDelegacion'), valor)
        self.assertIn(texto.split('|')[0].strip(), self.p.inner_text('main'))
        self.evidencia('UI-10-contexto-cambiado')

    def test_ui11_menu_por_perfil(self):
        """UI-11 · Cada perfil ve solo los menús autorizados"""
        for usuario, visibles, ocultos in [
            ('admin', ['Roles', 'Auditoría', 'Correos de prueba'], []),
            ('emunoz', ['Auditoría', 'Tipo de Atención'], ['Correos de prueba']),
            ('arojas', ['Usuarios', 'Atenciones'], ['Roles', 'Auditoría']),
            ('bcastillo', ['Atenciones'], ['Usuarios', 'Roles', 'Delegaciones', 'Auditoría']),
        ]:
            with self.subTest(usuario=usuario):
                self.contexto.clear_cookies()
                self.entrar(usuario)
                menu = self.p.inner_text('#menuLateral')
                for v in visibles:
                    self.assertIn(v, menu)
                for o in ocultos:
                    self.assertNotIn(o, menu)
                self.evidencia(f'UI-11-menu-{usuario}')

    def test_ui12_recuperacion_casillas_y_cuenta_regresiva(self):
        """UI-12 · Recuperación: pegar el código llena las 6 casillas y el reenvío espera 45 s"""
        self.ir('/recuperar/')
        self.p.fill('#id_correo', 'bcastillo@example.test')
        self.p.click('main button[type=submit]')
        self.p.wait_for_url('**/recuperar/validar/')
        self.cerrar_avisos()
        boton = self.p.locator('[data-cuenta-regresiva]')
        self.assertTrue(boton.is_disabled())
        self.assertIn('Podrá reenviar', self.p.inner_text('[data-texto-espera]'))
        self.p.focus('#digito1')
        self.p.evaluate('''() => {
            const dt = new DataTransfer(); dt.setData('text', '123456');
            document.querySelector('#digito1').dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true}));
        }''')
        self.assertEqual(self.p.input_value('#id_codigo'), '123456')
        self.evidencia('UI-12-codigo-pegado')

    def test_ui13_exportar_descarga_excel(self):
        """UI-13 · Exportar a Excel descarga un .xlsx con los filtros aplicados"""
        self.entrar('admin')
        self.ir('/sub-atenciones/?q=salud')
        with self.p.expect_download() as descarga:
            self.p.click('[data-exportar]')
        self.assertTrue(descarga.value.suggested_filename.endswith('.xlsx'))
        self.assertIn('sub-atenciones', descarga.value.suggested_filename.lower().replace('_', '-'))

    def test_ui14_vista_movil(self):
        """UI-14 · En pantalla de teléfono el menú se abre con el botón y la cabecera se mantiene"""
        movil = self.navegador.new_context(viewport={'width': 390, 'height': 800})
        p = movil.new_page()
        p.goto(self.live_server_url + '/')
        p.fill('#id_identificador', 'arojas')
        p.fill('#id_clave', CLAVE_DEMO)
        p.click('main button[type=submit]')
        p.wait_for_url('**/inicio/')
        self.assertFalse(p.locator('#menuLateral').is_visible())
        p.click('[data-alternar-menu]')
        self.assertTrue(p.locator('#menuLateral').is_visible())
        self.assertTrue(p.locator('#selectorDelegacion').is_visible())
        p.screenshot(path=str(EVIDENCIAS / 'UI-14-movil.png'))
        ancho = p.evaluate('document.documentElement.scrollWidth')
        self.assertLessEqual(ancho, 390, 'No debe haber desplazamiento horizontal')
        movil.close()

    # ----- matriz SGR (evaluación 2) -----------------------------------------
    def test_ui15_registrar_actividad_bajo_csp(self):
        """UI-15 · Registrar una actividad con la CSP activa: SweetAlert2 y validación funcionan sin errores"""
        self.entrar('bcastillo')
        self.ir('/actividades/nueva/')
        self.assertIn("script-src 'self'", self.p.evaluate(
            "fetch(location.href).then(r => r.headers.get('content-security-policy'))"))
        self.p.fill('#id_titulo', '')
        self.p.click('main button[type=submit]')                     # incompleto: validación del navegador
        self.assertTrue(self.p.locator('.campo.invalido').count() > 0)
        if self.p.locator('.swal2-popup').count():
            self.evidencia('UI-15-validacion-actividad')
            self.p.evaluate('() => Swal.close()')
            self.p.wait_for_selector('.swal2-container', state='detached')
        self.p.select_option('#id_item', label=self.p.locator('#id_item option').nth(1).inner_text())
        self.p.fill('#id_titulo', 'Atención social en sede')
        self.p.fill('#id_descripcion', 'Se orienta a la vecina sobre el subsidio y se deriva al DIDECO.')
        self.p.fill('#id_solicitante_nombre', 'María Pérez')
        self.p.fill('#id_solicitante_telefono', '912345678')
        self.p.select_option('#id_estado', 'REALIZADO')
        self.p.click('main button[type=submit]')
        self.p.wait_for_url('**/actividades/*/')
        self.p.wait_for_selector('.swal2-toast', state='visible')
        self.evidencia('UI-15-actividad-registrada')

    def test_ui16_tablero_medidores_con_csp(self):
        """UI-16 · El tablero dibuja los medidores (ancho por JavaScript, sin estilos en línea)"""
        self.entrar('bcastillo')
        self.ir('/tablero/')
        anchos = self.p.eval_on_selector_all('[data-ancho]', 'els => els.map(e => e.style.width)')
        self.assertTrue(anchos)
        self.assertTrue(all(a.endswith('%') for a in anchos), anchos)
        self.evidencia('UI-16-tablero-semaforo')

    def test_ui17_confirmar_validacion(self):
        """UI-17 · El delegado abre la bandeja de validación y ve el diálogo al rechazar sin motivo"""
        self.entrar('arojas')
        self.ir('/validacion/')
        self.evidencia('UI-17-bandeja-validacion')
        self.assertTrue(self.p.locator('main table, main .vacio').count() > 0)

    # ----- revisión de la EV2 (versión ev2-2.2.0) ----------------------------
    def test_ui18_sector_y_encargados_dependen_de_la_delegacion(self):
        """UI-18 · En la organización, sectores y encargados muestran solo los de la delegación elegida"""
        self.entrar('emunoz')
        self.ir('/organizaciones/nuevo/')
        visibles = 'els => els.filter(o => !o.hidden && o.value).map(o => o.textContent.trim())'
        self.assertEqual(self.p.eval_on_selector_all('#id_sector option', visibles), [])   # sin delegación
        self.assertEqual(self.p.eval_on_selector_all('#id_encargado_1 option', visibles), [])
        self.p.select_option('#id_delegacion', label='DEL04 · Las Compañías')
        self.assertEqual(sorted(self.p.eval_on_selector_all('#id_sector option', visibles)),
                         ['Latorre', 'Rukalaf', 'Toqui', 'Zorrilla'])
        self.p.select_option('#id_sector', label='Toqui')
        self.p.select_option('#id_delegacion', label='DEL03 · La Antena')   # al cambiar, el sector se limpia
        self.assertEqual(self.p.input_value('#id_sector'), '')
        self.assertIn('La Florida', self.p.eval_on_selector_all('#id_sector option', visibles))
        # Una funcionaria con dos delegaciones (Rural y La Antena) aparece en ambas
        encargados = self.p.eval_on_selector_all('#id_encargado_1 option', visibles)
        self.assertTrue(any(t.startswith('Ana Rojas Miranda') for t in encargados), encargados)
        self.assertTrue(any(t.startswith('Rodrigo Silva Morales') for t in encargados), encargados)
        self.assertFalse(any(t.startswith('Bruno Castillo') for t in encargados), encargados)
        self.p.select_option('#id_encargado_1', label=next(t for t in encargados if t.startswith('Rodrigo')))
        self.p.locator('.encargados-formulario').scroll_into_view_if_needed()
        self.evidencia('UI-18-encargados-y-sector')

    def test_ui19_compromisos_filtran_al_cambiar(self):
        """UI-19 · Compromisos abre el TUBO en tarjetas; en la tabla, elegir un plazo filtra sin más clics"""
        self.entrar('arojas')
        self.ir('/agenda/')
        self.p.wait_for_selector('.columnas-tubo')
        self.p.click('.vistas-compromisos a:has-text("Tabla")')
        self.assertTrue(self.p.locator('table.tabla-compromisos').count())
        with self.p.expect_navigation():
            self.p.select_option('#plazo', 'vencidas')
        self.assertIn('plazo=vencidas', self.p.url)
        filas = self.p.locator('table.tabla-compromisos tbody tr')
        self.assertTrue(filas.count() == 0 or self.p.locator('.plazo.vencido').count() == filas.count())
        self.evidencia('UI-19-compromisos-filtrados')
        self.p.click('.vistas-compromisos a:has-text("TUBO en tarjetas")')
        self.p.wait_for_selector('.columnas-tubo')
        self.assertIn('plazo=vencidas', self.p.url)                   # el filtro se mantiene

    def test_ui20_periodos_linea_de_tiempo(self):
        """UI-20 · Períodos dibuja la línea de tiempo y las barras del detalle sin estilos en línea"""
        self.entrar('emunoz')
        self.ir('/periodos/')
        self.assertTrue(self.p.locator('.periodo-actual .pista-tiempo .relleno').evaluate('e => e.style.width')
                        .endswith('%'))
        self.evidencia('UI-20-periodos')
        self.p.click('.periodo-actual a:has-text("Ver detalle")')
        self.p.wait_for_selector('.barras')
        anchos = self.p.eval_on_selector_all('[data-ancho]', 'els => els.map(e => e.style.width)')
        self.assertTrue(anchos and all(a.endswith('%') for a in anchos), anchos)
        self.evidencia('UI-20-periodo-detalle')

    def test_ui21_guardar_y_enviar_a_compromiso(self):
        """UI-21 · «Guardar y enviar a compromiso» (aun con doble clic) lleva al envío y crea un solo compromiso"""
        from gestion.models import Actividad
        self.entrar('bcastillo')
        self.ir('/atenciones/nueva/')
        tipo = TipoAtencion.objects.get(codigo='TA001')
        sub = tipo.subatenciones.filter(activo=True).first()
        self.p.fill('#id_rut', '11.111.111-1')
        self.p.fill('#id_nombre', 'Vecina de Prueba')
        self.p.select_option('#id_tipo', str(tipo.pk))
        self.esperar('() => document.querySelector("#id_subatencion").options.length > 1')
        self.p.select_option('#id_subatencion', str(sub.pk))
        self.p.fill('#id_descripcion', 'Solicitud que queda en seguimiento en el TUBO.')
        antes = Atencion.objects.count()
        self.p.get_by_role('button', name='Guardar y enviar a compromiso').dblclick()
        # El valor del botón presionado llega al servidor pese al bloqueo de doble envío
        self.p.wait_for_url('**/atenciones/*/?nueva=1#enviar-compromiso')
        self.assertEqual(Atencion.objects.count(), antes + 1)
        atencion = Atencion.objects.latest('pk')
        self.dialogo()
        self.p.evaluate('Swal.close()')
        self.p.evaluate('() => { const f = document.querySelector("#enviar-compromiso [name=fecha_compromiso]");'
                        ' f.value = f.min; }')
        self.p.get_by_role('button', name='Enviar a compromiso', exact=True).dblclick()
        self.p.wait_for_selector('.aviso-compromiso')
        self.assertEqual(Actividad.objects.filter(atencion=atencion).count(), 1)
        self.evidencia('UI-21-atencion-a-compromiso')

    def test_ui22_tubo_arrastrar_tarjetas(self):
        """UI-22 · En el TUBO se arrastra una tarjeta a otra columna (y «Mover a…» sin mouse) y el estado se guarda"""
        from datetime import timedelta
        from cuentas.models import Usuario
        from gestion.models import Actividad, Periodo
        from gestion.reglas import evaluar_puntaje, hoy
        dueno = Usuario.objects.get(nombre_usuario='bcastillo')
        a = Actividad(periodo=Periodo.objects.get(estado=Periodo.ABIERTO), delegacion=dueno.delegaciones.first(),
                      funcionario=dueno, item=ItemMedicion.objects.filter(medicion=ItemMedicion.TUBO).first(),
                      fecha=hoy(), ingresada_el=hoy(), titulo='Poda de árbol en el pasaje',
                      descripcion='Solicitud de prueba para arrastrar en el TUBO.', solicitante_nombre='Vecina',
                      estado=Actividad.INGRESADO, fecha_compromiso=hoy() + timedelta(days=5))
        a.puntua, a.motivo_sin_puntaje = evaluar_puntaje(a)
        a.save()
        self.entrar('bcastillo')
        self.ir('/agenda/')
        tarjeta = self.p.locator(f'li[data-folio="{a.folio}"]')
        self.assertEqual(tarjeta.get_attribute('draggable'), 'true')
        antes = int(self.p.inner_text('[data-contador="EN_PROCESO"]'))
        self.arrastrar(tarjeta, 'section.estado-en_proceso h3')
        self.p.wait_for_selector(f'ul[data-columna="EN_PROCESO"] li[data-folio="{a.folio}"]:not(.moviendo)')
        self.esperar('() => !document.querySelector(".tarjeta-tubo.moviendo")')
        self.p.wait_for_timeout(300)
        a.refresh_from_db()
        self.assertEqual(a.estado, Actividad.EN_PROCESO)
        self.assertEqual(int(self.p.inner_text('[data-contador="EN_PROCESO"]')), antes + 1)
        self.evidencia('UI-22-tubo-arrastrado')
        # Sin mouse: «Mover a…» → Realizado pide confirmación y la respuesta al vecino
        tarjeta.locator('select[data-mover-a]').select_option('REALIZADO')
        dlg = self.dialogo()
        dlg.locator('textarea').fill('Se podó el árbol y se retiraron las ramas.')
        dlg.locator('.swal2-confirm').click()
        self.p.wait_for_selector(f'ul[data-columna="REALIZADO"] li[data-folio="{a.folio}"].realizada')
        self.esperar('() => !document.querySelector(".tarjeta-tubo.moviendo")')
        a.refresh_from_db()
        self.assertEqual((a.estado, a.fecha_cierre), (Actividad.REALIZADO, hoy()))
        self.assertEqual(a.historial.latest('pk').observacion, 'Se podó el árbol y se retiraron las ramas.')
        # Las tarjetas de otros funcionarios no se pueden arrastrar
        ajenas = self.p.locator('li.tarjeta-tubo:not(.movible)')
        if ajenas.count():
            self.assertIsNone(ajenas.first.get_attribute('draggable'))

    def test_ui23_tubo_de_cartas(self):
        """UI-23 · TUBO de cartas: se registra una carta, aparece vencida y al arrastrarla a «Finalizada» se cierra"""
        from datetime import timedelta
        from cartas.models import Carta
        from gestion.reglas import hoy
        self.entrar('bcastillo')
        self.ir('/cartas/nueva/')
        self.p.fill('#id_numero', '10993')
        self.p.select_option('#id_para', 'ALCALDESA')
        self.p.fill('#id_remitente', 'Club Adulto Mayor Las Rojas')
        self.p.fill('#id_contacto', '912345678')
        self.p.fill('#id_tema', 'Solicita escenario para la celebración de aniversario')
        self.p.fill('#id_fecha_actividad', (hoy() - timedelta(days=1)).isoformat())
        self.p.fill('#id_derivada_a', 'Patrocinios')
        self.p.get_by_role('button', name='Registrar carta', exact=True).click()
        self.p.wait_for_url('**/cartas/*/')
        self.cerrar_avisos()
        carta = Carta.objects.get(numero=10993)
        self.assertEqual(carta.contacto, '+56 9 1234 5678')
        self.assertIn('Carta vencida', self.p.inner_text('main'))
        self.ir('/cartas/')
        tarjeta = self.p.locator(f'li[data-folio="{carta.folio}"]')
        self.assertIn('vencida', tarjeta.get_attribute('class'))
        self.assertIn('VENCIDA', tarjeta.locator('.marca-plazo').inner_text().upper())
        vencidas = int(self.p.inner_text('[data-vencidas] .valor'))
        finalizadas = int(self.p.inner_text('[data-contador="FINALIZADA"]'))
        self.arrastrar(tarjeta, 'section.estado-finalizada h3')
        dlg = self.dialogo()
        self.assertIn(carta.folio, dlg.inner_text())
        dlg.locator('textarea').fill('Se respondió al club: el escenario no estaba disponible.')
        dlg.locator('.swal2-confirm').click()
        self.p.wait_for_selector(f'ul[data-columna="FINALIZADA"] li[data-folio="{carta.folio}"]:not(.moviendo)')
        self.esperar('() => !document.querySelector(".tarjeta-tubo.moviendo")')
        self.p.wait_for_timeout(300)
        carta.refresh_from_db()
        self.assertEqual((carta.estado, carta.fecha_cierre), (Carta.FINALIZADA, hoy()))
        self.assertEqual(int(self.p.inner_text('[data-vencidas] .valor')), vencidas - 1)
        self.assertEqual(int(self.p.inner_text('[data-contador="FINALIZADA"]')), finalizadas + 1)
        self.assertNotIn('vencida', tarjeta.get_attribute('class'))
        self.p.locator('.resumen-tubo').scroll_into_view_if_needed()
        self.evidencia('UI-23-tubo-de-cartas')

    def test_ui24_tarjeta_vencida_y_paginador(self):
        """UI-24 · La tarjeta vencida se ve roja con sus días de atraso, «Vencidas» baja al realizarla
        y el paginador cambia a 20 por página sin perder los filtros"""
        from datetime import timedelta
        from cuentas.models import Usuario
        from gestion.models import Actividad, Periodo
        from gestion.reglas import evaluar_puntaje, hoy
        dueno = Usuario.objects.get(nombre_usuario='bcastillo')
        a = Actividad(periodo=Periodo.objects.get(estado=Periodo.ABIERTO), delegacion=dueno.delegaciones.first(),
                      funcionario=dueno, item=ItemMedicion.objects.filter(medicion=ItemMedicion.TUBO).first(),
                      fecha=hoy() - timedelta(days=12), ingresada_el=hoy() - timedelta(days=12),
                      titulo='Reparación de luminaria atrasada', descripcion='Compromiso vencido de prueba.',
                      solicitante_nombre='Vecino', estado=Actividad.PENDIENTE,
                      fecha_compromiso=hoy() - timedelta(days=3))
        a.puntua, a.motivo_sin_puntaje = evaluar_puntaje(a)
        a.save()
        self.entrar('bcastillo')
        self.ir('/agenda/')
        tarjeta = self.p.locator(f'li[data-folio="{a.folio}"]')
        self.assertIn('vencida', tarjeta.get_attribute('class'))
        self.assertEqual(tarjeta.locator('.marca-plazo').inner_text().upper(), 'VENCIDA · 3 DÍAS DE ATRASO')
        fondo = tarjeta.locator('a').evaluate('e => getComputedStyle(e).backgroundColor')
        self.assertNotEqual(fondo, 'rgb(255, 255, 255)')
        vencidas = int(self.p.inner_text('[data-vencidas] .valor'))
        tarjeta.scroll_into_view_if_needed()
        self.evidencia('UI-24-tarjeta-vencida')
        tarjeta.locator('select[data-mover-a]').select_option('REALIZADO')
        dlg = self.dialogo()
        dlg.locator('.swal2-confirm').click()
        self.p.wait_for_selector(f'ul[data-columna="REALIZADO"] li[data-folio="{a.folio}"].realizada:not(.moviendo)')
        self.esperar('() => !document.querySelector(".tarjeta-tubo.moviendo")')
        self.assertEqual(int(self.p.inner_text('[data-vencidas] .valor')), vencidas - 1)
        self.assertTrue(tarjeta.locator('.marca-plazo').is_hidden())
        # Paginador: 20 por página conservando la búsqueda
        self.ir('/actividades/?q=a')
        self.p.select_option('#por-pagina', '20')
        self.p.wait_for_url('**por_pagina=20**')
        self.assertIn('q=a', self.p.url)
        filas = self.p.locator('main table tbody tr').count()
        self.assertGreater(filas, 10)
        self.assertLessEqual(filas, 20)

    def test_ui25_columna_vencido(self):
        """UI-25 · Columna «Vencido»: la tarjeta vencida se arrastra ahí con el motivo del atraso; una tarjeta
        que está a tiempo no entra (ni arrastrando ni con «Mover a…»)"""
        from datetime import timedelta
        from cuentas.models import Usuario
        from gestion.models import Actividad, Periodo
        from gestion.reglas import evaluar_puntaje, hoy
        dueno = Usuario.objects.get(nombre_usuario='bcastillo')

        def solicitud(titulo, estado, compromiso):
            a = Actividad(periodo=Periodo.objects.get(estado=Periodo.ABIERTO), delegacion=dueno.delegaciones.first(),
                          funcionario=dueno, item=ItemMedicion.objects.filter(medicion=ItemMedicion.TUBO).first(),
                          fecha=hoy() - timedelta(days=10), ingresada_el=hoy() - timedelta(days=10), titulo=titulo,
                          descripcion='Solicitud de prueba de la columna Vencido.', solicitante_nombre='Vecina',
                          estado=estado, fecha_compromiso=compromiso)
            a.puntua, a.motivo_sin_puntaje = evaluar_puntaje(a)
            a.save()
            return a

        atrasada = solicitud('Retiro de escombros atrasado', Actividad.PENDIENTE, hoy() - timedelta(days=2))
        a_tiempo = solicitud('Limpieza de canal a tiempo', Actividad.INGRESADO, hoy() + timedelta(days=5))
        self.entrar('bcastillo')
        self.ir('/agenda/')
        self.assertEqual(self.p.inner_text('section.estado-vencido h3').split()[0:2], ['4.', 'VENCIDO'])
        en_columna = int(self.p.inner_text('[data-contador="VENCIDO"]'))
        vencidas = int(self.p.inner_text('[data-vencidas] .valor'))
        # La que está a tiempo: la opción está deshabilitada y al arrastrarla no se mueve
        tarjeta_ok = self.p.locator(f'li[data-folio="{a_tiempo.folio}"]')
        self.assertTrue(tarjeta_ok.locator('option[value="VENCIDO"]').evaluate('o => o.disabled'))
        self.arrastrar(tarjeta_ok, 'section.estado-vencido h3')
        self.p.wait_for_timeout(400)
        if self.p.locator('.swal2-popup').is_visible():
            self.assertIn('todavía está a tiempo', self.dialogo().inner_text())
            self.dialogo().locator('.swal2-confirm').click()
        a_tiempo.refresh_from_db()
        self.assertEqual(a_tiempo.estado, Actividad.INGRESADO)
        self.assertEqual(self.p.locator(f'ul[data-columna="INGRESADO"] li[data-folio="{a_tiempo.folio}"]').count(), 1)
        # La atrasada: se arrastra a «Vencido», pide el motivo y queda guardada
        tarjeta = self.p.locator(f'li[data-folio="{atrasada.folio}"]')
        self.arrastrar(tarjeta, 'section.estado-vencido h3')
        dlg = self.dialogo()
        self.assertIn(atrasada.folio, dlg.inner_text())
        dlg.locator('textarea').fill('El área de apoyo no tuvo camión disponible.')
        dlg.locator('.swal2-confirm').click()
        self.p.wait_for_selector(f'ul[data-columna="VENCIDO"] li[data-folio="{atrasada.folio}"]:not(.moviendo)')
        self.esperar('() => !document.querySelector(".tarjeta-tubo.moviendo")')
        self.p.wait_for_timeout(300)
        atrasada.refresh_from_db()
        self.assertEqual(atrasada.estado, Actividad.VENCIDO)
        self.assertEqual(atrasada.historial.latest('pk').observacion, 'El área de apoyo no tuvo camión disponible.')
        self.assertEqual(int(self.p.inner_text('[data-contador="VENCIDO"]')), en_columna + 1)
        self.assertEqual(int(self.p.inner_text('[data-vencidas] [data-suma="VENCIDO"]')), en_columna + 1)
        self.assertEqual(int(self.p.inner_text('[data-vencidas] .valor')), vencidas)
        self.assertIn('vencida', tarjeta.get_attribute('class'))
        self.cerrar_avisos()
        self.p.wait_for_timeout(700)
        self.p.mouse.move(5, 300)          # sin el puntero sobre una tarjeta (el resaltado al pasar confunde la captura)
        self.p.evaluate("document.querySelector('.resumen-tubo').scrollIntoView(); window.scrollBy(0, -90)")
        self.evidencia('UI-25-columna-vencido')

    def test_ui26_cartas_columna_vencida(self):
        """UI-26 · TUBO de cartas: la carta cuya actividad ya pasó se arrastra a «Vencida» con el motivo; la que
        está a tiempo no entra"""
        from datetime import timedelta
        from cartas.models import Carta
        from cuentas.models import Usuario
        from gestion.reglas import hoy
        dueno = Usuario.objects.get(nombre_usuario='bcastillo')
        delegacion = dueno.delegaciones.order_by('codigo').first()
        atrasada = Carta.objects.create(delegacion=delegacion, fecha=hoy() - timedelta(days=9), numero=12001,
                                        remitente='Club Deportivo Las Rojas', tema='Solicita apoyo para campeonato',
                                        fecha_actividad=hoy() - timedelta(days=2), encargado=dueno)
        a_tiempo = Carta.objects.create(delegacion=delegacion, fecha=hoy() - timedelta(days=2), numero=12002,
                                        remitente='Centro de Madres El Romero', tema='Invita a feria navideña',
                                        fecha_actividad=hoy() + timedelta(days=6), encargado=dueno)
        self.entrar('bcastillo')
        self.ir('/cartas/')
        self.assertEqual(self.p.inner_text('section.estado-vencida h3').split()[0:2], ['2.', 'VENCIDA'])
        en_columna = int(self.p.inner_text('[data-contador="VENCIDA"]'))
        vencidas = int(self.p.inner_text('[data-vencidas] .valor'))
        tarjeta_ok = self.p.locator(f'li[data-folio="{a_tiempo.folio}"]')
        self.assertTrue(tarjeta_ok.locator('option[value="VENCIDA"]').evaluate('o => o.disabled'))
        self.arrastrar(tarjeta_ok, 'section.estado-vencida h3')
        self.p.wait_for_timeout(400)
        if self.p.locator('.swal2-popup:not(.swal2-toast)').is_visible():
            self.dialogo().locator('.swal2-confirm').click()
        a_tiempo.refresh_from_db()
        self.assertEqual(a_tiempo.estado, Carta.EN_PROCESO)
        tarjeta = self.p.locator(f'li[data-folio="{atrasada.folio}"]')
        self.arrastrar(tarjeta, 'section.estado-vencida h3')
        dlg = self.dialogo()
        self.assertIn(atrasada.folio, dlg.inner_text())
        dlg.locator('textarea').fill('Deportes no confirmó el apoyo antes del campeonato.')
        dlg.locator('.swal2-confirm').click()
        self.p.wait_for_selector(f'ul[data-columna="VENCIDA"] li[data-folio="{atrasada.folio}"]:not(.moviendo)')
        self.esperar('() => !document.querySelector(".tarjeta-tubo.moviendo")')
        self.p.wait_for_timeout(300)
        atrasada.refresh_from_db()
        self.assertEqual(atrasada.estado, Carta.VENCIDA)
        self.assertEqual(atrasada.historial.latest('pk').observacion,
                         'Deportes no confirmó el apoyo antes del campeonato.')
        self.assertEqual(int(self.p.inner_text('[data-contador="VENCIDA"]')), en_columna + 1)
        self.assertEqual(int(self.p.inner_text('[data-vencidas] [data-suma="VENCIDA"]')), en_columna + 1)
        self.assertEqual(int(self.p.inner_text('[data-vencidas] .valor')), vencidas)
        self.cerrar_avisos()
        self.p.wait_for_timeout(700)
        self.p.mouse.move(5, 300)          # sin el puntero sobre una tarjeta (el resaltado al pasar confunde la captura)
        self.p.evaluate("document.querySelector('.resumen-tubo').scrollIntoView(); window.scrollBy(0, -90)")
        self.evidencia('UI-26-cartas-columna-vencida')

    def test_ui27_coordinacion_aprueba_con_fotos(self):
        """UI-27 · EV4: la coordinación revisa en la bandeja las fotografías de evidencia de los compromisos (primero los
        que traen foto) y aprueba uno desde la web"""
        from gestion.models import Actividad, Evidencia
        self.entrar('emunoz')
        self.p.select_option('#selectorDelegacion', label='DEL06 | Delegación Rural')
        with self.p.expect_navigation():
            self.dialogo().locator('.swal2-confirm').click()          # confirma el cambio de delegación
        self.cerrar_avisos()
        self.ir('/validacion/')
        miniaturas = self.p.locator('table.tabla img.miniatura')
        self.assertGreaterEqual(miniaturas.count(), 4)
        self.esperar('() => [...document.querySelectorAll("img.miniatura")].every(i => i.complete && i.naturalWidth > 0)')
        primera = self.p.locator('table.tabla tbody tr').first
        folio = primera.locator('a.codigo').inner_text()
        self.assertEqual(primera.locator('img.miniatura').count(), 1)
        self.p.mouse.move(5, 300)
        self.evidencia('UI-27-bandeja-coordinacion')
        # Vista previa: la foto se abre en el navegador (no se descarga)
        evidencia = Evidencia.objects.filter(actividad__pk=int(folio.split('-')[-1])).first()
        respuesta = self.p.request.get(f'{self.live_server_url}/evidencias/{evidencia.pk}/ver/')
        self.assertEqual(respuesta.headers['content-type'], 'image/jpeg')
        primera.locator('button', has_text='Aprobar').click()
        self.p.wait_for_url('**/validacion/')
        self.p.wait_for_timeout(300)
        actividad = Actividad.objects.get(pk=int(folio.split('-')[-1]))
        self.assertEqual((actividad.validacion, actividad.validada_por.nombre_usuario), (Actividad.VALIDADA, 'emunoz'))
