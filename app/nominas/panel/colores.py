"""La paleta de «personalizar/» como hoja de estilos: las variables que usa panel.css."""

import hashlib

from flask import Blueprint, Response, current_app

from ..personalizar import colores, letras

bp = Blueprint("colores", __name__)


def _regla(selector, variables):
    return f"{selector} {{\n" + "".join(f"  --{nombre}: {valor};\n" for nombre, valor in variables.items()) + "}\n"


_CSS = _regla(":root", {**colores.PANEL_CLARO, "letra": letras.PANEL}) + _regla(
    ":root[data-tema=oscuro]", colores.PANEL_OSCURO
)
VERSION = hashlib.sha256(_CSS.encode()).hexdigest()[:10]  # al cambiar un color, el navegador lo pide de nuevo


@bp.get("/colores.css")
def css():
    respuesta = Response(_CSS, mimetype="text/css")
    respuesta.cache_control.public = True
    respuesta.cache_control.max_age = current_app.config["SEND_FILE_MAX_AGE_DEFAULT"]
    return respuesta
