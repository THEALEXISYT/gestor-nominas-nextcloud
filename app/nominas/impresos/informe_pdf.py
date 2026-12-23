"""El informe de reparto en PDF."""

import io
import re

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from ..personalizar import colores
from ..personalizar import informe as textos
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
    OSCURO,
    cabecera,
)

_MARCAS = {"✓": HexColor(colores.BIEN), "=": GRIS, "✗": HexColor(colores.MAL), "⚠": ACENTO, "+": ACENTO_OSCURO}
_FILA = HexColor(colores.FILA_PDF)
_ANCHO_UTIL = ANCHO - 2 * MARGEN


def informe_pdf(empresa, cuando, resumen, secciones):
    """resumen: [(número, texto)]; secciones: [(título, líneas)]."""
    return _Informe(empresa, cuando).dibujar(resumen, secciones)


class _Informe:
    def __init__(self, empresa, cuando):
        self.empresa, self.cuando = empresa, cuando
        self.salida = io.BytesIO()
        self.c = canvas.Canvas(self.salida, pagesize=(ANCHO, ALTO))
        self.c.setTitle(f"{textos.TITULO} {cuando}")

    def dibujar(self, resumen, secciones):
        self._pagina_nueva()
        self._resumen(resumen)
        for titulo, lineas in secciones:
            self._titulo(titulo)
            for i, texto in enumerate(lineas):
                self._linea(texto, sombreada=i % 2 == 0)
            self.y -= 12
        self.c.save()
        return self.salida.getvalue()

    def _pagina_nueva(self):
        c = self.c
        cabecera(c, textos.TITULO, 62, 18)
        c.setFont(NORMAL, 10)
        c.drawRightString(ANCHO - MARGEN, ALTO - 30, self.cuando)
        c.drawRightString(ANCHO - MARGEN, ALTO - 44, textos.PAGINA.format(numero=c.getPageNumber()))
        c.setFillColor(GRIS)
        c.setFont(NORMAL, 8)
        c.drawString(MARGEN, 20, textos.PIE.format(empresa=self.empresa))
        self.y = ALTO - 92

    def _hueco(self, minimo):
        if self.y < minimo:
            self.c.showPage()
            self._pagina_nueva()

    def _resumen(self, cifras):
        c, separacion = self.c, 12
        ancho = (_ANCHO_UTIL - separacion * (len(cifras) - 1)) / len(cifras)
        for i, (numero, texto) in enumerate(cifras):
            x = MARGEN + i * (ancho + separacion)
            c.setFillColor(ACENTO_CLARO)
            c.roundRect(x, self.y - 58, ancho, 58, 8, fill=1, stroke=0)
            c.setFillColor(ACENTO_OSCURO)
            c.setFont(NEGRITA, 24)
            c.drawString(x + 14, self.y - 32, str(numero))
            c.setFillColor(OSCURO)
            c.setFont(NORMAL, 10)
            c.drawString(x + 14, self.y - 48, texto)
        self.y -= 80

    def _titulo(self, titulo):
        self._hueco(110)
        c = self.c
        c.setFillColor(OSCURO)
        c.setFont(NEGRITA, 12)
        c.drawString(MARGEN, self.y, titulo)
        c.setStrokeColor(ACENTO)
        c.setLineWidth(1.5)
        c.line(MARGEN, self.y - 14, ANCHO - MARGEN, self.y - 14)
        self.y -= 28

    def _linea(self, texto, sombreada):
        c = self.c
        texto = re.sub(r"\s{2,}", "   ", texto.strip())
        color = _MARCAS.get(texto[:1])
        renglones = simpleSplit(texto[1:].strip() if color else texto, NORMAL, 8.5, _ANCHO_UTIL - 20)
        alto = 11 * len(renglones) + 3
        self._hueco(36 + alto)
        if sombreada:
            c.setFillColor(_FILA)
            c.rect(MARGEN, self.y + 10 - alto, _ANCHO_UTIL, alto, fill=1, stroke=0)
        if color:
            c.setFillColor(color)
            c.circle(MARGEN + 7, self.y + 3, 3.2, fill=1, stroke=0)
        c.setFillColor(GRIS if color is GRIS else OSCURO)
        c.setFont(NORMAL, 8.5)
        for i, renglon in enumerate(renglones):
            c.drawString(MARGEN + 16, self.y - 11 * i, renglon)
        self.y -= alto
