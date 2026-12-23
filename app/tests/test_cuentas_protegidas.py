"""Quien tiene algún grupo además de «trabajadores» usa la nube para más que ver sus nóminas: desde el panel no se le
toca la cuenta ni se ve su hoja. A quien solo es trabajador se le gestiona entero."""

import pytest
from papeles import ANA, LUIS

from nominas.reparto import accesos
from nominas.reparto.repartir import repasar

DOC = ANA[0]


OTROS_GRUPOS = ["admin", "gestion-nominas", "oficina"]


@pytest.fixture(params=OTROS_GRUPOS)
def jefa(request, nube, gestora):
    """Una trabajadora con algún grupo más."""
    nube.anadir_trabajador(DOC, "Ana")
    nube.usuarios[DOC]["groups"].append(request.param)
    return nube.usuarios[DOC]


@pytest.mark.parametrize(
    ("accion", "datos"),
    [
        ("password", {}),
        ("", {"nombre": "Otra Persona"}),
        ("estado", {"activo": "0"}),
        ("documento", {"documento": "00000000T"}),
        ("borrar", {"confirmacion": DOC}),
    ],
)
def test_no_se_le_toca_la_cuenta(nube, gestora, jefa, accion, datos):
    antes = dict(jefa)
    respuesta = gestora.seguir(gestora.enviar(f"/trabajador/{DOC}/{accion}".rstrip("/"), **datos))
    assert respuesta.status_code == 200
    assert "tiene además otros grupos" in respuesta.text
    assert nube.usuarios[DOC] == antes
    assert "00000000T" not in nube.usuarios


def test_la_ficha_lo_explica_y_no_ofrece_cambios(gestora, jefa):
    ficha = gestora.ver(f"/trabajador/{DOC}").text
    assert "no se cambian desde aquí" in ficha
    assert "Ver sus nóminas" in ficha
    assert "Corregir documento" not in ficha and "Borrar trabajador" not in ficha


def test_a_quien_solo_es_trabajador_se_le_gestiona(nube, gestora):
    nube.anadir_trabajador(DOC, "Ana")
    ficha = gestora.ver(f"/trabajador/{DOC}").text
    assert "Corregir documento" in ficha and "Además está en" not in ficha
    gestora.seguir(gestora.enviar(f"/trabajador/{DOC}/estado", activo="0"))
    assert not nube.usuarios[DOC]["enabled"]


@pytest.mark.parametrize("grupo", OTROS_GRUPOS)
def test_al_darle_otro_grupo_su_hoja_deja_de_verse_y_se_retira(nube, gestora, gestion, grupo):
    gestora.seguir(gestora.enviar("/alta", documento=LUIS[0], nombre="Luis", apellidos="Gil Mora"))
    assert gestora.ver(f"/trabajador/{LUIS[0]}/hoja.pdf").status_code == 200
    nube.usuarios[LUIS[0]]["groups"].append(grupo)
    assert gestora.ver(f"/trabajador/{LUIS[0]}/hoja.pdf").status_code == 404
    assert gestora.ver("/hojas/todas.pdf").status_code == 404
    repasar(gestion)
    assert not accesos.guardadas(gestion)
