"""Mientras se reparte se ve por dónde va y lo que se va guardando."""

from datetime import datetime

from nominas.panel import tareas
from nominas.reparto import actividad


def test_la_espera_lleva_barra_y_lo_guardado(gestora):
    tarea = tareas.Tarea("Repartiendo")  # en marcha: sin pasar por la cola, para que no termine
    tarea.anotar("Dando de alta", 1, 3)
    token = tareas._tareas.guardar("gestora", tarea)
    actividad.anotar(actividad.ALTA, "Trabajadores/Luis", {"documento": "12345678Z", "nombre": "Luis Gil"})

    pagina = gestora.ver(f"/trabajo/{token}").text

    assert '<progress max="3" value="1">' in pagina
    assert "Usuario creado" in pagina and "Luis Gil" in pagina


def test_la_espera_no_enseña_lo_de_antes(gestora):
    actividad.anotar(actividad.ALTA, "Trabajadores/Luis", {"documento": "12345678Z", "nombre": "Luis Gil"})
    tarea = tareas.Tarea("Repartiendo")
    tarea.desde = datetime.max.isoformat()
    token = tareas._tareas.guardar("gestora", tarea)

    assert "Luis Gil" not in gestora.ver(f"/trabajo/{token}").text
