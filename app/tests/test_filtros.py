"""Las listas de trabajadores y el historial de Repartir se buscan, filtran, ordenan y descargan."""

from navegador import Navegador
from papeles import ANA

from nominas.panel.consulta import ConsultaTrabajadores
from nominas.reparto import actividad


def _ficha(nombre, documento, tipo="DNI", activo=True):
    return dict(nombre=nombre, documento=documento, tipo=tipo, activo=activo)


_GENTE = [
    _ficha("Zoe Vidal", "90000102K"),
    _ficha("Álvaro Núñez", "90000101C", activo=False),
    _ficha("Marta Gil", "X1234567L", tipo="NIE"),
]
_ALTAS = {"90000102K": "2026-03-01T09:00:00", "X1234567L": "2026-04-01T09:00:00"}


def _nombres(con_hoja=(), **campos):
    return [t["nombre"].split()[0] for t in ConsultaTrabajadores.de(campos).aplicar(_GENTE, con_hoja, _ALTAS)]


def test_busca_y_filtra_trabajadores():
    assert _nombres(texto="alvaro nunez") == ["Álvaro"]
    assert _nombres(texto="x-123.4567") == ["Marta"]
    assert _nombres(estado="baja") == ["Álvaro"]
    assert _nombres(tipo="NIE") == ["Marta"]
    assert _nombres(hoja="con", con_hoja={"90000102K", "90000101C"}) == ["Zoe"]
    assert _nombres(estado="inventado", orden="inventado") == ["Álvaro", "Marta", "Zoe"]


def test_ordena_trabajadores():
    assert _nombres(orden="nombre_z") == ["Zoe", "Marta", "Álvaro"]
    assert _nombres(orden="recientes") == ["Marta", "Zoe", "Álvaro"]
    assert _nombres(orden="antiguas") == ["Álvaro", "Zoe", "Marta"]
    assert _nombres(orden="documento") == ["Álvaro", "Zoe", "Marta"]


def test_la_pagina_y_el_excel_respetan_los_filtros(gestora):
    assert "Ana Ruiz Soto" in gestora.enviar("/trabajadores", texto="ana").text
    assert "Nadie cumple la búsqueda" in gestora.enviar("/trabajadores", texto="nadie asi").text
    assert "Ana Ruiz Soto" in gestora.enviar("/trabajadores.csv").text
    assert "Ana Ruiz Soto" not in gestora.enviar("/trabajadores.csv", estado="baja").text


def test_el_historial_de_repartir_se_filtra(gestora):
    actividad.anotar(actividad.SUBIDA, detalle="marca-uno")
    actividad.anotar(actividad.LISTA, detalle="marca-dos")

    pagina = gestora.enviar("/nominas/actividad", texto="marca-uno").text

    assert "marca-uno" in pagina and "marca-dos" not in pagina
    assert "No hay nada que cumpla" in gestora.enviar("/nominas/actividad", texto="nada de nada").text


def test_quien_no_gestiona_no_ve_las_listas(app, gestora):
    ana = Navegador(app, ANA[0])
    for ruta in ("/trabajadores.csv", "/nominas/actividad"):
        assert ana.ver(ruta).status_code == 403
        assert ana.cliente.post(ruta, headers=ana.cabeceras).status_code == 403
    assert ana.cliente.post("/trabajadores", headers=ana.cabeceras).status_code == 403
