"""
Genera la matriz de pruebas funcionales de la EV2 (docs/pruebas/matriz_pruebas_sgr_ev2.xlsx).

1. Ejecuta las pruebas automatizadas (pruebas/ y, con --ui, pruebas_ui/).
2. Cruza cada caso funcional con las pruebas que lo verifican y marca el estado.
3. Agrega las hojas de pruebas automatizadas, estrés, umbrales y pendientes.

Uso:  python scripts/generar_matriz_pruebas.py [--ui] [--estres docs/pruebas/estres/local]
"""

import argparse
import csv
import os
import sys
import time
import unittest
from datetime import date, datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sgr.settings')
os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', 'true')

import django  # noqa: E402

django.setup()

from django.test.utils import get_runner  # noqa: E402
from django.conf import settings  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

NOTA_ESTRES = ('Lectura: el cuello de botella es el inicio de sesión simultáneo (cada acceso calcula el hash '
                   'PBKDF2 de la contraseña, ~0,3 s de CPU). Al subir 50-100 usuarios a razón de 10-20 por segundo, '
                   'la CPU llega al 100 % mientras ingresan; una vez dentro, las páginas vuelven a responder en '
                   'decenas de milisegundos. En la corrida local Locust compartía la misma CPU que el servidor; '
                   'en AWS (t3.small) las latencias incluyen ~150 ms de red entre Chile y us-east-1. '
                   'Mejora propuesta: más vCPU o un balanceador con dos instancias para absorber los ingresos simultáneos.')

ALEXIS, MATIAS, CARLOS = 'Alexis Muñoz', 'Matías Zepeda', 'Carlos Araya'
EQUIPO_AWS = 'Equipo de sistema y AWS'      # EV4: la parte de sistema y AWS (la app y el informe los hacen otros integrantes)
HOY = date.today().strftime('%d-%m-%Y')

# ---------------------------------------------------------------------------
# Casos funcionales (lo que pide el enunciado), cada uno con sus pruebas
# automatizadas de respaldo y su evidencia visual cuando existe.
# (id, requisito, módulo, precondiciones, pasos, esperado, pruebas, evidencia, responsable)
# ---------------------------------------------------------------------------
CASOS = [
    # ----- Acceso -----
    ('CF-01', 'Acceso con usuario o correo', 'Acceso', 'Cuenta activa bcastillo',
     '1. Abrir el sistema. 2. Ingresar «bcastillo» y la contraseña. 3. Repetir con «BCastillo@Example.TEST».',
     'Ingresa al inicio; la cabecera muestra nombre, rol y delegación activa. Correo sin distinguir mayúsculas.',
     ['PA-01', 'PA-02', 'PD-01'], '', ALEXIS),
    ('CF-02', 'Acceso incorrecto', 'Acceso', 'Cuenta activa admin',
     '1. Ingresar «admin» con contraseña errónea. 2. Ingresar un usuario inexistente.',
     'SweetAlert2 de error con el mismo mensaje genérico en ambos casos; no se crea sesión; queda en auditoría.',
     ['PA-03', 'PA-04', 'UI-01'], 'UI-01-acceso-incorrecto.png', ALEXIS),
    ('CF-03', 'Campos vacíos', 'Acceso', 'Ninguna',
     '1. Presionar «Ingresar» sin completar los campos.',
     'Ambos campos se marcan como obligatorios en el navegador y el servidor también los rechaza.',
     ['PA-05', 'UI-02'], 'UI-02-validacion-cliente.png', ALEXIS),
    ('CF-04', 'Cuenta inactiva', 'Acceso', 'Cuenta dfuentes inactiva',
     '1. Ingresar «dfuentes» con su contraseña correcta. 2. Con contraseña errónea.',
     'Con la clave correcta informa «cuenta inactiva»; con la errónea, mensaje genérico. No ingresa.',
     ['PA-06', 'PA-07', 'PA-08'], '', ALEXIS),
    ('CF-05', 'Bloqueo por intentos fallidos', 'Acceso', 'Cuenta activa cvega',
     '1. Fallar la contraseña 5 veces seguidas. 2. Ingresar con la contraseña correcta.',
     'El acceso queda bloqueado temporalmente (10 min) aunque la contraseña sea correcta.',
     ['PA-09'], '', ALEXIS),
    ('CF-06', 'Cerrar sesión', 'Acceso', 'Sesión iniciada',
     '1. Presionar «Salir». 2. Volver atrás o escribir /inicio/.',
     'Vuelve al acceso; las páginas internas exigen iniciar sesión nuevamente.',
     ['PA-10', 'PA-11'], '', ALEXIS),
    ('CF-07', 'Rutas protegidas', 'Acceso', 'Sin sesión',
     '1. Escribir directamente /delegaciones/, /usuarios/, /atenciones/nueva/, /auditoria/.',
     'Redirige al acceso y, tras ingresar, vuelve a la ruta pedida (nunca a un sitio externo).',
     ['PA-12', 'PA-13'], '', ALEXIS),
    # ----- Recuperación -----
    ('CF-08', 'Solicitar código', 'Recuperación', 'Cuenta activa bcastillo',
     '1. «¿Olvidó su contraseña?». 2. Ingresar bcastillo@example.test. 3. Revisar la bandeja de correos de prueba.',
     'Mensaje que no revela si la cuenta existe; llega un correo con un código de 6 dígitos que vence en 10 minutos.',
     ['PR-01', 'PR-02', 'PR-04', 'PR-09', 'PR-21'], '', ALEXIS),
    ('CF-09', 'Validar código correcto e incorrecto', 'Recuperación', 'Código solicitado',
     '1. Ingresar un código incorrecto. 2. Ingresar el código correcto (puede pegarse en las 6 casillas).',
     'El incorrecto informa los intentos restantes; el correcto avanza al paso 3.',
     ['PR-06', 'PR-11', 'UI-12'], 'UI-12-codigo-pegado.png', ALEXIS),
    ('CF-10', 'Código vencido, reutilizado y límite de intentos', 'Recuperación', 'Código solicitado',
     '1. Usar un código después de 10 min. 2. Reusar un código ya utilizado. 3. Fallar 5 veces y luego usar el correcto.',
     'Los tres casos se rechazan con un mensaje claro y piden solicitar un código nuevo.',
     ['PR-07', 'PR-08', 'PR-10'], '', ALEXIS),
    ('CF-11', 'Reenvío de código', 'Recuperación', 'Código solicitado',
     '1. Intentar reenviar antes de 45 s. 2. Reenviar después de 45 s. 3. Usar el código anterior.',
     'El botón espera 45 s con cuenta regresiva; el nuevo código anula el anterior; máximo 5 códigos por hora.',
     ['PR-12', 'PR-13', 'PR-14', 'UI-12'], '', ALEXIS),
    ('CF-12', 'Nueva contraseña', 'Recuperación', 'Código verificado',
     '1. Probar claves que no cumplen requisitos o no coinciden. 2. Guardar una válida. 3. Ingresar con la antigua y con la nueva.',
     'Requisitos visibles y validados; el código queda invalidado; la nueva funciona y la antigua no.',
     ['PR-05', 'PR-17', 'PR-18', 'PR-19', 'PR-20'], '', ALEXIS),
    ('CF-13', 'Pasos fuera de orden', 'Recuperación', 'Sin código',
     '1. Escribir /recuperar/validar/ o /recuperar/nueva/ directamente.',
     'Redirige al paso que corresponde; no se puede cambiar la contraseña sin código verificado.',
     ['PR-15', 'PR-16'], '', ALEXIS),
    # ----- Mantenedores -----
    ('CF-14', 'CRUD de Delegaciones', 'Delegaciones', 'Perfil admin',
     '1. Crear DEL07. 2. Consultar. 3. Editar dirección. 4. Desactivar/activar. 5. Eliminar.',
     'Cada operación confirma con SweetAlert2 y queda en el historial de auditoría.',
     ['PC-01', 'PC-04', 'PC-06'], '', MATIAS),
    ('CF-15', 'CRUD de Roles y permisos', 'Roles', 'Perfil admin',
     '1. Crear un rol con permisos en la matriz. 2. Editar. 3. Desactivar. 4. Eliminar.',
     'El rol y sus permisos se guardan; el rol protegido no se elimina ni desactiva.',
     ['PC-01', 'PI-09', 'PI-10'], '', MATIAS),
    ('CF-16', 'CRUD de Usuarios', 'Usuarios', 'Perfil admin',
     '1. Crear usuario con rol, cargo y delegaciones (sin contraseña). 2. Editar. 3. Desactivar. 4. Eliminar.',
     'Correo y usuario únicos; el formulario no tiene contraseña; nadie se desactiva a sí mismo.',
     ['PC-01', 'PI-11', 'PI-12', 'PI-13', 'PI-14', 'PI-15'], '', MATIAS),
    ('CF-17', 'CRUD de Ítems y metas', 'Ítems', 'Perfil admin',
     '1. Crear IT099. 2. Consultar. 3. Editar. 4. Desactivar. 5. Eliminar.', 'Operaciones completas y auditadas.',
     ['PC-01', 'PC-02'], 'UI-04-eliminado.png', MATIAS),
    ('CF-18', 'CRUD de Tipo de Atención', 'Tipo de Atención', 'Perfil admin',
     '1. Crear TA099. 2. Editar. 3. Intentar desactivar un tipo con sub atenciones activas. 4. Intentar eliminarlo.',
     'Alta y edición correctas; desactivar o eliminar un tipo con sub atenciones se rechaza con mensaje de error.',
     ['PC-01', 'PC-05', 'PI-03', 'PI-04', 'UI-05'], 'UI-05-eliminar-con-relaciones.png', MATIAS),
    ('CF-19', 'CRUD de Sub Atención', 'Sub Atención', 'Perfil admin',
     '1. Crear SA099 con tipo activo. 2. Intentar con tipo inactivo. 3. Duplicar nombre en el mismo tipo. 4. Eliminar una usada.',
     'Solo tipos activos; nombre único dentro del tipo; no se elimina si tiene atenciones.',
     ['PC-01', 'PI-05', 'PI-06', 'PI-07', 'PI-08'], '', MATIAS),
    ('CF-20', 'Validaciones de formularios', 'Mantenedores', 'Perfil admin',
     '1. Guardar formularios vacíos. 2. Duplicar código/nombre. 3. Código con formato inválido.',
     'Errores por campo en el navegador y en el servidor; SweetAlert2 de error y nunca de éxito.',
     ['PC-03', 'PC-04', 'PC-05', 'PS-02'], '', MATIAS),
    ('CF-21', 'Confirmar y cancelar eliminación', 'Mantenedores', 'Perfil admin',
     '1. Presionar «Eliminar». 2. Cancelar en el diálogo. 3. Repetir y confirmar.',
     'Cancelar no elimina; confirmar elimina y muestra éxito. Eliminar por GET no está permitido.',
     ['UI-03', 'UI-04', 'PC-02', 'PS-03'], 'UI-03-confirmar-eliminar.png', MATIAS),
    # ----- Listados y Excel -----
    ('CF-22', 'Paginador y total', 'Listados', '29 ítems cargados',
     '1. Abrir Ítems y metas. 2. Navegar páginas. 3. Escribir una página inexistente en la URL.',
     'Muestra «Mostrando X a Y de N registros»; página inválida muestra la última válida sin error.',
     ['PL-01', 'PL-02'], '', MATIAS),
    ('CF-23', 'Búsqueda inteligente', 'Listados', 'Datos de demostración',
     '1. Buscar «aNTEN» en Delegaciones. 2. Buscar por dirección. 3. Buscar dos palabras en Usuarios.',
     'Coincidencia parcial, sin distinguir mayúsculas y en varios campos; estado «sin coincidencias» claro.',
     ['PL-03', 'PL-04', 'PL-05'], '', MATIAS),
    ('CF-24', 'Filtros al paginar', 'Listados', 'Datos de demostración',
     '1. Filtrar por texto y estado. 2. Ir a la página 2.', 'Los filtros se conservan en la URL y en el paginador.',
     ['PL-06', 'PL-07', 'PL-08'], '', MATIAS),
    ('CF-25', 'Exportar a Excel', 'Listados', 'Listado filtrado',
     '1. Filtrar Sub Atención por «salud». 2. «Exportar a Excel». 3. Comparar con el listado.',
     'El .xlsx trae todos los resultados filtrados (no solo la página), filtros aplicados y total; sin contraseñas ni tokens.',
     ['PL-09', 'PL-10', 'PL-11', 'PL-12', 'PL-13', 'UI-13'], '', MATIAS),
    # ----- Ingreso de atención -----
    ('CF-26', 'Registrar atención', 'Ingreso de atención', 'Funcionario bcastillo (DEL06)',
     '1. «Ingresar atención». 2. Completar RUT, nombre, tipo, sub atención y descripción. 3. Guardar.',
     'SweetAlert2 con el folio AT-AAAA-NNNNNN; delegación, responsable y fecha asignados automáticamente.',
     ['PT-01', 'PT-02', 'PT-12'], 'UI-07-folio-confirmado.png', CARLOS),
    ('CF-27', 'Lista dependiente tipo → sub atención', 'Ingreso de atención', 'Tipos con sub atenciones',
     '1. Elegir un tipo y una sub atención. 2. Cambiar el tipo.',
     'Solo aparecen sub atenciones activas del tipo; al cambiar el tipo la sub atención se limpia.',
     ['PT-04', 'PT-05', 'PT-06', 'PT-07', 'PT-08', 'UI-06'], 'UI-06-lista-dependiente.png', CARLOS),
    ('CF-28', 'Prevenir doble envío', 'Ingreso de atención', 'Formulario completo',
     '1. Hacer doble clic en «Guardar atención». 2. Reenviar el mismo formulario.',
     'Se crea una sola atención; el segundo envío informa que ya estaba registrada.',
     ['PT-03', 'UI-07'], 'UI-07-folio-confirmado.png', CARLOS),
    ('CF-29', 'Cancelar ingreso', 'Ingreso de atención', 'Formulario con datos',
     '1. Escribir datos. 2. «Cancelar» y confirmar descartar.', 'Pide confirmación y no crea registros.',
     ['PT-13', 'UI-08'], 'UI-08-descartar-cambios.png', CARLOS),
    ('CF-30', 'Validaciones de la atención', 'Ingreso de atención', 'Formulario',
     '1. Guardar vacío. 2. RUT con dígito verificador incorrecto. 3. Descripción corta.',
     'Errores por campo; no se guarda.', ['PT-09', 'PT-10', 'PT-11'], 'UI-02-validacion-cliente.png', CARLOS),
    # ----- Perfiles y delegación -----
    ('CF-31', 'Menú por perfil', 'Roles y permisos', 'Cuentas admin, emunoz, arojas, bcastillo',
     '1. Ingresar con cada perfil y revisar el menú lateral.',
     'Cada perfil ve solo sus módulos; los simulados se marcan «Simulado».',
     ['PP-01', 'PP-02', 'PP-03', 'PP-04', 'PP-05', 'UI-11'], 'UI-11-menu-bcastillo.png', ALEXIS),
    ('CF-32', 'Rechazo al alterar rutas', 'Roles y permisos', 'Funcionario bcastillo',
     '1. Escribir /roles/, /usuarios/nuevo/, /auditoria/. 2. Enviar un POST de eliminar sin permiso.',
     'Pantalla 403 «Acceso denegado», sin cambios en los datos y con registro en auditoría.',
     ['PP-07', 'PP-08', 'PP-09', 'PP-10', 'PD-08', 'PD-09'], '', ALEXIS),
    ('CF-33', 'Escalada de privilegios', 'Usuarios', 'Delegada arojas',
     '1. Crear un usuario con rol Superadministrador. 2. Asignar una delegación ajena. 3. Editar un usuario de otra delegación por URL.',
     'Todo se rechaza en el servidor; las delegaciones fuera de su alcance se conservan al editar.',
     ['PP-11', 'PP-12', 'PP-13', 'PP-14', 'PP-15', 'PP-16'], '', ALEXIS),
    ('CF-34', 'Contexto con una delegación', 'Cabecera', 'Funcionario bcastillo',
     '1. Ingresar y revisar la cabecera.', 'Muestra DEL06 · Delegación Rural con candado: contexto fijo, sin selector.',
     ['PD-01', 'PD-02'], 'UI-07-folio-confirmado.png', ALEXIS),
    ('CF-35', 'Cambio de delegación activa', 'Cabecera', 'Delegada arojas (DEL03, DEL06)',
     '1. Elegir la otra delegación en el selector. 2. Confirmar. 3. Revisar listado y Excel.',
     'Solo ofrece las autorizadas; al confirmar cambian cabecera, listados, filtros y exportación.',
     ['PD-03', 'PD-04', 'UI-10'], 'UI-10-contexto-cambiado.png', ALEXIS),
    ('CF-36', 'Advertencia de cambios sin guardar', 'Cabecera', 'Formulario con datos',
     '1. Escribir en un formulario. 2. Cambiar la delegación activa.',
     'SweetAlert2 advierte que se perderán los cambios; al cancelar se mantiene la delegación.',
     ['UI-09'], 'UI-09-cambio-contexto.png', ALEXIS),
    ('CF-37', 'Contexto forzado', 'Cabecera', 'Delegada arojas',
     '1. Enviar al servidor una delegación no autorizada. 2. Alterar la sesión.',
     'Se rechaza con 403 y auditoría; el servidor vuelve a una delegación válida.',
     ['PD-05', 'PD-06', 'PD-07'], '', ALEXIS),
    # ----- Transversales -----
    ('CF-38', 'Mensajes con SweetAlert2', 'Interfaz', 'Cualquier perfil',
     '1. Guardar un registro. 2. Provocar un error. 3. Cancelar una acción.',
     'Éxito, error, advertencia y confirmación con SweetAlert2 institucional; nunca éxito si la operación falló.',
     ['PS-01', 'PS-02', 'PS-04', 'PS-05', 'UI-04', 'UI-05'], 'UI-04-eliminado.png', CARLOS),
    ('CF-39', 'Auditoría', 'Auditoría', 'Perfil admin',
     '1. Realizar operaciones. 2. Revisar Auditoría y filtrar por evento.',
     'Registro de solo lectura, sin contraseñas, filtrable y exportable.',
     ['PU-01', 'PU-02'], '', CARLOS),
    ('CF-40', 'Robustez y seguridad básica', 'Sistema', 'Ninguna',
     '1. Consultar /salud/. 2. Abrir rutas inexistentes. 3. Enviar formularios sin token CSRF.',
     'Salud 200; 404 claros; envíos sin token se rechazan sin guardar; cabeceras de seguridad presentes.',
     ['PX-01', 'PX-02', 'PX-03', 'PX-04', 'PX-06'], '', CARLOS),
    ('CF-41', 'Módulos de la matriz operativos', 'Matriz SGR', 'Perfil admin y bcastillo',
     '1. Abrir tablero, actividades, evidencias, validación, agenda, atención social, períodos, metas e informes.',
     'Todas las pantallas cargan con datos reales de la base, sin marca «simulado», y respetan los permisos del rol.',
     ['PX-05', 'PP-10'], '', CARLOS),
    ('CF-42', 'Diseño adaptable', 'Interfaz', 'Teléfono (390 px)',
     '1. Ingresar desde un teléfono. 2. Abrir el menú.',
     'Sin desplazamiento horizontal; menú desplegable; selector de delegación visible.',
     ['UI-14'], 'UI-14-movil.png', CARLOS),
    # ----- Matriz SGR: nuevo requerimiento (EV2) -----
    ('CF-43', 'Regla 1: solicitud del delegado no puntúa', 'Actividades', 'Funcionaria ftest (DEL06), período abierto',
     '1. Registrar una actividad marcando «La solicita el delegado».',
     'Se guarda como otra gestión: no suma puntos y muestra el motivo «regla 1».',
     ['RG-01', 'PM-04'], '', MATIAS),
    ('CF-44', 'Regla 2: nombre y teléfono del usuario', 'Actividades', 'Funcionaria ftest',
     '1. Registrar sin teléfono. 2. Registrar sin nombre. 3. Registrar con teléfono «12345». 4. Con «912345678».',
     'Sin nombre o teléfono se guarda sin puntaje; un teléfono inválido se rechaza; el válido se normaliza a +56 9.',
     ['RG-02', 'RG-03', 'RG-04', 'RG-05'], '', MATIAS),
    ('CF-45', 'Regla 3: máximo 7 ingresos por día', 'Actividades', 'Funcionaria con 6 y con 7 ingresos hoy',
     '1. Con 6 ingresos, registrar el 7.º. 2. Con 7, intentar el 8.º. 3. Con 7 ingresos ayer, registrar hoy.',
     'El 7.º se acepta; el 8.º se rechaza con mensaje y no se guarda; el cupo es por día de ingreso.',
     ['RG-06', 'RG-07', 'RG-08', 'PM-13'], '', MATIAS),
    ('CF-46', 'Regla 4: cierre semanal el lunes', 'Actividades', 'Fecha del sistema fija (SGR_FECHA_HOY)',
     '1. El miércoles 04-11 registrar el lunes 02-11 y el domingo 01-11. 2. El lunes 09-11 registrar el viernes 06-11. '
     '3. El martes 10-11 registrar el viernes 06-11. 4. Registrar una fecha futura.',
     'Semana en curso aceptada; la semana anterior se acepta hasta el lunes siguiente y se rechaza desde el martes; '
     'fecha futura rechazada.', ['RG-09', 'RG-10', 'RG-11', 'RG-12'], '', MATIAS),
    ('CF-47', 'Regla 5: gestiones previas no puntúan', 'Actividades', 'Funcionaria ftest',
     '1. Registrar una coordinación (gestión previa). 2. Registrar una solicitud pendiente y luego pasarla a Realizado.',
     'La gestión previa no suma; la solicitud suma recién al quedar Realizada y deja historial y fecha de cierre.',
     ['RG-13', 'RG-14', 'RG-17'], '', MATIAS),
    ('CF-48', 'Regla 6: alertas de registro para cumplir', 'Tablero', 'Delegada arojas',
     '1. Registrar 7 actividades el mismo día. 2. Abrir el tablero del equipo.',
     'Aparece la alerta «Tope diario» (también texto repetido, ingreso tardío y muchas sin puntaje).',
     ['PM-13'], '', ALEXIS),
    ('CF-49', 'Regla 7: tope de 120 % por ítem', 'Tablero', 'Meta de 90 atenciones',
     '1. Registrar 45 atenciones. 2. Registrar 200. 3. Con meta 10, registrar exactamente 12.',
     '50 % y 10 puntos ponderados; 200 queda en 120 % y marcado como topado; 12 de 10 es 120 % sin marca.',
     ['PM-01', 'PM-02', 'PM-03'], '', ALEXIS),
    ('CF-50', 'Regla 8: felicitaciones con respaldo, solo el delegado', 'Felicitaciones y reclamos',
     'Delegada arojas y funcionaria ftest',
     '1. Como delegada, registrar sin respaldo. 2. Registrar con PDF. 3. Como funcionaria, intentar registrar.',
     'Sin respaldo no se guarda; con respaldo suma +10 % (máx. 3); el funcionario recibe 403; reclamo descuenta 20 %.',
     ['PV-09', 'PV-10', 'PV-11', 'PM-08', 'PM-09'], '', ALEXIS),
    ('CF-51', 'Regla 9: ausencias ajustan la meta', 'Ausencias', 'Delegada arojas',
     '1. Registrar 23 días de licencia en el trimestre. 2. Registrar una ausencia superpuesta. 3. Como funcionaria, '
     'intentar registrar.', 'Meta 90 pasa a 67,5 (69 de 92 días); superpuesta rechazada; funcionario 403; solo '
     'cuentan los días dentro del período.', ['PM-06', 'PM-07', 'PV-07', 'PV-08'], '', ALEXIS),
    ('CF-52', 'Regla 10: resultado de equipo', 'Tablero', 'Delegación Rural con datos de demostración',
     '1. Abrir el tablero como delegada.', 'Se muestra el promedio del equipo (solo quienes tienen metas) y su semáforo.',
     ['PM-12', 'PM-10', 'PM-11'], 'UI-16-tablero-semaforo.png', ALEXIS),
    ('CF-53', 'Ítem TUBO: solicitudes resueltas', 'Compromisos (TUBO)', 'Funcionaria con 4 solicitudes con compromiso',
     '1. Dejar 3 realizadas y 1 pendiente.', 'El ítem TUBO marca 75 % de avance frente a la meta de 80 %.',
     ['PM-05'], '', MATIAS),
    ('CF-54', 'Validación del delegado', 'Validación', 'Actividades pendientes de validar',
     '1. Rechazar sin motivo. 2. Rechazar con motivo. 3. Validar una actividad propia. 4. Validar como funcionario.',
     'Sin motivo no se rechaza; la rechazada deja de sumar; nadie valida lo propio ni sin el permiso (403).',
     ['PV-01', 'PV-02', 'PV-03', 'UI-17'], 'UI-17-bandeja-validacion.png', ALEXIS),
    ('CF-55', 'Acceso por objeto', 'Actividades', 'Funcionarios y delegados de distintas delegaciones',
     '1. Abrir la actividad de un compañero. 2. Abrir una actividad de otra delegación. 3. Listar actividades.',
     '403 en ambos casos y queda en auditoría; el funcionario solo lista lo suyo.',
     ['PV-04', 'PV-05', 'PV-06', 'PV-15'], '', ALEXIS),
    ('CF-56', 'Registro sin duplicados ni campos alterados', 'Actividades', 'Formulario completo',
     '1. Enviar dos veces el mismo formulario. 2. Alterar responsable, delegación y fecha de ingreso en el envío.',
     'Una sola actividad; responsable, delegación y día de ingreso los asigna el servidor.',
     ['RG-15', 'RG-16', 'UI-15'], 'UI-15-actividad-registrada.png', MATIAS),
    ('CF-57', 'Períodos y metas', 'Configuración', 'Coordinador emunoz',
     '1. Abrir un segundo período. 2. Crear un período superpuesto. 3. Agregar metas que superen 100 %. 4. Cambiar '
     'estado en un período cerrado.', 'Todo se rechaza con mensaje; un solo período abierto; el cerrado queda congelado; '
     'las metas de la matriz suman 100 % por cargo; la base rechaza un segundo período abierto.', ['PV-12', 'PV-13', 'PV-14', 'PV-16', 'PM-14', 'PM-15'], '', CARLOS),
    ('CF-58', 'Evidencias seguras', 'Evidencias', 'Funcionaria ftest',
     '1. Subir un PNG con nombre malicioso. 2. Subir un .exe. 3. Subir texto renombrado a .pdf. 4. Subir sobre el '
     'tamaño máximo. 5. Descargar desde otra delegación. 6. Adjuntar a una actividad ajena.',
     'Solo se aceptan formatos permitidos con contenido real; nombre aleatorio; descarga y carga fuera de alcance 403.',
     ['PE-01', 'PE-02', 'PE-03', 'PE-04', 'PE-05', 'PE-06'], '', CARLOS),
    ('CF-59', 'Importación de la base JJVV', 'Organizaciones', 'Excel con filas dudosas',
     '1. Importar con territorios, socios no numéricos, repetidos y sin registro. 2. Reimportar. 3. Simular.',
     'Normaliza nombres, traduce territorios, clasifica subfamilia, omite repetidos y anota observaciones; no pisa '
     'organizaciones verificadas; la simulación no guarda.', ['PO-01', 'PO-02', 'PO-03', 'PO-04'], '', CARLOS),
    ('CF-60', 'Organizaciones por territorio', 'Organizaciones', 'Delegado mtapia y funcionaria ftest',
     '1. Listar organizaciones. 2. Abrir el formulario de actividad.',
     'Cada perfil ve y ofrece solo organizaciones de su delegación.', ['PO-05', 'PO-06'], '', CARLOS),
    ('CF-61', 'Informes y exportación de la matriz', 'Informes', 'Delegada arojas',
     '1. Abrir el tablero propio. 2. Exportar la matriz a Excel.', 'Ficha propia visible; descarga .xlsx con todas las filas.',
     ['PM-16'], '', CARLOS),
    ('CF-62', 'Rendimiento con volumen', 'Tablero', '500 actividades adicionales',
     '1. Medir consultas del tablero con pocas y con 500 actividades más.',
     'Las consultas no crecen con el volumen (sin N+1) y quedan bajo 60.', ['PF-01'], '', CARLOS),
    ('CF-63', 'Cabeceras de seguridad y CSP', 'Sistema', 'Ninguna',
     '1. Revisar cabeceras de la página de acceso y de una página con sesión. 2. Revisar plantillas. 3. Usar '
     'SweetAlert2 y los medidores con la CSP activa.', 'CSP sin unsafe-inline, Permissions-Policy, nosniff, DENY, '
     'no-store con sesión; sin errores de CSP en el navegador.', ['SG-01', 'SG-02', 'SG-03', 'UI-15', 'UI-16'], '',
     ALEXIS),
    ('CF-64', 'Límite de intentos por IP', 'Acceso', 'Límite configurado en 3 intentos',
     '1. Probar 4 cuentas distintas desde la misma IP. 2. Probar desde otra IP. 3. Falsificar X-Forwarded-For. '
     '4. Repetir en recuperación de clave.', 'El 4.º intento responde 429 con Retry-After; otra IP no se afecta; '
     'falsificar la cabecera no evita el límite.', ['SG-04', 'SG-05', 'SG-06', 'SG-07', 'SG-08', 'SG-09'], '', ALEXIS),
    ('CF-65', 'Correo de bienvenida al crear una cuenta', 'Usuarios', 'Perfil admin',
     '1. Crear una cuenta sin contraseña. 2. Intentar ingresar. 3. Abrir el enlace del correo y crear la contraseña. '
     '4. Reusar o alterar el enlace. 5. Simular una falla del correo.',
     'Llega un correo con un enlace de un solo uso; sin usarlo no se puede ingresar; con él se crea la contraseña '
     'con los mismos requisitos; reusado o alterado se rechaza; si el correo falla la cuenta igual queda creada.',
     ['PB-01', 'PB-02', 'PB-03', 'PB-04', 'PB-05', 'PB-06', 'PB-07', 'PB-08', 'PB-09'], '16-crear-contrasena.png', ALEXIS),
    # ----- Correcciones de la revisión EV2 (ev2-2.1.0) -----
    ('CF-66', 'Comuna de la delegación con selector', 'Delegaciones', 'Perfil admin',
     '1. Abrir «Nueva delegación». 2. Revisar la comuna. 3. Elegir otra comuna y guardar. 4. Enviar una comuna fuera de la lista.',
     'La comuna viene seleccionada en La Serena; se puede cambiar a otra comuna de la región; un valor ajeno a la lista se rechaza.',
     ['PI-30', 'PI-31'], '', MATIAS),
    ('CF-67', 'Seguimiento de la atención (abierta o cerrada)', 'Atenciones', 'Funcionario bcastillo y consultor lectura',
     '1. Registrar una atención. 2. Agregar una nota de seguimiento. 3. Cerrar con resolución. 4. Intentar una nota en la '
     'cerrada. 5. Reabrir con motivo. 6. Filtrar y exportar por estado. 7. Intentar cerrar como consultor o en otra delegación.',
     'Nace abierta; cada paso queda con autor y fecha; cerrar exige comentario y registra quién y cuándo; la cerrada solo '
     'admite reapertura; el listado filtra y el Excel trae estado y cierre; sin permiso o fuera de su delegación responde 403.',
     ['PT-20', 'PT-21', 'PT-22', 'PT-23', 'PT-24', 'PT-25', 'PT-26', 'PT-27', 'PT-28'], '', CARLOS),
    ('CF-68', 'El administrador no ve ni cambia contraseñas ajenas', 'Usuarios', 'Perfil admin',
     '1. Abrir crear y editar usuario. 2. Enviar una contraseña al editar. 3. Revisar detalle y exportación. '
     '4. Con correo real, revisar la bandeja tras una recuperación.',
     'No hay campos de contraseña; la contraseña enviada se ignora; ni el detalle ni el Excel la muestran; la bandeja oculta '
     'códigos y enlaces; editar conserva el cargo.',
     ['PI-14', 'PB-07', 'PB-10', 'PB-11', 'PB-12', 'PB-13', 'PR-23', 'PR-24'], '', ALEXIS),
    # ----- Observaciones de la revisión EV2 (ev2-2.2.0) -----
    ('CF-69', 'Períodos detallados: línea de tiempo, parámetros y resultado por delegación', 'Períodos',
     'Coordinador emunoz, delegada arojas y funcionario bcastillo',
     '1. Abrir Períodos. 2. Revisar el período en curso y sus parámetros. 3. Abrir «Ver detalle». '
     '4. Comparar totales por estado y por mes. 5. Cerrar el período desde el detalle. 6. Entrar como delegada y como funcionario.',
     'Muestra el día del trimestre y lo esperado al día; los totales por estado y por mes suman lo mismo; el coordinador ve '
     'las 6 delegaciones y la delegada solo las suyas; cerrar vuelve al detalle; el funcionario recibe 403.',
     ['PN-01', 'PN-02', 'PN-03', 'PN-04', 'PN-05', 'UI-20'], 'UI-20-periodo-detalle.png', ALEXIS),
    ('CF-70', 'Compromisos del TUBO: tabla con filtros', 'Compromisos (TUBO)', 'Delegada arojas y funcionario bcastillo',
     '1. Abrir Compromisos (se ve la tabla). 2. Filtrar por plazo, estado, sector, responsable y fechas. 3. Buscar por folio. '
     '4. Pasar al tablero por estado. 5. Exportar a Excel con filtros. 6. Como funcionario, pedir los de otro responsable.',
     'La tabla ordena lo pendiente por urgencia y lo realizado al final; cada filtro solo deja lo que corresponde y se '
     'mantiene al cambiar de vista; el Excel trae las mismas filas con sector y plazo; el funcionario solo ve lo suyo.',
     ['PK-01', 'PK-02', 'PK-03', 'PK-04', 'PK-05', 'PK-06', 'UI-19'], 'UI-19-compromisos-filtrados.png', CARLOS),
    ('CF-71', 'Organizaciones con hasta 3 encargados municipales y sector del territorio', 'Organizaciones y sectores',
     'Delegada arojas, coordinador emunoz y funcionaria ftest',
     '1. Crear una organización con 3 funcionarios encargados y su sector. 2. Elegir un funcionario de otra delegación o '
     'repetido. 3. Editar dejando puestos vacíos. 4. Elegir un sector de otra delegación. 5. Buscar por encargado, filtrar '
     '«a mi cargo» y exportar. '
     '6. Crear sectores. 7. Registrar una actividad con sector. 8. Importar la base con sectores en el nombre.',
     'La ficha muestra los encargados con su cargo y el territorio con su sector; solo se ofrecen funcionarios de la '
     'delegación y no se repiten; la base impide un cuarto encargado; los puestos quedan correlativos; las listas de '
     'sectores y encargados cambian con la delegación; la actividad hereda el sector de la organización; Alfalfares '
     'queda como sector de La Antena.',
     ['PG-01', 'PG-02', 'PG-03', 'PG-04', 'PG-05', 'PG-06', 'PG-07', 'PG-08', 'PG-09', 'PG-10', 'PG-11', 'PG-12',
      'PO-02', 'UI-18'],
     'UI-18-encargados-y-sector.png', MATIAS),
    # ----- Correcciones del profesor tras la presentación de la EV2 -----
    ('CF-72', 'Directiva vecinal de la organización', 'Organizaciones', 'Delegada arojas',
     '1. Editar una organización y asignar presidente, tesorero y encargado por RUT. 2. Usar un RUT nuevo. '
     '3. Repetir un vecino en dos cargos. 4. Dejar un cargo vacío. 5. Abrir el historial del vecino.',
     'Cada cargo queda vinculado a un vecino; un RUT nuevo se registra; un vecino no ocupa dos cargos y la base no admite '
     'dos personas en un cargo; el historial del vecino muestra su cargo.', ['PJ-01', 'PJ-02', 'PJ-03', 'PJ-04'], '', MATIAS),
    ('CF-73', 'Enviar una atención a compromiso', 'Atenciones y Compromisos', 'Funcionario bcastillo',
     '1. Registrar una atención con «Guardar y enviar a compromiso» (doble clic). 2. Completar la fecha de compromiso. '
     '3. Reintentar el envío. 4. Enviar una atención cerrada o de otra delegación.',
     'Llega al TUBO una sola solicitud «Ingresada» con los datos del vecino y queda el rastro en la atención; no hay '
     'duplicados ni fechas pasadas; la cerrada o ajena se rechaza.', ['PJ-05', 'PJ-06', 'PJ-07', 'PJ-08', 'UI-21'],
     'UI-21-atencion-a-compromiso.png', CARLOS),
    ('CF-74', 'TUBO en tarjetas arrastrables', 'Compromisos (TUBO)', 'Funcionaria ftest, funcionario bcastillo y delegada arojas',
     '1. Abrir Compromisos (abre en tarjetas). 2. Arrastrar una tarjeta propia a otra columna. 3. Usar «Mover a…» hasta '
     'Realizado. 4. Intentar mover la de otro funcionario o con el período cerrado.',
     'Cada movimiento cambia el estado, actualiza contadores y tasa sin recargar y queda en el historial; Realizado pide '
     'confirmación y fija la fecha de cierre; lo ajeno o cerrado se rechaza y la tarjeta vuelve a su lugar.',
     ['PJ-09', 'PW-01', 'PW-02', 'PW-03', 'PW-04', 'PW-05', 'PW-06', 'UI-22'], 'UI-22-tubo-arrastrado.png', CARLOS),
    ('CF-75', 'Trimestre en curso visible en la cabecera', 'Sistema', 'Todos los perfiles',
     '1. Ingresar con cada perfil. 2. Recorrer pantallas.', 'La cabecera muestra el trimestre, sus fechas y los días que quedan.',
     ['PJ-10'], '', ALEXIS),
    # ----- Correcciones de la evaluación de la unidad 3 (ev3-3.0.0) -----
    ('CF-76', 'Tarjeta vencida en el TUBO', 'Compromisos (TUBO)', 'Funcionaria ftest y funcionario bcastillo',
     '1. Tener solicitudes con compromiso vencido, por vencer en 7 días, lejano y realizado. 2. Abrir el TUBO. '
     '3. Pulsar la tarjeta «Vencidas». 4. Mover una vencida a Realizado.',
     'La tarjeta «Vencidas» cuenta solo las vencidas sin realizar y filtra esas; cada vencida se ve roja con sus días de '
     'atraso y las próximas con marca ámbar; al realizarla pierde la marca y el contador baja; en la tabla la fecha '
     'vencida tiene relleno rojo como en la hoja.', ['PW-07', 'PW-08', 'UI-24'], 'UI-24-tarjeta-vencida.png', CARLOS),
    ('CF-77', 'TUBO de cartas (hoja TUBO CARTAS)', 'TUBO de cartas', 'Funcionario bcastillo, delegada arojas y consultor lectura',
     '1. Registrar una carta con N.º, destinatario, remitente, contacto, tema y fecha de la actividad. 2. Probar fecha '
     'futura, contacto inválido y encargado de otra delegación. 3. Revisar el resumen. 4. Arrastrar la carta a Finalizada '
     'y volverla a En proceso. 5. Actualizar seguimiento desde la ficha. 6. Filtrar, buscar por N.º y exportar. '
     '7. Intentar modificar como consultor o en otra delegación y eliminar como funcionario.',
     'La carta queda con folio en la delegación activa y en el historial; los datos inválidos se rechazan; el resumen '
     'calcula los porcentajes sobre las que aplican como la hoja; la vencida se ve roja y sale de vencidas al cerrarse; '
     'el Excel trae las columnas de la hoja; consulta solo mira, el funcionario no elimina y lo ajeno responde 403.',
     ['PY-01', 'PY-02', 'PY-03', 'PY-04', 'PY-05', 'PY-06', 'PY-07', 'PY-08', 'PY-09', 'PY-10', 'PY-11', 'UI-23'],
     'UI-23-tubo-de-cartas.png', ALEXIS),
    ('CF-78', 'Paginador de 10, 20, 50 o 100 y búsqueda automática', 'Listados', 'Delegada arojas y admin',
     '1. En un listado, elegir 20, 50 y 100 por página. 2. Pedir un valor fuera de la lista por la URL. 3. Buscar y '
     'cambiar de página. 4. Escribir en la búsqueda de Compromisos sin pulsar «Filtrar».',
     'El listado muestra la cantidad elegida y conserva búsqueda y filtros; un valor ajeno vuelve a 10; la búsqueda filtra '
     'sola al dejar de escribir.', ['PH-01', 'PH-02', 'PH-03', 'UI-24'], '', MATIAS),
    # ----- Columna «Vencido» (ev3-3.1.0) -----
    ('CF-79', 'Columna «Vencido» en el TUBO', 'Compromisos (TUBO)', 'Funcionario bcastillo y funcionaria ftest',
     '1. Arrastrar una solicitud con la fecha de compromiso pasada a la columna «Vencido» y anotar el motivo. '
     '2. Intentar lo mismo con una que vence en unos días y con una que vence hoy (arrastrando, con «Mover a…», '
     'por la URL y desde la ficha). 3. Revisar el resumen, el filtro de vencidas y la tasa de resolución. '
     '4. Pasar la solicitud de «Vencido» a «Realizado».',
     'El TUBO tiene 5 columnas; la vencida queda en «Vencido» con el motivo en el historial; la que está a tiempo no '
     'entra (columna bloqueada, opción deshabilitada y rechazo del servidor); «Vencidas» cuenta las de la columna y '
     'las que faltan por mover; «Vencido» cuenta como no resuelta y al realizarla se cierra con la fecha de hoy.',
     ['PW-09', 'PW-10', 'PW-11', 'PW-12', 'UI-25'], 'UI-25-columna-vencido.png', CARLOS),
    # ----- Columna «Vencida» del TUBO de cartas (ev3-3.2.0) -----
    ('CF-80', 'Columna «Vencida» en el TUBO de cartas', 'TUBO de cartas', 'Funcionario bcastillo, funcionaria ftest y delegada arojas',
     '1. Arrastrar una carta en proceso cuya actividad ya pasó a la columna «Vencida» y anotar el motivo. 2. Intentar lo '
     'mismo con una carta a tiempo y con una sin fecha de actividad (tablero, URL y ficha). 3. Registrar una carta y '
     'revisar que no se ofrezca «Vencida». 4. Editar una carta vencida dejando la actividad en el futuro. 5. Revisar el '
     'resumen y el filtro de vencidas. 6. Finalizar la carta vencida.',
     'El TUBO de cartas tiene 5 columnas; la carta vencida queda en «Vencida» con el motivo en el historial; la que está '
     'a tiempo o sin fecha no entra; la edición inconsistente se rechaza; «Vencidas» cuenta las de la columna y las que '
     'faltan por mover; la carta vencida cuenta como pendiente en los porcentajes y al finalizarla se cierra hoy.',
     ['PY-12', 'PY-13', 'PY-14', 'PY-15', 'UI-26'], 'UI-26-cartas-columna-vencida.png', ALEXIS),
    # ----- Entrega final EV4 (ev4-4.0.0 y 4.1.0): API de la app móvil, aprobación de la coordinación, HTTPS -----
    ('CF-81', 'Sesión de la app móvil (API)', 'API /api/v1/sesion', 'Cuentas de evaluación activas, una inactiva',
     '1. Iniciar sesión desde la app con usuario y con correo. 2. Probar clave errónea, cuenta inexistente, 5 fallos '
     'seguidos y cuenta inactiva. 3. Usar el token, cerrarlo, dejarlo vencer y desactivar la cuenta. 4. Abrir 6 '
     'sesiones de la misma cuenta. 5. Repetir inicios de sesión desde la misma conexión detrás de CloudFront.',
     'Token con vencimiento (en la base solo su huella SHA-256) y auditoría; mismo mensaje para clave errónea o '
     'cuenta inexistente; bloqueo 423; inactiva 403; token cerrado, vencido o de cuenta desactivada responde 401; '
     'máximo 5 sesiones abiertas; límite por IP 429 en JSON, contado por visitante y no por borde de CloudFront; la '
     'cookie de la web no sirve en la API.',
     ['AM-01', 'AM-02', 'AM-03', 'AM-04', 'AM-05', 'AM-06', 'AM-07', 'AM-08'], '', EQUIPO_AWS),
    ('CF-82', 'Evidencia desde la app y corrección', 'API /api/v1/compromisos', 'Funcionaria con compromisos; '
     'delegada; período abierto y cerrado',
     '1. Listar los compromisos con filtros. 2. Abrir uno propio y uno ajeno. 3. Subir una foto JPG; luego un '
     'archivo de otro formato, uno falso y uno de más de 2 MB. 4. Marcarlo realizado y probar «Vencido» a tiempo. '
     '5. Tras un rechazo, subir una nueva foto.',
     'Solo los compromisos propios (el ajeno responde 404 y queda en auditoría), sin datos de vecinos; la foto se '
     'guarda con nombre aleatorio y se ve con el token; formatos y tamaño rechazados con mensaje; período cerrado '
     '409; el estado cambia con historial y fecha de cierre; la nueva foto devuelve el compromiso a revisión marcado '
     'como corregido.',
     ['AM-09', 'AM-10', 'AM-11', 'AM-12', 'AM-14', 'AM-16', 'AM-17', 'AC-03'], '', EQUIPO_AWS),
    ('CF-83', 'Aprobación de la coordinación', 'Validación (web) y API /api/v1/aprobaciones',
     'Coordinadora emunoz; delegada arojas; compromisos con foto de demostración',
     '1. Abrir la bandeja de Validación con la Delegación Rural. 2. Ver la foto y aprobar. 3. Rechazar otro sin motivo '
     'y con motivo. 4. Intentar aprobar lo propio (delegada) y aprobar desde la cuenta de consulta. 5. Aprobar dos '
     'veces el mismo compromiso desde la app.',
     'La bandeja muestra primero los compromisos con foto, con su miniatura; la aprobación registra quién y cuándo; '
     'el rechazo exige motivo; nadie aprueba lo propio y la consulta no aprueba (403); la segunda decisión responde '
     '409; la coordinación no mueve tarjetas del TUBO.',
     ['AM-13', 'AM-15', 'AC-01', 'AC-02', 'AC-04', 'AC-05', 'UI-27'], 'UI-27-bandeja-coordinacion.png', EQUIPO_AWS),
    # ----- ev4-4.1.0: indicadores para la app (revisión del equipo, S-1 a S-3) -----
    ('CF-84', 'Indicadores para la app: cumplimiento, puntaje y «sin foto»', 'API /api/v1/resumen y /compromisos',
     'Funcionaria con atenciones realizadas; delegada con dos delegaciones; compromisos con y sin foto',
     '1. Pedir el resumen como funcionaria y comparar con «Mi cumplimiento» del tablero web. 2. Pedirlo como '
     'delegada, con y sin ?delegacion=DEL06. 3. Listar con evidencia=sin y evidencia=con. 4. Revisar si cada '
     'compromiso suma puntaje.',
     'El cumplimiento es el mismo valor y color del tablero, con mínimo, tope y lo esperado al día; la delegada '
     '(sin metas propias) recibe el resultado del equipo, de una delegación o de todas; «sin foto» trae los abiertos '
     'sin evidencia (el mismo número del resumen) y «con foto» los que tienen; cada compromiso dice si suma puntaje.',
     ['AM-18', 'AM-19'], '', EQUIPO_AWS),
]

GRUPOS = {
    'PA': 'Acceso', 'PR': 'Recuperación', 'PC': 'Mantenedores', 'PI': 'Integridad', 'PL': 'Listados y Excel',
    'PP': 'Perfiles y permisos', 'PD': 'Contexto de delegación', 'PT': 'Ingreso de atención',
    'PS': 'SweetAlert2', 'PU': 'Auditoría', 'PX': 'Sistema', 'UI': 'Interfaz (navegador)',
    'RG': 'Reglas del requerimiento', 'PM': 'Cálculo de la matriz', 'PV': 'Validación y acceso por objeto',
    'PE': 'Evidencias', 'PO': 'Organizaciones e importación', 'PF': 'Rendimiento', 'SG': 'Seguridad', 'PB': 'Correo de bienvenida',
    'PN': 'Períodos', 'PK': 'Compromisos del TUBO', 'PG': 'Encargados y sectores',
    'PJ': 'Correcciones tras la presentación', 'PW': 'TUBO en tarjetas', 'PY': 'TUBO de cartas',
    'PH': 'Paginador', 'AM': 'API de la app móvil', 'AC': 'Aprobación de la coordinación',
}


# ---------------------------------------------------------------------------
# Ejecución de las pruebas automatizadas
# ---------------------------------------------------------------------------
class Registro(unittest.TextTestResult):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.resultados = {}
        self._inicio = {}

    def _id(self, test):
        doc = (test.shortDescription() or test.id()).split('·')
        return doc[0].strip(), (doc[1].strip() if len(doc) > 1 else ''), test.id()

    def startTest(self, test):
        self._inicio[test.id()] = time.perf_counter()
        super().startTest(test)

    def _guardar(self, test, estado, detalle=''):
        cid, desc, ruta = self._id(test)
        previo = self.resultados.get(cid)
        if previo and previo[2] != 'Aprobada' and estado == 'Aprobada':
            return  # un subTest fallido prevalece
        dur = time.perf_counter() - self._inicio.get(test.id(), time.perf_counter())
        self.resultados[cid] = (desc, ruta, estado, detalle[:300], round(dur, 2))

    def addSuccess(self, test):
        super().addSuccess(test)
        self._guardar(test, 'Aprobada')

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._guardar(test, 'Fallida', str(err[1]))

    def addError(self, test, err):
        super().addError(test, err)
        self._guardar(test, 'Error', str(err[1]))

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self._guardar(test, 'Fallida', f'{subtest._subDescription()}: {err[1]}')


def ejecutar(etiquetas):
    Runner = get_runner(settings)

    class RunnerConRegistro(Runner):
        def get_resultclass(self):
            return Registro

        def run_suite(self, suite, **kwargs):
            self.ultimo = super().run_suite(suite, **kwargs)
            return self.ultimo

    runner = RunnerConRegistro(verbosity=1)
    runner.run_tests(etiquetas)
    return runner.ultimo.resultados


# ---------------------------------------------------------------------------
# Resultados de estrés
# ---------------------------------------------------------------------------
def leer_estres(carpeta):
    carpeta = Path(carpeta)
    etapas = []
    monitor = []
    if (carpeta / 'monitor.csv').exists():
        monitor = list(csv.DictReader(open(carpeta / 'monitor.csv', encoding='utf-8')))
    for usuarios in (10, 25, 50, 100):
        stats = carpeta / f'c{usuarios}_stats.csv'
        if not stats.exists():
            continue
        filas = list(csv.DictReader(open(stats, encoding='utf-8')))
        total = next(f for f in filas if f['Name'] == 'Aggregated')
        historial = list(csv.DictReader(open(carpeta / f'c{usuarios}_stats_history.csv', encoding='utf-8')))
        agregados = [h for h in historial if h['Name'] == 'Aggregated']
        t0, t1 = int(agregados[0]['Timestamp']), int(agregados[-1]['Timestamp'])
        etapas.append({'usuarios': usuarios, 'total': total, 'filas': filas, 'inicio': t0, 'fin': t1})
    return etapas, monitor


def recursos(monitor, inicio_monitor, t0, t1):
    if not monitor or inicio_monitor is None:
        return None
    ventana = [m for m in monitor if t0 <= inicio_monitor + int(m['segundo']) <= t1]
    if not ventana:
        return None
    cpu = [float(m['cpu_total_pct']) for m in ventana]
    mem = [float(m['memoria_usada_mb']) for m in ventana]
    return {'cpu_prom': sum(cpu) / len(cpu), 'cpu_max': max(cpu), 'mem_max': max(mem),
            'gunicorn_mem': max(float(m['gunicorn_mem_mb']) for m in ventana),
            'mysqld_mem': max(float(m['mysqld_mem_mb']) for m in ventana)}


def recuperacion(carpeta, etapas):
    """Mide cuánto tarda la mediana en volver a ≤ 100 ms tras el pico de la etapa mayor."""
    if not etapas:
        return 'Sin datos', 'Pendiente'
    mayor = etapas[-1]
    historial = [h for h in csv.DictReader(open(Path(carpeta) / f"c{mayor['usuarios']}_stats_history.csv",
                                                encoding='utf-8')) if h['Name'] == 'Aggregated' and h['50%'] != 'N/A']
    medianas = [(int(h['Timestamp']) - mayor['inicio'], int(float(h['50%']))) for h in historial]
    t_pico, pico = max(medianas, key=lambda x: x[1])
    normal = next(((t, m) for t, m in medianas if t > t_pico and m <= 100), None)
    salud = Path(carpeta) / 'salud.txt'
    salud_txt = (' · ' + salud.read_text(encoding='utf-8').strip().replace('\n', ' · ')) if salud.exists() else ''
    if normal is None:
        return f'Con {mayor["usuarios"]} usuarios la mediana no volvió a ≤ 100 ms durante la etapa.{salud_txt}', 'No cumple'
    texto = (f'Con {mayor["usuarios"]} usuarios la mediana subió a {pico} ms durante el ingreso masivo (s {t_pico}) '
             f'y volvió a {normal[1]} ms en el segundo {normal[0]} ({normal[0] - t_pico} s después), sin errores.'
             f'{salud_txt}')
    return texto, 'Cumple' if normal[0] - t_pico <= 30 else 'Parcial'


# ---------------------------------------------------------------------------
# Excel
# ---------------------------------------------------------------------------
ROJO = '920000'
FINO = Side(style='thin', color='D9D9D9')
BORDE = Border(left=FINO, right=FINO, top=FINO, bottom=FINO)
COLORES = {'Aprobada': 'E6F4EA', 'Aprobado': 'E6F4EA', 'Cumple': 'E6F4EA', 'Fallida': 'FDE7E9',
           'Error': 'FDE7E9', 'No cumple': 'FDE7E9', 'Pendiente': 'FFF4E5', 'Parcial': 'FFF4E5',
           'Sin ejecutar': 'FFF4E5'}


def hoja_tabla(libro, titulo, subtitulo, encabezados, filas, anchos, columna_estado=None, nota=''):
    h = libro.create_sheet(titulo[:31])
    h['A1'] = titulo
    h['A1'].font = Font(bold=True, size=14, color=ROJO)
    h['A2'] = subtitulo
    h['A2'].font = Font(italic=True, color='5C554E')
    if nota:
        h['A3'] = nota
        h['A3'].alignment = Alignment(wrap_text=True, vertical='top')
        h.merge_cells(start_row=3, start_column=1, end_row=3, end_column=len(encabezados))
        h.row_dimensions[3].height = 48
    fila0 = 4
    for c, e in enumerate(encabezados, 1):
        celda = h.cell(row=fila0, column=c, value=e)
        celda.font = Font(bold=True, color='FFFFFF')
        celda.fill = PatternFill('solid', fgColor=ROJO)
        celda.alignment = Alignment(vertical='center', wrap_text=True)
        celda.border = BORDE
    for r, fila in enumerate(filas, fila0 + 1):
        for c, v in enumerate(fila, 1):
            celda = h.cell(row=r, column=c, value=v)
            celda.alignment = Alignment(vertical='top', wrap_text=True)
            celda.border = BORDE
            if columna_estado and c == columna_estado and v in COLORES:
                celda.fill = PatternFill('solid', fgColor=COLORES[v])
                celda.font = Font(bold=True)
    for c, a in enumerate(anchos, 1):
        h.column_dimensions[get_column_letter(c)].width = a
    h.freeze_panes = h.cell(row=fila0 + 1, column=1)
    if filas:
        h.auto_filter.ref = f'A{fila0}:{get_column_letter(len(encabezados))}{fila0 + len(filas)}'
    return h


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ui', action='store_true', help='incluir pruebas de interfaz (navegador)')
    parser.add_argument('--estres', default=str(BASE / 'docs/pruebas/estres/local'))
    parser.add_argument('--entorno-estres', default='Local: 2 vCPU, 8 GB RAM, Ubuntu 24.04, '
                        'Gunicorn 5 procesos × 2 hilos, MySQL 8.0 (Locust en la misma máquina)')
    parser.add_argument('--salida', default=str(BASE / 'docs/pruebas/matriz_pruebas_sgr_ev2.xlsx'))
    args = parser.parse_args()

    etiquetas = ['pruebas'] + (['pruebas_ui'] if args.ui else [])
    resultados = ejecutar(etiquetas)
    motor = settings.DATABASES['default']['ENGINE'].rsplit('.', 1)[-1]

    libro = Workbook()
    libro.remove(libro.active)

    # ----- Hoja 1: matriz funcional -----
    filas = []
    for cid, req, mod, pre, pasos, esperado, pruebas, evid, resp in CASOS:
        estados = [resultados.get(p, (None, None, 'Sin ejecutar'))[2] for p in pruebas]
        if all(e == 'Aprobada' for e in estados):
            estado, obtenido = 'Aprobado', 'Conforme a lo esperado. Verificado por las pruebas automatizadas ' + ', '.join(pruebas) + '.'
        elif any(e in ('Fallida', 'Error') for e in estados):
            fallas = [p for p, e in zip(pruebas, estados) if e in ('Fallida', 'Error')]
            estado, obtenido = 'Fallida', 'No conforme en: ' + ', '.join(fallas) + ' (ver hoja «Pruebas automatizadas»).'
        else:
            pend = [p for p, e in zip(pruebas, estados) if e == 'Sin ejecutar']
            estado = 'Parcial'
            obtenido = ('Conforme en las pruebas ejecutadas; pendiente de ejecutar: ' + ', '.join(pend)
                        + ' (pruebas de interfaz: python manage.py test pruebas_ui).')
        evidencia = ' · '.join(filter(None, ['Pruebas: ' + ', '.join(pruebas),
                                             f'Captura: docs/pruebas/evidencias/{evid}' if evid else '']))
        filas.append([cid, req, mod, pre, pasos, esperado, obtenido, estado, evidencia, resp, HOY])
    aprobados = sum(1 for f in filas if f[7] == 'Aprobado')
    hoja_tabla(libro, 'Matriz funcional',
               f'SGR La Serena · EV2 · {len(filas)} casos · {aprobados} aprobados · base de datos de prueba: {motor} · '
               f'generado {datetime.now():%d-%m-%Y %H:%M}',
               ['ID', 'Requisito', 'Módulo', 'Precondiciones', 'Pasos', 'Resultado esperado', 'Resultado obtenido',
                'Estado', 'Evidencia', 'Responsable', 'Fecha'],
               filas, [8, 26, 16, 24, 48, 44, 40, 11, 34, 15, 11], columna_estado=8)

    # ----- Hoja 2: pruebas automatizadas -----
    filas = []
    for cid in sorted(resultados, key=lambda c: (c[:2], c)):
        desc, ruta, estado, detalle, dur = resultados[cid]
        archivo = ruta.split('.')[0] + '/' + ruta.split('.')[1] + '.py'
        filas.append([cid, GRUPOS.get(cid[:2], ''), desc, archivo, ruta.rsplit('.', 1)[-1], estado, dur, detalle])
    ok = sum(1 for f in filas if f[5] == 'Aprobada')
    hoja_tabla(libro, 'Pruebas automatizadas',
               f'{len(filas)} pruebas · {ok} aprobadas · comando: python manage.py test {" ".join(etiquetas)}',
               ['ID', 'Grupo', 'Descripción', 'Archivo', 'Método', 'Resultado', 'Duración (s)', 'Detalle de la falla'],
               filas, [8, 20, 60, 30, 46, 12, 12, 40], columna_estado=6)

    # ----- Hoja 3: umbrales -----
    UMBRALES = [
        ('Tasa de errores', '< 1 % de las solicitudes', 'errores'),
        ('Latencia p95 de páginas (listados, búsqueda, detalle, formularios)', '≤ 800 ms', 'p95_paginas'),
        ('Latencia p95 de inicio de sesión (incluye hash de contraseña)', '≤ 1500 ms', 'p95_login'),
        ('Latencia p95 de exportación a Excel', '≤ 2000 ms', 'p95_excel'),
        ('Latencia promedio global', '≤ 400 ms', 'promedio'),
        ('Uso de CPU sostenido del servidor', '≤ 85 %', 'cpu'),
        ('Recuperación tras la carga', 'Salud 200 y latencia normal antes de 30 s', 'recuperacion'),
    ]
    etapas, monitor = leer_estres(args.estres)
    inicio_monitor = None
    if monitor and etapas:
        # el monitor se inició justo antes de la primera etapa
        if 'epoch' in monitor[0]:
            inicio_monitor = int(float(monitor[0]['epoch'])) - int(monitor[0]['segundo'])
        else:  # versión anterior del monitor: se deduce de la última escritura
            ruta = Path(args.estres) / 'monitor.csv'
            inicio_monitor = int(ruta.stat().st_mtime) - int(monitor[-1]['segundo'])

    def p95(etapa, prefijos):
        valores = [int(f['95%']) for f in etapa['filas'] if f['Name'] != 'Aggregated'
                   and f['Name'][:2] in prefijos and int(f['Request Count'])]
        return max(valores) if valores else None

    filas_estres, eval_umbral = [], {}
    for e in etapas:
        t = e['total']
        n, fallas = int(t['Request Count']), int(t['Failure Count'])
        rec = recursos(monitor, inicio_monitor, e['inicio'], e['fin'])
        pp = p95(e, {'03', '04', '05', '06', '07', '09', '10', '11', '12'})
        pl = p95(e, {'02'})
        px = p95(e, {'08'})
        filas_estres.append([
            'Locust 2.x', args.entorno_estres,
            'Base MySQL con 6 delegaciones, 14 usuarios, 21 sub atenciones y atenciones crecientes',
            'Acceso, inicio, listado/búsqueda/paginación/detalle de atenciones, búsqueda de sub atenciones, '
            'Excel, formulario + lista dependiente + registro de atención',
            e['usuarios'], round((e['fin'] - e['inicio'])), n, round(float(t['Requests/s']), 1),
            round(float(t['Average Response Time'])), int(t['95%']), f'{fallas} ({fallas / n * 100:.2f} %)' if n else '0',
            pp, pl, px,
            f"{rec['cpu_prom']:.0f} % / {rec['cpu_max']:.0f} %" if rec else 'sin datos',
            f"{rec['mem_max']:.0f} MB (Gunicorn {rec['gunicorn_mem']:.0f} MB · MySQL {rec['mysqld_mem']:.0f} MB)" if rec else 'sin datos',
        ])
        eval_umbral.setdefault('errores', []).append((e['usuarios'], fallas / n * 100 if n else 0, 1.0))
        eval_umbral.setdefault('p95_paginas', []).append((e['usuarios'], pp, 800))
        eval_umbral.setdefault('p95_login', []).append((e['usuarios'], pl, 1500))
        eval_umbral.setdefault('p95_excel', []).append((e['usuarios'], px, 2000))
        eval_umbral.setdefault('promedio', []).append((e['usuarios'], float(t['Average Response Time']), 400))
        if rec:
            eval_umbral.setdefault('cpu', []).append((e['usuarios'], rec['cpu_prom'], 85))

    hoja_tabla(libro, 'Estrés',
               'Carga progresiva (10 → 25 → 50 → 100 usuarios). Cada usuario espera 1-3 s entre acciones. '
               'Resultados completos en docs/pruebas/estres/ (carpetas local/ y aws/).',
               ['Herramienta', 'Entorno', 'Volumen de datos', 'Escenarios', 'Usuarios concurrentes', 'Duración (s)',
                'Solicitudes', 'Solicitudes/s', 'Latencia promedio (ms)', 'Latencia p95 (ms)', 'Errores',
                'p95 páginas (ms)', 'p95 acceso (ms)', 'p95 Excel (ms)', 'CPU promedio / máx.', 'Memoria máx.'],
               filas_estres, [12, 30, 26, 40, 12, 10, 11, 11, 12, 11, 12, 11, 11, 11, 14, 30],
               nota=NOTA_ESTRES if etapas else '')


    filas_u = []
    for nombre, umbral, clave in UMBRALES:
        if clave == 'recuperacion':
            texto, estado = recuperacion(args.estres, etapas)
            filas_u.append([nombre, umbral, texto, estado])
            continue
        datos = eval_umbral.get(clave, [])
        if not datos:
            filas_u.append([nombre, umbral, 'Sin datos', 'Pendiente'])
            continue
        texto = ' · '.join(f'{u} usuarios: {v:.1f}' if isinstance(v, float) else f'{u} usuarios: {v}'
                           for u, v, _ in datos)
        cumple = all(v is not None and v <= lim for _, v, lim in datos)
        hasta = [u for u, v, lim in datos if v is not None and v <= lim]
        estado = 'Cumple' if cumple else ('Parcial' if hasta else 'No cumple')
        if estado == 'Parcial':
            texto += f' (cumple hasta {max(hasta)} usuarios)'
        filas_u.append([nombre, umbral, texto, estado])
    hoja_tabla(libro, 'Umbrales', 'Umbrales definidos antes de ejecutar la prueba y su resultado por etapa.',
               ['Indicador', 'Umbral aceptado', 'Resultado medido', 'Evaluación'], filas_u, [52, 28, 70, 12],
               columna_estado=4)

    # ----- Hoja 5: pendientes -----
    PENDIENTES = [
        ('Prueba de estrés en AWS', 'Pendiente',
         'Requiere la instancia publicada. Se ejecuta con bash pruebas_estres/ejecutar.sh http://IP-ELÁSTICA 90 '
         'desde un equipo externo y se agrega a la hoja «Estrés».', CARLOS),
        ('Envío de correo real (SMTP)', 'Simulado',
         'La recuperación se demuestra con la «Bandeja de correos de prueba» para no depender de credenciales SMTP. '
         'Basta configurar SGR_CORREO_BACKEND y SGR_SMTP_* (por ejemplo Amazon SES) para enviar correos reales.', ALEXIS),
        ('HTTPS con certificado', 'Pendiente',
         'Depende de contar con un dominio. La configuración está lista (SGR_HTTPS=1: cookies seguras, redirección y HSTS).',
         CARLOS),
        ('Datos reales de la base JJVV', 'Pendiente',
         'El archivo entregado es confidencial y el repositorio es público: no se sube. Se importa en el servidor con '
         'python manage.py sgr_importar_organizaciones archivo.xlsx (primero con --simular).', CARLOS),
        ('Estrés de la matriz SGR en AWS', 'Pendiente',
         'La prueba de estrés publicada cubre atenciones y acceso. La carga de la matriz se cubre con PF-01 '
         '(consultas acotadas); repetir Locust en AWS tras desplegar esta versión.', CARLOS),
        ('Logo oficial', 'Pendiente', 'Se muestra automáticamente al copiar el archivo oficial en '
         'static/img/logo-municipalidad.png (no se reproduce sin autorización).', MATIAS),
        ('Pruebas en navegadores distintos de Chromium', 'Pendiente',
         'Las pruebas de interfaz usan Chromium. Firefox y Safari se revisan manualmente en la presentación.', CARLOS),
    ]
    hoja_tabla(libro, 'Pendientes y simulados', 'Lo que no se probó o se simula, y por qué.',
               ['Elemento', 'Estado', 'Justificación', 'Responsable'], [list(p) for p in PENDIENTES],
               [44, 12, 90, 16], columna_estado=2)

    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    libro.save(args.salida)
    print(f'\nMatriz guardada en {args.salida} · {ok}/{len(resultados)} pruebas aprobadas')


if __name__ == '__main__':
    main()
