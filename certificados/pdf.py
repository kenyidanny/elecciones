from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
import os

# Tamaño tarjeta crédito (ID-1): 85.60mm × 53.98mm
CARD_W = 85.60 * mm
CARD_H = 53.98 * mm

def _fit_text(c, text, max_width, font_name="Helvetica", font_size=9):
    """Recorta con '...' si el texto se pasa del ancho."""
    if not text:
        return ""
    c.setFont(font_name, font_size)
    if c.stringWidth(text, font_name, font_size) <= max_width:
        return text

    ell = "..."
    max_text = text
    while max_text and c.stringWidth(max_text + ell, font_name, font_size) > max_width:
        max_text = max_text[:-1]
    return (max_text + ell) if max_text else ell


def render_certificado_pdf(buffer, *, codigo: str, eleccion_nombre: str, fecha_str: str, nombre_completo: str,  fondo_path: str = "certificados/static/certificados/fondo.png",):
    
    c = canvas.Canvas(buffer, pagesize=(CARD_W, CARD_H))

    # =========================
    # Fondo (imagen o fallback)
    # =========================
    try:
        if fondo_path and os.path.exists(fondo_path):
            bg = ImageReader(fondo_path)
            c.drawImage(bg, 0, 0, width=CARD_W, height=CARD_H, mask="auto")
        else:
            # Fallback si no existe el archivo
            c.setFillColor(colors.whitesmoke)
            c.rect(0, 0, CARD_W, CARD_H, stroke=0, fill=1)
    except Exception:
        # Fallback si falla la carga de la imagen
        c.setFillColor(colors.whitesmoke)
        c.rect(0, 0, CARD_W, CARD_H, stroke=0, fill=1)

    # (Opcional) Borde sutil
    c.setStrokeColor(colors.lightgrey)
    c.setLineWidth(1)
    c.roundRect(3*mm, 3*mm, CARD_W-6*mm, CARD_H-6*mm, 4*mm, stroke=1, fill=0)  
    
    # ===== Estilo base =====
    margin_x = 8 * mm
    top_margin = 14 * mm
    bottom_margin = 7 * mm

    inner_w = CARD_W - 2 * margin_x

    # ===== Rejilla vertical (simetría) =====
    # Cursor desde arriba hacia abajo
    y = CARD_H - top_margin

    # 1) Título centrado
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(CARD_W / 2, y, "CERTIFICADO DE SUFRAGIO")
    y -= 7 * mm  # espacio fijo después del título

    # 2) Bloque info: Titular / Elección / Fecha
    line_gap = 5 * mm  # espaciado uniforme entre líneas
    c.setFont("Helvetica", 9)

    titular = _fit_text(c, f"Titular: {nombre_completo}", inner_w, "Helvetica", 9)
    c.drawString(margin_x, y, titular)
    y -= line_gap

    elec = _fit_text(c, f"Elección: {eleccion_nombre}", inner_w, "Helvetica", 9)
    c.drawString(margin_x, y, elec)
    y -= line_gap

    c.drawString(margin_x, y, f"Fecha: {fecha_str}")
    y -= (line_gap + 2*mm)  # un poquito más de aire antes del código

    # 3) Código (normal, más arriba y alineado)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin_x, y, f"Código de verificación: {codigo}")

    # 4) Texto de verificación (siempre cerca del borde inferior)
    c.setFont("Helvetica", 7.5)
    c.setFillColor(colors.grey)
    c.drawString(
        margin_x,
        bottom_margin,
        "Verificación: ingrese este código en el sistema para validar su voto."
    )

    c.showPage()
    c.save()
