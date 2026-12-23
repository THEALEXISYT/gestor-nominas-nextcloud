"""La imagen de los PDF: colores, letra y cabecera."""

from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from ..config import MARCA
from ..personalizar import colores, letras

ACENTO = HexColor(colores.ACENTO)
ACENTO_OSCURO = HexColor(colores.ACENTO_OSCURO)
ACENTO_SUAVE = HexColor(colores.ACENTO_SUAVE)
ACENTO_CLARO = HexColor(colores.ACENTO_CLARO)
OSCURO = HexColor(colores.OSCURO)
GRIS = HexColor(colores.GRIS_PDF)

ANCHO, ALTO = A4
MARGEN = 36


def _fuente(nombre, rutas, de_reserva):
    """Una letra con tildes y eñes; si el sistema no la tiene, la de los PDF."""
    ruta = next((r for r in rutas if Path(r).exists()), None)
    if not ruta:
        return de_reserva
    pdfmetrics.registerFont(TTFont(nombre, ruta))
    return nombre


NORMAL = _fuente("Texto", letras.PDF_NORMAL, "Helvetica")
NEGRITA = _fuente("TextoNegrita", letras.PDF_NEGRITA, "Helvetica-Bold")


def banda(c, y, alto):
    """Una franja oscura con una línea de color."""
    c.setFillColor(OSCURO)
    c.rect(0, y, ANCHO, alto, fill=1, stroke=0)
    c.setFillColor(ACENTO)
    c.rect(0, y - 4 if y else alto, ANCHO, 4 if y else 3, fill=1, stroke=0)


def cabecera(c, titulo, alto, tamano, subtitulo=""):
    banda(c, ALTO - alto, alto)
    alto_logo = alto - 24
    ancho_logo = alto_logo * 2.7
    logo = str(MARCA / "logo-negativo.png")
    c.drawImage(logo, MARGEN, ALTO - alto + 12, ancho_logo, alto_logo, mask="auto", preserveAspectRatio=True)
    x = MARGEN + ancho_logo + 16
    c.setFillColor(ACENTO_SUAVE)
    c.setFont(NEGRITA, 12)
    c.drawString(x, ALTO - alto + 16, subtitulo)
    c.setFillColor(white)
    c.setFont(NEGRITA, tamano)
    c.drawString(x, ALTO - alto + (36 if subtitulo else 26), titulo)
