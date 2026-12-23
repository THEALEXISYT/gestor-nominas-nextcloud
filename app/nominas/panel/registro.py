"""El registro de lo hecho: verlo, buscar en él y llevárselo a Excel.

La búsqueda va por POST: los nombres y documentos no quedan en la dirección ni en los registros del servidor."""

from math import ceil

from flask import Blueprint, render_template, request

from ..reparto import actividad
from .comunes import enlace_carpeta
from .consulta import ORDENES, PERIODOS, Consulta
from .excel import descarga

bp = Blueprint("registro", __name__)

_POR_PAGINA = 100
_COLUMNAS = ("Fecha", "Qué", "Documento", "Nombre", "Detalle", "Hecho por", "Carpeta")


@bp.route("/registro", methods=["GET", "POST"])
def pagina():
    todas, consulta = actividad.ultimas(), Consulta.de(request.form)
    elegidas = consulta.aplicar(todas)
    paginas = max(1, ceil(len(elegidas) / _POR_PAGINA))
    numero = min(max(request.form.get("pagina", 1, type=int), 1), paginas)
    return render_template(
        "registro.html",
        consulta=consulta,
        total=len(elegidas),
        numero=numero,
        paginas=paginas,
        historial=filas(elegidas[(numero - 1) * _POR_PAGINA : numero * _POR_PAGINA]),
        periodos=PERIODOS,
        **opciones(todas),
    )


@bp.route("/nominas/registro.csv", methods=["GET", "POST"])
def excel():
    """Todo lo que cumpla los filtros, no solo lo que cabe en pantalla."""
    elegidas = Consulta.de(request.form).aplicar(actividad.ultimas())
    return descarga("registro_nominas.csv", _COLUMNAS, map(_para_excel, elegidas))


def _para_excel(a):
    titulo = actividad.TITULOS.get(a["que"], a["que"])
    fecha = a["fecha"].replace("T", " ")
    return fecha, titulo, a["documento"], a["nombre"], a["detalle"], a.get("autor", ""), a["carpeta"]


def opciones(todas):
    """Lo que se puede elegir en los filtros del registro."""
    autores = sorted({a.get("autor", "") for a in todas} - {""})
    return {"acciones": actividad.TITULOS, "autores": {a: a for a in autores}, "ordenes": ORDENES}


def filas(anotaciones):
    """Lo anotado, listo para la tabla."""
    return [
        {
            **a,
            "titulo": actividad.TITULOS.get(a["que"], a["que"]),
            "enlace": enlace_carpeta(a["carpeta"]) if a["carpeta"] else "",
        }
        for a in anotaciones
    ]
