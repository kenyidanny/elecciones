from django import forms

class UploadExcelForm(forms.Form):
    archivo = forms.FileField(
        label="Archivo Excel (.xlsx)",
        help_text="Debe contener columnas: username, first_name, last_name, email, cedula, telefono, grupo"
    )
