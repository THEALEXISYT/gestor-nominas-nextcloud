"""Archivos y carpetas de la cuenta de servicio (WebDAV)."""

import itertools
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import PurePosixPath
from urllib.parse import unquote

from .conexion import Conexion, ErrorNextcloud

_DAV = {"d": "DAV:"}
_TRANSFERENCIA = 300  # segundos para subir o bajar un archivo
_TROZO = 1024 * 1024
_NOMBRE, _EXTENSION = 200, 10  # bytes de un nombre, y letras de su extensión


class Archivos(Conexion):
    def mirar(self, ruta):
        """{nombre, ruta, carpeta, modificado, tamano, version}, o None si no existe. Solo es que no si la nube lo
        confirma: un fallo pasajero no puede acabar pisando un archivo."""
        r = self._webdav("PROPFIND", ruta, headers={"Depth": "0"})
        if r.status_code == 404:
            return None
        return self._entradas(ruta, r)[0]

    def existe(self, ruta):
        return self.mirar(ruta) is not None

    def listar(self, ruta):
        """Lo que hay en una carpeta, como en «mirar», por orden alfabético."""
        r = self._webdav("PROPFIND", ruta, headers={"Depth": "1"})
        if r.status_code == 404:
            return []
        dentro = (e for e in self._entradas(ruta, r) if e["ruta"] != ruta.strip("/"))
        return sorted(dentro, key=lambda e: e["nombre"].lower())

    def _entradas(self, ruta, r):
        if r.status_code != 207:
            raise ErrorNextcloud(f"No pude mirar {ruta}: {r.status_code}")
        return [self._entrada(x) for x in ET.fromstring(r.content).findall("d:response", _DAV)]  # noqa: S314 (es de nuestra nube)

    def _entrada(self, respuesta):
        href = unquote(respuesta.find("d:href", _DAV).text)
        ruta = href.split(f"/remote.php/dav/files/{self.servicio[0]}/", 1)[-1].strip("/")
        propiedades = respuesta.find("d:propstat/d:prop", _DAV)
        fecha = propiedades.findtext("d:getlastmodified", default="", namespaces=_DAV)
        return {
            "nombre": ruta.rsplit("/", 1)[-1],
            "ruta": ruta,
            "carpeta": propiedades.find("d:resourcetype/d:collection", _DAV) is not None,
            "modificado": parsedate_to_datetime(fecha) if fecha else None,
            "tamano": int(propiedades.findtext("d:getcontentlength", default="0", namespaces=_DAV)),
            "version": propiedades.findtext("d:getetag", default="", namespaces=_DAV),
        }

    def archivos_bajo(self, ruta):
        """Todos los archivos de una carpeta y de sus subcarpetas."""
        archivos = []
        for e in self.listar(ruta):
            archivos += self.archivos_bajo(e["ruta"]) if e["carpeta"] else [e]
        return archivos

    def crear_carpetas(self, ruta):
        """Lo normal es que ya esté o que solo falte la última: las de arriba se crean si hace falta."""
        r = self._webdav("MKCOL", ruta)
        if r.status_code == 409 and "/" in ruta:
            self.crear_carpetas(ruta.rpartition("/")[0])
            r = self._webdav("MKCOL", ruta)
        if r.status_code not in (201, 405):  # 405: ya existe
            raise ErrorNextcloud(f"No pude crear la carpeta {ruta}: {r.status_code}")

    def subir(self, ruta, contenido):
        """«contenido»: bytes o un archivo abierto. Si ya había algo, lo cambia."""
        r = self._webdav("PUT", ruta, espera=_TRANSFERENCIA, data=contenido)
        if r.status_code not in (201, 204):
            raise ErrorNextcloud(f"No pude subir {ruta}: {r.status_code} {r.text[:200]}")

    def guardar(self, carpeta, nombre, contenido):
        """Lo sube sin pisar nada: si ya hay otro que se llama igual, con (2), (3)…; si ya está ese mismo, no lo
        repite. Devuelve la ruta."""
        self.crear_carpetas(carpeta)
        for libre in _nombres(nombre):
            ruta = f"{carpeta}/{libre}"
            hay = self.mirar(ruta)
            if not hay:
                self.subir(ruta, contenido)
            if not hay or (hay["tamano"] == len(contenido) and self.bajar(ruta) == contenido):
                break
        return ruta

    def bajar(self, ruta):
        r = self._webdav("GET", ruta, espera=_TRANSFERENCIA)
        if r.status_code != 200:
            raise ErrorNextcloud(f"No pude descargar {ruta}: {r.status_code}")
        return r.content

    def bajar_a(self, ruta, destino):
        """Directo al disco: un archivo grande no ocupa memoria."""
        with self._webdav("GET", ruta, espera=_TRANSFERENCIA, stream=True) as r, open(destino, "wb") as archivo:
            if r.status_code != 200:
                raise ErrorNextcloud(f"No pude descargar {ruta}: {r.status_code}")
            for trozo in r.iter_content(_TROZO):
                archivo.write(trozo)

    def bajar_texto(self, ruta):
        """El texto de un archivo, o "" si no existe."""
        return self.bajar(ruta).decode("utf-8", "replace") if self.existe(ruta) else ""

    def nombre_libre(self, carpeta, nombre):
        """El mismo nombre o, si ya está cogido, con (2), (3)…"""
        return next(libre for libre in _nombres(nombre) if not self.existe(f"{carpeta}/{libre}"))

    def mover(self, origen, destino):
        """Mueve un archivo o carpeta sin pisar nada: si el destino ya existe, le añade (2), (3)… Devuelve la ruta."""
        carpeta, _, nombre = destino.rpartition("/")
        self.crear_carpetas(carpeta)
        ruta = f"{carpeta}/{self.nombre_libre(carpeta, nombre)}"
        r = self._webdav("MOVE", origen, headers={"Destination": self._dav(ruta), "Overwrite": "F"})
        if r.status_code not in (201, 204):
            raise ErrorNextcloud(f"No pude llevar {origen} a {ruta}: {r.status_code}")
        return ruta

    def borrar(self, ruta):
        """Va a la papelera de la cuenta de servicio."""
        r = self._webdav("DELETE", ruta)
        if r.status_code not in (204, 404):
            raise ErrorNextcloud(f"No pude borrar {ruta}: {r.status_code}")


def _nombres(nombre):
    """«a.pdf», «a (2).pdf», «a (3).pdf»… Los demasiado largos se recortan: la nube no los admite."""
    extension = PurePosixPath(nombre).suffix
    if len(extension) > _EXTENSION:
        extension = ""
    base = nombre.removesuffix(extension).encode()[:_NOMBRE].decode("utf-8", "ignore")
    yield base + extension
    for n in itertools.count(2):
        yield f"{base} ({n}){extension}"
