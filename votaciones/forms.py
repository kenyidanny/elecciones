from django import forms
from .models import Voto
from candidatos.models import Lista

class VotoForm(forms.ModelForm):
    
    class Meta:
        model = Voto
        fields = ['lista']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
         # SOLO listas que tengan candidatos
        self.fields['lista'].queryset = (
            Lista.objects
            .filter(candidatos__isnull=False)
            .distinct()
        )
        
         # SOLO listas que tengan candidatos
        self.fields['lista'].queryset = (
            Lista.objects
            .filter(candidatos__isnull=False)
            .distinct()
        )
   
    