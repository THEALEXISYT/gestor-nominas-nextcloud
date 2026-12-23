"""Quién entra al panel y qué puede hacer el navegador. Todo se comprueba antes de llegar a cada página: una
página nueva está protegida aunque quien la escriba se olvide."""

import secrets
import time

from flask import abort, current_app, g, render_template, request, session

from ..config import url_publica
from ..reparto import actividad
from . import appapi

_INTERNAS = {"interno.heartbeat", "interno.init", "interno.enabled"}  # las llama Nextcloud, no una persona
_ESTATICOS = {"static", "marca.static", "colores.css"}
_REVISAR = 60  # cada cuántos segundos se vuelve a mirar que sigue en el grupo de gestión


def proteger(app):
    app.before_request(_identificar)
    app.before_request(_comprobar_formulario)
    app.after_request(_cabeceras)
    app.context_processor(lambda: {"nonce": _nonce()})


def usuario_de_la_nube():
    return appapi.usuario(request.headers.get("AUTHORIZATION-APP-API"), current_app.config["SECRETO_APPAPI"])


def _identificar():
    """Cada petición trae el usuario de la nube firmado con el secreto; sin eso, fuera."""
    if request.endpoint in _INTERNAS:
        return None
    uid = usuario_de_la_nube()
    if not uid:
        abort(401)
    if request.endpoint in _ESTATICOS:
        return None
    if session.get("usuario") != uid:
        session.clear()
        session.update(usuario=uid, csrf=secrets.token_hex(16))
    if time.time() - session.get("comprobado", 0) > _REVISAR:
        if not current_app.gestion.es_gestor(uid):
            session.clear()
            return render_template("sin_permiso.html"), 403
        session["comprobado"] = time.time()
    actividad.firmar(uid)
    current_app.gestion.nc.olvidar_carpetas()  # quien gestiona puede haberlas renombrado a mano
    return None


def _comprobar_formulario():
    """Nadie puede enviar un formulario en nombre de otro desde una página de fuera."""
    if request.method in ("GET", "HEAD", "OPTIONS") or request.endpoint in _INTERNAS:
        return
    esperado, recibido = session.get("csrf", ""), request.form.get("csrf", "")
    if not esperado or not secrets.compare_digest(esperado.encode(), recibido.encode()):
        abort(400)


def _nonce():
    if "nonce" not in g:
        g.nonce = secrets.token_urlsafe(16)
    return g.nonce


def _cabeceras(respuesta):
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["Referrer-Policy"] = "no-referrer"
    # Solo se ejecuta el código del propio panel, y solo se enseña dentro de la nube
    respuesta.headers["Content-Security-Policy"] = (
        f"default-src 'self'; script-src 'nonce-{_nonce()}'; style-src 'self'; img-src 'self' data:; "
        "object-src 'none'; base-uri 'none'; form-action 'self'; "
        f"frame-ancestors 'self' {url_publica(current_app.gestion.cfg)}"
    )
    if request.endpoint not in _ESTATICOS:
        respuesta.headers["Cache-Control"] = "no-store"  # el proxy de Nextcloud guarda lo que no diga esto
    return respuesta
