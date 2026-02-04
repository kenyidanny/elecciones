from django.contrib import admin
from django.urls import path,include
from django.shortcuts import redirect
from django.contrib.auth import views as auth_views


def home(request):
    if request.user.is_authenticated:
        return redirect('/votaciones/')   # o '/reportes/' si prefieres
    return redirect('/accounts/login/')

urlpatterns = [
    path('', home),
    
    path('admin/', admin.site.urls),
    
    # ✅ Sobrescribe login para que si ya está logueado NO muestre el formulario
    path(
        'accounts/login/',
        auth_views.LoginView.as_view(
            #template_name='registration/login.html',
            redirect_authenticated_user=True
        ),
        name='login'
    ),
    
    path('accounts/', include('django.contrib.auth.urls')),
    path('candidatos/', include('candidatos.urls')),
    path('votaciones/', include('votaciones.urls')),
    path('reportes/', include('reportes.urls')),
    path('certificados/', include('certificados.urls')),
    path("usuarios/", include("usuarios.urls")),
    #path("elecciones/", include("elecciones.urls")),
    path("gestion-elecciones/", include("gestion_elecciones.urls")),
    path("importacion-usuarios/", include("importacion_usuarios.urls")),

    ]
