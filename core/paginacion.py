"""
Paginación común de los listados (corrección del profesor: «habilitar paginador 10, 20, 50, 100»).

Cada listado pagina con paginar(request, consulta): respeta ?por_pagina= solo si es una de las
opciones permitidas, así nadie puede pedir 100.000 filas por la URL.
"""

from django.conf import settings
from django.core.paginator import Paginator

OPCIONES_POR_PAGINA = (10, 20, 50, 100)


def por_pagina(request, defecto=None):
    defecto = defecto or settings.SGR_POR_PAGINA
    valor = request.GET.get('por_pagina', '')
    return int(valor) if valor.isdigit() and int(valor) in OPCIONES_POR_PAGINA else defecto


def paginar(request, consulta, defecto=None):
    pagina = Paginator(consulta, por_pagina(request, defecto)).get_page(request.GET.get('pagina'))
    pagina.opciones_por_pagina = OPCIONES_POR_PAGINA
    return pagina
