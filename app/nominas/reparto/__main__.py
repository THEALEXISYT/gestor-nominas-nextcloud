"""El reparto automático: mira la carpeta cada pocos segundos y, una vez por hora, da un repaso general.

python -m nominas.reparto [--vigilar SEGUNDOS]"""

import argparse
import logging
import signal
import sys
import time

from ..config import cargar_config
from ..log import preparar_log
from .entrada import queda_algo
from .gestion import Gestion
from .repartir import ordenar, repartir, repasar

_REPASO = 3600


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--vigilar", type=int, metavar="SEGUNDOS", help="repetir cada tantos segundos")
    segundos = ap.parse_args().vigilar
    preparar_log()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # «docker stop»

    vigilante = Vigilante(Gestion(cargar_config()))
    while True:
        vigilante.vuelta()
        if not segundos:
            break
        time.sleep(segundos)


class Vigilante:
    def __init__(self, g):
        self._g = g
        self._preparado = False
        self._siguiente_repaso = 0
        self._sin_novedad = None  # cómo estaban las carpetas la última vez que no quedaba nada por hacer

    def vuelta(self):
        """Pase lo que pase no se para: apunta el error y lo intenta en la siguiente. Si nadie ha tocado nada, solo
        cuesta una petición."""
        try:
            if time.monotonic() >= self._siguiente_repaso:
                repasar(self._g)
                self._siguiente_repaso = time.monotonic() + _REPASO
                self._sin_novedad = None  # y una vuelta completa, aunque nadie haya tocado nada
            elif not self._preparado:
                self._g.preparar()
            self._preparado = True
            ahora = self._g.version()
            if ahora != self._sin_novedad:
                repartir(self._g)
                ordenar(self._g)
                self._sin_novedad = None if queda_algo(self._g) else ahora
        except Exception:
            logging.exception("ha fallado esta vuelta; se reintenta")
            self._preparado, self._sin_novedad = False, None  # por si lo que falla es que falta una carpeta


if __name__ == "__main__":
    main()
