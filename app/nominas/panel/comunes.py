"""Lo que comparten las páginas del panel."""

from urllib.parse import quote

from flask import Response, abort, current_app, session

from ..config import url_publica
from ..identidad import normalizar_documento


def gestion():
    return current_app.gestion


def usuario():
    return session["usuario"]


def trabajador_o_404(doc):
    return gestion().nc.trabajadores().get(normalizar_documento(doc)) or abort(404)


def enlace_carpeta(carpeta):
    return f"{url_publica(gestion().cfg)}/index.php/apps/files/?dir=" + quote(f"/{carpeta}")


def enlace_nominas(ficha):
    """La carpeta del trabajador, en la nube."""
    return enlace_carpeta(gestion().nc.carpeta_trabajador(ficha["uid"]))


def pdf(datos, nombre):
    return Response(datos, mimetype="application/pdf", headers={"Content-Disposition": f'inline; filename="{nombre}"'})
