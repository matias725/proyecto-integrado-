from django.urls import path

from . import views

urlpatterns = [
    path('cartas/', views.cartas, name='cartas'),
    path('cartas/exportar/', views.cartas_exportar, name='cartas_exportar'),
    path('cartas/nueva/', views.carta_nueva, name='carta_nueva'),
    path('cartas/<int:pk>/', views.carta_ver, name='carta_ver'),
    path('cartas/<int:pk>/editar/', views.carta_editar, name='carta_editar'),
    path('cartas/<int:pk>/estado/', views.carta_estado, name='carta_estado'),
    path('cartas/<int:pk>/mover/', views.carta_mover, name='carta_mover'),
    path('cartas/<int:pk>/eliminar/', views.carta_eliminar, name='carta_eliminar'),
]
