"""Lo que Nextcloud le pregunta al panel."""

from flask import Blueprint, abort

from .seguridad import usuario_de_la_nube

bp = Blueprint("interno", __name__)


@bp.get("/heartbeat")
def heartbeat():
    """Si está en marcha. No pide usuario ni da ningún dato."""
    return {"status": "ok"}


@bp.post("/init")
def init():
    """No hay nada que preparar: con un 404, Nextcloud da la app por lista."""
    abort(404)


@bp.put("/enabled")
def enabled():
    if not usuario_de_la_nube():
        abort(401)
    return {"error": ""}
