"""Dibujos sencillos para quien no lee bien el español."""

from reportlab.lib.colors import white

from .estilo import ACENTO, NEGRITA

_S = 34  # lado de cada dibujo


def camara(c, x, y):
    c.setFillColor(ACENTO)
    c.roundRect(x, y, _S, _S * 0.7, 5, fill=1, stroke=0)
    c.rect(x + _S * 0.3, y + _S * 0.65, _S * 0.35, _S * 0.15, fill=1, stroke=0)
    for color, radio in ((white, 0.2), (ACENTO, 0.12)):
        c.setFillColor(color)
        c.circle(x + _S / 2, y + _S * 0.35, _S * radio, fill=1, stroke=0)


def llave(c, x, y):
    c.setStrokeColor(ACENTO)
    for color, radio in ((ACENTO, 0.2), (white, 0.08)):
        c.setFillColor(color)
        c.circle(x + _S * 0.22, y + _S * 0.4, _S * radio, fill=1, stroke=0)
    c.setLineWidth(_S * 0.12)
    c.line(x + _S * 0.4, y + _S * 0.4, x + _S, y + _S * 0.4)
    c.line(x + _S * 0.8, y + _S * 0.4, x + _S * 0.8, y + _S * 0.18)
    c.line(x + _S * 0.94, y + _S * 0.4, x + _S * 0.94, y + _S * 0.22)
    c.setLineWidth(1)


def carpeta(c, x, y):
    contorno = ((0, 0.75), (0.38, 0.75), (0.46, 0.65), (1, 0.65), (1, 0))
    c.setFillColor(ACENTO)
    p = c.beginPath()
    p.moveTo(x, y)
    for dx, dy in contorno:
        p.lineTo(x + _S * dx, y + _S * dy)
    p.close()
    c.drawPath(p, fill=1, stroke=0)


def numero(c, x, y, n):
    c.setFillColor(ACENTO)
    c.circle(x, y, 13, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont(NEGRITA, 15)
    c.drawCentredString(x, y - 5, str(n))
