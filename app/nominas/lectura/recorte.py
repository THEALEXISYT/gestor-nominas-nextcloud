"""Sacar unas páginas de un PDF sin llevarse nada de las demás.

Una página lleva enganchadas cosas que no se ven: enlaces a otras, o un almacén de imágenes y trozos común a todo el
documento. Copiada tal cual, la nómina de cada trabajador llevaría escondidas dentro las de sus compañeros."""

import io
import re

from pypdf import PageObject, PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, StreamObject

# Lo único que se copia: lo que se ve y lo que está escrito, en la página y en cada nota o casilla que tenga encima
_DE_LA_PAGINA = ("/Type", "/MediaBox", "/CropBox", "/Rotate", "/UserUnit", "/Group", "/Contents")
_DE_LA_NOTA = ("/Type", "/Subtype", "/Rect", "/F", "/AP", "/AS", "/C", "/BS", "/Border", "/Contents", "/MK", "/DA")
_DE_LA_CASILLA = ("/FT", "/Ff", "/V", "/T", "/Q")  # pueden venir de su campo, que es común a varias páginas
_DEL_DIBUJO = ("/PieceInfo", "/Metadata", "/Ref", "/OPI", "/Alternates")  # esto, en cambio, es lo que se quita

_NOMBRE = re.compile(rb"/[^\s/%<>\[\](){}]+")


class Recortador:
    """Se abre una vez por archivo: puede tener cientos de nóminas."""

    def __init__(self, ruta):
        self._paginas = list(PdfReader(ruta).pages)
        self._limpios = set()  # dibujos que ya se han limpiado

    def pdf(self, numeros, creador=None):
        """Un PDF solo con esas páginas (numeradas desde 1)."""
        escritor, salida = PdfWriter(), io.BytesIO()
        for n in numeros:
            escritor.add_page(_solo_lo_suyo(self._paginas[n - 1], self._limpios))
        if creador:
            escritor.add_metadata({"/Creator": creador})
        escritor.write(salida)
        return salida.getvalue()


def _solo_lo_suyo(pagina, limpios):
    suya = PageObject(pagina.pdf)
    _copiar(pagina, suya, _DE_LA_PAGINA)
    recursos = pagina.get("/Resources", DictionaryObject()).get_object()
    suya[NameObject("/Resources")] = _los_que_usa(recursos, contenido_de(pagina), limpios)
    if "/Annots" in pagina:
        suya[NameObject("/Annots")] = ArrayObject(_nota(n.get_object(), limpios) for n in pagina["/Annots"])
    return suya


def contenido_de(pagina):
    """Las órdenes con las que se dibuja."""
    contenido = pagina.get_contents()
    return b"" if contenido is None else contenido.get_data()


def _copiar(origen, destino, claves):
    for clave in claves:
        if clave in origen and clave not in destino:
            destino[NameObject(clave)] = origen.raw_get(clave)


def _nota(nota, limpios):
    suya = DictionaryObject()
    _copiar(nota, suya, _DE_LA_NOTA + _DE_LA_CASILLA)
    _copiar(nota.get("/Parent", DictionaryObject()).get_object(), suya, _DE_LA_CASILLA)
    for aspecto in nota.get("/AP", DictionaryObject()).get_object().values():
        aspecto = aspecto.get_object()
        for dibujo in [aspecto] if isinstance(aspecto, StreamObject) else aspecto.values():
            _limpiar(dibujo.get_object(), limpios)
    return suya


def _los_que_usa(recursos, contenido, limpios):
    """De un almacén de recursos, solo los que nombra ese contenido y, en ellos, lo mismo."""
    nombres = {NameObject.read_from_stream(io.BytesIO(n + b" "), None) for n in _NOMBRE.findall(contenido)}
    usados = DictionaryObject()
    for tipo, todos in recursos.items():
        todos = todos.get_object()
        if isinstance(todos, DictionaryObject):
            suyos = DictionaryObject({nombre: todos.raw_get(nombre) for nombre in todos if nombre in nombres})
            usados[NameObject(tipo)] = suyos
            for recurso in suyos.values():
                _limpiar(recurso.get_object(), limpios)
    return usados


def _limpiar(recurso, limpios):
    """Un dibujo puede llevar otros dentro, con su propio almacén. También algunas letras y transparencias."""
    if not isinstance(recurso, DictionaryObject) or id(recurso) in limpios:
        return
    limpios.add(id(recurso))
    for clave in _DEL_DIBUJO:
        recurso.pop(clave, None)
    if "/Resources" in recurso:
        suyos = _los_que_usa(recurso["/Resources"], _contenido(recurso), limpios)
        recurso[NameObject("/Resources")] = suyos
    mascara = recurso.get("/SMask")
    if isinstance(mascara, DictionaryObject) and "/G" in mascara:
        _limpiar(mascara["/G"], limpios)


def _contenido(recurso):
    letras = recurso.get("/CharProcs", DictionaryObject()).get_object().values()
    dibujos = [recurso, *(letra.get_object() for letra in letras)]
    return b"\n".join(d.get_data() for d in dibujos if isinstance(d, StreamObject))
