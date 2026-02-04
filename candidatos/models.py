from django.db import models


class Lista(models.Model):
    eleccion = models.ForeignKey(
        'elecciones.Eleccion',
        on_delete=models.CASCADE,
        related_name='listas',
        null=True,
        blank=True
    )
    nombre = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Lista'
        verbose_name_plural = 'Listas'

    def __str__(self):
        if self.eleccion:
            return f"{self.nombre} ({self.eleccion.nombre})"
        return self.nombre


class Cargo(models.Model):
    nombre = models.CharField(max_length=50, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Cargo"
        verbose_name_plural = "Cargos"

    def __str__(self):
        return self.nombre


class Candidato(models.Model):
    lista = models.ForeignKey(
        Lista,
        on_delete=models.CASCADE,
        related_name='candidatos'
    )

    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)

    # ✅ definitivo: cargo ahora es FK
    cargo = models.ForeignKey(
        Cargo,
        on_delete=models.PROTECT,
        related_name="candidatos"
    )

    activo = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["lista", "cargo"], name="unique_candidato_por_lista_y_cargo")
        ]
        verbose_name = 'Candidato'
        verbose_name_plural = 'Candidatos'

    def __str__(self):
        return f"{self.nombres} {self.apellidos} - {self.cargo.nombre}"
