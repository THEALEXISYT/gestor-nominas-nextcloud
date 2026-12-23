"""La hoja (A4) que se entrega a cada trabajador: QR, dirección, usuario, contraseña y tres pasos con dibujos."""

import io

import qrcode
from reportlab.lib.colors import black, white
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from ..config import url_publica
from ..personalizar import hoja as textos
from ..personalizar import letras
from . import iconos
from .estilo import (
    ACENTO,
    ACENTO_CLARO,
    ACENTO_OSCURO,
    ALTO,
    ANCHO,
    GRIS,
    MARGEN,
    NEGRITA,
    NORMAL,
    banda,
    cabecera,
)


def hojas_pdf(accesos, cfg):
    """accesos: [(ficha, contraseña)]. Devuelve el PDF, con una hoja por trabajador."""
    salida = io.BytesIO()
    c = canvas.Canvas(salida, pagesize=(ANCHO, ALTO))
    c.setTitle(textos.NOMBRE_DEL_PDF)
    for ficha, password in accesos:
        _hoja(c, ficha, password, cfg)
        c.showPage()
    c.save()
    return salida.getvalue()


def _hoja(c, ficha, password, cfg):
    _titulo(c, ficha, cfg["hoja"]["empresa"])
    _paso_1(c, ALTO - 95, url_publica(cfg), cfg["hoja"]["direccion_visible"])
    _paso_2(c, ALTO - 290, ficha, password)
    _paso_3(c, ALTO - 490)
    _recuerda(c, ALTO - 550)
    _pie(c, cfg["hoja"]["contacto"])


def _titulo(c, ficha, empresa):
    cabecera(c, textos.TITULO, 70, 21, subtitulo=ficha["nombre"])
    c.setFont(NORMAL, 11)
    c.drawRightString(ANCHO - MARGEN, ALTO - 32, empresa)


def _paso_1(c, y, url, direccion):
    x = MARGEN + 195
    c.drawImage(_qr(url), MARGEN, y - 170, 170, 170)
    iconos.numero(c, x + 5, y - 16, 1)
    iconos.camara(c, x + 27, y - 32)
    _lineas(c, x + 5, y - 60, *textos.PASO_1)
    c.setFillColor(ACENTO_CLARO)
    c.roundRect(x, y - 150, ANCHO - MARGEN - x, 52, 8, fill=1, stroke=0)
    c.setFillColor(ACENTO_OSCURO)
    c.setFont(NEGRITA, 26 if len(direccion) <= 22 else 20)
    c.drawString(x + 13, y - 133, direccion)


def _paso_2(c, y, ficha, password):
    iconos.numero(c, MARGEN + 13, y - 10, 2)
    iconos.llave(c, MARGEN + 36, y - 24)
    _lineas(c, MARGEN + 82, y - 6, *textos.PASO_2)
    _caja(c, y - 40, textos.USUARIO, textos.NOTA_USUARIO.format(tipo=ficha["tipo"]), ficha["documento"])
    _caja(c, y - 112, textos.CONTRASENA, textos.NOTA_CONTRASENA, password)


def _paso_3(c, y):
    iconos.numero(c, MARGEN + 13, y - 10, 3)
    iconos.carpeta(c, MARGEN + 36, y - 26)
    _lineas(c, MARGEN + 82, y - 6, *textos.PASO_3)
    c.setFont(NORMAL, 11)
    c.setFillColor(GRIS)
    c.drawString(MARGEN + 300, y - 6, textos.EJEMPLO_DE_CARPETA)


def _recuerda(c, y):
    c.setFillColor(ACENTO_CLARO)
    alto = 43 + 21 * len(textos.CONSEJOS)
    c.roundRect(MARGEN, y - alto, ANCHO - 2 * MARGEN, alto, 8, fill=1, stroke=0)
    c.setFillColor(ACENTO_OSCURO)
    c.setFont(NEGRITA, 14)
    c.drawString(MARGEN + 16, y - 26, textos.TITULO_CONSEJOS)
    c.setFillColor(black)
    c.setFont(NORMAL, 12.5)
    for i, consejo in enumerate(textos.CONSEJOS):
        c.drawString(MARGEN + 16, y - 50 - i * 21, f"•  {consejo}")


def _pie(c, contacto):
    banda(c, 0, 58)
    c.setFillColor(white)
    c.setFont(NEGRITA, 13)
    c.drawString(MARGEN, 34, textos.PIE)
    c.setFont(NORMAL, 11)
    c.drawString(MARGEN, 15, textos.PIE_AYUDA.format(contacto=contacto))


def _caja(c, y, etiqueta, nota, valor):
    c.setStrokeColor(ACENTO)
    c.setLineWidth(2)
    c.roundRect(MARGEN, y - 62, ANCHO - 2 * MARGEN, 62, 8, fill=0, stroke=1)
    c.setLineWidth(1)
    c.setFillColor(GRIS)
    c.setFont(NEGRITA, 11)
    c.drawString(MARGEN + 14, y - 20, etiqueta)
    c.setFont(NORMAL, 9)
    c.drawString(MARGEN + 14, y - 34, nota)
    c.setFillColor(black)
    c.setFont(letras.PDF_CLAVES, 30)
    c.drawString(MARGEN + 175, y - 44, valor)


def _lineas(c, x, y, *lineas):
    c.setFillColor(black)
    c.setFont(NORMAL, 13)
    for i, texto in enumerate(lineas):
        c.drawString(x, y - i * 16.25, texto)


def _qr(url):
    imagen = io.BytesIO()
    qrcode.make(url, border=1, error_correction=qrcode.constants.ERROR_CORRECT_M).save(imagen, format="PNG")
    imagen.seek(0)
    return ImageReader(imagen)
