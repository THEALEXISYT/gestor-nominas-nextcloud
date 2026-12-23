"""Topes al abrir lo que llega de fuera: un archivo de pocos KB hecho a mala idea puede llenar la memoria o tardar
horas."""

import resource
import signal
import sys
from contextlib import contextmanager

from . import ErrorLectura

_SEGUNDOS = 60
_MEMORIA = 1536 * 1024 * 1024


class _Excedido(BaseException):
    """No es una Exception: pypdf se traga las que no entiende y seguiría adelante."""


@contextmanager
def limites():
    """Solo sirve en el hilo principal de un proceso: por eso cada archivo se lee en uno aparte (ver procesos.py)."""

    def parar(*_):
        raise _Excedido

    antes, memoria = signal.signal(signal.SIGALRM, parar), resource.getrlimit(resource.RLIMIT_AS)
    signal.alarm(_SEGUNDOS)
    _limitar_memoria(_MEMORIA, memoria[1])
    try:
        yield
    except (_Excedido, MemoryError) as e:
        raise ErrorLectura("pesa demasiado para poder leerlo") from e
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, antes)
        _limitar_memoria(*memoria)


def _limitar_memoria(blando, duro):
    if sys.platform == "linux":  # en un Mac no se puede
        resource.setrlimit(resource.RLIMIT_AS, (blando, duro))
