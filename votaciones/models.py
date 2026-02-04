from django.db import models
from django.conf import settings
from candidatos.models import Lista


class Voto(models.Model):

    TIPO_VOTO = (
        ('LISTA', 'Voto por lista'),
        ('BLANCO', 'Voto en blanco'),
        ('NULO', 'Voto nulo'),
    )

    # ✅ NUEVO: a qué elección pertenece este voto
    eleccion = models.ForeignKey(
        'elecciones.Eleccion',
        on_delete=models.CASCADE,
        related_name='votos'        
    )

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=10, choices=TIPO_VOTO, default='LISTA')
    lista = models.ForeignKey(
        Lista,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='votos'
    )
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        # ✅ 1 voto por usuario por elección
        constraints = [
            models.UniqueConstraint(fields=['usuario', 'eleccion'], name='unique_voto_por_usuario_por_eleccion')
        ]

    def __str__(self):
        if self.tipo == 'LISTA' and self.lista:
            return f"{self.usuario} -> {self.lista.nombre} ({self.eleccion.nombre})"
        return f"{self.usuario} -> {self.get_tipo_display()} ({self.eleccion.nombre})"
