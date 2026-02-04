from django import forms
from .models import Candidato, Cargo


class CandidatoForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        self.eleccion = kwargs.pop("eleccion", None)
        super().__init__(*args, **kwargs)

        # ✅ SOLO cargos activos
        self.fields["cargo"].queryset = Cargo.objects.filter(activo=True).order_by("nombre")

        # (Opcional) Si quieres que cargue solo listas de la elección activa
        if self.eleccion:
            self.fields["lista"].queryset = self.fields["lista"].queryset.filter(eleccion=self.eleccion)

    class Meta:
        model = Candidato
        fields = ["lista", "nombres", "apellidos", "cargo", "activo"]
