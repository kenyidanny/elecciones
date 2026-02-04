from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from .models import Voto
from candidatos.models import Lista
from elecciones.models import Eleccion


def puede_votar(user):
    """
    Permite votar a:
    - Superusuario / Staff (siempre)
    - Usuarios en los grupos: estudiante, administrativo, nombramiento
    (comparación insensible a mayúsculas/minúsculas)
    """
    if user.is_superuser or user.is_staff:
        return True

    return user.groups.filter(
        Q(name__iexact="estudiante") |
        Q(name__iexact="administrativo") |
        Q(name__iexact="nombramiento") |
        Q(name__iexact="Elector") 
    ).exists()


@login_required
def votar(request):
    # ✅ BLOQUEO POR ROL (sin loop de login)
    if not puede_votar(request.user):
        messages.error(request, "Tu usuario no tiene permisos para votar.")
        return redirect("votaciones:sin_permiso")

    # ✅ ELECCIÓN ACTIVA OBLIGATORIA
    eleccion_activa = Eleccion.objects.filter(activa=True).first()
    if not eleccion_activa:
        messages.error(request, "La elección está cerrada o no existe una elección activa.")
        return redirect('/candidatos/listas/')

    # ✅ SOLO listas con candidatos DE ESA elección
    listas = (
        Lista.objects
        .filter(eleccion=eleccion_activa, candidatos__isnull=False)
        .prefetch_related('candidatos')
        .distinct()
        .order_by('nombre')
    )

    # ✅ 1 voto por usuario POR ELECCIÓN
    if Voto.objects.filter(usuario=request.user, eleccion=eleccion_activa).exists():
        messages.error(request, "Ya registraste tu voto en esta elección.")
        return redirect('votaciones:gracias')

    if request.method == 'POST':
        opcion = request.POST.get('opcion')

        if not opcion:
            return render(request, 'votaciones/votar.html', {
                'listas': listas,
                'error': 'Debe seleccionar una opción',
                'eleccion': eleccion_activa
            })

        # ✅ Seguridad extra (por si recarga)
        if Voto.objects.filter(usuario=request.user, eleccion=eleccion_activa).exists():
            messages.error(request, "Ya registraste tu voto en esta elección.")
            return redirect('votaciones:gracias')

        # ✅ Voto blanco
        if opcion == 'BLANCO':
            Voto.objects.create(
                usuario=request.user,
                eleccion=eleccion_activa,
                tipo='BLANCO',
                lista=None
            )
            messages.success(request, "Voto registrado correctamente.")
            return redirect('votaciones:gracias')

        # ✅ Voto nulo
        if opcion == 'NULO':
            Voto.objects.create(
                usuario=request.user,
                eleccion=eleccion_activa,
                tipo='NULO',
                lista=None
            )
            messages.success(request, "Voto registrado correctamente.")
            return redirect('votaciones:gracias')

        # ✅ Lista seleccionada
        if opcion.startswith('LISTA_'):
            lista_id = opcion.replace('LISTA_', '').strip()

            try:
                lista = Lista.objects.get(id=lista_id, eleccion=eleccion_activa)
            except Lista.DoesNotExist:
                return render(request, 'votaciones/votar.html', {
                    'listas': listas,
                    'error': 'La lista seleccionada no existe o no pertenece a la elección activa',
                    'eleccion': eleccion_activa
                })

            Voto.objects.create(
                usuario=request.user,
                eleccion=eleccion_activa,
                tipo='LISTA',
                lista=lista
            )
            messages.success(request, "Voto registrado correctamente.")
            return redirect('votaciones:gracias')

        return render(request, 'votaciones/votar.html', {
            'listas': listas,
            'error': 'Opción inválida',
            'eleccion': eleccion_activa
        })

    return render(request, 'votaciones/votar.html', {
        'listas': listas,
        'eleccion': eleccion_activa
    })


@login_required
def gracias(request):
    # Busca la elección activa (si no hay, igual mostramos la página sin botón)
    eleccion_activa = Eleccion.objects.filter(activa=True).order_by("-id").first()

    ya_voto = False
    if eleccion_activa:
        ya_voto = Voto.objects.filter(usuario=request.user, eleccion=eleccion_activa).exists()

    return render(request, 'votaciones/gracias.html', {
        "eleccion": eleccion_activa,
        "mostrar_boton_certificado": ya_voto
    })
    


@login_required
def sin_permiso(request):
    # Página simple para cortar el loop
    return render(request, 'votaciones/sin_permiso.html')
