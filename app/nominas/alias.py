"""Números de documento corregidos que siguen siendo de la misma persona: un NIE que pasa a DNI, o un
número que la gestoría pone mal una y otra vez."""

from .almacen import guardar_json, leer_json
from .config import SALIDA

ARCHIVO = SALIDA / ".alias.json"  # documento anterior → documento actual


def leer_alias():
    return leer_json(ARCHIVO)


def anotar_alias(viejo, nuevo, recordar):
    """Al corregir un documento. «recordar»: el número anterior también era de esta persona."""
    alias = {a: (nuevo if actual == viejo else actual) for a, actual in leer_alias().items()}
    alias.pop(nuevo, None)
    if recordar:
        alias[viejo] = nuevo
    guardar_json(ARCHIVO, alias)


def quitar_alias(doc):
    guardar_json(ARCHIVO, {a: actual for a, actual in leer_alias().items() if doc not in (a, actual)})


def resolver_alias(documentos, trabajadores):
    """Cambia los números anteriores por el actual. Si el anterior es hoy de otro trabajador, manda el
    trabajador: nunca se le quitan documentos a quien está dado de alta con ese número."""
    alias = leer_alias()
    return {d if d in trabajadores or alias.get(d) not in trabajadores else alias[d] for d in documentos}
