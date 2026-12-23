"""La nube y la carpeta «Gestion de nominas»: lo que usan todas las piezas del reparto."""

from pathlib import Path

from ..config import url_panel
from ..nube import GESTIONAR, Nextcloud
from . import carpetas
from .turno import turno

_TEXTOS = Path(__file__).parent.parent / "personalizar" / "textos"
_LEEME = {
    carpetas.SUBIR: "subir.md",
    carpetas.ACCESOS: "accesos.md",
    carpetas.INFORMES: "informes.md",
    carpetas.REVISAR: "revisar.md",
}


class Gestion:
    def __init__(self, cfg):
        self.cfg = cfg
        self.nc = Nextcloud(cfg)
        opciones = cfg["buzon"]
        self.raiz = opciones["carpeta"].strip("/")
        self.grupo = opciones["grupo_gestion"]
        self.nombre_grupo = opciones["grupo_nombre"]
        # Quien aparece en una nómina con DNI o NIE y no está dado de alta, se da de alta solo
        self.alta_automatica = opciones.getboolean("alta_automatica")

    def ruta(self, *partes):
        return "/".join((self.raiz, *partes))

    def es_gestor(self, uid):
        """Puede usar el panel quien esté en el grupo de gestión: lo decide quien administra la nube."""
        return self.grupo in self.nc.grupos_de(uid)

    def version(self):
        """Cambia en cuanto alguien toca algo de lo que se vigila, aunque sea en una subcarpeta."""
        vigiladas = (self.raiz, carpetas.ENTRADA)
        return {e["ruta"]: e["version"] for e in self.nc.listar("") if e["ruta"] in vigiladas}

    def escribir(self, ruta, texto):
        self.nc.subir(ruta, texto.encode())

    def escribir_si_cambia(self, ruta, texto):
        if self.nc.bajar_texto(ruta) != texto:
            self.escribir(ruta, texto)

    def preparar(self):
        """Deja puestas las carpetas y los permisos. Quien gestiona puede corregir o quitar lo que esté mal
        (lo borrado va a la papelera); cada trabajador solo ve lo suyo y sin tocar nada."""
        with turno():
            self.nc.crear_grupo(self.grupo, self.nombre_grupo)
            for carpeta, archivo in _LEEME.items():
                self.nc.crear_carpetas(self.ruta(carpeta))
                self.escribir_si_cambia(self.ruta(carpeta, carpetas.LEEME), (_TEXTOS / archivo).read_text("utf-8"))
            inicio = (_TEXTOS / "inicio.md").read_text("utf-8").replace("{panel}", url_panel(self.cfg))
            self.escribir_si_cambia(self.ruta(carpetas.LEEME), inicio)
            self.nc.borrar(self.ruta(carpetas.AVISO))  # por si se reinició a medias y se quedó puesto
            for carpeta in (carpetas.ENTRADA, carpetas.ORIGINALES):
                self.nc.crear_carpetas(carpeta)
            for carpeta in (self.raiz, self.nc.raiz):
                self.nc.compartir(carpeta, self.grupo, GESTIONAR, grupo=True)
