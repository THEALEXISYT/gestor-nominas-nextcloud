"""El aviso de que se están leyendo archivos: con muchos escaneos se tarda minutos y parece que no pasa nada."""

import logging
import time

from ..nube import ErrorNextcloud
from .carpetas import AVISO, INFORMES

_CADA = 10  # segundos; lo que tarda menos no lo necesita

log = logging.getLogger(__name__)


class Aviso:
    def __init__(self, g, total):
        self._g, self._total, self._hechos = g, total, 0
        self._ultimo, self._puesto = time.monotonic(), False

    def uno_mas(self):
        self._hechos += 1
        if time.monotonic() - self._ultimo > _CADA:
            self._ultimo, self._puesto = time.monotonic(), True
            self._intentar(self._g.escribir, self._texto())

    def quitar(self):
        if self._puesto:
            self._intentar(self._g.nc.borrar)

    def _texto(self):
        return (
            f"Hay {self._total} archivos y ya se han repartido {self._hechos}.\n\n"
            "Las fotos y los escaneos tardan más. No hace falta hacer nada: al terminar, este aviso\n"
            f"desaparece y el resultado queda en «{INFORMES}».\n"
        )

    def _intentar(self, que, *args):
        try:
            que(self._g.ruta(AVISO), *args)
        except ErrorNextcloud as e:
            log.warning("no se pudo poner o quitar el aviso: %s", e)
