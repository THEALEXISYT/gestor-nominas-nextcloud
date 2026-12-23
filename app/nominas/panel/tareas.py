"""Trabajos largos (repartir, alta de una lista) en segundo plano y de uno en uno.

El panel se usa a través de proxies que cortan las peticiones que tardan: la petición solo encarga el trabajo y el
navegador va preguntando. Si el panel se reinicia, lo ya subido lo reparte el proceso automático."""

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from ..avance import anotando
from ..nube import ErrorNextcloud
from ..reparto import actividad
from .caducos import Caducos

_cola = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tarea")
_tareas = Caducos(12 * 3600)

log = logging.getLogger(__name__)


class Tarea:
    def __init__(self, titulo, quien=actividad.AUTOMATICO):
        self.titulo = titulo
        self.quien = quien
        self.desde = datetime.now().isoformat(timespec="seconds")  # para enseñar lo que se va guardando
        self.terminada = False
        self.resultado = None  # adónde ir al terminar
        self.error = None
        self.avance = None  # (qué, hechos, total), si el trabajo se puede contar

    def anotar(self, que, hechos, total):
        self.avance = que, hechos, total

    def hacer(self, funcion, *args):
        actividad.firmar(self.quien)
        try:
            with anotando(self.anotar):
                self.resultado = funcion(*args)
        except Exception as e:  # el hilo no puede morir en silencio: se enseña y se anota
            log.exception("ha fallado «%s»", self.titulo)
            self.error = str(e) if isinstance(e, ErrorNextcloud) else "ha habido un error inesperado"
        finally:
            self.terminada = True


def encargar(usuario, titulo, funcion, *args):
    """Pone funcion(*args) en la cola. Devuelve el token para preguntar por ella."""
    tarea = Tarea(titulo, usuario)
    _cola.submit(tarea.hacer, funcion, *args)
    return _tareas.guardar(usuario, tarea)


def buscar(token, usuario):
    return _tareas.buscar(token, usuario)
