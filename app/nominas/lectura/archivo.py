"""Leer un archivo subido (PDF, Word o foto): su texto y la copia que hay que guardar."""

import logging
import re
import shutil
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from . import ErrorLectura, ocr
from .correccion import corregir
from .pdf import Pdf
from .recorte import Recortador
from .word import texto_word

PDF = (".pdf",)
WORD = (".docx", ".odt")
FOTO = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".heic", ".heif", ".webp")
EXTENSIONES = PDF + WORD + FOTO

_LETRAS_DE_UNA_PAGINA = 300_000  # un Word entero cuenta como una
_MARCA_OCR = "ocrmypdf (nominas)"  # para saber, si el PDF vuelve, que su texto viene de un OCR
# Cómo empieza por dentro cada formato
_FIRMAS = {
    PDF: re.compile(rb"%PDF-"),
    WORD: re.compile(rb"\APK\x03\x04"),
    FOTO: re.compile(rb"\A(?:\xff\xd8\xff|\x89PNG|II\*\0|MM\0\*|....ftyp(?:hei|hev|mif)|RIFF....WEBP)", re.DOTALL),
}

log = logging.getLogger(__name__)


@dataclass
class Lectura:
    guardar: Path  # el original o, si se ha pasado el OCR, su copia con el texto reconocido
    paginas: list[str]
    maquetas: list[str]  # lo mismo, con cada cosa en su sitio (ver maqueta.py)
    ocr: bool = False  # el texto puede tener errores
    ocr_fallido: bool = False

    @property
    def texto(self):
        return "\n".join(self.paginas)

    @property
    def maqueta(self):
        return "\n".join(self.maquetas)

    @cached_property
    def _recortador(self):
        return Recortador(self.guardar)

    def recortar(self, paginas):
        """Un PDF solo con esas páginas (numeradas desde 1)."""
        return self._recortador.pdf(paginas, creador=_MARCA_OCR if self.ocr else None)


def leer(ruta, con_ocr=True):
    lectura = _leer(ruta, con_ocr)
    if any(len(texto) > _LETRAS_DE_UNA_PAGINA for texto in (*lectura.paginas, *lectura.maquetas)):
        raise ErrorLectura("tiene demasiado texto para leerlo")
    return lectura


def _leer(ruta, con_ocr):
    formato = _formato(ruta)
    if formato == PDF:
        return _leer_pdf(ruta, con_ocr)
    if formato == WORD:
        texto = texto_word(ruta)
        return Lectura(ruta, [texto], [texto])
    return _leer_foto(ruta, con_ocr)


def _formato(ruta):
    """El que es por dentro, porque hay fotos que se llaman .pdf; si no se reconoce, el que dice su nombre."""
    with open(ruta, "rb") as f:
        principio = f.read(1024)
    por_dentro = (formato for formato, firma in _FIRMAS.items() if firma.search(principio))
    por_nombre = (formato for formato in _FIRMAS if ruta.suffix.lower() in formato)
    return next(por_dentro, None) or next(por_nombre)


def _leer_pdf(ruta, con_ocr):
    pdf = Pdf(ruta)
    original = ruta if ruta.suffix.lower() in PDF else Path(shutil.copy(ruta, _copia(ruta, "original")))
    lectura = Lectura(original, pdf.paginas, pdf.maquetas, ocr=pdf.de_ocr)
    if con_ocr and any(pdf.escaneadas) and ocr.disponible():
        try:
            lectura = _reconocer(pdf, original)
        except (ocr.ErrorOCR, ErrorLectura) as e:
            log.warning("OCR de %s: %s", ruta.name, e)
            lectura.ocr_fallido = True
    return _corregida(lectura)


def _reconocer(pdf, ruta):
    copia = _copia(ruta, "ocr")
    if pdf.cifrado:  # el OCR no los admite
        ruta = _copia(ruta, "descifrado")
        pdf.guardar_descifrado(ruta)
    con_sellos = any(e and t.strip() for e, t in zip(pdf.escaneadas, pdf.paginas, strict=True))
    ocr.pdf_con_texto(ruta, copia, con_sellos)
    leido = Pdf(copia)
    return Lectura(copia, leido.paginas, leido.maquetas, ocr=True)


def _leer_foto(ruta, con_ocr):
    if not (con_ocr and ocr.disponible()):
        raise ErrorLectura("es una foto y no hay OCR para leerla")
    copia = _copia(ruta, "ocr")
    try:
        ocr.foto_a_pdf(ruta, copia)
    except ocr.ErrorOCR as e:
        log.warning("OCR de %s: %s", ruta.name, e)
        raise ErrorLectura("no se ha podido leer la foto") from e
    leido = Pdf(copia)
    return _corregida(Lectura(copia, leido.paginas, leido.maquetas, ocr=True))


def _corregida(lectura):
    if lectura.ocr:
        lectura.paginas = [corregir(p) for p in lectura.paginas]
        lectura.maquetas = [corregir(m) for m in lectura.maquetas]
    return lectura


def _copia(ruta, para):
    carpeta = ruta.parent / para
    carpeta.mkdir(exist_ok=True)
    return carpeta / f"{ruta.stem}.pdf"
