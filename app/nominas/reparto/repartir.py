"""Una vuelta completa del reparto."""

import logging
import shutil
import tempfile
from pathlib import Path

from .. import listas
from ..avance import marcha, recorrer
from ..lectura.archivo import EXTENSIONES
from ..lectura.nominas import clasificar
from ..lectura.procesos import leer_varios
from ..nube import ErrorNextcloud
from . import accesos, actividad, altas, entrada, pendientes
from .apartar import apartar_paginas, mover_a_revisar
from .aviso import Aviso
from .carpetas import CON_ERROR, OTROS_FORMATOS, REVISAR
from .documentos import guardar_documento
from .fallos import Fallos
from .informe import Informe
from .nominas import Guardador
from .registro import Registro
from .reintentar import reintentar
from .turno import turno

_MAXIMO = 500 * 1024 * 1024

log = logging.getLogger(__name__)


def repartir(g):
    """Reparte lo que haya. Devuelve el Informe, o None si no había nada."""
    with turno():
        g.nc.olvidar_carpetas()  # el otro proceso puede haberlas cambiado
        reintentar(g, g.nc.trabajadores())
        archivos = entrada.recoger(g)
        return _repartir(g, archivos) if archivos else None


def ordenar(g):
    """Tras repartir, desde aquí o desde el panel: fuera las carpetas vacías y al día la lista de lo pendiente."""
    with turno():
        entrada.borrar_carpetas_vacias(g)
        pendientes.actualizar(g, g.nc.trabajadores())


def _repartir(g, archivos):
    informe, aviso = Informe([a.nombre for a in archivos]), Aviso(g, len(archivos))
    try:
        with Registro() as registro, Fallos(g, informe) as fallos, marcha("Procesando archivos") as marcar:
            reparto = _Reparto(g, registro, informe, fallos)
            marcar(0, len(archivos))
            for leidos, _ in enumerate(reparto.hacer(archivos), 1):
                aviso.uno_mas()
                marcar(leidos, len(archivos))
            informe.sin_nomina = reparto.guardador.sin_nomina()
    finally:  # también si la nube se cae a medias: lo ya repartido tiene que constar
        aviso.quitar()
        informe.guardar(g)
        if informe.apartados:
            actividad.anotar(actividad.REVISAR, g.ruta(REVISAR), detalle=f"{len(informe.apartados)} sin subir")
    log.info("reparto: %s", ", ".join(f"{n} {que}" for n, que in informe.resumen))
    return informe


class _Reparto:
    """Cada archivo se hace de principio a fin antes de empezar el siguiente: si uno falla o se va la luz, los demás
    ya están en su sitio."""

    def __init__(self, g, registro, informe, fallos):
        self.g, self.registro, self.informe, self.fallos = g, registro, informe, fallos
        self.trabajadores = g.nc.trabajadores()
        self.guardador = Guardador(g, self.trabajadores, registro, informe)

    def hacer(self, archivos):
        """Va devolviendo cada archivo terminado. Se bajan según se van leyendo, para no llenar el disco."""
        with tempfile.TemporaryDirectory() as tmp:
            bajados = {}
            for original, lectura in leer_varios(self._bajar(archivos, Path(tmp), bajados)):
                archivo = bajados.pop(original)
                archivo.lectura = lectura
                with self.fallos.de(archivo):
                    self._uno(archivo)
                    entrada.archivar(self.g, archivo)
                archivo.lectura = None  # puede ocupar mucha memoria
                shutil.rmtree(original.parent)
                yield archivo

    def _bajar(self, archivos, carpeta, bajados):
        for i, archivo in enumerate(archivos):
            with self.fallos.de(archivo):
                if self._se_lee(archivo):
                    entrada.bajar(self.g, archivo, carpeta / str(i))
                    bajados[archivo.original] = archivo
            if archivo.original:
                yield archivo.original

    def _se_lee(self, archivo):
        """Si no, lo deja ya resuelto: es una lista de trabajadores o hay que revisarlo."""
        carpeta, motivo = OTROS_FORMATOS, "no es un PDF, ni un Word, ni una foto"
        if self.fallos.tumba_el_programa(archivo):
            carpeta, motivo = CON_ERROR, "ha parado el programa varias veces"
        elif archivo.tamano > _MAXIMO:
            carpeta, motivo = CON_ERROR, f"pesa más de {_MAXIMO // 1024**2} MB: divídelo y vuelve a soltarlo"
        elif archivo.extension in EXTENSIONES:
            return True
        elif archivo.extension in listas.EXTENSIONES:
            try:
                altas.alta_de_archivo(self.g, archivo)
                self.trabajadores.update(self.g.nc.trabajadores())
                return False
            except listas.ErrorLista as e:
                motivo = f"no se puede leer como lista de trabajadores: {e}"
        mover_a_revisar(self.g, archivo, carpeta, motivo, self.informe)
        return False

    def _uno(self, archivo):
        if not archivo.es_nomina:
            guardar_documento(self.g, archivo, self.trabajadores, self.registro, self.informe)
            return
        nominas, dudosas = clasificar(archivo, self.trabajadores)
        if self.g.alta_automatica and altas.altas_automaticas(self.g, dudosas, self.trabajadores, self.informe):
            nominas, dudosas = clasificar(archivo, self.trabajadores)
        dudosas += filter(None, map(self.guardador.guardar, recorrer(nominas, "Guardando nóminas")))
        apartar_paginas(self.g, dudosas, self.trabajadores, self.informe)


def repasar(g):
    """Cada hora: que estén las carpetas, que cada trabajador tenga la suya y que lo apartado se reintente."""
    g.preparar()
    g.nc.olvidar_carpetas()
    arregladas = 0
    trabajadores = g.nc.trabajadores()
    accesos.retirar_protegidas(g, trabajadores)
    for ficha in trabajadores.values():
        if ficha["activo"]:
            try:
                arregladas += g.nc.compartir_con_trabajador(ficha["uid"])
            except ErrorNextcloud as e:
                log.warning("repaso de %s: %s", ficha["documento"], e)
    with turno():
        devueltos = reintentar(g, trabajadores, con_altas=True)
    if arregladas or devueltos:
        log.info("repaso: %d carpetas vueltas a compartir, %d archivos reintentados", arregladas, devueltos)
