from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User

from django.http import JsonResponse
from django.core.exceptions import ValidationError

from .forms import UsuarioEditarForm
from .forms import UsuarioCompletoForm, validar_cedula_ecuatoriana
from .models import Perfil

from django.db import transaction
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash

def solo_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


@login_required
@user_passes_test(solo_admin)
def crear_usuario(request):
    if request.method == "POST":
        form = UsuarioCompletoForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password1"],
                first_name=form.cleaned_data["first_name"],
                last_name=form.cleaned_data["last_name"],
                email=form.cleaned_data["email"],
            )

            Perfil.objects.create(
                user=user,
                cedula=form.cleaned_data["cedula"],
                telefono=form.cleaned_data["telefono"],
            )

            # ✅ Asignar grupo (ahora viene como objeto Group)
            grupo_obj = form.cleaned_data["grupo"]
            user.groups.add(grupo_obj)

            messages.success(request, f"Usuario creado y asignado al grupo: {grupo_obj.name}.")
            return redirect("usuarios:crear_usuario")

        messages.error(request, "Revisa los campos. No se pudo crear el usuario.")
    else:
        form = UsuarioCompletoForm()

    return render(request, "usuarios/crear_usuario.html", {"form": form})


# ✅ Endpoint AJAX: valida cédula al llegar al 10mo dígito
@login_required
@user_passes_test(solo_admin)
def validar_cedula(request):
    cedula = (request.GET.get("cedula") or "").strip()

    if len(cedula) != 10 or not cedula.isdigit():
        return JsonResponse({"valida": False, "mensaje": "Debe tener 10 dígitos numéricos."})

    try:
        validar_cedula_ecuatoriana(cedula)
    except ValidationError as e:
        return JsonResponse({"valida": False, "mensaje": str(e.message)})

    if Perfil.objects.filter(cedula=cedula).exists():
        return JsonResponse({"valida": False, "mensaje": "Ya existe un usuario con esta cédula."})

    return JsonResponse({"valida": True, "mensaje": "Cédula válida."})


@login_required
def cambiar_clave(request):
    if request.method == "POST":
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()  # guarda hasheada
            update_session_auth_hash(request, user)  # evita que cierre sesión
            messages.success(request, "Contraseña actualizada correctamente.")
            return redirect("usuarios:cambiar_clave")
    else:
        form = PasswordChangeForm(user=request.user)

    return render(request, "usuarios/cambiar_clave.html", {"form": form})


@login_required
@user_passes_test(solo_admin)
def listar_usuarios(request):
    usuarios = (
        User.objects
        .select_related("perfil")
        .prefetch_related("groups")
        .order_by("username")
    )
    return render(request, "usuarios/listar_usuarios.html", {"usuarios": usuarios})


@login_required
@user_passes_test(solo_admin)
def editar_usuario(request, user_id):
    user_obj = get_object_or_404(User, id=user_id)

    # Asegura que exista perfil
    Perfil.objects.get_or_create(user=user_obj, defaults={"cedula": f"0000000000", "telefono": ""})
    user_obj.refresh_from_db()

    if request.method == "POST":
        form = UsuarioEditarForm(request.POST, instance=user_obj)
        if form.is_valid():
            with transaction.atomic():
                user = form.save(commit=False)
                user.first_name = form.cleaned_data["first_name"]
                user.last_name = form.cleaned_data["last_name"]
                user.email = form.cleaned_data["email"]
                user.username = form.cleaned_data["username"]
                user.save()

                perfil = user.perfil
                perfil.cedula = form.cleaned_data["cedula"]
                perfil.telefono = form.cleaned_data["telefono"]
                perfil.save()

                # Grupo
                grupo = form.cleaned_data["grupo"]
                user.groups.clear()
                if grupo:
                    user.groups.add(grupo)

            messages.success(request, "Usuario actualizado correctamente.")
            return redirect("usuarios:listar_usuarios")
        else:
            messages.error(request, "Revisa los campos. No se pudo actualizar.")
    else:
        form = UsuarioEditarForm(instance=user_obj, initial={
            "cedula": getattr(user_obj.perfil, "cedula", ""),
            "telefono": getattr(user_obj.perfil, "telefono", ""),
            "grupo": user_obj.groups.first().id if user_obj.groups.exists() else "",
        })

    return render(request, "usuarios/editar_usuario.html", {"form": form, "user_obj": user_obj})


@login_required
@user_passes_test(solo_admin)
def eliminar_usuario(request, user_id):
    user_obj = get_object_or_404(User, id=user_id)

    # Seguridad: evitar borrar tu propio usuario logueado
    if user_obj.id == request.user.id:
        messages.error(request, "No puedes eliminar tu propio usuario.")
        return redirect("usuarios:listar_usuarios")

    if request.method == "POST":
        user_obj.delete()
        messages.success(request, "Usuario eliminado correctamente.")
        return redirect("usuarios:listar_usuarios")

    return render(request, "usuarios/confirmar_eliminar.html", {"user_obj": user_obj})