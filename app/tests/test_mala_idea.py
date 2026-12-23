"""Textos hechos para que el análisis se eternice: colgado un archivo, no se repartiría nada más."""

import time

import pytest
from papeles import ANA

from nominas.lectura.archivo import Lectura
from nominas.lectura.correccion import corregir
from nominas.lectura.nombres import nombre_en_documento, nombre_en_nomina
from nominas.lectura.nominas import dueno
from nominas.lectura.titular import de_quien
from nominas.periodo import detectar_periodo

LETRAS = 60_000
TRABAJADORES = {ANA[0]: {"documento": ANA[0], "tipo": "DNI", "nombre": "x", "activo": True}}


@pytest.mark.parametrize(
    "trozo",
    [
        "PERIODO ",
        "01/02/2026 ",
        "01/02/2026 a ",
        f"{ANA[0]} ",
        f"D. Ana Ruiz, con DNI {ANA[0]}, y ",
        "Trabajador  x  ",
        "' ",
    ],
)
def test_repetido_miles_de_veces(trozo):
    _analizar(trozo * (LETRAS // len(trozo)))


@pytest.mark.parametrize(
    ("antes", "despues"), [("DNI", ANA[0]), ("01/02/2026", "x 28/02/2026"), ("D. Ana Ruiz", "x con DNI")]
)
def test_con_miles_de_espacios_en_medio(antes, despues):
    _analizar(antes + " " * LETRAS + despues)


def test_una_lista_con_miles_de_personas():
    _analizar("".join(f"PASAPORTE AB{n:07d} DNI {n * 23:08d}T\n" for n in range(1_000_000, 1_000_000 + LETRAS // 40)))


def _analizar(texto):
    empieza = time.perf_counter()
    corregir(texto)
    detectar_periodo(texto, texto)
    dueno(texto, texto, TRABAJADORES, Lectura("x", [texto], [texto]))
    de_quien(texto, TRABAJADORES)
    nombre_en_nomina(texto, ANA[0], texto)
    nombre_en_documento(texto, ANA[0])
    assert time.perf_counter() - empieza < 5
