"""Un Nextcloud de mentira, en memoria: responde a las mismas peticiones que hace el programa."""

import json
import re
import zlib
from datetime import UTC, datetime
from email.utils import format_datetime
from urllib.parse import unquote, urlsplit
from xml.sax.saxutils import escape

URL = "http://tu-nube"
_DAV = "/remote.php/dav/files/gestion-nominas/"
_VIEJO = datetime(2026, 1, 1, tzinfo=UTC)
_CAMBIOS_DE_CUENTAS = 50  # los que admite Nextcloud en diez minutos


class Respuesta:
    def __init__(self, codigo, contenido=b""):
        self.status_code = codigo
        self.content = contenido

    @property
    def text(self):
        return self.content.decode("utf-8", "replace")

    def json(self):
        return json.loads(self.content)

    def iter_content(self, _trozo):
        yield self.content

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass


class NubeFalsa:
    def __init__(self):
        self.archivos = {}  # ruta → contenido
        self.carpetas = {""}
        self.usuarios = {}  # uid → {displayname, password, enabled, groups}
        self.compartidos = {}  # id → {path, share_with, share_type, permissions}
        self.fallar = lambda metodo, ruta: False  # para simular que la nube falla al hacer algo
        self.caida = False  # y que no responde a nada
        self.fechas = {}  # ruta → cuándo se cambió; si no, hace tiempo
        self.peticiones = 0
        self.cambios_de_cuentas = 0

    # ------------------------------------------------ lo que usan las pruebas
    def poner(self, ruta, contenido):
        partes = ruta.split("/")
        for i in range(1, len(partes)):
            self.carpetas.add("/".join(partes[:i]))
        self.archivos[ruta] = contenido if isinstance(contenido, bytes) else contenido.encode()

    def en(self, carpeta):
        """Las rutas de los archivos de una carpeta, sin el nombre de esta."""
        return sorted(r.removeprefix(f"{carpeta}/") for r in self.archivos if r.startswith(f"{carpeta}/"))

    def leer(self, ruta):
        return self.archivos[ruta].decode("utf-8")

    def anadir_trabajador(self, doc, nombre, password="x"):
        self.usuarios[doc] = {"displayname": nombre, "password": password, "enabled": True, "groups": ["trabajadores"]}

    # ------------------------------------------------ lo que hace de Nextcloud
    def pedir(self, _sesion, metodo, url, data=None, params=None, headers=None, **_):
        self.peticiones += 1
        ruta = unquote(urlsplit(url).path)
        if self.caida or self.fallar(metodo, ruta):
            return Respuesta(503)
        if ruta == "/status.php":
            return Respuesta(200, b'{"installed": true, "maintenance": false}')
        if ruta.startswith(_DAV):
            return self._webdav(metodo, ruta.removeprefix(_DAV).strip("/"), data, headers or {})
        if metodo == "PUT" and re.fullmatch(r"/ocs/v1\.php/cloud/users/[^/]+", ruta):
            self.cambios_de_cuentas += 1
            if self.cambios_de_cuentas > _CAMBIOS_DE_CUENTAS:
                return Respuesta(429)
        codigo, datos = self._ocs(metodo, ruta.removeprefix("/ocs/v1.php/"), data or {}, params or {})
        return Respuesta(200, json.dumps({"ocs": {"meta": {"statuscode": codigo}, "data": datos}}).encode())

    def _webdav(self, metodo, ruta, data, headers):
        es_carpeta, existe = ruta in self.carpetas, ruta in self.carpetas or ruta in self.archivos
        if metodo == "MKCOL":
            if existe:
                return Respuesta(405)
            if ruta.rpartition("/")[0] not in self.carpetas:
                return Respuesta(409)
            self.carpetas.add(ruta)
            return Respuesta(201)
        if metodo == "PUT":
            if ruta.rpartition("/")[0] not in self.carpetas:
                return Respuesta(409)
            self.archivos[ruta] = data if isinstance(data, bytes) else data.read()
            return Respuesta(204 if existe else 201)
        if not existe:
            return Respuesta(404)
        if metodo == "GET":
            return Respuesta(200, self.archivos[ruta])
        if metodo == "PROPFIND":
            return Respuesta(207, self._propiedades(ruta, es_carpeta and headers.get("Depth") == "1"))
        if metodo == "DELETE":
            self._quitar(ruta)
            return Respuesta(204)
        destino = unquote(urlsplit(headers["Destination"]).path).removeprefix(_DAV).strip("/")
        if destino in self.archivos or destino in self.carpetas:
            return Respuesta(412)
        return self._llevar(metodo, ruta, destino)

    def _llevar(self, metodo, ruta, destino):
        def nueva(r):
            return destino + r.removeprefix(ruta)

        dentro = [r for r in self.archivos if r == ruta or r.startswith(f"{ruta}/")]
        subcarpetas = [c for c in self.carpetas if c == ruta or c.startswith(f"{ruta}/")]
        self.archivos |= {nueva(r): self.archivos[r] for r in dentro}
        self.carpetas |= {nueva(c) for c in subcarpetas}
        if metodo == "MOVE":
            for c in self.compartidos.values():
                if c["path"] == f"/{ruta}":
                    c["path"] = f"/{destino}"
            self._quitar(ruta)
        return Respuesta(201)

    def _quitar(self, ruta):
        self.archivos = {r: d for r, d in self.archivos.items() if r != ruta and not r.startswith(f"{ruta}/")}
        self.carpetas = {c for c in self.carpetas if c != ruta and not c.startswith(f"{ruta}/")}
        self.compartidos = {
            i: c
            for i, c in self.compartidos.items()
            if c["path"] != f"/{ruta}" and not c["path"].startswith(f"/{ruta}/")
        }

    def _propiedades(self, ruta, con_hijos):
        rutas = [ruta]
        if con_hijos:
            rutas += [r for r in (*self.carpetas, *self.archivos) if r and r.rpartition("/")[0] == ruta and r != ruta]
        respuestas = "".join(
            f"<d:response><d:href>{escape(_DAV + r)}</d:href><d:propstat><d:prop>"
            f"<d:getlastmodified>{format_datetime(self.fechas.get(r, _VIEJO))}</d:getlastmodified>"
            f"<d:getcontentlength>{len(self.archivos.get(r, ''))}</d:getcontentlength>"
            f"<d:getetag>{self._version(r)}</d:getetag>"
            f"<d:resourcetype>{'<d:collection/>' if r in self.carpetas else ''}</d:resourcetype>"
            "</d:prop></d:propstat></d:response>"
            for r in rutas
        )
        return f'<d:multistatus xmlns:d="DAV:">{respuestas}</d:multistatus>'.encode()

    def _version(self, ruta):
        """Como en Nextcloud, la de una carpeta cambia con cualquier cosa de dentro."""
        dentro = sorted((r, d) for r, d in self.archivos.items() if r == ruta or r.startswith(f"{ruta}/"))
        return zlib.crc32(repr((dentro, sorted(c for c in self.carpetas if c.startswith(f"{ruta}/")))).encode())

    def _ocs(self, metodo, ruta, data, params):
        if ruta == "cloud/users":
            if data["userid"] in self.usuarios:
                return 102, None
            self.usuarios[data["userid"]] = {
                "displayname": data["displayName"],
                "password": data["password"],
                "enabled": True,
                "groups": [data["groups[]"]],
                "quota": data["quota"],
            }
            return 100, {"id": data["userid"]}
        if ruta == "cloud/groups" or re.fullmatch(r"cloud/groups/[^/]+", ruta):
            return 100, None
        if ruta.startswith("cloud/groups/"):
            grupo = ruta.split("/")[2]
            return 100, {"users": {u: d for u, d in self.usuarios.items() if grupo in d["groups"]}}
        if ruta.startswith("cloud/users/"):
            return self._usuario(metodo, *ruta.split("/")[2:], data=data)
        return self._compartir(metodo, ruta, data, params)

    def _usuario(self, metodo, uid, accion="", *, data):
        if uid not in self.usuarios:
            return 404, None
        usuario = self.usuarios[uid]
        if metodo == "DELETE":
            del self.usuarios[uid]
        elif accion == "groups":
            return 100, {"groups": usuario["groups"]}
        elif accion in ("enable", "disable"):
            usuario["enabled"] = accion == "enable"
        elif metodo == "PUT":
            usuario[data["key"]] = data["value"]
        return 100, usuario

    def _compartir(self, metodo, ruta, data, params):
        identificador = ruta.rpartition("/")[2]
        if metodo == "GET":
            pedida = params.get("path")
            return 100, [{"id": i, **c} for i, c in self.compartidos.items() if pedida in (None, c["path"])]
        if metodo == "POST":
            nuevo = str(len(self.compartidos) + 1 + self.peticiones)
            self.compartidos[nuevo] = {
                "path": data["path"],
                "share_with": data["shareWith"],
                "share_type": data["shareType"],
                "permissions": data["permissions"],
            }
        elif metodo == "PUT":
            self.compartidos[identificador]["permissions"] = data["permissions"]
        else:
            del self.compartidos[identificador]
        return 100, None
