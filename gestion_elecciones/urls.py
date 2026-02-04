from django.urls import path
from . import views

app_name = "gestion_elecciones"

urlpatterns = [    
    path("nueva/", views.crear_eleccion, name="crear_eleccion"),
    path("elecciones/", views.listar_elecciones, name="listar"),
    path("elecciones/<int:eleccion_id>/cerrar-reporte/", views.cerrar_eleccion_y_reporte_pdf, name="cerrar_reporte"),
]
