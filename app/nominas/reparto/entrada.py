"""Lo que se ha soltado para repartir: en «Subir nominas aqui» o desde el panel."""

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import cached_property
from pathlib import Path

from ..identidad import buscar_documentos
from ..lectura import ErrorLectura
from ..lectura.archivo import WORD, Lectura
from ..lectura.tipos import es_pagina_de_nomina
from ..periodo import periodo_de_nombre
from .carpetas import ENTRADA, LEEME, ORIGINALES, SUBIR

_REPOSO = timedelta(seconds=20)  # un archivo recién cambiado puede estar todavía subiéndose
_REPOSO_CARPETA = timedelta(minutes=10)  # a una carpeta vacía le puede estar llegando algo grande
# Lo que dejan el Mac, Windows y Office al lado de los archivos de verdad
_BASURA = re.compile(r"\.DS_Store|\._.*|Thumbs\.db|desktop\.ini|~\$.*|\.~lock\..*", re.IGNORECASE)


@dataclass
class Archivo:
    nombre: str
    ruta: str
    tamano: int
    carpetas: tuple[str, ...] = ()  # las subcarpetas en las que venía
    original: Path | None = None  # copia local, tal como llegó
    lectura: Lectura | ErrorLectura | None = None
    periodo: tuple[int, int] | None = None  # el de su primera nómina

    @property
    def base(self):
        return Path(self.nombre).stem

    @property
    def extension(self):
        return Path(self.nombre).suffix.lower()

    @property
    def pista(self):
        """El mes que dice su carpeta o su nombre, por si la nómina no lo pone. Antes la carpeta: se pone a mano."""
        nombres = (*reversed(self.carpetas), self.nombre)
        return next((p for p in map(periodo_de_nombre, nombres) if p), None)

    @property
    def etiqueta(self):
        return "Paga extra" if any("extra" in n.lower() for n in (*self.carpetas, self.nombre)) else ""

    @property
    def ilegible(self):
        return isinstance(self.lectura, ErrorLectura)

    @cached_property
    def es_nomina(self):
        if self.ilegible or self.extension in WORD:
            return False
        return any(map(es_pagina_de_nomina, self.lectura.paginas))

    def dueno_de_su_carpeta(self, trabajadores):
        """Si viene en una carpeta con el documento de un trabajador, es suyo: así se arregla a mano."""
        for carpeta in reversed(self.carpetas):
            for doc in buscar_documentos(carpeta, trabajadores.keys()) & trabajadores.keys():
                return doc
        return None


def recoger(g):
    """Todo lo que haya, en cualquier orden y en cualquier carpeta. Lo del panel ya está subido entero; en la
    carpeta de la nube se espera a que termine de subirse."""
    return [a for a, listo in _recorrer(g) if listo]


def queda_algo(g):
    return any(_recorrer(g))


def _recorrer(g):
    """[(Archivo, si ya se puede repartir)]"""
    yield from _en_carpeta(g.nc, ENTRADA)
    yield from _en_carpeta(g.nc, g.ruta(SUBIR), esperar=True)


def _en_carpeta(nc, ruta, esperar=False, carpetas=()):
    for e in nc.listar(ruta):
        if e["carpeta"]:
            yield from _en_carpeta(nc, e["ruta"], esperar, (*carpetas, e["nombre"]))
        elif _BASURA.fullmatch(e["nombre"]):
            nc.borrar(e["ruta"])
        elif carpetas or e["nombre"] != LEEME:
            yield Archivo(e["nombre"], e["ruta"], e["tamano"], carpetas), not esperar or _en_reposo(e, _REPOSO)


def _en_reposo(e, cuanto):
    """La fecha puede ser del futuro: es la que tenía en el ordenador de quien lo subió."""
    return e["modificado"] is None or abs(datetime.now(UTC) - e["modificado"]) > cuanto


def bajar(g, archivo, carpeta):
    carpeta.mkdir()  # cada uno en la suya: puede haber dos que se llamen igual
    local = carpeta / archivo.nombre[-100:]
    g.nc.bajar_a(archivo.ruta, local)
    archivo.original = local


def archivar(g, archivo):
    """Ya repartido, tal como llegó, a «Nominas originales»."""
    periodo = archivo.pista or archivo.periodo
    if not archivo.es_nomina:
        carpeta = "Documentos"
    elif periodo:
        carpeta = f"{periodo[0]}-{periodo[1]:02d}"
    else:
        carpeta = "sin fecha"
    g.nc.mover(archivo.ruta, f"{ORIGINALES}/{carpeta}/{archivo.nombre}")


def borrar_carpetas_vacias(g):
    for origen in (ENTRADA, g.ruta(SUBIR)):
        for e in g.nc.listar(origen):
            if e["carpeta"]:
                _borrar_si_vacia(g.nc, e, timedelta() if origen == ENTRADA else _REPOSO_CARPETA)


def _borrar_si_vacia(nc, carpeta, reposo):
    quedan = [e for e in nc.listar(carpeta["ruta"]) if not (e["carpeta"] and _borrar_si_vacia(nc, e, reposo))]
    if quedan or not _en_reposo(carpeta, reposo):
        return False
    nc.borrar(carpeta["ruta"])
    return True
