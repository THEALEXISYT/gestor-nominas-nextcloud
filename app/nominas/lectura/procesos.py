"""Leer muchos archivos: varios a la vez y cada uno en un proceso aparte, para que uno malo no afecte a los demás."""

import logging
import multiprocessing
import os
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from itertools import islice

from ..log import preparar_log
from . import ErrorLectura
from .archivo import leer

A_LA_VEZ = int(os.environ.get("NOMINAS_OCR_ARCHIVOS", "3"))
_EN_COLA = 2 * A_LA_VEZ  # para que ningún proceso se quede esperando

log = logging.getLogger(__name__)


def leer_varios(rutas, con_ocr=True):
    """Va devolviendo (ruta, Lectura o ErrorLectura), en el mismo orden. A «rutas» le pide las siguientes según hay
    sitio: puede ir bajándolas de la nube sobre la marcha."""
    rutas, cola, procesos = iter(rutas), deque(), _procesos(A_LA_VEZ)
    try:
        while True:
            for ruta in islice(rutas, _EN_COLA - len(cola)):
                cola.append((ruta, procesos.submit(_leer_o_error, ruta, con_ocr)))
            if not cola:
                return
            ruta, tarea = cola.popleft()
            try:
                yield ruta, tarea.result()
            except BrokenProcessPool:  # uno ha tumbado su proceso, y con él los demás: se ve cuál es leyéndolos solos
                procesos = _procesos(A_LA_VEZ)
                yield ruta, _leer_solo(ruta, con_ocr)
                while cola:
                    ruta, _ = cola.popleft()
                    yield ruta, _leer_solo(ruta, con_ocr)
    finally:  # si quien los pide lo deja a medias, no se sigue leyendo para nada
        procesos.shutdown(cancel_futures=True)


def _procesos(cuantos):
    return ProcessPoolExecutor(cuantos, mp_context=multiprocessing.get_context("spawn"), initializer=preparar_log)


def _leer_solo(ruta, con_ocr):
    try:
        with _procesos(1) as procesos:
            return procesos.submit(_leer_o_error, ruta, con_ocr).result()
    except BrokenProcessPool:
        log.error("%s tumba el proceso que lo lee", ruta.name)
        return ErrorLectura("no se ha podido leer")


def _leer_o_error(ruta, con_ocr):
    try:
        return leer(ruta, con_ocr)
    except ErrorLectura as e:
        log.warning("%s: %s (%r)", ruta.name, e, e.__cause__)
        return e
    except Exception:  # lo que viene de fuera puede ser cualquier cosa: uno raro no para a los demás
        log.exception("no se ha podido leer %s", ruta.name)
        return ErrorLectura("no se ha podido leer")
