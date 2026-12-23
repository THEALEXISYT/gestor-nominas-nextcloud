"""Las hojas y los mensajes con el usuario y la contraseña de cada trabajador."""

from io import BytesIO

from flask import Blueprint, abort, redirect, render_template, url_for
from pypdf import PdfReader, PdfWriter

from ..impresos.hoja_acceso import hojas_pdf
from ..impresos.mensaje import mensaje
from ..reparto import accesos
from .caducos import Caducos
from .comunes import gestion, pdf, trabajador_o_404, usuario

bp = Blueprint("accesos", __name__)

_recientes = Caducos(30 * 60)


def mostrar_acceso(ficha, password, titulo, aviso=None):
    """A la página con los datos recién creados."""
    token = _recientes.guardar(usuario(), {"ficha": ficha, "password": password, "titulo": titulo, "aviso": aviso})
    return redirect(url_for("accesos.reciente", token=token), 303)


def _reciente_o_404(token):
    return _recientes.buscar(token, usuario()) or abort(404)


@bp.get("/acceso/<token>")
def reciente(token):
    a = _reciente_o_404(token)
    return render_template(
        "acceso_reciente.html", a=a, token=token, mensaje=mensaje(a["ficha"], a["password"], gestion().cfg)
    )


@bp.get("/acceso/<token>/hoja.pdf")
def hoja_reciente(token):
    a = _reciente_o_404(token)
    return pdf(hojas_pdf([(a["ficha"], a["password"])], gestion().cfg), f"acceso_{a['ficha']['documento']}.pdf")


@bp.get("/trabajador/<doc>/acceso")
def guardado(doc):
    g, t = gestion(), trabajador_o_404(doc)
    hoja = accesos.visibles(g, {t["documento"]: t}).get(t["documento"], {})
    texto = g.nc.bajar_texto(hoja["txt"]) if "txt" in hoja else ""
    return render_template("acceso_guardado.html", t=t, hay_hoja="pdf" in hoja, mensaje=texto)


@bp.get("/trabajador/<doc>/hoja.pdf")
def hoja_guardada(doc):
    g, t = gestion(), trabajador_o_404(doc)
    ruta = accesos.visibles(g, {t["documento"]: t}).get(t["documento"], {}).get("pdf") or abort(404)
    return pdf(g.nc.bajar(ruta), f"acceso_{t['documento']}.pdf")


@bp.get("/hojas/todas.pdf")
def todas():
    """Las hojas guardadas de quien sigue activo, por orden alfabético."""
    g, junto, salida = gestion(), PdfWriter(), BytesIO()
    trabajadores = g.nc.trabajadores()
    hojas = accesos.visibles(g, trabajadores)
    for t in sorted(trabajadores.values(), key=lambda t: t["nombre"].lower()):
        ruta = hojas.get(t["documento"], {}).get("pdf")
        if t["activo"] and ruta:
            junto.append(PdfReader(BytesIO(g.nc.bajar(ruta))))
    if not junto.pages:
        abort(404)
    junto.write(salida)
    return pdf(salida.getvalue(), "hojas_de_acceso.pdf")
