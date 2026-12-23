"""De quién es cada papel. El fallo grave es dar lo de uno a otro: ante la duda, que lo revise alguien."""

from types import SimpleNamespace

import pytest

from nominas.lectura.nominas import dueno
from nominas.lectura.titular import de_quien

ANA, JEFE, PASAPORTE, NIE = "48392017V", "12345678Z", "AB1234567", "Y1234567X"


def trabajadores(*documentos):
    tipos = {PASAPORTE: "PASAPORTE", NIE: "NIE"}
    return {d: {"documento": d, "tipo": tipos.get(d, "DNI"), "nombre": d, "activo": True} for d in documentos}


TODOS = trabajadores(ANA, JEFE, PASAPORTE)
SIN_PASAPORTE = trabajadores(ANA, JEFE)


@pytest.mark.parametrize(
    ("texto", "de"),
    [
        (
            f"D. Luis Gil, con DNI {JEFE}, en representación de GRUPO SL. De otra parte, Dª Ana Ruiz, con DNI {ANA}.",
            ANA,
        ),
        (
            f"D. Luis Gil, con DNI {JEFE}, gerente de la empresa, contrata a Dª Ana Ruiz, con DNI {ANA}, como cajera",
            ANA,
        ),
        (f"D. Luis Gil, con DNI {JEFE}, en representación de GRUPO SL y Dª Ana Ruiz, con DNI {ANA}, gerente", ANA),
        (f"D. Luis Gil, con DNI {JEFE}, CERTIFICA que Dª Ana Ruiz, con DNI {ANA}, trabaja aquí.", ANA),
        (f"D. Luis Gil, con DNI {JEFE}, CERTIFICA que D. Omar Diallo, con pasaporte {PASAPORTE}, trabaja", PASAPORTE),
        (f"Certificado de Ana Ruiz, NIF {ANA}. Firmado por {JEFE} LUIS GIL (R: B12345674) el 31/03/2026", ANA),
        (f"GRUPO SL, representada por D. Luis Gil, DNI {JEFE}, y de otra parte Dª Ana Ruiz, DNI {ANA}", ANA),
        (f"FINIQUITO de Ana Ruiz, DNI {ANA}\n\nLa empresa: Luis Gil {JEFE}\nEl trabajador: Ana Ruiz {ANA}", ANA),
        # No está claro, o solo aparece quien firma
        (f"D. Luis Gil, DNI {JEFE}. Dª Ana Ruiz, DNI {ANA}. Firman.", None),
        (f"D. Luis Gil, con DNI {JEFE}, gerente, comunica a Dª Ana Ruiz que", None),
        (f"D. Luis Gil, con DNI {JEFE}, CERTIFICA que Dª Ana Ruiz trabaja aquí.", None),
        (f"D. Luis Gil, DNI {JEFE}. Dª Ana Ruiz, DNI 48392017A. Firman.", None),
        (f"MODELO 145. NIF {ANA}. NIF del cónyuge 11111111H", None),
    ],
)
def test_de_quien_es_un_documento(texto, de):
    assert de_quien(texto, TODOS)[0] == de


def test_con_nie_y_pasaporte_manda_el_nie():
    assert de_quien(f"OMAR DIALLO  PASAPORTE: {PASAPORTE}  NIE: {NIE}", trabajadores(NIE))[0] == NIE


def test_un_pasaporte_sin_alta_no_se_le_da_a_quien_firma():
    texto = f"D. Luis Gil, con DNI {JEFE}, CERTIFICA que D. Omar Diallo, con pasaporte {PASAPORTE}, trabaja"
    doc, motivo, personas = de_quien(texto, SIN_PASAPORTE)
    assert doc is None and "NO está dado de alta" in motivo and personas == {PASAPORTE}


@pytest.mark.parametrize(
    ("texto", "maqueta", "de"),
    [
        (f"ANA RUIZ NIF: {ANA}\nPor la empresa: D. Luis Gil, DNI {JEFE}, administrador", None, ANA),
        (f"ANA RUIZ NIF: {ANA} GERENTE\nPor la empresa: D. Luis Gil, DNI {JEFE}", None, ANA),
        (f"ANA RUIZ NIF {ANA}\nRecibí: {ANA}    Por la empresa: {JEFE}", None, ANA),
        (f"EMPRESA NIF: B12345674\nANA RUIZ NIF: {ANA} PERIODO 01012026 A 31012026", None, ANA),
        (f"ANA RUIZ NIF: 48392011V\nRecibí: {ANA}", None, ANA),  # mal leído una vez y bien la otra
        (f"NÓMINA\nRECIBÍ ANA RUIZ {ANA}", f"NÓMINA\nFIRMA Y SELLO          RECIBÍ\n                       {ANA}", ANA),
        (f"LUIS GIL NIF: {JEFE}\nCategoría: ADMINISTRADOR", None, JEFE),
        # El único que se lee es el de quien firma
        (f"OMAR DIALLO Pasaporte: {PASAPORTE}\nPor la empresa: D. Luis Gil, DNI {JEFE}", None, None),
        (f"ANA RUIZ NIF: 48392011V\nFirma y sello: Luis Gil {JEFE}", None, None),
        (f"OMAR DIALLO\nFIRMA Y SELLO\nLUIS GIL {JEFE}", None, None),
        # Con los dos números al pie no se sabe cuál es cuál
        (
            f"El trabajador Por la empresa\nANA RUIZ LUIS GIL\n{ANA} {JEFE}",
            f"El trabajador       Por la empresa\nANA RUIZ            LUIS GIL\n{ANA}           {JEFE}",
            None,
        ),
    ],
)
def test_de_quien_es_una_pagina_de_nomina(texto, maqueta, de):
    lectura = SimpleNamespace(ocr=False, ocr_fallido=False)
    assert dueno(texto, maqueta or texto, SIN_PASAPORTE, lectura)[0] == de
