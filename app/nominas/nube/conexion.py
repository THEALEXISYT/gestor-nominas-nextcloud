"""Las peticiones a Nextcloud, con dos cuentas:
- admin: crea usuarios y consulta grupos (API OCS);
- servicio: dueña de las nóminas; las guarda (WebDAV) y las comparte."""

from http.cookiejar import DefaultCookiePolicy
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

# Un tropiezo de la nube no para el reparto: se repite lo que da igual hacer dos veces (ni POST ni MOVE)
_REINTENTOS = Retry(
    total=3,
    backoff_factor=0.3,
    status_forcelist=(500, 502, 503, 504),
    allowed_methods=("GET", "PROPFIND", "MKCOL", "PUT", "DELETE"),
    raise_on_status=False,
    respect_retry_after_header=False,
)
_SIN_COOKIES = DefaultCookiePolicy(allowed_domains=[])


class _Cookies(DefaultCookiePolicy):
    """La nube las marca «solo https», pero dentro del servidor se le habla por http y no se devolverían."""

    def set_ok(self, cookie, request):
        cookie.secure = False
        return super().set_ok(cookie, request)


class ErrorNextcloud(Exception):
    """La nube no ha podido hacer lo que se le ha pedido."""


class Conexion:
    def __init__(self, cfg):
        s = cfg["nextcloud"]
        self.url = s["url"].rstrip("/")
        self.admin = (s["admin_usuario"], s["admin_password"])
        self.servicio = (s["cuenta_servicio"], s["cuenta_servicio_password"])
        self.verificar_tls = s.getboolean("verificar_certificado", True)
        self._sesiones = {}

    def _sesion(self, cuenta, metodo):
        """Si la nube recuerda la sesión no comprueba la contraseña en cada petición, que le cuesta veinte veces más
        que lo que se le pide. Para tocar usuarios no puede ser: a la media hora pediría confirmarla."""
        recordada = cuenta == self.servicio or metodo == "GET"
        if (cuenta, recordada) not in self._sesiones:
            s = requests.Session()
            s.auth = cuenta
            s.verify = self.verificar_tls
            s.headers.update({"OCS-APIRequest": "true", "Accept": "application/json"})
            s.cookies.set_policy(_Cookies() if recordada else _SIN_COOKIES)
            for protocolo in ("http://", "https://"):
                s.mount(protocolo, HTTPAdapter(max_retries=_REINTENTOS))
            self._sesiones[cuenta, recordada] = s
        return self._sesiones[cuenta, recordada]

    def responde(self):
        """Si la nube está en marcha: distingue un archivo que da problemas de una nube caída o en mantenimiento."""
        try:
            r = self._pedir(self.servicio, "GET", f"{self.url}/status.php", timeout=15)
            return r.status_code == 200 and not r.json().get("maintenance")
        except (ErrorNextcloud, ValueError):
            return False

    def _pedir(self, cuenta, metodo, url, **opciones):
        try:
            return self._sesion(cuenta, metodo).request(metodo, url, **opciones)
        except requests.RequestException as e:
            raise ErrorNextcloud(f"La nube no responde: {e}") from e

    def _ocs(self, metodo, ruta, cuenta, datos=None, params=None, aceptar=(100, 200)):
        """Devuelve (código, datos). Lanza ErrorNextcloud si el código no es de los aceptados."""
        url = f"{self.url}/ocs/v1.php/{ruta}"
        r = self._pedir(cuenta, metodo, url, data=datos, params=params, timeout=60)
        if r.status_code == 401:
            raise ErrorNextcloud(f"Usuario o contraseña incorrectos para '{cuenta[0]}'")
        if r.status_code == 429:
            raise ErrorNextcloud(
                "Nextcloud pide esperar: se han hecho muchos cambios seguidos. Vuelve a intentarlo en diez minutos."
            )
        try:
            respuesta = r.json()["ocs"]
            codigo, mensaje = respuesta["meta"]["statuscode"], respuesta["meta"].get("message")
        except (ValueError, KeyError) as e:
            raise ErrorNextcloud(f"Respuesta inesperada ({r.status_code}) en {ruta}: {r.text[:200]}") from e
        if codigo not in aceptar:
            raise ErrorNextcloud(f"{ruta}: {codigo} {mensaje}")
        return codigo, respuesta["data"]

    def _dav(self, ruta):
        partes = [quote(p) for p in ruta.split("/") if p]
        return f"{self.url}/remote.php/dav/files/{quote(self.servicio[0])}/" + "/".join(partes)

    def _webdav(self, metodo, ruta, espera=60, **opciones):
        return self._pedir(self.servicio, metodo, self._dav(ruta), timeout=espera, **opciones)
