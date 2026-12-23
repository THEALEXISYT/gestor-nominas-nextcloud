"""El texto de una página con cada cosa en su sitio, tal como se ve: sirve para saber qué hay junto a un rótulo."""

import re
from itertools import islice

from ..identidad import sin_acentos

_CELDA = re.compile(r"\S+(?: \S+)*")  # con dos espacios o más empieza otra columna
_CERCA = 2  # líneas con algo escrito que se miran hacia abajo y hacia arriba
# Topes por si la página está hecha a mala idea: en una de verdad no se llega
_ANCHO = 300  # letras que se miran a cada lado
_VECES = 60  # veces que sale lo que se busca


def junto_a(maqueta, rotulo):
    """Lo que hay a la derecha de cada rótulo, hasta el final de la línea, y lo que hay debajo, en su columna."""
    lineas = _con_algo(maqueta)
    for i, m in _donde(lineas, rotulo):
        yield lineas[i][m.end() : m.end() + _ANCHO].strip(" :.-/")
        for debajo in lineas[i + 1 : i + 1 + _CERCA]:
            yield _columna(debajo, m)


def rotulos_de(maqueta, dato):
    """Por cada vez que sale un dato, lo que tiene a la izquierda, en su línea, y encima, en su columna."""
    lineas = _con_algo(maqueta)
    for i, m in _donde(lineas, dato):
        encima = [_columna(linea, m) for linea in lineas[max(0, i - _CERCA) : i]]
        yield " ".join([*encima, lineas[i][max(0, m.start() - _ANCHO) : m.start()]])


def _con_algo(maqueta):
    return [linea for linea in maqueta.splitlines() if linea.strip()]


def _donde(lineas, patron):
    """[(número de línea, coincidencia)]"""
    todas = ((i, m) for i, linea in enumerate(lineas) for m in patron.finditer(sin_acentos(linea)))
    return islice(todas, _VECES)


def _columna(linea, m):
    celdas = _CELDA.finditer(linea, max(0, m.start() - _ANCHO), m.end() + _ANCHO)
    return " ".join(c[0] for c in celdas if c.start() < m.end() and c.end() > m.start())
