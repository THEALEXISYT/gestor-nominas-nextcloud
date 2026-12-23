"""El panel como app de Nextcloud (AppAPI, «instalación manual»).

Nextcloud hace de puerta: el navegador abre https://NUBE/index.php/apps/app_api/proxy/nominas/ y Nextcloud, que
sabe quién ha iniciado sesión, pasa la petición por dentro con «usuario:secreto». Solo él conoce el secreto: el
panel se fía de ese usuario, no pide contraseña y no responde a nadie más."""

import base64
import hmac
import io
import json
import logging
import re
import secrets
import threading
import time

from ..config import PANEL, SALIDA
from ..occ import ejecutar

_ID = "nominas"  # el de la app y el de su «daemon»
_SECRETO = SALIDA / ".appapi_secreto"
_INTENTOS = 5
_FRONTERA = re.compile(rb"--([0-9A-Za-z'+_.=-]{1,70})\r\n")  # la primera línea de una subida

log = logging.getLogger(__name__)


def leer_secreto():
    """Devuelve (secreto, si es nuevo). Se crea la primera vez, en el volumen de datos: nadie lo copia ni lo ve."""
    if _SECRETO.exists() and (guardado := _SECRETO.read_text().strip()):
        return guardado, False
    nuevo = secrets.token_hex(32)
    SALIDA.mkdir(parents=True, exist_ok=True)
    _SECRETO.touch(mode=0o600)
    _SECRETO.write_text(nuevo)
    return nuevo, True


def usuario(cabecera, secreto):
    """El usuario de la nube, si la petición viene de Nextcloud; si no, None."""
    try:
        uid, _, recibido = base64.b64decode(cabecera or "").decode().partition(":")
    except ValueError:
        return None
    return uid if uid and hmac.compare_digest(recibido.encode(), secreto.encode()) else None


class Prefijo:
    """Las peticiones llegan sin la ruta de delante: se pone para que los enlaces del panel salgan bien."""

    def __init__(self, wsgi):
        self.wsgi = wsgi

    def __call__(self, entorno, responder):
        if entorno.get("HTTP_AUTHORIZATION_APP_API"):
            entorno["SCRIPT_NAME"] = PANEL
            _corregir_frontera(entorno)
        return self.wsgi(entorno, responder)


def _corregir_frontera(entorno):
    """Nextcloud rehace el cuerpo de las subidas, pero si la cabecera le llega en minúsculas (detrás de HAProxy)
    no la cambia: anuncia una frontera que ya no es la del cuerpo y el formulario se lee vacío. Se usa la del
    cuerpo."""
    if not entorno.get("CONTENT_TYPE", "").lower().startswith("multipart/form-data"):
        return
    cuerpo = entorno["wsgi.input"]
    primera = cuerpo.readline(80)
    if frontera := _FRONTERA.fullmatch(primera):
        entorno["CONTENT_TYPE"] = f'multipart/form-data; boundary="{frontera[1].decode()}"'
    entorno["wsgi.input"] = io.BufferedReader(_Devuelto(primera, cuerpo))


class _Devuelto(io.RawIOBase):
    """Un cuerpo del que ya se ha leído el principio: se entrega otra vez y luego lo que falta."""

    def __init__(self, leido, resto):
        self.leido, self.resto = leido, resto

    def readable(self):
        return True

    def readinto(self, destino):
        trozo = self.leido[: len(destino)] if self.leido else self.resto.read(len(destino))
        self.leido = self.leido[len(trozo) :]
        destino[: len(trozo)] = trozo
        return len(trozo)


def registrar_en_segundo_plano(occ, secreto, es_nuevo, host, puerto, url_nube):
    """Nextcloud comprueba el panel al registrarlo: hay que hacerlo con el panel ya en marcha."""

    def registrar():
        for intento in range(_INTENTOS):
            time.sleep(3 + 60 * intento)
            if _registrar(occ, secreto, es_nuevo, host, puerto, url_nube):
                return

    threading.Thread(target=registrar, daemon=True).start()


def _registrar(occ, secreto, es_nuevo, host, puerto, url_nube):
    """Solo añade lo suyo: un «daemon» que no crea contenedores y la app. Con un secreto nuevo (primera vez o
    volumen perdido) se vuelve a registrar la app."""
    codigo, daemons = ejecutar(occ, "app_api:daemon:list")
    if codigo:
        log.warning("AppAPI: no pude registrar el panel: %s", daemons.strip())
        return False
    if f" {_ID} " not in daemons:
        ejecutar(occ, "app_api:daemon:register", _ID, "Nóminas", "manual-install", "http", host, url_nube)
    _, apps = ejecutar(occ, "app_api:app:list")
    registrada = any(linea.split()[:1] == [_ID] for linea in apps.splitlines())
    if registrada and not es_nuevo:
        ejecutar(occ, "app_api:app:enable", _ID)
        log.info("AppAPI: el panel ya estaba registrado")
        return True
    if registrada:
        ejecutar(occ, "app_api:app:unregister", _ID, "--silent", "--force")
    datos = json.dumps(_ficha(secreto, puerto))
    codigo, salida = ejecutar(occ, "app_api:app:register", _ID, _ID, "--json-info", datos, "--wait-finish")
    log.info("AppAPI: registro → %s", (salida.strip().splitlines() or [codigo])[-1])
    return codigo == 0


def _ficha(secreto, puerto):
    ruta = {
        "url": "^/.*", "verb": "GET,POST", "access_level": "USER",
        "headers_to_exclude": [], "bruteforce_protection": [],
    }  # fmt: skip
    return {
        "id": _ID, "name": "Gestión de nóminas", "daemon_config_name": _ID, "version": "1.0.0",
        "secret": secreto, "port": puerto, "routes": [ruta],
    }  # fmt: skip
