from django.db import models
from votaciones.models import Voto

class CertificadoVotacion(models.Model):
    voto = models.OneToOneField(Voto, on_delete=models.CASCADE, related_name="certificado")
    codigo = models.CharField(max_length=5, unique=True, db_index=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Certificado {self.codigo} (voto_id={self.voto_id})"
    