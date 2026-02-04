from django.urls import path
from . import views

app_name = 'votaciones'

urlpatterns = [
    path('', views.votar, name='votar'),     # ✅ /votaciones/
    path('gracias/', views.gracias, name='gracias'),  
    path('sin-permiso/', views.sin_permiso, name='sin_permiso'),    
]