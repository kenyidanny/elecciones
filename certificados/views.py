import io
from django.http import FileResponse, HttpResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from elecciones.models import Eleccion
from votaciones.models import Voto
from .models import CertificadoVotacion
from .pdf import render_certificado_pdf
from django.shortcuts import render
from .utils import generar_codigo_unico

def solo_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@login_required
def mi_certificado_pdf(request):
    eleccion_activa = Eleccion.objects.filter(activa=True).order_by("-id").first()
    if not eleccion_activa:
        return HttpResponse("No hay elección activa.", status=400)

    voto = Voto.objects.filter(usuario=request.user, eleccion=eleccion_activa).first()
    if not voto:
        return HttpResponse("No registras un voto en la elección activa.", status=404)

    cert = CertificadoVotacion.objects.filter(voto=voto).first()
    if not cert:
        cert = CertificadoVotacion.objects.create(
            voto=voto,
            codigo=generar_codigo_unico()
        )

    # ✅ Nombre completo (fallback si no tiene first_name/last_name)
    nombre_completo = (request.user.get_full_name() or request.user.username).strip()

    buffer = io.BytesIO()
    render_certificado_pdf(
        buffer,
        codigo=cert.codigo,
        eleccion_nombre=voto.eleccion.nombre,
        fecha_str=voto.fecha.strftime("%Y-%m-%d"),
        nombre_completo=nombre_completo,  # ✅ NUEVO
    )
    buffer.seek(0)

    filename = f"certificado_{cert.codigo}.pdf"
    return FileResponse(buffer, as_attachment=True, filename=filename)

@login_required
@user_passes_test(solo_admin)
def verificar_certificado(request):
    resultado = None
    codigo = ""

    if request.method == "POST":
        codigo = (request.POST.get("codigo") or "").strip()
        if len(codigo) == 5 and codigo.isdigit():
            existe = CertificadoVotacion.objects.filter(codigo=codigo).exists()
            resultado = "VALIDO" if existe else "NO_EXISTE"
        else:
            resultado = "FORMATO_INVALIDO"

    return render(request, "certificados/verificar.html", {
        "resultado": resultado,
        "codigo": codigo,
    })
    

