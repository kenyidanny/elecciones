from django import forms
from django.contrib.auth.models import User, Group
from django.core.exceptions import ValidationError
from .models import Perfil
import re

def validar_cedula_ecuatoriana(cedula: str) -> None:
    """
    Valida cédula ecuatoriana (persona natural):
    - 10 dígitos
    - provincia 01..24
    - tercer dígito 0..5
    - dígito verificador con coeficientes 2,1,2,1,2,1,2,1,2
    """
    if not cedula or not cedula.isdigit() or len(cedula) != 10:
        raise ValidationError("La cédula debe tener exactamente 10 dígitos.")

    provincia = int(cedula[:2])
    if provincia < 1 or provincia > 24:
        raise ValidationError("La cédula tiene un código de provincia inválido (01-24).")

    tercer = int(cedula[2])
    if tercer < 0 or tercer > 5:
        raise ValidationError("La cédula no corresponde a persona natural (3er dígito inválido).")

    coef = [2, 1, 2, 1, 2, 1, 2, 1, 2]
    suma = 0
    for i in range(9):
        val = int(cedula[i]) * coef[i]
        if val >= 10:
            val -= 9
        suma += val

    verificador_calculado = (10 - (suma % 10)) % 10
    verificador = int(cedula[9])

    if verificador != verificador_calculado:
        raise ValidationError("Cédula inválida (dígito verificador no coincide).")


class UsuarioCompletoForm(forms.ModelForm):
    password1 = forms.CharField(label="Contraseña", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password2 = forms.CharField(label="Confirmar contraseña", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    cedula = forms.CharField(label="Cédula", max_length=10, widget=forms.TextInput(attrs={"maxlength": "10"}))
    telefono = forms.CharField(label="Teléfono", max_length=15)

    # ✅ Grupo dinámico desde BD
    grupo = forms.ModelChoiceField(
        label="Grupo / Rol",
        queryset=Group.objects.all().order_by("name"),
        empty_label="-- Seleccione un grupo --"
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email"]

    def clean_password2(self):
        p1 = self.cleaned_data.get("password1")
        p2 = self.cleaned_data.get("password2")
        if p1 != p2:
            raise forms.ValidationError("Las contraseñas no coinciden.")
        return p2

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip()
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe un usuario con este email.")
        return email

    def clean_cedula(self):
        cedula = (self.cleaned_data.get("cedula") or "").strip()
        validar_cedula_ecuatoriana(cedula)
        if Perfil.objects.filter(cedula=cedula).exists():
            raise forms.ValidationError("Ya existe un usuario con esta cédula.")
        return cedula


def clean_first_name(self):
    nombre = (self.cleaned_data.get("first_name") or "").strip().upper()

    # Letras + espacios (uno o más nombres)
    if not re.match(r"^[A-ZÁÉÍÓÚÑ]+(\s[A-ZÁÉÍÓÚÑ]+)*$", nombre):
        raise ValidationError("El nombre solo puede contener letras y espacios.")

    return nombre


def clean_last_name(self):
    apellido = (self.cleaned_data.get("last_name") or "").strip().upper()

    if not re.match(r"^[A-ZÁÉÍÓÚÑ]+(\s[A-ZÁÉÍÓÚÑ]+)*$", apellido):
        raise ValidationError("El apellido solo puede contener letras y espacios.")

    return apellido

class UsuarioEditarForm(forms.ModelForm):
    cedula = forms.CharField(label="Cédula", max_length=10)
    telefono = forms.CharField(label="Teléfono", max_length=15)

    grupo = forms.ModelChoiceField(
        label="Grupo",
        queryset=Group.objects.all().order_by("name"),
        required=False,
        empty_label="-- Sin grupo --"
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email"]

    def clean_cedula(self):
        cedula = (self.cleaned_data.get("cedula") or "").strip()

        validar_cedula_ecuatoriana(cedula)

        # Evitar duplicados en perfil (excepto el mismo usuario)
        user_id = self.instance.id
        qs = Perfil.objects.filter(cedula=cedula).exclude(user_id=user_id)
        if qs.exists():
            raise ValidationError("Ya existe otro usuario con esta cédula.")

        return cedula

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip()
        if email:
            qs = User.objects.filter(email__iexact=email).exclude(id=self.instance.id)
            if qs.exists():
                raise ValidationError("Ya existe otro usuario con este email.")
        return email