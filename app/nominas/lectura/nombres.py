"""Cómo se llama la persona de un documento. Solo sirve para rellenar su carpeta y su hoja de acceso: de quién es cada
cosa lo decide siempre el documento de identidad."""

import re

from ..identidad import patron_con_separadores, sin_acentos
from .maqueta import junto_a

_TRATAMIENTO = r"(?:D\.ª|Dª|Dña\.?|D\.|Don|Doña|Sr\.|Sra\.)"
_PALABRA = r"[A-ZÁÉÍÓÚÜÑ][A-Za-zÁÉÍÓÚÜÑáéíóúüñ'\-]+"
_NOMBRE = rf"{_PALABRA}(?:\s+(?:de\s+|del\s+|la\s+)?{_PALABRA}){{1,4}}"
_CON_DOCUMENTO = (
    r"\s*,?\s*(?:mayor de edad,?\s*)?(?:con|provist[oa] de)\s+(?:el\s+)?"
    r"(?:DNI|D\.N\.I\.|NIE|N\.I\.E\.|NIF|pasaporte)[^A-Za-z0-9]{0,20}(?:n[º°o.]\s*)?"
)

_ROTULO = re.compile(r"\b(?:NOMBRE Y APELLIDOS|APELLIDOS Y NOMBRE|NOMBRE|TRABAJADOR(?:/?A)?|EMPLEAD[OA]|PERCEPTOR)\b")
_ROTULO_DELANTE = re.compile(rf"(?i)^(?:{_ROTULO.pattern}\s*:?\s*)+")
_FIN_DEL_NOMBRE = re.compile(r"(?i)\s{2,}|\b(?:n\.?i\.?[fe]|d\.?n\.?i|pasaporte|categor[ií]a)\b")
_SOLO_LETRAS = re.compile(r"[^\W\d_]+(?:[ '´’.,\-]+[^\W\d_]+){1,6}")
_MAXIMO = 64  # letras que admite la nube
# Con una de estas palabras no es una persona: son de la nómina o de la empresa
_NO_ES_NOMBRE = re.compile(
    r"\b(?:EMPRESA|GRUPO|SOCIEDAD|S\.? ?L\.?|S\.? ?L\.? ?U|S\.? ?A\.?|CIF|N\.?I\.?[FE]|DNI|SOCIAL|SEGURIDAD|AFILIACION"
    r"|CATEGORIA|COTIZACION|ANTIGUEDAD|PERIODO|LIQUID\w+|TOTAL|DIAS|DEVENG\w+|DEDUCCIONES|PERCIBIR|SALARI\w+|PLUS|BASE"
    r"|FECHA|IBAN|BANCO|DOMICILIO|CENTRO|TRABAJO|CONTRATO|CODIGO|RECIBO|NOMINA|FIRMA|SELLO|PASAPORTE|PUESTO|CONVENIO)\b"
)
_PARTICULAS = {"de", "del", "la", "las", "los", "y", "da", "dos"}


def nombre_en_nomina(texto, doc, maqueta=""):
    """Está junto a su rótulo («Trabajador») o, si no, en la línea del documento o en la de antes. Devuelve «Nombre
    Apellidos», o "" si no se ve claro."""
    pagina = maqueta or texto
    candidatos = [*junto_a(pagina, _ROTULO), *_junto_al_documento(pagina, doc)]
    return next(filter(None, map(_como_nombre, candidatos)), "")


def _junto_al_documento(pagina, doc):
    suyo = re.compile(patron_con_separadores(doc), re.IGNORECASE)
    lineas = [linea for linea in pagina.splitlines() if linea.strip()]
    for i, linea in enumerate(lineas):
        if suyo.search(linea):
            yield from re.split(r"\s{2,}", suyo.sub("  ", linea).strip())
            if i:
                yield from re.split(r"\s{2,}", lineas[i - 1].strip())


def _como_nombre(candidato):
    """«RUIZ SOTO, ANA» → «Ana Ruiz Soto»; "" si no parece una persona."""
    nombre = _FIN_DEL_NOMBRE.split(_ROTULO_DELANTE.sub("", candidato.strip()))[0].strip(" :;,.-")
    if len(nombre) > _MAXIMO or not _SOLO_LETRAS.fullmatch(nombre) or _NO_ES_NOMBRE.search(sin_acentos(nombre)):
        return ""
    return en_orden(nombre)


def limpiar(nombre):
    """Sin espacios de más ni caracteres que no se ven: los hay que dan la vuelta al texto."""
    return " ".join("".join(c for c in nombre if c.isprintable() or c.isspace()).split())


def problema_de(nombre):
    """Por qué no vale para una cuenta; "" si vale."""
    if not re.search(r"[^\W\d_]", nombre):
        return "falta el nombre"
    return f"el nombre es demasiado largo (como mucho, {_MAXIMO} letras)" if len(nombre) > _MAXIMO else ""


def en_orden(nombre):
    """«RUIZ SOTO, ANA» → «Ana Ruiz Soto». Las mayúsculas solo se cambian si venía todo igual."""
    apellidos, coma, propio = nombre.partition(",")
    ordenado = " ".join((f"{propio} {apellidos}" if coma else nombre).split())
    if not (ordenado.isupper() or ordenado.islower()):
        return ordenado
    palabras = ordenado.title().split()
    return " ".join(p.lower() if i and p.lower() in _PARTICULAS else p for i, p in enumerate(palabras))


def nombre_en_documento(texto, doc):
    """En contratos y certificados: «D. Kofi Mensah Boateng, con NIE Y1234567X». Devuelve "" si no aparece."""
    patron = rf"{_TRATAMIENTO}\s*({_NOMBRE}){_CON_DOCUMENTO}{patron_con_separadores(doc)}"
    m = re.search(patron, " ".join(texto.split()), re.IGNORECASE)
    return en_orden(m[1]) if m else ""
