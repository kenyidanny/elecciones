from django.contrib import admin
from .models import Eleccion
from candidatos.models import Lista
import string


# Si Eleccion ya estaba registrada, la quitamos para volverla a registrar con nuestra clase
try:
    admin.site.unregister(Eleccion)
except admin.sites.NotRegistered:
    pass


@admin.register(Eleccion)
class EleccionAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'activa')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        # Crear Listas A–Z para esta elección si no existen
        for letra in string.ascii_uppercase:
            Lista.objects.get_or_create(
                eleccion=obj,
                nombre=f"Lista {letra}"
            )