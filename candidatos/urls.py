from django.urls import path
from . import views

app_name = 'candidatos'

urlpatterns = [
    path('', views.registrar_candidatos, name='lista_candidatos'),
    path('listas/', views.listas_con_candidatos, name='listas'),
    path('registrar/', views.registrar_candidatos, name='registrar'),
]