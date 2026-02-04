from django.contrib import admin
from .models import Lista, Candidato, Cargo


@admin.register(Cargo)
class CargoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre",)


@admin.register(Lista)
class ListaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "eleccion", "activo", "fecha_registro")
    list_filter = ("activo", "eleccion")
    search_fields = ("nombre",)


@admin.register(Candidato)
class CandidatoAdmin(admin.ModelAdmin):
    list_display = ("nombres", "apellidos", "cargo", "lista", "activo")
    list_filter = ("activo", "cargo", "lista")
    search_fields = ("nombres", "apellidos")
