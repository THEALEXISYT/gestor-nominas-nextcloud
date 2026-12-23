"""La web de gestión: dar de alta, hojas de acceso, contraseñas y repartir. Se abre dentro de la nube."""

import hashlib
import secrets
from pathlib import Path

from flask import Blueprint, Flask, render_template, url_for

from ..config import MARCA, PANEL, url_publica
from ..nube import ErrorNextcloud
from ..personalizar.menu import MENU
from . import accesos, appapi, colores, interno, listas, nominas, registro, seguridad, trabajadores

_SUBIDA_MAXIMA = 200 * 1024 * 1024
_ERRORES = {
    400: "La página había caducado. Vuelve atrás, recárgala y prueba otra vez.",
    401: "Abre el panel desde la nube.",
    404: "Esta página ya no existe. Las hojas y resultados recién creados caducan al rato.",
    413: "Los archivos pesan demasiado. Súbelos en tandas más pequeñas.",
    500: "Algo ha fallado. No se pierde nada: vuelve a intentarlo en un minuto.",
}


def crear_app(gestion, secreto):
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.gestion = gestion
    app.secret_key = secrets.token_hex(32)
    app.config.update(
        SECRETO_APPAPI=secreto,
        MAX_CONTENT_LENGTH=_SUBIDA_MAXIMA,
        SEND_FILE_MAX_AGE_DEFAULT=86400,
        SESSION_COOKIE_NAME="nominas_sesion",
        SESSION_COOKIE_PATH=PANEL,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=url_publica(gestion.cfg).startswith("https"),
    )
    app.wsgi_app = appapi.Prefijo(app.wsgi_app)
    seguridad.proteger(app)
    for modulo in (interno, colores, trabajadores, accesos, listas, nominas, registro):
        app.register_blueprint(modulo.bp)
    app.register_blueprint(Blueprint("marca", __name__, static_folder=MARCA, static_url_path="/marca"))

    version = _version(Path(app.static_folder))
    app.context_processor(
        lambda: {
            "url_nube": f"{url_publica(gestion.cfg)}/index.php/apps/files/",
            "carpeta": gestion.raiz,
            "empresa": gestion.cfg["hoja"]["empresa"],
            "estatico": lambda archivo: url_for("static", filename=archivo, v=version),
            "url_colores": url_for("colores.css", v=colores.VERSION),
            "menu": MENU,
        }
    )
    for codigo in _ERRORES:
        app.register_error_handler(codigo, _error)
    app.register_error_handler(ErrorNextcloud, _error_de_la_nube)
    return app


def _version(carpeta):
    """Cambia con los archivos: el navegador pide los nuevos en cuanto se actualiza el panel."""
    contenido = b"".join(f.read_bytes() for f in sorted(carpeta.iterdir()))
    return hashlib.sha256(contenido).hexdigest()[:10]


def _error(e):
    codigo = getattr(e, "code", 500)
    return render_template("error.html", texto=_ERRORES.get(codigo, _ERRORES[500])), codigo


def _error_de_la_nube(e):
    return render_template("error.html", texto=f"La nube no ha podido hacerlo: {e}"), 502
