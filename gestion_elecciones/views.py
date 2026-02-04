from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from elecciones.models import Eleccion
from .forms import EleccionForm

from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from elecciones.models import Eleccion
from candidatos.models import Lista
from votaciones.models import Voto

from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib import colors

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, String
from django.contrib.auth import get_user_model

from django.conf import settings
from reportlab.lib.utils import ImageReader
import os

def solo_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@login_required
@user_passes_test(solo_admin)
def crear_eleccion(request):
    if request.method == "POST":
        form = EleccionForm(request.POST)
        if form.is_valid():
            eleccion = form.save(commit=False)

            # ✅ Solo 1 activa
            if eleccion.activa:
                Eleccion.objects.filter(activa=True).update(activa=False)

            eleccion.save()
            messages.success(request, "Elección creada correctamente.")
            return redirect("gestion_elecciones:crear_eleccion")
        messages.error(request, "Revisa los campos.")
    else:
        form = EleccionForm()

    return render(request, "gestion_elecciones/crear_eleccion.html", {"form": form})

@login_required
@user_passes_test(solo_admin)
def listar_elecciones(request):
    elecciones = Eleccion.objects.all().order_by("-id")
    return render(request, "gestion_elecciones/lista_elecciones.html", {
        "elecciones": elecciones
    })

@login_required
@user_passes_test(lambda u: u.is_authenticated and (u.is_staff or u.is_superuser))
@transaction.atomic
def cerrar_eleccion_y_reporte_pdf(request, eleccion_id):
    """
    POST:
    - Cierra la elección (activa=False) si estaba activa
    - Genera y devuelve inmediatamente el PDF del reporte
    - Incluye: total electores + % participación
    - SIN gráfica
    """
    if request.method != "POST":
        return HttpResponse("Método no permitido.", status=405)

    eleccion = (
        Eleccion.objects.select_for_update()
        .filter(id=eleccion_id)
        .first()
    )
    if not eleccion:
        return HttpResponse("Elección no encontrada.", status=404)

    # ✅ Cerrar elección (si estaba activa)
    if eleccion.activa:
        eleccion.activa = False
        eleccion.save(update_fields=["activa"])

    # ====== Total electores habilitados (dinámico por grupos existentes) ======
    User = get_user_model()

    total_electores = (
        User.objects
        .filter(
            Q(is_superuser=True) |
            Q(is_staff=True) |
            Q(groups__isnull=False)   # ✅ pertenece a al menos un grupo
        )
        .distinct()
        .count()
    )

    # ====== Totales de votos ======
    blancos = Voto.objects.filter(eleccion=eleccion, tipo="BLANCO").count()
    nulos = Voto.objects.filter(eleccion=eleccion, tipo="NULO").count()
    total_lista = Voto.objects.filter(eleccion=eleccion, tipo="LISTA").count()
    total_votos = blancos + nulos + total_lista

    # ✅ % Participación
    if total_electores > 0:
        participacion = (total_votos / total_electores) * 100
    else:
        participacion = 0.0

    # ====== Votos por lista (listas con candidatos, aunque tengan 0 votos) ======
    listas = (
        Lista.objects
        .filter(eleccion=eleccion, candidatos__isnull=False)
        .annotate(
            total=Count(
                "votos",
                filter=Q(votos__eleccion=eleccion, votos__tipo="LISTA"),
                distinct=True
            )
        )
        .distinct()
        .order_by("nombre")
    )

    fecha_cierre = timezone.localtime(timezone.now()).strftime("%Y-%m-%d %H:%M")

    # ====== PDF ======
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="reporte_eleccion_{eleccion.id}.pdf"'

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        leftMargin=15*mm, 
        rightMargin=15*mm,
        topMargin=30*mm,
        bottomMargin=15*mm,
    )

    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Informe de jornada electoral", styles["Title"]))
    story.append(Spacer(1, 4*mm))
    story.append(Paragraph(f"<b>Elección:</b> {eleccion.nombre}", styles["Normal"]))
    story.append(Paragraph("<b>Estado:</b> CERRADA", styles["Normal"]))
    story.append(Paragraph(f"<b>Generado:</b> {fecha_cierre}", styles["Normal"]))
    story.append(Spacer(1, 6*mm))

    # ✅ Línea de resumen (incluye participación)
    story.append(Paragraph(
        f"<b>Total electores:</b> {total_electores} &nbsp;&nbsp; "
        f"<b>Total votos:</b> {total_votos} &nbsp;&nbsp; "
        f"<b>Participación:</b> {participacion:.2f}% &nbsp;&nbsp; "
        f"<b>Por lista:</b> {total_lista} &nbsp;&nbsp; "
        f"<b>Blancos:</b> {blancos} &nbsp;&nbsp; "
        f"<b>Nulos:</b> {nulos}",
        styles["Normal"]
    ))
    story.append(Spacer(1, 8*mm))

    # ====== Tabla (compacta) ======
    data = [["#", "Lista", "Votos"]]
    for i, l in enumerate(listas, start=1):
        data.append([str(i), l.nombre, str(l.total)])

    # Columnas más ajustadas:
    # - # muy angosta
    # - Lista ocupa el resto
    # - Votos angosta y centrada
    col_widths = [10*mm, 50*mm, 20*mm]  # ✅ ajusta fino si quieres

    table = Table(data, colWidths=col_widths, hAlign="CENTER")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),

        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),

        ("ALIGN", (0, 1), (0, -1), "CENTER"),   # columna #
        ("ALIGN", (2, 1), (2, -1), "CENTER"),   # columna votos
        ("ALIGN", (1, 1), (1, -1), "CENTER")
        
    ]))

    story.append(table)
    story.append(Spacer(1, 6*mm))
    story.append(Paragraph(
        "Este informe fue generado automáticamente al cerrar la elección.",
        styles["Italic"]
    ))

     
    doc.build(
        story,
        onFirstPage=fondo_pdf,
        onLaterPages=fondo_pdf
    )
    return response

def fondo_pdf(canvas, doc):
    """
    Dibuja una imagen de fondo en cada página del PDF
    """
    fondo_path = os.path.join(
        settings.BASE_DIR,
        "static",
        "reportes",
        "fondo_reporte.png"
    )

    if os.path.exists(fondo_path):
        bg = ImageReader(fondo_path)

        canvas.saveState()
        canvas.drawImage(
            bg,
            0,
            0,
            width=doc.pagesize[0],
            height=doc.pagesize[1],
            preserveAspectRatio=True,
            mask="auto"
        )
        canvas.restoreState()