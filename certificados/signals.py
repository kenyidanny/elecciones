from django.db.models.signals import post_save
from django.dispatch import receiver
from votaciones.models import Voto
from .models import CertificadoVotacion
from .utils import generar_codigo_unico

@receiver(post_save, sender=Voto)
def crear_certificado_al_votar(sender, instance: Voto, created: bool, **kwargs):
    if not created:
        return

    # Evita duplicados por si algo raro pasa
    if hasattr(instance, "certificado"):
        return

    CertificadoVotacion.objects.create(
        voto=instance,
        codigo=generar_codigo_unico()
    )