"""Arreglar las confusiones típicas del OCR dentro de un DNI o NIE.

Solo se tocan trozos con forma de documento, y la letra de control decide después si vale: una corrección
mal hecha casi nunca da un documento válido, y menos el de otro trabajador."""

import re

from ..identidad import letra_esperada

_A_CIFRA = str.maketrans("OIlSB", "01158")
_A_LETRA = {"5": "S", "8": "B", "2": "Z", "6": "G", "4": "A", "0": "D", "1": "L", "7": "T"}

# «¥2384756S», «X48291 73R», «X4829I73R»
_DOCUMENTO = re.compile(r"(?<![A-Z0-9])(?:([XYZ¥]) ?)?((?:[0-9OIlSB] ?){7,8})[- ]?([A-Z])(?![A-Za-z0-9])")
# La letra final leída como cifra: «X77319025» es «X7731902S»; «NIF: 112233448» es «11223344B»
_NIE_SIN_LETRA = re.compile(r"(?<![A-Z0-9])([XYZ¥])([0-9OIlSB]{7})([0-9OIlSB])(?![A-Za-z0-9])")
_DNI_SIN_LETRA = re.compile(r"((?:N\.? ?[IL1]\.? ?F|D\.? ?N\.? ?[IL1])\.?[\s:]{0,30})(\d{8})(\d)(?![A-Za-z0-9])")


def corregir(texto):
    texto = _DOCUMENTO.sub(_cifras, texto or "")
    texto = _NIE_SIN_LETRA.sub(_letra_de_nie, texto)
    return _DNI_SIN_LETRA.sub(_letra_de_dni, texto)


def _cifras(m):
    letra, numeros, control = (m[1] or "").replace("¥", "Y"), re.sub(r"\s", "", m[2]), m[3]
    completo = len(numeros) == (7 if letra else 8)
    if not completo or sum(c.isdigit() for c in numeros) < 5:
        return m[0]
    return letra + numeros.translate(_A_CIFRA) + control


def _letra_de_nie(m):
    sin_letra = m[1].replace("¥", "Y") + m[2].translate(_A_CIFRA)
    return _con_letra(sin_letra, m[3].translate(_A_CIFRA)) or m[0]


def _letra_de_dni(m):
    corregido = _con_letra(m[2], m[3])
    return m[1] + corregido if corregido else m[0]


def _con_letra(sin_letra, cifra):
    """El documento completo, solo si la letra que se parece a esa cifra es la que le toca."""
    letra = _A_LETRA.get(cifra)
    return sin_letra + letra if letra and letra_esperada(sin_letra + letra) == letra else None
