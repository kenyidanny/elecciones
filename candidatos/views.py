from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages

from .forms import CandidatoForm
from .models import Lista
from elecciones.models import Eleccion
from candidatos.models import Candidato


def es_admin(user):
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(es_admin)
def registrar_candidatos(request):
    # 1️⃣ Obtener la elección activa
    eleccion_activa = Eleccion.objects.filter(activa=True).order_by("-id").first()

    # 2️⃣ SI NO HAY ELECCIÓN ACTIVA → NO SE PUEDE REGISTRAR
    if not eleccion_activa:
        messages.error(
            request,
            "No existe una elección activa. Active una elección antes de registrar candidatos."
        )
        return redirect('/admin/')

    # 3️⃣ Crear / procesar el formulario
    if request.method == 'POST':
        form = CandidatoForm(request.POST, request.FILES, eleccion=eleccion_activa)
        if form.is_valid():
            form.save()
            messages.success(request, "CANDIDATO CREADO")
            return redirect('candidatos:lista_candidatos')
    else:
        form = CandidatoForm(eleccion=eleccion_activa)

    # 4️⃣ Renderizar template (enviando la elección)
    return render(request, 'candidatos/registrar.html', {
        'form': form,
        'eleccion': eleccion_activa
    })


@login_required
def listas_con_candidatos(request):
    
    # 1️⃣ Obtiene la elección activa más reciente (ordenada por id descendente)
    # .first() devuelve el primer objeto o None si no hay resultados
    eleccion_activa = Eleccion.objects.filter(activa=True).order_by("-id").first()

    # 2️⃣ Si NO existe una elección activa
    if not eleccion_activa:
        # Renderiza el template indicando que no hay elección activa
        # Se envía una lista vacía y un mensaje informativo
        return render(request, "candidatos/listas.html", {
            "eleccion": None,
            "listas": [],
            "mensaje": "No hay una elección activa en este momento."
        })
        
    # 3️⃣ Si SÍ existe una elección activa:
    # Se obtienen solo las listas que:
    # - pertenecen a la elección activa
    # - tienen al menos un candidato asociado (candidatos__isnull=False)
    # .distinct() evita que se repitan listas si tienen varios candidatos
    listas = (
        Lista.objects
        .filter(eleccion=eleccion_activa, candidatos__isnull=False)
        .distinct()
    )

    # 4️⃣ Renderiza el template enviando:
    # - la elección activa
    # - las listas con candidatos
    # - mensaje vacío (no hay error)
    return render(request, "candidatos/listas.html", {
        "eleccion": eleccion_activa,
        "listas": listas,
        "mensaje": ""
    })


def listar_candidatos(request):
    # ✅ SOLO elección activa
    eleccion_activa = Eleccion.objects.filter(activa=True).order_by('-id').first()

    # ✅ Si no hay elección activa, NO mostrar candidatos
    if not eleccion_activa:
        return render(request, "candidatos/lista.html", {
            "eleccion": None,
            "candidatos": [],
            "mensaje": "No hay una elección activa en este momento."
        })

    # ✅ Si hay elección activa, traer candidatos SOLO de esa elección
    candidatos = Candidato.objects.filter(eleccion=eleccion_activa).order_by('id')

    return render(request, "candidatos/lista.html", {
        "eleccion": eleccion_activa,
        "candidatos": candidatos,
        "mensaje": ""
    })
