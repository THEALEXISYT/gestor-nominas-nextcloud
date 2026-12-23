"""El texto de un PDF, página a página."""

import re
from functools import wraps

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError
from pypdf.generic import TextStringObject

from . import ErrorLectura
from .limites import limites
from .recorte import contenido_de

_LETRAS_DE_UN_SELLO = 400  # una nómina escrita tiene bastantes más
_PIXELES_DE_UN_ESCANEO = 500_000
_PAGINA_EN_BLANCO = 200  # bytes: menos que esto no dibuja nada
_DANADO = (PyPdfError, OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, RecursionError)


class Pdf:
    """Se lee entero al abrirlo."""

    def __init__(self, ruta):
        try:
            with limites():
                self._lector = PdfReader(ruta)
                paginas = list(self._lector.pages)
                self.paginas = [_texto(p) for p in paginas]
                self.maquetas = [_maqueta(p) for p in paginas]
                self.escaneadas = [_es_escaneo(p, t) for p, t in zip(paginas, self.paginas, strict=True)]
                self.de_ocr = _hecho_con_ocr(self._lector) or any(map(_texto_invisible, paginas))
        except _DANADO as e:
            raise ErrorLectura("PDF dañado o protegido con contraseña") from e

    @property
    def cifrado(self):
        """Los hay que se abren sin contraseña: los de la Seguridad Social, por ejemplo."""
        return self._lector.is_encrypted

    def guardar_descifrado(self, ruta):
        PdfWriter(clone_from=self._lector).write(ruta)


def _si_falla(valor):
    """Una página rara no estropea las demás: pypdf lanza de todo con un PDF mal hecho."""

    def proteger(funcion):
        @wraps(funcion)
        def protegida(*args):
            try:
                return funcion(*args)
            except MemoryError:
                raise
            except Exception:
                return valor

        return protegida

    return proteger


@_si_falla("")
def _texto(pagina):
    return "\n".join(filter(None, [pagina.extract_text(), *_casillas(pagina)]))


@_si_falla("")
def _maqueta(pagina):
    return pagina.extract_text(extraction_mode="layout")


@_si_falla(())
def _casillas(pagina):
    """Lo escrito en un formulario (los contratos del SEPE lo son): no forma parte del texto de la página."""
    escritas = []
    for casilla in (referencia.get_object() for referencia in pagina.get("/Annots") or ()):
        padre = casilla["/Parent"].get_object() if "/Parent" in casilla else {}
        valor = casilla.get("/V", padre.get("/V"))
        if casilla.get("/Subtype") == "/Widget" and isinstance(valor, TextStringObject) and valor.strip():
            escritas.append(f"{casilla.get('/T', padre.get('/T', ''))}: {valor}".replace("_", " "))
    return escritas


def _es_escaneo(pagina, texto):
    """Dibuja algo pero no tiene texto, o tiene muy poco encima de una foto: el sello de una firma digital, la marca
    de la app de escanear…"""
    letras, pixeles = len(re.sub(r"\s", "", texto)), _pixeles(pagina)
    if letras:
        return letras < _LETRAS_DE_UN_SELLO and pixeles > _PIXELES_DE_UN_ESCANEO
    return pixeles > 0 or len(_contenido(pagina)) > _PAGINA_EN_BLANCO


def _hecho_con_ocr(lector):
    """Aquí o en otro sitio: el texto puede tener errores."""
    datos = lector.metadata or {}
    programas = f"{datos.get('/Creator', '')} {datos.get('/Producer', '')}".lower()
    return "ocrmypdf" in programas or "tesseract" in programas


def _texto_invisible(pagina):
    """La capa de texto que ponen los escáneres sobre la foto."""
    return _pixeles(pagina) > _PIXELES_DE_UN_ESCANEO and re.search(rb"\b3 Tr\b", _contenido(pagina)) is not None


@_si_falla(b"")
def _contenido(pagina):
    return contenido_de(pagina)


@_si_falla(0)
def _pixeles(pagina):
    """Los de su imagen más grande."""
    objetos = [referencia.get_object() for referencia in pagina["/Resources"].get("/XObject", {}).values()]
    imagenes = [o for o in objetos if o.get("/Subtype") == "/Image"]
    return max((int(i["/Width"]) * int(i["/Height"]) for i in imagenes), default=0)
