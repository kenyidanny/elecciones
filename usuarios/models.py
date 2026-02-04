from django.db import models
from django.conf import settings

class Perfil(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil"
    )
    cedula = models.CharField(max_length=10, unique=True)
    telefono = models.CharField(max_length=15)

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.cedula})"
