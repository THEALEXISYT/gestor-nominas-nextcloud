"""El texto de un documento de Word (.docx) o de LibreOffice (.odt): los dos son un zip con el texto en XML."""

import html
import re
import zipfile

from . import ErrorLectura
from .limites import limites

_MAXIMO = 20 * 1024 * 1024  # abierto: un zip trampa de pocos KB puede ocupar varios GB
# El texto, el encabezado y el pie: a veces los datos del trabajador solo están arriba
_CON_TEXTO = re.compile(r"word/(?:document|header\d*|footer\d*)\.xml|content\.xml|styles\.xml")
_PRINCIPAL = ("word/document.xml", "content.xml")
_FIN_DE_LINEA = re.compile(r"</w:p>|</text:p>|</text:h>|<w:br/>|<w:tab/>|<text:tab/>|<text:line-break/>")


def texto_word(ruta):
    try:
        with limites(), zipfile.ZipFile(ruta) as z:
            partes = [i for i in z.infolist() if _CON_TEXTO.fullmatch(i.filename)]
            if not any(i.filename in _PRINCIPAL for i in partes):
                raise ErrorLectura("documento de Word dañado")
            if sum(i.file_size for i in partes) > _MAXIMO:
                raise ErrorLectura("el documento es demasiado grande para leerlo")
            return "\n".join(_solo_texto(z.read(i).decode("utf-8", "replace")) for i in partes)
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError, ValueError) as e:
        raise ErrorLectura("documento de Word dañado o protegido con contraseña") from e


def _solo_texto(xml):
    return html.unescape(re.sub(r"<[^>]+>", "", _FIN_DE_LINEA.sub("\n", xml)))
