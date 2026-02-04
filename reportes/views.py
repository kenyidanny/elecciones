from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from candidatos.models import Lista
from votaciones.models import Voto
from elecciones.models import Eleccion
from django.http import JsonResponse


def es_admin(user):
    """
    Permite ver resultados a:
    - Superusuario / Staff (siempre)
    - Usuarios en los grupos: Estudiante, Administrativo, Nombramiento
    """
    if user.is_superuser or user.is_staff:
        return True

    return user.groups.filter(
        name__in=["Estudiante", "Administrativo", "Nombramiento","Elector"]
    ).exists()


@login_required
@user_passes_test(es_admin)
def resultados(request):
    eleccion_activa = Eleccion.objects.filter(activa=True).order_by("-id").first()

    if not eleccion_activa:
        return render(request, "reportes/resultados.html", {
            "eleccion": None,
            "labels": [],
            "data": [],
            "blancos": 0,
            "nulos": 0,
            "mensaje": "No hay elección activa."
        })

    # ✅ SOLO listas que tienen candidatos
    # ✅ Aunque tengan 0 votos
    # ✅ Orden alfabético
    listas = (
        Lista.objects
        .filter(eleccion=eleccion_activa, candidatos__isnull=False)
        .annotate(
            total=Count(
                "votos",
                filter=Q(votos__eleccion=eleccion_activa, votos__tipo="LISTA"),
                distinct=True
            )
        )
        .distinct()
        .order_by("nombre")
    )

    labels = [l.nombre for l in listas]
    data = [l.total for l in listas]

    blancos = Voto.objects.filter(eleccion=eleccion_activa, tipo="BLANCO").count()
    nulos = Voto.objects.filter(eleccion=eleccion_activa, tipo="NULO").count()

    return render(request, "reportes/resultados.html", {
        "eleccion": eleccion_activa,
        "labels": labels,
        "data": data,
        "blancos": blancos,
        "nulos": nulos,
        "mensaje": ""
    })


@login_required
@user_passes_test(es_admin)
def resultados_json(request):
    eleccion_activa = Eleccion.objects.filter(activa=True).order_by("-id").first()
    if not eleccion_activa:
        return JsonResponse({"activa": False, "mensaje": "No hay elección activa."})

    # ✅ SOLO listas que tienen candidatos
    # ✅ Aunque tengan 0 votos
    # ✅ Orden alfabético
    listas = (
        Lista.objects
        .filter(eleccion=eleccion_activa, candidatos__isnull=False)
        .annotate(
            total=Count(
                "votos",
                filter=Q(votos__eleccion=eleccion_activa, votos__tipo="LISTA"),
                distinct=True
            )
        )
        .distinct()
        .order_by("nombre")
    )

    labels = [l.nombre for l in listas]
    data = [l.total for l in listas]

    blancos = Voto.objects.filter(eleccion=eleccion_activa, tipo="BLANCO").count()
    nulos = Voto.objects.filter(eleccion=eleccion_activa, tipo="NULO").count()

    return JsonResponse({
        "activa": True,
        "eleccion": eleccion_activa.nombre,
        "labels": labels,
        "data": data,
        "blancos": blancos,
        "nulos": nulos,
    })
