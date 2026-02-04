from django.urls import path
from . import views

app_name = "importacion_usuarios"

urlpatterns = [
    path("", views.subir_excel, name="subir_excel"),
    path("preview/", views.preview, name="preview"),
    path("confirmar/", views.confirmar_importacion, name="confirmar"),
    path("resultado/", views.resultado_importacion, name="resultado"),
    path("resultado/pdf/", views.resultado_pdf, name="resultado_pdf"),
    
]
