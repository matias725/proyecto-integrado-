"""
Paginador con 10, 20, 50 o 100 registros por página (pizarra del profesor: «habilitar paginador»).

Prefijo PH.
"""

from django.urls import reverse

from core.paginacion import OPCIONES_POR_PAGINA, por_pagina

from .test_matriz import BaseMatriz


class PaginacionTests(BaseMatriz):

    def test_cantidad_por_pagina(self):
        """PH-01 · Los listados muestran 10, 20, 50 o 100 por página; otro valor vuelve a 10"""
        self.entrar('arojas')
        for n in OPCIONES_POR_PAGINA:
            r = self.client.get(reverse('actividades'), {'por_pagina': n})
            self.assertEqual(r.context['pagina'].paginator.per_page, n)
        for malo in ('7', '100000', 'abc', '-20'):
            r = self.client.get(reverse('actividades'), {'por_pagina': malo})
            self.assertEqual(r.context['pagina'].paginator.per_page, 10, malo)

    def test_selector_conserva_los_filtros(self):
        """PH-02 · El selector «Mostrar N por página» conserva búsqueda y filtros, y la paginación conserva la cantidad"""
        self.entrar('arojas')
        r = self.client.get(reverse('actividades'), {'q': 'taller', 'por_pagina': 20})
        self.assertContains(r, 'name="por_pagina"')
        self.assertContains(r, '<input type="hidden" name="q" value="taller">', html=True)
        for n in OPCIONES_POR_PAGINA:
            self.assertContains(r, f'<option value="{n}"')
        if r.context['pagina'].has_next():
            self.assertContains(r, 'por_pagina=20')

    def test_todos_los_listados(self):
        """PH-03 · El selector está en los mantenedores, atenciones, compromisos, cartas y auditoría"""
        self.entrar('admin', delegacion='DEL06')
        for nombre, extra in (('usuarios_lista', {}), ('atenciones_lista', {}), ('agenda', {'vista': 'tabla'}),
                              ('cartas', {'vista': 'tabla', 'periodo': 'todos'}), ('auditoria', {})):
            r = self.client.get(reverse(nombre), {'por_pagina': 50, **extra})
            self.assertEqual(r.status_code, 200, nombre)
            self.assertEqual(r.context['pagina'].paginator.per_page, 50, nombre)
        self.assertEqual(por_pagina(type('R', (), {'GET': {}})(), defecto=20), 20)
