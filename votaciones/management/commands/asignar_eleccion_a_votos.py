from django.core.management.base import BaseCommand
from elecciones.models import Eleccion
from votaciones.models import Voto

class Command(BaseCommand):
    help = "Asigna la elección activa a votos existentes que no tengan eleccion"

    def handle(self, *args, **options):
        eleccion = Eleccion.objects.filter(activa=True).first()
        if not eleccion:
            self.stdout.write(self.style.ERROR("No hay una elección activa. Activa una en /admin/"))
            return

        actualizados = Voto.objects.filter(eleccion__isnull=True).update(eleccion=eleccion)
        self.stdout.write(self.style.SUCCESS(
            f"Listo. Votos actualizados: {actualizados} -> Elección: {eleccion.nombre}"
        ))