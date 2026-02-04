from django.urls import path
from . import views

app_name = "certificados"

urlpatterns = [
    path("mi-certificado/", views.mi_certificado_pdf, name="mi_certificado_pdf"),
    path("verificar/", views.verificar_certificado, name="verificar"),
]
