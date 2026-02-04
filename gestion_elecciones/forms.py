from django import forms
from elecciones.models import Eleccion  # 👈 tu modelo real (app elecciones.models)

class EleccionForm(forms.ModelForm):
    class Meta:
        model = Eleccion
        fields = ["nombre", "activa"]
        widgets = {
            "nombre": forms.TextInput(attrs={
                "placeholder": "Ej: Elecciones 2026",
                "autocomplete": "off"
            })
        }
