from django.urls import path
from . import views

app_name = "usuarios"

urlpatterns = [
    path("nuevo/", views.crear_usuario, name="crear_usuario"),
    path("validar-cedula/", views.validar_cedula, name="validar_cedula"),
    path("cambiar-clave/", views.cambiar_clave, name="cambiar_clave"),
    path("listado/", views.listar_usuarios, name="listar_usuarios"),
    path("editar/<int:user_id>/", views.editar_usuario, name="editar_usuario"),
    path("eliminar/<int:user_id>/", views.eliminar_usuario, name="eliminar_usuario"),
]