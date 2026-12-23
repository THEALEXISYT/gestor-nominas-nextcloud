"""Dar de alta a muchos a la vez con un CSV o un Excel."""

import tempfile
from pathlib import Path

from flask import Blueprint, Response, abort, redirect, render_template, request, url_for

from ..impresos.hoja_acceso import hojas_pdf
from ..listas import EJEMPLO, EXTENSIONES, ErrorLista, leer_trabajadores
from ..reparto import actividad, altas
from . import tareas
from .caducos import Caducos
from .comunes import gestion, pdf, usuario

bp = Blueprint("listas", __name__, url_prefix="/alta-masiva")

_resultados = Caducos(30 * 60)


@bp.get("")
def formulario(msg=None):
    return render_template("lista.html", msg=msg)


@bp.get("/plantilla.csv")
def plantilla():
    texto = "\ufeff" + ";".join(EJEMPLO) + "\r\n" + ";".join(EJEMPLO.values()) + "\r\n"
    cabeceras = {"Content-Disposition": 'attachment; filename="plantilla_trabajadores.csv"'}
    return Response(texto, mimetype="text/csv", headers=cabeceras)


@bp.post("")
def subir():
    archivo = request.files.get("lista")
    nombre = Path(archivo.filename or "").name if archivo else ""
    extension = Path(nombre).suffix.lower()
    if extension not in EXTENSIONES:
        return formulario(
            ("mal", "Tiene que ser un CSV o un Excel (.xlsx). Si es un .xls antiguo, ábrelo y guárdalo como .xlsx.")
        )
    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp) / f"lista{extension}"
        archivo.save(local)
        try:
            fichas, errores = leer_trabajadores(local)
        except ErrorLista as e:
            return formulario(("mal", f"No se ha podido leer el archivo: {e}"))
    token = tareas.encargar(usuario(), "Dando de alta", _alta, gestion(), usuario(), nombre, fichas, errores)
    return redirect(url_for("nominas.trabajo", token=token), 303)


def _alta(g, quien, nombre, fichas, errores):
    resultado = altas.alta_de_lista(g, fichas, errores)
    actividad.anotar(actividad.LISTA, detalle=f"{len(resultado.nuevos)} usuarios nuevos")
    return "listas.resultado", _resultados.guardar(quien, (nombre, resultado))


@bp.get("/<token>")
def resultado(token):
    nombre, r = _resultados.buscar(token, usuario()) or abort(404)
    return render_template("lista_resultado.html", nombre=nombre, r=r, token=token)


@bp.get("/<token>/hojas.pdf")
def hojas(token):
    _, r = _resultados.buscar(token, usuario()) or abort(404)
    actividad.anotar(actividad.HOJA, detalle=f"{len(r.nuevos)} hojas nuevas descargadas")
    return pdf(hojas_pdf(r.nuevos, gestion().cfg), "hojas_de_acceso.pdf")
