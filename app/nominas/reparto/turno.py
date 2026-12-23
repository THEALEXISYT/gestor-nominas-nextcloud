"""El panel y el reparto automático son dos procesos: aquí se ponen de acuerdo para no pisarse."""

import fcntl
import threading
from contextlib import contextmanager

from ..config import SALIDA

_mios = threading.local()


class Ocupado(Exception):
    """Se están repartiendo archivos ahora mismo."""


def turno(esperar=True):
    """Para repartir o cambiar de sitio las carpetas de los trabajadores. Sin «esperar», lanza Ocupado."""
    return _cerrojo(".nominas.lock", esperar)


def turno_de_cuentas():
    """Para crear una cuenta o cambiarle la contraseña, que es un momento. Dos clics seguidos dejarían una hoja con la
    contraseña de uno y la cuenta con la del otro. Se puede pedir teniendo el otro turno, pero no al revés."""
    return _cerrojo(".cuentas.lock", esperar=True)


def turno_del_historial():
    """Para escribir el historial, que lo hacen los dos procesos."""
    return _cerrojo(".historial.lock", esperar=True)


@contextmanager
def _cerrojo(nombre, esperar):
    """Se puede anidar: quien ya lo tiene no se espera a sí mismo."""
    if getattr(_mios, nombre, False):
        yield
        return
    SALIDA.mkdir(exist_ok=True)
    with open(SALIDA / nombre, "w") as cerrojo:
        try:
            fcntl.flock(cerrojo, fcntl.LOCK_EX | (0 if esperar else fcntl.LOCK_NB))
        except BlockingIOError as e:
            raise Ocupado from e
        setattr(_mios, nombre, True)
        try:
            yield
        finally:
            setattr(_mios, nombre, False)
