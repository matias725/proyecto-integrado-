"""
TUBO en tarjetas arrastrable (corrección del profesor): mover una solicitud a otra columna cambia su estado.

Prefijo PW. El arrastre en el navegador está en pruebas_ui (UI-22); aquí se prueban las reglas del servidor,
que son las mismas de la ficha de la actividad: solo el responsable o el delegado, período abierto,
fecha de cierre al quedar realizada, historial y auditoría.
"""

from datetime import date, timedelta

from django.urls import reverse

from core.models import Auditoria
from gestion.models import Actividad, HistorialActividad, Periodo

from .test_matriz import HOY, BaseMatriz


class TuboArrastrableTests(BaseMatriz):

    def compromiso(self, **campos):
        valores = dict(estado=Actividad.INGRESADO, fecha_compromiso=HOY + timedelta(days=5), titulo='Solicitud TUBO')
        valores.update(campos)
        return self.actividad(**valores)

    def mover(self, actividad, estado, **extra):
        return self.client.post(reverse('actividad_mover', args=[actividad.pk]), {'estado': estado, **extra},
                                HTTP_ACCEPT='application/json')

    def test_responsable_mueve_su_tarjeta(self):
        """PW-01 · El responsable mueve su solicitud: cambia el estado, queda en el historial y en la auditoría"""
        a = self.compromiso()
        self.entrar('ftest')
        r = self.mover(a, Actividad.EN_PROCESO)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['estado'], Actividad.EN_PROCESO)
        a.refresh_from_db()
        self.assertEqual(a.estado, Actividad.EN_PROCESO)
        self.assertIsNone(a.fecha_cierre)
        h = HistorialActividad.objects.get(actividad=a)
        self.assertEqual((h.estado_anterior, h.estado_nuevo), (Actividad.INGRESADO, Actividad.EN_PROCESO))
        self.assertIn('Movida en el TUBO', h.observacion)
        self.assertTrue(Auditoria.objects.filter(evento='CAMBIO_ESTADO', registro=str(a.pk)).exists())

    def test_realizado_cierra_y_guarda_la_respuesta(self):
        """PW-02 · Al soltar en «Realizado» la solicitud se cierra con la fecha de hoy y guarda la respuesta"""
        a = self.compromiso(estado=Actividad.PENDIENTE, fecha_compromiso=HOY - timedelta(days=2))
        self.assertTrue(a.vencida)
        self.entrar('ftest')
        r = self.mover(a, Actividad.REALIZADO, observacion='Se instaló la luminaria en el pasaje.')
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()['vencida'])
        a.refresh_from_db()
        self.assertEqual((a.estado, a.fecha_cierre), (Actividad.REALIZADO, HOY))
        self.assertEqual(a.historial.get().observacion, 'Se instaló la luminaria en el pasaje.')
        # Si se devuelve a «Pendiente», se reabre y vuelve a quedar vencida
        r = self.mover(a, Actividad.PENDIENTE)
        a.refresh_from_db()
        self.assertTrue(r.json()['vencida'])
        self.assertIsNone(a.fecha_cierre)

    def test_otro_funcionario_no_puede_mover(self):
        """PW-03 · Un funcionario no mueve la solicitud de otro; el delegado sí puede"""
        a = self.compromiso()
        self.entrar('bcastillo')
        r = self.mover(a, Actividad.PENDIENTE)
        self.assertEqual(r.status_code, 403)
        a.refresh_from_db()
        self.assertEqual(a.estado, Actividad.INGRESADO)
        self.assertTrue(Auditoria.objects.filter(evento='ACCESO_DENEGADO').exists())
        self.entrar('arojas')
        self.assertEqual(self.mover(a, Actividad.PENDIENTE).status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.estado, Actividad.PENDIENTE)

    def test_periodo_cerrado_no_se_mueve(self):
        """PW-04 · En un período cerrado las tarjetas no se mueven (ni por la URL)"""
        cerrado = Periodo.objects.create(nombre='Trimestre de prueba cerrado', inicio=date(2025, 1, 1),
                                         termino=date(2025, 3, 31), estado=Periodo.CERRADO)
        a = self.compromiso(periodo=cerrado, fecha=date(2025, 2, 3), ingresada_el=date(2025, 2, 3),
                            fecha_compromiso=date(2025, 2, 10))
        self.entrar('ftest')
        r = self.mover(a, Actividad.REALIZADO)
        self.assertEqual(r.status_code, 409)
        a.refresh_from_db()
        self.assertEqual(a.estado, Actividad.INGRESADO)

    def test_datos_no_validos(self):
        """PW-05 · Estado inexistente o el mismo estado se rechazan; solo se acepta POST; sin sesión no entra"""
        a = self.compromiso()
        self.entrar('ftest')
        self.assertEqual(self.mover(a, 'INVENTADO').status_code, 400)
        self.assertEqual(self.mover(a, Actividad.INGRESADO).status_code, 400)
        self.assertEqual(self.client.get(reverse('actividad_mover', args=[a.pk])).status_code, 405)
        self.client.logout()
        self.assertEqual(self.mover(a, Actividad.PENDIENTE).status_code, 401)
        a.refresh_from_db()
        self.assertEqual(a.estado, Actividad.INGRESADO)
        self.assertFalse(a.historial.exists())

    def test_tablero_marca_solo_lo_que_se_puede_mover(self):
        """PW-06 · En el TUBO solo son arrastrables las tarjetas que el usuario puede mover"""
        propia = self.compromiso(titulo='Solicitud propia')
        ajena = self.compromiso(funcionario=self.usuario('bcastillo'), titulo='Solicitud ajena')
        self.entrar('ftest')
        r = self.client.get(reverse('agenda'))
        self.assertContains(r, 'data-tubo-arrastrable')
        self.assertContains(r, reverse('actividad_mover', args=[propia.pk]))
        self.assertNotContains(r, reverse('actividad_mover', args=[ajena.pk]))
        self.assertContains(r, 'Mover a…')
        self.entrar('arojas')
        r = self.client.get(reverse('agenda'))
        self.assertContains(r, reverse('actividad_mover', args=[ajena.pk]))

    def test_tarjeta_vencida(self):
        """PW-07 · Tarjeta vencida (corrección del profesor): resumen «Vencidas», tarjeta roja con días de atraso
        y marca «Vence en N días» para lo próximo"""
        vencida = self.compromiso(titulo='Poda atrasada', fecha_compromiso=HOY - timedelta(days=4))
        proxima = self.compromiso(titulo='Poda de esta semana', fecha_compromiso=HOY + timedelta(days=3))
        self.compromiso(titulo='Poda lejana', fecha_compromiso=HOY + timedelta(days=20))
        self.compromiso(titulo='Poda hecha', estado=Actividad.REALIZADO, fecha_compromiso=HOY - timedelta(days=4))
        self.assertEqual(vencida.plazo, {'texto': 'Vencida · 4 días de atraso', 'clase': 'vencido'})
        self.assertEqual(proxima.plazo, {'texto': 'Vence en 3 días', 'clase': 'proximo'})
        self.entrar('ftest')
        r = self.client.get(reverse('agenda'))
        self.assertEqual(r.context['vencidas'], 1)
        html = r.content.decode()
        self.assertIn('tubo-vencidas rojo', html)
        self.assertIn(f'data-folio="{vencida.folio}" data-vencida', html)
        self.assertIn('Vencida · 4 días de atraso', html)
        self.assertIn('Vence en 3 días', html)
        # La tarjeta «Vencidas» filtra solo esas
        r = self.client.get(reverse('agenda'), {'plazo': 'vencidas', 'vista': 'tabla'})
        self.assertEqual([a.pk for a in r.context['pagina'].object_list], [vencida.pk])
        self.assertContains(r, 'compromiso-vencido')

    def test_mover_informa_el_plazo(self):
        """PW-08 · Al mover una tarjeta, el servidor devuelve su marca de plazo para repintarla"""
        a = self.compromiso(fecha_compromiso=HOY - timedelta(days=2))
        self.entrar('ftest')
        r = self.mover(a, Actividad.EN_PROCESO).json()
        self.assertEqual((r['vencida'], r['plazo']['clase']), (True, 'vencido'))
        r = self.mover(a, Actividad.REALIZADO).json()
        self.assertEqual((r['vencida'], r['plazo']), (False, None))

    # --- EV3 · Columna «Vencido» (corrección del profesor: mover la tarjeta vencida a su propia columna) ---

    def test_mover_a_vencido(self):
        """PW-09 · Columna «Vencido»: una solicitud con la fecha de compromiso pasada se mueve ahí con el motivo
        del atraso; sigue contando como vencida y después se puede cerrar como realizada"""
        a = self.compromiso(estado=Actividad.EN_PROCESO, fecha_compromiso=HOY - timedelta(days=3))
        self.entrar('ftest')
        r = self.mover(a, Actividad.VENCIDO, observacion='El área de apoyo no respondió a tiempo.')
        self.assertEqual(r.status_code, 200)
        datos = r.json()
        self.assertEqual((datos['estado'], datos['nombre'], datos['vencida']), (Actividad.VENCIDO, 'Vencido', True))
        self.assertEqual(datos['plazo']['clase'], 'vencido')
        a.refresh_from_db()
        self.assertEqual(a.estado, Actividad.VENCIDO)
        self.assertIsNone(a.fecha_cierre)
        h = a.historial.get()
        self.assertEqual((h.estado_anterior, h.estado_nuevo), (Actividad.EN_PROCESO, Actividad.VENCIDO))
        self.assertEqual(h.observacion, 'El área de apoyo no respondió a tiempo.')
        r = self.client.get(reverse('agenda'))
        self.assertEqual(r.context['vencidas'], 1)
        self.assertEqual(r.context['en_vencido'], 1)
        columna = next(c for c in r.context['columnas'] if c['codigo'] == Actividad.VENCIDO)
        self.assertEqual([f.pk for f in columna['filas']], [a.pk])
        # Desde «Vencido» se cierra como realizada (fuera de plazo)
        r = self.mover(a, Actividad.REALIZADO).json()
        self.assertEqual((r['estado'], r['vencida']), (Actividad.REALIZADO, False))
        a.refresh_from_db()
        self.assertEqual(a.fecha_cierre, HOY)

    def test_vencido_solo_si_la_fecha_paso(self):
        """PW-10 · No pasa a «Vencido» una solicitud que todavía está a tiempo: ni arrastrando, ni por la URL,
        ni desde la ficha; en el menú «Mover a…» la opción aparece deshabilitada"""
        a_tiempo = self.compromiso(fecha_compromiso=HOY + timedelta(days=2), titulo='A tiempo')
        hoy_vence = self.compromiso(fecha_compromiso=HOY, titulo='Vence hoy')
        self.entrar('ftest')
        for actividad in (a_tiempo, hoy_vence):
            r = self.mover(actividad, Actividad.VENCIDO)
            self.assertEqual(r.status_code, 400)
            self.assertIn('todavía está a tiempo', r.json()['error'])
            actividad.refresh_from_db()
            self.assertEqual(actividad.estado, Actividad.INGRESADO)
            self.assertFalse(actividad.historial.exists())
        # Ficha de la actividad: «Vencido» no se ofrece y, si se fuerza, se rechaza
        r = self.client.get(reverse('actividad_ver', args=[a_tiempo.pk]))
        self.assertNotIn(Actividad.VENCIDO, dict(r.context['form_estado'].fields['estado'].choices))
        self.client.post(reverse('actividad_estado', args=[a_tiempo.pk]),
                         {'estado': Actividad.VENCIDO, 'observacion': 'Intento forzado'})
        a_tiempo.refresh_from_db()
        self.assertEqual(a_tiempo.estado, Actividad.INGRESADO)
        # Tablero: la columna declara la regla y la opción del menú queda deshabilitada para esta tarjeta
        html = self.client.get(reverse('agenda')).content.decode()
        self.assertIn('data-columna="VENCIDO" data-nombre="Vencido" data-solo-vencidas=', html)
        self.assertIn('<option value="VENCIDO" data-solo-vencidas disabled>Vencido</option>', html)
        # Una actividad nueva no nace vencida
        r = self.client.get(reverse('actividad_nueva'))
        self.assertNotIn(Actividad.VENCIDO, dict(r.context['form'].fields['estado'].choices))

    def test_vencido_en_columnas_filtros_y_resumen(self):
        """PW-11 · El TUBO tiene 5 columnas (Vencido entre En proceso y Realizado); «Vencido» cuenta como vencida
        en el resumen y en el filtro, y como no resuelta en la tasa de resolución"""
        en_columna = self.compromiso(estado=Actividad.VENCIDO, fecha_compromiso=HOY - timedelta(days=6))
        por_mover = self.compromiso(estado=Actividad.PENDIENTE, fecha_compromiso=HOY - timedelta(days=1))
        self.compromiso(estado=Actividad.PENDIENTE, fecha_compromiso=HOY + timedelta(days=3))
        self.compromiso(estado=Actividad.REALIZADO, fecha_compromiso=HOY - timedelta(days=2))
        self.entrar('ftest')
        r = self.client.get(reverse('agenda'))
        self.assertEqual([c['codigo'] for c in r.context['columnas']],
                         ['INGRESADO', 'PENDIENTE', 'EN_PROCESO', 'VENCIDO', 'REALIZADO'])
        self.assertEqual((r.context['vencidas'], r.context['en_vencido']), (2, 1))
        self.assertEqual(r.context['porcentaje'], 25)
        self.assertContains(r, 'data-tasa="REALIZADO|INGRESADO PENDIENTE EN_PROCESO VENCIDO REALIZADO"')
        self.assertContains(r, 'columnas-tubo columnas-5')
        r = self.client.get(reverse('agenda'), {'plazo': 'vencidas', 'vista': 'tabla'})
        self.assertEqual({a.pk for a in r.context['pagina'].object_list}, {en_columna.pk, por_mover.pk})
        r = self.client.get(reverse('agenda'), {'plazo': 'semana', 'vista': 'tabla'})
        self.assertNotIn(en_columna.pk, [a.pk for a in r.context['pagina'].object_list])
        # Tablero del funcionario: el mismo criterio de vencidas
        self.assertEqual(self.client.get(reverse('tablero')).context['vencidas'], 2)

    def test_demo_columna_vencido(self):
        """PW-12 · Datos de demostración: la mitad de lo vencido parte en «Vencido» y la otra mitad queda por
        mover; si la columna ya tiene tarjetas no se toca nada"""
        from gestion.inicial import _demo_columna_vencido
        base = Actividad.objects.filter(periodo=self.periodo)
        base.filter(estado=Actividad.VENCIDO).update(estado=Actividad.PENDIENTE)   # columna vacía
        for d in (1, 2, 3, 4):
            self.compromiso(estado=Actividad.PENDIENTE, fecha_compromiso=HOY - timedelta(days=d))
        a_tiempo = self.compromiso(estado=Actividad.PENDIENTE, fecha_compromiso=HOY + timedelta(days=4))
        vencidas = list(base.filter(fecha_compromiso__lt=HOY).exclude(estado=Actividad.REALIZADO).order_by('id'))
        _demo_columna_vencido(self.periodo)
        movidas = set(base.filter(estado=Actividad.VENCIDO).values_list('pk', flat=True))
        self.assertEqual(movidas, {a.pk for a in vencidas[::2]})
        self.assertEqual(len(movidas), (len(vencidas) + 1) // 2)
        self.assertTrue(HistorialActividad.objects.filter(actividad_id__in=movidas, estado_nuevo=Actividad.VENCIDO)
                        .count() >= len(movidas))
        a_tiempo.refresh_from_db()
        self.assertEqual(a_tiempo.estado, Actividad.PENDIENTE)
        _demo_columna_vencido(self.periodo)
        self.assertEqual(set(base.filter(estado=Actividad.VENCIDO).values_list('pk', flat=True)), movidas)
