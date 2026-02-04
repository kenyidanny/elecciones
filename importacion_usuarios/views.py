import re
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User, Group
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils.crypto import get_random_string
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from django.http import HttpResponse
from openpyxl import load_workbook

from usuarios.models import Perfil
from usuarios.forms import validar_cedula_ecuatoriana  # reutilizamos tu validador real
from .forms import UploadExcelForm

from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    
    
from reportlab.lib.styles import getSampleStyleSheet

from reportlab.pdfbase.pdfmetrics import stringWidth
from django.http import HttpResponse




def solo_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def _norm_text_upper_only_letters_spaces(value: str) -> str:
    """
    MAYÚSCULAS, solo letras/acentos/Ñ y espacios.
    Colapsa espacios dobles y quita espacios al inicio/fin.
    """
    v = (value or "").strip().upper()
    v = re.sub(r"[^A-ZÁÉÍÓÚÑ\s]", "", v)
    v = re.sub(r"\s{2,}", " ", v)
    return v


def _get_cell(row_dict, key: str) -> str:
    return (row_dict.get(key) or "").strip()


def _leer_excel_a_rows(file_obj):
    """
    Lee la primera hoja del xlsx y devuelve lista de dicts por fila.
    Espera encabezados exactamente con los nombres de columna.
    """
    wb = load_workbook(filename=file_obj, data_only=True)
    ws = wb.active

    # Encabezados
    headers = []
    for cell in ws[1]:
        headers.append((cell.value or "").strip())

    required = ["username", "first_name", "last_name", "email", "cedula", "telefono", "grupo"]
    missing = [h for h in required if h not in headers]
    if missing:
        raise ValidationError(f"Faltan columnas requeridas: {', '.join(missing)}")

    rows = []
    for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        row_dict = dict(zip(headers, row))
        # convertir None a ""
        cleaned = {k: ("" if v is None else str(v)).strip() for k, v in row_dict.items()}
        rows.append({"excel_row": idx, **cleaned})
    return rows


def _validar_rows(rows):
    """
    Valida cada fila y devuelve:
      - preview_rows: lista con data normalizada + errores
      - can_import: True si no hay errores
    """
    preview_rows = []
    any_error = False

    # Para detectar duplicados dentro del mismo Excel
    seen_usernames = set()
    seen_emails = set()
    seen_cedulas = set()

    # Para detectar duplicados vs BD (precargamos sets)
    existing_usernames = set(User.objects.values_list("username", flat=True))
    existing_emails = set(User.objects.exclude(email="").values_list("email", flat=True))
    existing_cedulas = set(Perfil.objects.values_list("cedula", flat=True))

    for r in rows:
        errors = []

        username = _get_cell(r, "username")
        first_name = _norm_text_upper_only_letters_spaces(_get_cell(r, "first_name"))
        last_name = _norm_text_upper_only_letters_spaces(_get_cell(r, "last_name"))
        email = _get_cell(r, "email")
        cedula = _get_cell(r, "cedula")
        telefono = _get_cell(r, "telefono")
        grupo = _get_cell(r, "grupo")

        # Reglas mínimas
        if not username:
            errors.append("username vacío.")
        if not first_name:
            errors.append("first_name vacío.")
        if not last_name:
            errors.append("last_name vacío.")
        if not email:
            errors.append("email vacío.")
        if not cedula:
            errors.append("cedula vacío.")
        if not telefono:
            errors.append("telefono vacío.")
        if not grupo:
            errors.append("grupo vacío.")

        # Username duplicado
        if username:
            if username in existing_usernames:
                errors.append("username ya existe en la base de datos.")
            if username in seen_usernames:
                errors.append("username repetido dentro del Excel.")
            seen_usernames.add(username)

        # Email duplicado (si quieres permitir emails repetidos, dime y lo relajamos)
        if email:
            if email in existing_emails:
                errors.append("email ya existe en la base de datos.")
            if email in seen_emails:
                errors.append("email repetido dentro del Excel.")
            seen_emails.add(email)

        # Cédula: formato + algoritmo EC + duplicados
        if cedula:
            try:
                validar_cedula_ecuatoriana(cedula)
            except ValidationError as e:
                errors.append(str(e.message))

            if cedula in existing_cedulas:
                errors.append("cedula ya existe en la base de datos.")
            if cedula in seen_cedulas:
                errors.append("cedula repetida dentro del Excel.")
            seen_cedulas.add(cedula)

        # Grupo: si no existe, no es error (lo creamos en importación), pero lo marcamos como “se creará”
        grupo_existe = Group.objects.filter(name=grupo).exists() if grupo else False

        if errors:
            any_error = True

        preview_rows.append({
            "excel_row": r["excel_row"],
            "username": username,
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "cedula": cedula,
            "telefono": telefono,
            "grupo": grupo,
            "grupo_existe": grupo_existe,
            "errores": errors,
            "ok": (len(errors) == 0)
        })

    return preview_rows, (not any_error)


@login_required
@user_passes_test(solo_admin)
def subir_excel(request):
    if request.method == "POST":
        form = UploadExcelForm(request.POST, request.FILES)
        if form.is_valid():
            archivo = form.cleaned_data["archivo"]
            if not archivo.name.lower().endswith(".xlsx"):
                messages.error(request, "Solo se permiten archivos .xlsx")
                return render(request, "importacion_usuarios/subir_excel.html", {"form": form})

            try:
                rows = _leer_excel_a_rows(archivo)
                preview_rows, can_import = _validar_rows(rows)

                # Guardamos en sesión para confirmar (serializable)
                request.session["import_usuarios_preview"] = preview_rows
                request.session["import_usuarios_can_import"] = can_import

                return redirect("importacion_usuarios:preview")
            except ValidationError as e:
                messages.error(request, str(e.message))
            except Exception as e:
                messages.error(request, f"Error leyendo el Excel: {e}")
    else:
        form = UploadExcelForm()

    return render(request, "importacion_usuarios/subir_excel.html", {"form": form})


@login_required
@user_passes_test(solo_admin)
def preview(request):
    preview_rows = request.session.get("import_usuarios_preview", [])
    can_import = request.session.get("import_usuarios_can_import", False)

    total = len(preview_rows)
    ok_count = sum(1 for r in preview_rows if r.get("ok"))
    bad_count = total - ok_count

    return render(request, "importacion_usuarios/preview.html", {
        "rows": preview_rows,
        "can_import": can_import,
        "total": total,
        "ok_count": ok_count,
        "bad_count": bad_count
    })


@login_required
@user_passes_test(solo_admin)
def confirmar_importacion(request):
    if request.method != "POST":
        return redirect("importacion_usuarios:preview")

    preview_rows = request.session.get("import_usuarios_preview", [])
    can_import = request.session.get("import_usuarios_can_import", False)

    if not preview_rows:
        messages.error(request, "No hay datos para importar. Sube el Excel nuevamente.")
        return redirect("importacion_usuarios:subir_excel")

    if not can_import:
        messages.error(request, "Hay errores en el Excel. Corrige y vuelve a subirlo.")
        return redirect("importacion_usuarios:preview")

    creados = []

    try:
        with transaction.atomic():
            for r in preview_rows:
                if not r.get("ok"):
                    continue

                password = get_random_string(5)

                user = User.objects.create_user(
                    username=r["username"],
                    password=password,
                    first_name=r["first_name"],
                    last_name=r["last_name"],
                    email=r["email"],
                )

                Perfil.objects.create(
                    user=user,
                    cedula=r["cedula"],
                    telefono=r["telefono"],
                )

                grupo_obj, _ = Group.objects.get_or_create(name=r["grupo"])
                user.groups.add(grupo_obj)

                creados.append({
                    "username": r["username"],
                    "nombre": f"{r['first_name']} {r['last_name']}".strip(),
                    "email": r["email"],
                    "cedula": r["cedula"],
                    "telefono": r["telefono"],
                    "grupo": grupo_obj.name,
                    "password": password,
                })

        # Limpieza de sesión del preview
        request.session.pop("import_usuarios_preview", None)
        request.session.pop("import_usuarios_can_import", None)

        # Guardar resultado para mostrarlo en GET (evita “pantalla blanca” en POST)
        request.session["import_usuarios_resultado"] = creados

        messages.success(request, f"Importación completada: {len(creados)} usuarios creados.")
        return redirect("importacion_usuarios:resultado")

    except Exception as e:
        messages.error(request, f"No se pudo completar la importación: {e}")
        return redirect("importacion_usuarios:preview")


@login_required
@user_passes_test(solo_admin)
def resultado_importacion(request):
    creados = request.session.get("import_usuarios_resultado", [])

    if not creados:
        messages.info(request, "No hay un resultado reciente. Sube un Excel para importar.")
        return redirect("importacion_usuarios:subir_excel")

    # Si quieres que solo se vea una vez, descomenta:
    # request.session.pop("import_usuarios_resultado", None)

    return render(request, "importacion_usuarios/resultado.html", {"creados": creados})

@login_required
@user_passes_test(solo_admin)
def resultado_pdf(request):
    
    creados = request.session.get("import_usuarios_resultado", [])

    if not creados:
        messages.error(
            request,
            "No hay un resultado reciente para exportar. Realiza una importación primero."
        )
        return redirect("importacion_usuarios:subir_excel")

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="credenciales_importacion.pdf"'

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Credenciales de usuarios importados", styles["Title"]))
    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph(f"Total de usuarios: {len(creados)}", styles["Normal"]))
    story.append(Spacer(1, 8 * mm))

    # =========================
    # Tabla (cabecera fija)
    # =========================
    headers = [
        "#","Usuario", "Nombres", "Apellidos", "Teléfono", "Email", "Clave temporal"
    ]
    
    data = [headers]
    
    # =========================
    # Filas numeradas
    # =========================
    for idx, u in enumerate(creados, start=1):
        full = (u.get("nombre") or "").strip()
        parts = full.split()

        if len(parts) >= 2:
            mid = max(1, len(parts) // 2)
            nombres = " ".join(parts[:mid])
            apellidos = " ".join(parts[mid:])
        else:
            nombres = full
            apellidos = ""

        # 🔐 clave temporal segura de 5 dígitos
        raw_password = str(u.get("password") or "")
        password_5 = raw_password[:5].zfill(5)

        # ⚠️ SIEMPRE 7 COLUMNAS
        row = [
            str(idx),                              # ← numeración
            str(u.get("username") or ""),
            nombres,
            apellidos,
            str(u.get("telefono") or ""),
            str(u.get("email") or ""),
            password_5,
        ]

        data.append(row)


    # =========================
    # Cálculo dinámico de anchos (SEGURO)
    # =========================
    FONT_NAME = "Helvetica"
    FONT_SIZE = 9
    PADDING = 14

    num_cols = len(headers)
    max_widths = [0] * num_cols

    for row in data:
        for i in range(num_cols):
            text = str(row[i])
            w = stringWidth(text, FONT_NAME, FONT_SIZE) + PADDING
            if w > max_widths[i]:
                max_widths[i] = w

    MIN_COL = 55
    MAX_COL = 220
    max_widths = [max(MIN_COL, min(w, MAX_COL)) for w in max_widths]

    available_width = doc.width
    total_width = sum(max_widths)
    if total_width > available_width:
        scale = available_width / total_width
        max_widths = [w * scale for w in max_widths]

    # =========================
    # Tabla centrada
    # =========================
    table = Table(
        data,
        colWidths=max_widths,
        repeatRows=1,
        hAlign="CENTER"
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),

        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),

        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),

        ("ALIGN", (-1, 1), (-1, -1), "CENTER"),
    ]))

    story.append(table)
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph(
        "Nota: Estas claves son temporales. Se recomienda a los usuarios cambiar su clave "
        "al primer inicio de sesión.",
        styles["Italic"]
    ))

    doc.build(story)
    return response