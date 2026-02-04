from django.urls import path
from . import views

app_name = 'reportes'

urlpatterns = [
    path('resultados/', views.resultados, name='resultados'),  # ✅ /reportes/resultados/
    path("json/", views.resultados_json, name="resultados_json"),
]