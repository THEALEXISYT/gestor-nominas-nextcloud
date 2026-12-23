"""Editar la ficha de alguien: corregir su documento o su nombre."""

import pytest
from papeles import LUIS

DOC, NUEVO = LUIS[0], "00000000T"


@pytest.fixture
def luis(nube, gestora):
    gestora.enviar("/alta", documento=DOC, nombre="Luis", apellidos="Gil")
    return nube.usuarios[DOC]


def _corregir(gestora, nuevo, **datos):
    return gestora.seguir(gestora.enviar(f"/trabajador/{DOC}/documento", documento=nuevo, **datos))


def test_su_usuario_pasa_a_ser_el_documento_bueno(nube, gestora, luis):
    vieja = luis["password"]
    respuesta = _corregir(gestora, NUEVO)
    assert "Documento corregido" in respuesta.text
    assert DOC not in nube.usuarios
    assert nube.usuarios[NUEVO]["password"] != vieja
    assert not [ruta for ruta in nube.archivos if DOC in ruta]


@pytest.mark.parametrize(("nuevo", "aviso"), [("123", "no es válido"), (DOC, "Es el mismo documento")])
def test_si_no_vale_no_se_toca_nada(nube, gestora, luis, nuevo, aviso):
    antes, archivos = dict(nube.usuarios), dict(nube.archivos)
    assert aviso in _corregir(gestora, nuevo).text
    assert nube.usuarios == antes and nube.archivos == archivos


def test_si_ya_habia_otro_con_ese_documento_se_juntan(nube, gestora, luis):
    gestora.enviar("/alta", documento=NUEVO, nombre="Luis", apellidos="Gil")
    buena = nube.usuarios[NUEVO]["password"]
    assert "Se han juntado" in _corregir(gestora, NUEVO).text
    assert DOC not in nube.usuarios
    assert nube.usuarios[NUEVO]["password"] == buena


def test_no_se_pisa_una_cuenta_que_no_es_de_trabajador(nube, gestora, luis):
    nube.usuarios[NUEVO] = {"displayname": "Otra", "password": "suya", "enabled": True, "groups": ["otros"]}
    assert "No se pudo cambiar" in _corregir(gestora, NUEVO).text
    assert nube.usuarios[NUEVO]["password"] == "suya"
    assert DOC in nube.usuarios


def test_cambiar_el_nombre_renombra_su_carpeta(nube, gestora, luis):
    respuesta = gestora.seguir(gestora.enviar(f"/trabajador/{DOC}", nombre="Luis Mora"))
    assert "Cambios guardados" in respuesta.text
    assert nube.usuarios[DOC]["displayname"] == "Luis Mora"
    assert any("Luis Mora" in carpeta for carpeta in nube.carpetas)
