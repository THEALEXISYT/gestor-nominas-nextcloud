"""La hoja (A4) que se entrega a cada trabajador: QR, dirección, usuario, contraseña y tres pasos con dibujos."""

import io

import qrcode
from reportlab.lib.colors import black, white
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from ..config import url_publica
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

_RECUERDA = (
    "Cada mes aparece tu nómina nueva en tu carpeta. No tienes que pedirla.",
    "Puedes abrirla y descargarla en el móvil todas las veces que quieras.",
    "Tu contrato y tus certificados también están en tu carpeta.",
    "Tu usuario es siempre tu documento. Solo tienes que guardar la contraseña.",
    "Para entrar más rápido, guarda la dirección en la pantalla de inicio del móvil.",
)


def hojas_pdf(accesos, cfg):
    """accesos: [(ficha, contraseña)]. Devuelve el PDF, con una hoja por trabajador."""
    salida = io.BytesIO()
    c = canvas.Canvas(salida, pagesize=(ANCHO, ALTO))
    c.setTitle("Hojas de acceso a nóminas")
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
    cabecera(c, "Tus nóminas en el móvil", 70, 21, subtitulo=ficha["nombre"])
    c.setFont(NORMAL, 11)
    c.drawRightString(ANCHO - MARGEN, ALTO - 32, empresa)


def _paso_1(c, y, url, direccion):
    x = MARGEN + 195
    c.drawImage(_qr(url), MARGEN, y - 170, 170, 170)
    iconos.numero(c, x + 5, y - 16, 1)
    iconos.camara(c, x + 27, y - 32)
    _lineas(
        c, x + 5, y - 60, "Abre la CÁMARA del móvil y apunta al código.", "O escribe esta dirección en el navegador:"
    )
    c.setFillColor(ACENTO_CLARO)
    c.roundRect(x, y - 150, ANCHO - MARGEN - x, 52, 8, fill=1, stroke=0)
    c.setFillColor(ACENTO_OSCURO)
    c.setFont(NEGRITA, 26 if len(direccion) <= 22 else 20)
    c.drawString(x + 13, y - 133, direccion)


def _paso_2(c, y, ficha, password):
    iconos.numero(c, MARGEN + 13, y - 10, 2)
    iconos.llave(c, MARGEN + 36, y - 24)
    _lineas(c, MARGEN + 82, y - 6, "Escribe tu USUARIO y tu CONTRASEÑA.", "Pulsa «Iniciar sesión».")
    _caja(c, y - 40, "USUARIO", f"(tu {ficha['tipo']})", ficha["documento"])
    _caja(c, y - 112, "CONTRASEÑA", "(en minúsculas)", password)


def _paso_3(c, y):
    iconos.numero(c, MARGEN + 13, y - 10, 3)
    iconos.carpeta(c, MARGEN + 36, y - 26)
    _lineas(c, MARGEN + 82, y - 6, "Abre la carpeta con TU NOMBRE,", "luego el AÑO y el MES.")
    c.setFont(NORMAL, 11)
    c.setFillColor(GRIS)
    c.drawString(MARGEN + 300, y - 6, "Tu nombre  ›  2025  ›  03 - Marzo")


def _recuerda(c, y):
    c.setFillColor(ACENTO_CLARO)
    c.roundRect(MARGEN, y - 148, ANCHO - 2 * MARGEN, 148, 8, fill=1, stroke=0)
    c.setFillColor(ACENTO_OSCURO)
    c.setFont(NEGRITA, 14)
    c.drawString(MARGEN + 16, y - 26, "Recuerda")
    c.setFillColor(black)
    c.setFont(NORMAL, 12.5)
    for i, consejo in enumerate(_RECUERDA):
        c.drawString(MARGEN + 16, y - 50 - i * 21, f"•  {consejo}")


def _pie(c, contacto):
    banda(c, 0, 58)
    c.setFillColor(white)
    c.setFont(NEGRITA, 13)
    c.drawString(MARGEN, 34, "Guarda esta hoja. No se la enseñes a nadie.")
    c.setFont(NORMAL, 11)
    c.drawString(MARGEN, 15, f"¿Has perdido esta hoja o no puedes entrar? Pregunta en {contacto}.")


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
    c.setFont("Courier-Bold", 30)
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
