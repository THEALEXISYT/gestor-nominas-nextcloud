import pytest

from nominas.identidad import letra_esperada, normalizar_documento, tipo_documento
from nominas.periodo import detectar_periodo, periodo_de_nombre


@pytest.mark.parametrize(
    ("escrito", "tipo"),
    [
        ("48392017V", "DNI"),
        ("48.392.017-v", "DNI"),
        ("X1234567L", "NIE"),
        ("AB1234567", "PASAPORTE"),
        ("48392017A", None),  # la letra no cuadra
        ("", None),
    ],
)
def test_tipo_de_documento(escrito, tipo):
    assert tipo_documento(normalizar_documento(escrito)) == tipo


def test_letra_esperada():
    assert letra_esperada("48392017A") == "V"


@pytest.mark.parametrize(
    "texto",
    [
        "Periodo de liquidacion: 01 MAR 2026 a 31 MAR 2026",
        "PERIODO 01 MAR 26 a 31 MAR 26",
        "Antigüedad 12/05/2019 Periodo: del 01/03/2026 al 31/03/2026",
        "Periodo 01/03/26 - 31/03/26",
        "Periodo: MARZO 2026   Fecha de alta 01/06/2020",
        "Mensual 03/2026",
        "Marzo de 2026",
    ],
)
def test_periodo(texto):
    assert detectar_periodo(texto) == (2026, 3)


@pytest.mark.parametrize("texto", ["", "GARCIA 2026", "Periodo 45/2026", "Neto 1.234,56"])
def test_sin_periodo(texto):
    assert detectar_periodo(texto) is None


@pytest.mark.parametrize("nombre", ["2026-03", "Nominas 2026_3", "nomina 03-2026", "Marzo 2026", "Nomina_marzo_2026"])
def test_periodo_de_un_nombre(nombre):
    assert periodo_de_nombre(nombre) == (2026, 3)


@pytest.mark.parametrize("nombre", ["WhatsApp Image 2026-03-12 at 10.22.33", "Captura 2026-03-12 a las 9.01.02"])
def test_la_fecha_de_una_captura_no_es_un_mes(nombre):
    assert periodo_de_nombre(nombre) is None
