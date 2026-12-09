"""
TUBO de cartas (corrección del profesor): hoja «TUBO CARTAS» de la matriz como módulo del SGR.

Prefijo PY. Cubre el registro con sus validaciones, el resumen igual al de la hoja (cantidad por estado
y porcentaje sobre las cartas que aplican), las cartas vencidas, el cambio de estado desde el tablero y
desde la ficha, los permisos por rol y delegación y la exportación a Excel. El arrastre en el navegador
está en pruebas_ui (UI-23).
"""

from datetime import timedelta
from io import BytesIO

from django.urls import reverse
from openpyxl import load_workbook

from cartas.models import Carta, HistorialCarta
from catalogos.models import Delegacion
from core.models import Auditoria
from gestion.models import Organizacion

from .test_matriz import HOY, BaseMatriz


class TuboCartasTests(BaseMatriz):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # Sin las cartas de demostración: cada prueba controla sus conteos
        Carta.objects.all().delete()
        cls.antena = Delegacion.objects.get(codigo='DEL03')

    def carta(self, **campos):
        valores = dict(delegacion=self.rural, fecha=HOY - timedelta(days=3), numero=10500, remitente='Vecina de prueba',
                       tema='Solicita apoyo para una actividad', estado=Carta.EN_PROCESO)
        valores.update(campos)
        return Carta.objects.create(**valores)

    def datos(self, **cambios):
        datos = {'fecha': (HOY - timedelta(days=1)).isoformat(), 'numero': '10993', 'para': Carta.ALCALDESA,
                 'remitente': '  Junta de vecinos   Las Rojas ', 'contacto': '9 1234 5678',
                 'tema': 'Solicita patrocinio para bingo solidario', 'fecha_actividad': (HOY + timedelta(days=10)).isoformat(),
                 'fecha_actividad_hasta': '', 'encargado': self.usuario('bcastillo').pk, 'derivada_a': 'Patrocinios',
                 'estado': Carta.EN_PROCESO, 'pronunciamiento': '', 'observacion': ''}
        datos.update(cambios)
        return datos

    def mover(self, carta, estado, **extra):
        return self.client.post(reverse('carta_mover', args=[carta.pk]), {'estado': estado, **extra},
                                HTTP_ACCEPT='application/json')

    def test_registrar_carta(self):
        """PY-01 · El funcionario registra una carta: queda en su delegación, con folio, historial y auditoría"""
        self.entrar('ftest')
        r = self.client.post(reverse('carta_nueva'), self.datos())
        carta = Carta.objects.get()
        self.assertRedirects(r, reverse('carta_ver', args=[carta.pk]))
        self.assertEqual(carta.delegacion, self.rural)
        self.assertEqual(carta.registrada_por, self.nueva)
        self.assertEqual(carta.remitente, 'Junta de vecinos Las Rojas')     # espacios normalizados
        self.assertEqual(carta.contacto, '+56 9 1234 5678')                 # teléfono normalizado
        self.assertTrue(carta.folio.startswith('CA-2026-'))
        self.assertEqual(carta.historial.get().estado_nuevo, Carta.EN_PROCESO)
        self.assertTrue(Auditoria.objects.filter(evento='ALTA', entidad='cartas', registro=str(carta.pk)).exists())
        r = self.client.get(reverse('carta_ver', args=[carta.pk]))
        self.assertContains(r, 'Solicita patrocinio para bingo solidario')
        self.assertContains(r, 'N.º 10993')

    def test_validaciones(self):
        """PY-02 · No se aceptan fecha futura, contacto inválido, actividad que termina antes de empezar
        ni un encargado u organización de otra delegación"""
        self.entrar('ftest')
        org_ajena = Organizacion.objects.filter(delegacion=self.antena).first()
        r = self.client.post(reverse('carta_nueva'), self.datos(
            fecha=(HOY + timedelta(days=1)).isoformat(), contacto='12', fecha_actividad=HOY.isoformat(),
            fecha_actividad_hasta=(HOY - timedelta(days=2)).isoformat(), encargado=self.usuario('rsilva').pk,
            organizacion=org_ajena.pk, tema='abc'))
        self.assertEqual(r.status_code, 200)
        errores = r.context['form'].errors
        for campo in ('fecha', 'contacto', 'fecha_actividad_hasta', 'encargado', 'organizacion', 'tema'):
            self.assertIn(campo, errores, campo)
        self.assertFalse(Carta.objects.exists())
        # Correo válido como contacto
        r = self.client.post(reverse('carta_nueva'), self.datos(contacto='JJVV.LasRojas@Example.test'))
        self.assertEqual(Carta.objects.get().contacto, 'jjvv.lasrojas@example.test')

    def test_resumen_como_la_hoja(self):
        """PY-03 · Resumen igual al de la hoja: cantidad por estado y porcentaje sobre las que aplican"""
        for estado, n in ((Carta.EN_PROCESO, 3), (Carta.APROBADA, 1), (Carta.FINALIZADA, 2), (Carta.NO_APLICA, 4)):
            for _ in range(n):
                self.carta(estado=estado)
        self.carta(delegacion=self.antena)              # de otra delegación: no se cuenta
        self.entrar('ftest')
        r = self.client.get(reverse('cartas'))
        c = r.context
        self.assertEqual((c['total'], c['aplican'], c['no_aplica']), (10, 6, 4))
        self.assertAlmostEqual(c['pct_resueltas'], 50.0)          # (1 + 2) / 6
        self.assertAlmostEqual(c['pct_en_proceso'], 50.0)         # 3 / 6, «No aplica» no cuenta
        self.assertEqual([col['total'] for col in c['columnas']], [3, 0, 1, 2, 4])   # con la columna «Vencida»
        self.assertContains(r, 'data-tubo-arrastrable')
        self.assertContains(r, 'Mover a…')

    def test_vencidas(self):
        """PY-04 · Una carta en proceso cuya actividad ya pasó queda vencida: tarjeta roja, conteo y filtro"""
        vencida = self.carta(fecha_actividad=HOY - timedelta(days=5), tema='Feria ya realizada')
        proxima = self.carta(fecha_actividad=HOY + timedelta(days=2), tema='Feria del sábado')
        cerrada = self.carta(fecha_actividad=HOY - timedelta(days=5), estado=Carta.FINALIZADA, tema='Feria respondida')
        self.assertTrue(vencida.vencida)
        self.assertEqual(vencida.plazo['clase'], 'vencido')
        self.assertEqual(proxima.plazo, {'texto': 'Actividad en 2 días', 'clase': 'proximo'})
        self.assertFalse(cerrada.vencida)
        self.entrar('ftest')
        r = self.client.get(reverse('cartas'))
        self.assertEqual(r.context['vencidas'], 1)
        self.assertContains(r, 'Vencida · actividad hace 5 días')
        r = self.client.get(reverse('cartas'), {'plazo': 'vencidas'})
        self.assertEqual(r.context['total'], 1)
        self.assertContains(r, 'Feria ya realizada')
        self.assertNotContains(r, 'Feria del sábado')

    def test_mover_desde_el_tablero(self):
        """PY-05 · Mover una carta cambia su estado, la cierra con fecha, deja historial y la saca de vencidas"""
        carta = self.carta(fecha_actividad=HOY - timedelta(days=5))
        self.entrar('ftest')
        r = self.mover(carta, Carta.FINALIZADA, observacion='Se respondió por correo.')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['estado'], Carta.FINALIZADA)
        self.assertFalse(r.json()['vencida'])
        self.assertIsNone(r.json()['plazo'])
        carta.refresh_from_db()
        self.assertEqual((carta.estado, carta.fecha_cierre), (Carta.FINALIZADA, HOY))
        h = carta.historial.first()
        self.assertEqual((h.estado_anterior, h.estado_nuevo, h.observacion),
                         (Carta.EN_PROCESO, Carta.FINALIZADA, 'Se respondió por correo.'))
        # De vuelta a «En proceso»: se reabre y vuelve a estar vencida
        r = self.mover(carta, Carta.EN_PROCESO)
        self.assertTrue(r.json()['vencida'])
        self.assertEqual(r.json()['plazo']['clase'], 'vencido')
        carta.refresh_from_db()
        self.assertIsNone(carta.fecha_cierre)
        self.assertIn('Movida en el TUBO de cartas', carta.historial.first().observacion)
        # Datos no válidos
        self.assertEqual(self.mover(carta, 'INVENTADO').status_code, 400)
        self.assertEqual(self.mover(carta, Carta.EN_PROCESO).status_code, 400)
        self.assertEqual(self.client.get(reverse('carta_mover', args=[carta.pk])).status_code, 405)

    def test_permisos(self):
        """PY-06 · Consulta solo mira; el funcionario no elimina; nadie toca cartas de otra delegación"""
        carta = self.carta()
        ajena = self.carta(delegacion=self.antena)
        self.entrar('lectura', delegacion='DEL06')
        self.assertEqual(self.client.get(reverse('cartas')).status_code, 200)
        self.assertEqual(self.mover(carta, Carta.FINALIZADA).status_code, 403)
        self.assertEqual(self.client.get(reverse('carta_nueva')).status_code, 403)
        self.assertNotContains(self.client.get(reverse('cartas')), 'data-tubo-arrastrable')
        self.entrar('ftest')
        self.assertEqual(self.client.post(reverse('carta_eliminar', args=[carta.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse('carta_ver', args=[ajena.pk])).status_code, 403)
        self.assertEqual(self.mover(ajena, Carta.FINALIZADA).status_code, 403)
        self.assertEqual(self.client.get(reverse('carta_editar', args=[ajena.pk])).status_code, 403)
        ajena.refresh_from_db()
        self.assertEqual(ajena.estado, Carta.EN_PROCESO)
        self.client.logout()
        self.assertEqual(self.mover(carta, Carta.FINALIZADA).status_code, 401)
        # El delegado sí elimina, con auditoría
        self.entrar('arojas')
        r = self.client.post(reverse('carta_eliminar', args=[carta.pk]))
        self.assertRedirects(r, reverse('cartas'))
        self.assertFalse(Carta.objects.filter(pk=carta.pk).exists())
        self.assertTrue(Auditoria.objects.filter(evento='ELIMINACION', entidad='cartas').exists())

    def test_seguimiento_desde_la_ficha(self):
        """PY-07 · «Actualizar seguimiento» cambia estado, pronunciamiento y derivación en un solo paso"""
        carta = self.carta()
        self.entrar('ftest')
        r = self.client.post(reverse('carta_estado', args=[carta.pk]), {
            'estado': Carta.APROBADA, 'pronunciamiento': Carta.DELEGADO, 'derivada_a': 'Patentes',
            'observacion': 'El delegado aprueba el uso de la plaza.'})
        self.assertRedirects(r, reverse('carta_ver', args=[carta.pk]))
        carta.refresh_from_db()
        self.assertEqual((carta.estado, carta.pronunciamiento, carta.derivada_a, carta.fecha_cierre),
                         (Carta.APROBADA, Carta.DELEGADO, 'Patentes', HOY))
        self.assertEqual(HistorialCarta.objects.filter(carta=carta).count(), 1)
        # Sin cambios: se avisa y no se agrega historial
        r = self.client.post(reverse('carta_estado', args=[carta.pk]), {
            'estado': Carta.APROBADA, 'pronunciamiento': Carta.DELEGADO, 'derivada_a': 'Patentes',
            'observacion': 'Nada nuevo que contar.'}, follow=True)
        self.assertMensaje(r, 'No hay cambios')
        self.assertEqual(HistorialCarta.objects.filter(carta=carta).count(), 1)

    def test_editar(self):
        """PY-08 · Editar la carta conserva sus datos y, si cambia el estado, lo deja en el historial"""
        carta = self.carta()
        self.entrar('ftest')
        r = self.client.post(reverse('carta_editar', args=[carta.pk]), self.datos(
            estado=Carta.NO_APLICA, pronunciamiento=Carta.NO_APLICA, observacion='Solo para conocimiento.'))
        self.assertRedirects(r, reverse('carta_ver', args=[carta.pk]))
        carta.refresh_from_db()
        self.assertEqual((carta.estado, carta.fecha_cierre, carta.numero), (Carta.NO_APLICA, HOY, 10993))
        self.assertEqual(carta.historial.get().estado_nuevo, Carta.NO_APLICA)
        self.assertTrue(Auditoria.objects.filter(evento='MODIFICACION', entidad='cartas').exists())

    def test_busqueda_y_filtros(self):
        """PY-09 · Búsqueda por N.º, folio o texto y filtros por estado, destinatario y encargado"""
        a = self.carta(numero=10224, remitente='Club deportivo El Romero', tema='Solicita cancha',
                       encargado=self.usuario('bcastillo'))
        b = self.carta(numero=10993, remitente='Vecina', tema='Agradece apoyo', para=Carta.DELEGADO,
                       estado=Carta.NO_APLICA)
        self.entrar('ftest')

        def folios(**filtros):
            r = self.client.get(reverse('cartas'), {'vista': 'tabla', **filtros})
            return {c.pk for c in r.context['pagina'].object_list}

        self.assertEqual(folios(q='10224'), {a.pk})
        self.assertEqual(folios(q=b.folio), {b.pk})
        self.assertEqual(folios(q='romero'), {a.pk})
        self.assertEqual(folios(estado=Carta.NO_APLICA), {b.pk})
        self.assertEqual(folios(para=Carta.DELEGADO), {b.pk})
        self.assertEqual(folios(encargado=self.usuario('bcastillo').pk), {a.pk})
        self.assertEqual(folios(encargado='ninguno'), {b.pk})

    def test_exportar(self):
        """PY-10 · La exportación trae las columnas de la hoja TUBO CARTAS, solo lo filtrado, y se audita"""
        self.carta(tema='Carta en proceso', remitente='Remitente uno')
        self.carta(tema='Carta finalizada', estado=Carta.FINALIZADA, pronunciamiento=Carta.GABINETE)
        self.entrar('ftest')
        r = self.client.get(reverse('cartas_exportar'), {'estado': Carta.FINALIZADA})
        self.assertEqual(r.status_code, 200)
        hoja = load_workbook(BytesIO(r.content)).active
        filas = [[c for c in fila] for fila in hoja.iter_rows(values_only=True)]
        encabezado = next(f for f in filas if f and f[0] == 'Folio')
        for columna in ('N.º', 'Para', 'Remite', 'Fono o correo de contacto', 'Actividad o tema',
                        'Fecha de la actividad', 'Encargado de seguimiento', 'Estado', 'Pronunciamiento',
                        'Derivada a', 'Observación'):
            self.assertIn(columna, encabezado)
        datos = [f for f in filas[filas.index(encabezado) + 1:] if f and f[0]]
        self.assertEqual(len(datos), 1)
        self.assertIn('Carta finalizada', datos[0])
        self.assertTrue(Auditoria.objects.filter(evento='EXPORTACION', entidad='cartas').exists())

    def test_menu_y_demo(self):
        """PY-11 · «TUBO de cartas» aparece en el menú de quien puede verlo y la demostración trae cartas ficticias"""
        self.entrar('ftest')
        self.assertContains(self.client.get(reverse('inicio')), 'TUBO de cartas')
        from cartas.inicial import cargar_demo_cartas
        cargar_demo_cartas()
        self.assertTrue(Carta.objects.filter(delegacion=self.rural).exists())
        self.assertTrue(any(c.vencida for c in Carta.objects.all()))

    # --- EV3 · Columna «Vencida» (igual que en el TUBO de compromisos) ---

    def test_mover_a_vencida(self):
        """PY-12 · Columna «Vencida»: la carta cuya actividad ya pasó se mueve ahí con el motivo; sigue contando
        como vencida y como pendiente en los porcentajes, y después se puede finalizar"""
        carta = self.carta(fecha_actividad=HOY - timedelta(days=4), tema='Feria ya realizada')
        self.carta(estado=Carta.FINALIZADA)
        self.entrar('ftest')
        r = self.mover(carta, Carta.VENCIDA, observacion='La unidad de Patrocinios no respondió a tiempo.')
        self.assertEqual(r.status_code, 200)
        datos = r.json()
        self.assertEqual((datos['estado'], datos['nombre'], datos['vencida']), (Carta.VENCIDA, 'Vencida', True))
        carta.refresh_from_db()
        self.assertEqual(carta.estado, Carta.VENCIDA)
        self.assertIsNone(carta.fecha_cierre)
        h = carta.historial.get()
        self.assertEqual((h.estado_anterior, h.estado_nuevo), (Carta.EN_PROCESO, Carta.VENCIDA))
        self.assertEqual(h.observacion, 'La unidad de Patrocinios no respondió a tiempo.')
        c = self.client.get(reverse('cartas')).context
        self.assertEqual((c['vencidas'], c['en_vencida'], c['aplican']), (1, 1, 2))
        self.assertAlmostEqual(c['pct_resueltas'], 50.0)          # 1 finalizada de 2 que aplican
        self.assertEqual([col['codigo'] for col in c['columnas']],
                         ['EN_PROCESO', 'VENCIDA', 'APROBADA', 'FINALIZADA', 'NO_APLICA'])
        r = self.mover(carta, Carta.FINALIZADA).json()
        self.assertEqual((r['estado'], r['vencida']), (Carta.FINALIZADA, False))
        carta.refresh_from_db()
        self.assertEqual(carta.fecha_cierre, HOY)

    def test_vencida_solo_si_la_actividad_paso(self):
        """PY-13 · No pasa a «Vencida» una carta a tiempo o sin fecha de actividad: ni por el tablero, ni por la
        URL, ni desde la ficha, ni al registrarla; la opción del menú aparece deshabilitada"""
        a_tiempo = self.carta(fecha_actividad=HOY + timedelta(days=3), tema='Feria del sábado')
        sin_fecha = self.carta(tema='Saludo de la junta')
        self.entrar('ftest')
        for carta in (a_tiempo, sin_fecha):
            r = self.mover(carta, Carta.VENCIDA)
            self.assertEqual(r.status_code, 400)
            carta.refresh_from_db()
            self.assertEqual(carta.estado, Carta.EN_PROCESO)
        self.assertIn('todavía está a tiempo', self.mover(a_tiempo, Carta.VENCIDA).json()['error'])
        self.assertIn('no tiene fecha de actividad', self.mover(sin_fecha, Carta.VENCIDA).json()['error'])
        r = self.client.get(reverse('carta_ver', args=[a_tiempo.pk]))
        self.assertNotIn(Carta.VENCIDA, dict(r.context['form_estado'].fields['estado'].choices))
        self.client.post(reverse('carta_estado', args=[a_tiempo.pk]),
                         {'estado': Carta.VENCIDA, 'observacion': 'Intento forzado'})
        a_tiempo.refresh_from_db()
        self.assertEqual(a_tiempo.estado, Carta.EN_PROCESO)
        html = self.client.get(reverse('cartas')).content.decode()
        self.assertIn('data-columna="VENCIDA" data-nombre="Vencida" data-solo-vencidas=', html)
        self.assertIn('<option value="VENCIDA" data-solo-vencidas disabled>Vencida</option>', html)
        r = self.client.get(reverse('carta_nueva'))
        self.assertNotIn(Carta.VENCIDA, dict(r.context['form'].fields['estado'].choices))

    def test_vencida_en_filtros_y_edicion(self):
        """PY-14 · El filtro de vencidas trae las de la columna y las que faltan por mover; al editar, una carta
        «Vencida» no puede quedar con la actividad en el futuro"""
        en_columna = self.carta(estado=Carta.VENCIDA, fecha_actividad=HOY - timedelta(days=8), tema='En la columna')
        por_mover = self.carta(fecha_actividad=HOY - timedelta(days=1), tema='Por mover')
        self.carta(fecha_actividad=HOY + timedelta(days=2), tema='A tiempo')
        self.entrar('arojas')
        r = self.client.get(reverse('cartas'), {'plazo': 'vencidas', 'vista': 'tabla'})
        self.assertEqual({c.pk for c in r.context['pagina'].object_list}, {en_columna.pk, por_mover.pk})
        r = self.client.get(reverse('cartas'), {'plazo': 'semana', 'vista': 'tabla'})
        self.assertNotIn(en_columna.pk, [c.pk for c in r.context['pagina'].object_list])
        datos = self.datos(estado=Carta.VENCIDA, fecha_actividad=(HOY + timedelta(days=5)).isoformat())
        r = self.client.post(reverse('carta_editar', args=[en_columna.pk]), datos)
        self.assertEqual(r.status_code, 200)
        self.assertIn('estado', r.context['form'].errors)
        en_columna.refresh_from_db()
        self.assertEqual(en_columna.fecha_actividad, HOY - timedelta(days=8))

    def test_demo_columna_vencida(self):
        """PY-15 · Demostración: la mitad de las cartas vencidas parte en «Vencida»; si la columna ya tiene
        cartas no se toca nada"""
        from cartas.inicial import _demo_columna_vencida
        for d in (1, 2, 3, 4, 5):
            self.carta(fecha_actividad=HOY - timedelta(days=d))
        a_tiempo = self.carta(fecha_actividad=HOY + timedelta(days=2))
        vencidas = list(Carta.objects.filter(estado=Carta.EN_PROCESO, fecha_actividad__lt=HOY).order_by('id'))
        _demo_columna_vencida()
        movidas = set(Carta.objects.filter(estado=Carta.VENCIDA).values_list('pk', flat=True))
        self.assertEqual(movidas, {c.pk for c in vencidas[::2]})
        self.assertEqual(HistorialCarta.objects.filter(estado_nuevo=Carta.VENCIDA).count(), 3)
        a_tiempo.refresh_from_db()
        self.assertEqual(a_tiempo.estado, Carta.EN_PROCESO)
        _demo_columna_vencida()
        self.assertEqual(set(Carta.objects.filter(estado=Carta.VENCIDA).values_list('pk', flat=True)), movidas)
