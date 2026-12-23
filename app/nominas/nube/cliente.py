"""Las carpetas de los trabajadores: «Trabajadores/Nombre Apellidos (DOCUMENTO)», cada una compartida con
su dueño en solo lectura. El documento va en el nombre porque hay personas que se llaman igual."""

import re
import threading

from .compartidos import SOLO_LEER, Compartidos
from .conexion import ErrorNextcloud
from .usuarios import Usuarios


def nombre_carpeta(nombre, doc):
    limpio = " ".join(re.sub(r'[\\/:*?"<>|()]', " ", nombre or "").split())
    return f"{limpio or doc} ({doc})"


def documento_de_carpeta(nombre):
    """«Ana López (12345678Z)» → «12345678Z»; None si no acaba en un documento."""
    m = re.search(r"\(([^()]+)\)\s*$", nombre)
    return m[1].upper() if m else None


class _Vistas(threading.local):
    """Lo ya mirado en la nube. Cada hilo lleva lo suyo: quien navega por el panel no le borra la memoria al
    reparto que va en segundo plano, que si no volvería a leer todas las carpetas por cada persona."""

    carpetas = None  # documento → nombre de su carpeta
    compartidas = None  # {(carpeta, usuario)}


class Nextcloud(Compartidos, Usuarios):
    def __init__(self, cfg):
        super().__init__(cfg)
        self.raiz = cfg["nextcloud"].get("carpeta_raiz", "Trabajadores").strip("/")
        self._vistas = _Vistas()

    def carpeta_trabajador(self, uid):
        clave, carpetas = uid.upper(), self._vistas.carpetas
        if carpetas is None:
            carpetas = self._vistas.carpetas = {
                documento_de_carpeta(e["nombre"]): e["nombre"] for e in self.listar(self.raiz) if e["carpeta"]
            }
        if clave not in carpetas:  # aún no la tiene: así se llamará
            carpetas[clave] = nombre_carpeta(self.nombre_visible(uid), uid)
        return f"{self.raiz}/{carpetas[clave]}"

    def olvidar_carpetas(self):
        """Tras mover o borrar carpetas, o por si las ha tocado otro: se vuelven a mirar."""
        self._vistas.carpetas = self._vistas.compartidas = None

    def compartir_con_trabajador(self, uid):
        """Su carpeta, en solo lectura. Devuelve True si no la tenía."""
        suya, compartidas = (self.carpeta_trabajador(uid), uid), self._vistas.compartidas
        if compartidas is None:
            compartidas = self._vistas.compartidas = self.solo_para_leer()
        if suya in compartidas:
            return False
        nueva = self.compartir(*suya, SOLO_LEER)
        compartidas.add(suya)
        return nueva

    def guardar_a_trabajador(self, uid, nombre, contenido, dentro=""):
        """Un archivo en su carpeta, que se crea y se comparte con él si hace falta. Devuelve la ruta."""
        carpeta = "/".join(filter(None, (self.carpeta_trabajador(uid), dentro)))
        ruta = self.guardar(carpeta, nombre, contenido)
        self.compartir_con_trabajador(uid)
        return ruta

    def renombrar_trabajador(self, uid, nombre):
        """Corrige el nombre en la cuenta y en la carpeta, que se vuelve a compartir para que él también la
        vea con el nombre nuevo."""
        self.cambiar_nombre(uid, nombre)
        self.olvidar_carpetas()
        actual, nueva = self.carpeta_trabajador(uid), f"{self.raiz}/{nombre_carpeta(nombre, uid)}"
        if actual == nueva or not self.existe(actual):
            return
        self.mover(actual, nueva)
        self.olvidar_carpetas()
        self.dejar_de_compartir(nueva, uid)
        self.compartir_con_trabajador(uid)

    def cambiar_documento(self, ficha, nuevo, password):
        """Corrige el documento, que es el usuario. Nextcloud no deja renombrar usuarios: se crea el bueno, se
        le pasan sus archivos y se borra el viejo. Si el bueno ya era de un trabajador, se juntan en él.
        Devuelve True si se han juntado."""
        origen = self.carpeta_trabajador(ficha["uid"])
        juntar = nuevo in self.trabajadores()
        if juntar:
            destino = self.carpeta_trabajador(nuevo)
        else:
            if self.existe_usuario(nuevo):
                raise ErrorNextcloud(f"Ya hay una cuenta de Nextcloud «{nuevo}» que no es de un trabajador.")
            self.crear_usuario(nuevo, password, ficha["nombre"])
            destino = f"{self.raiz}/{nombre_carpeta(ficha['nombre'], nuevo)}"
        self.pasar_archivos(origen, destino)
        self.olvidar_carpetas()
        self.compartir_con_trabajador(nuevo)
        if not juntar and not ficha["activo"]:
            self.activar_usuario(nuevo, False)
        self.borrar_usuario(ficha["uid"])
        return juntar

    def pasar_archivos(self, origen, destino):
        """Todo lo de una carpeta a otra, que puede existir ya; la de origen desaparece."""
        if not self.existe(origen):
            return
        if not self.existe(destino):
            self.mover(origen, destino)
            return
        for f in self.archivos_bajo(origen):
            self.mover(f["ruta"], destino + f["ruta"].removeprefix(origen))
        self.borrar(origen)
