"""Único punto con acceso a Docker: ejecuta en Nextcloud unas pocas órdenes de «occ» y ninguna más.

El panel y el reparto abren PDF y fotos que vienen de fuera. Si uno malicioso lograra colarse en ellos,
el socket de Docker le daría todo el servidor. Por eso lo tiene solo este servicio, que no lee archivos,
no tiene red y rechaza cualquier orden que no esté en _PERMITIDAS.

    python -m nominas.ordenes servir          el servicio (contenedor «ordenes»)
    python -m nominas.ordenes <orden occ...>  pide una orden al servicio (es el «occ» que usa el panel)
"""

import json
import logging
import os
import re
import socket
import socketserver
import sys
import time
from pathlib import Path

from .log import preparar_log
from .occ import ejecutar

_CANAL = Path(os.environ.get("NOMINAS_ORDENES_CANAL", "/run/nominas/ordenes.sock"))
_OCC = os.environ.get("NOMINAS_ORDENES_OCC", "docker exec -u www-data nextcloud-app-1 php occ")
_TAMANO_MAXIMO = 64 * 1024
_ESPERA_ARRANQUE = 30  # segundos que se espera al servicio si aún no ha arrancado

_DOCUMENTO = r"(?=[A-Z0-9]*\d)[A-Z0-9]{5,20}"  # el usuario de un trabajador es siempre su documento
_HOST = r"[A-Za-z0-9.\-]+"
_URL = rf"https?://{_HOST}(:\d+)?"
_PERMITIDAS = [
    ("user:auth-tokens:delete", _DOCUMENTO, "--last-used-before=2999-01-01", "--no-interaction"),
    ("app_api:daemon:list",),
    ("app_api:daemon:register", "nominas", "Nóminas", "manual-install", "http", _HOST, _URL),
    ("app_api:app:list",),
    ("app_api:app:enable", "nominas"),
    ("app_api:app:unregister", "nominas", "--silent", "--force"),
    ("app_api:app:register", "nominas", "nominas", "--json-info", r"\{.*\}", "--wait-finish"),
]

log = logging.getLogger(__name__)


def permitida(orden):
    """Una lista de textos que encaja, palabra por palabra, con una de las permitidas."""
    if not isinstance(orden, list) or not all(isinstance(o, str) for o in orden):
        return False
    return any(len(orden) == len(patron) and all(map(re.fullmatch, patron, orden)) for patron in _PERMITIDAS)


class _Peticion(socketserver.StreamRequestHandler):
    timeout = 10

    def handle(self):
        try:
            orden = json.loads(self.rfile.readline(_TAMANO_MAXIMO))
        except ValueError:
            orden = None
        if permitida(orden):
            log.info("ordenes: %s", orden[0])
            codigo, salida = ejecutar(_OCC, *orden)
        else:
            log.warning("ordenes: rechazada una orden no permitida")
            codigo, salida = 126, "orden no permitida"
        self.wfile.write(json.dumps({"codigo": codigo, "salida": salida}).encode())


def servir():
    _CANAL.unlink(missing_ok=True)
    with socketserver.UnixStreamServer(str(_CANAL), _Peticion) as servicio:
        _CANAL.chmod(0o600)
        log.info("ordenes: en marcha")
        servicio.serve_forever()


def pedir(orden):
    """Devuelve (código, salida)."""
    with _conectar() as canal:
        canal.sendall(json.dumps(orden).encode() + b"\n")
        respuesta = json.loads(canal.makefile("rb").read())
    return respuesta["codigo"], respuesta["salida"]


def _conectar():
    limite = time.monotonic() + _ESPERA_ARRANQUE
    while True:
        canal = socket.socket(socket.AF_UNIX)
        try:
            canal.connect(str(_CANAL))
            return canal
        except OSError:
            canal.close()
            if time.monotonic() > limite:
                raise
            time.sleep(1)


if __name__ == "__main__":
    if sys.argv[1:] == ["servir"]:
        preparar_log()
        servir()
    else:
        codigo, salida = pedir(sys.argv[1:])
        print(salida, end="")
        sys.exit(codigo)
