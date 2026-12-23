"""Lo que falla con un archivo no para a los demás: se reintenta en la siguiente vuelta y, a la tercera, se aparta."""

import logging
from contextlib import contextmanager

from ..almacen import guardar_json, leer_json
from ..config import SALIDA
from ..nube import ErrorNextcloud
from .apartar import mover_a_revisar
from .carpetas import CON_ERROR

_ARCHIVO = SALIDA / ".fallos.json"  # ruta → fallos seguidos
_INTENTOS = 3

log = logging.getLogger(__name__)


class Fallos:
    """Los de una vuelta. Al salir del «with» quedan apuntados."""

    def __init__(self, g, informe):
        self._g, self._informe = g, informe
        self._antes, self._ahora = leer_json(_ARCHIVO), {}

    def __enter__(self):
        return self

    def __exit__(self, error, *_):
        """Si la vuelta se ha quedado a medias, los de antes siguen contando."""
        guardar_json(_ARCHIVO, {**(self._antes if error else {}), **self._ahora})

    def tumba_el_programa(self, archivo):
        """Ha llegado al tope sin que diera tiempo a apartarlo."""
        return self._antes.get(archivo.ruta, 0) >= _INTENTOS

    @contextmanager
    def de(self, archivo):
        """Lo que se haga dentro es cosa de ese archivo. Si lo que falla es la nube entera, no es culpa suya: se deja
        todo como está para la siguiente vuelta."""
        veces = self._antes.get(archivo.ruta, 0) + 1
        guardar_json(_ARCHIVO, {**self._antes, **self._ahora, archivo.ruta: veces})  # antes, por si no lo cuenta
        try:
            yield
        except Exception as e:
            if not self._g.nc.responde():
                raise
            log.exception("ha fallado %s", archivo.nombre)
            self._anotar(archivo, veces, str(e) if isinstance(e, ErrorNextcloud) else "error inesperado")

    def _anotar(self, archivo, veces, error):
        if veces >= _INTENTOS:
            motivo = f"no se ha podido repartir tras {_INTENTOS} intentos ({error})"
            try:
                mover_a_revisar(self._g, archivo, CON_ERROR, motivo, self._informe)
                return
            except ErrorNextcloud as e:  # tampoco se deja mover: en la siguiente vuelta
                log.warning("no se pudo apartar %s: %s", archivo.nombre, e)
        self._ahora[archivo.ruta] = min(veces, _INTENTOS - 1)
        self._informe.fallidos.append(f"{archivo.nombre}: {error}. Se reintentará solo")
