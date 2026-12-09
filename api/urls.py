"""Direcciones de la API (con o sin barra final, para que la app no dependa de ese detalle)."""

from django.urls import re_path

from . import views

urlpatterns = [
    re_path(r'^api/v1/?$', views.indice, name='api_indice'),
    re_path(r'^api/v1/sesion/?$', views.sesion, name='api_sesion'),
    re_path(r'^api/v1/yo/?$', views.yo, name='api_yo'),
    re_path(r'^api/v1/resumen/?$', views.resumen, name='api_resumen'),
    re_path(r'^api/v1/compromisos/?$', views.compromisos, name='api_compromisos'),
    re_path(r'^api/v1/compromisos/(?P<pk>[0-9]+)/?$', views.compromiso, name='api_compromiso'),
    re_path(r'^api/v1/compromisos/(?P<pk>[0-9]+)/evidencias/?$', views.compromiso_evidencias,
            name='api_compromiso_evidencias'),
    re_path(r'^api/v1/compromisos/(?P<pk>[0-9]+)/aprobacion/?$', views.compromiso_aprobacion,
            name='api_compromiso_aprobacion'),
    re_path(r'^api/v1/compromisos/(?P<pk>[0-9]+)/estado/?$', views.compromiso_estado, name='api_compromiso_estado'),
    re_path(r'^api/v1/aprobaciones/?$', views.aprobaciones, name='api_aprobaciones'),
    re_path(r'^api/v1/evidencias/(?P<pk>[0-9]+)/archivo/?$', views.evidencia_archivo, name='api_evidencia_archivo'),
]
