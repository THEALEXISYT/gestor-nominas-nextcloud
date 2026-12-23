"""Por dónde va un trabajo largo. Lo ven quien lo está esperando y, en el panel, cualquiera que gestione: también
cuando lo hace el proceso automático, porque se anota en un archivo de «salida»."""

import contextlib
import fcntl
import json
import os
import threading
import uuid

from .config import SALIDA

_hilo = threading.local()
_EN_MARCHA = ".en_marcha-"  # un archivo por trabajo, con su cerrojo puesto mientras dura


@contextlib.contextmanager
def anotando(anotar):
    """Mientras dure, lo que cuente este hilo se anota además con anotar(título, van, total)."""
    _hilo.anotar = anotar
    try:
        yield
    finally:
        del _hilo.anotar


@contextlib.contextmanager
def marcha(titulo):
    """Un trabajo que se puede contar. Dentro, marcar(van, total)."""
    anotar = getattr(_hilo, "anotar", None)
    SALIDA.mkdir(exist_ok=True)
    nombre = f"{os.getpid()}-{uuid.uuid4().hex}"
    ruta, naciendo = SALIDA / f"{_EN_MARCHA}{nombre}", SALIDA / f".naciendo-{nombre}"
    with open(naciendo, "w", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        naciendo.rename(ruta)  # no se ve hasta que tiene el cerrojo

        def marcar(van, total):
            f.seek(0)
            json.dump([titulo, van, total], f)
            f.truncate()
            f.flush()
            if anotar:
                anotar(titulo, van, total)

        try:
            yield marcar
        finally:
            ruta.unlink(missing_ok=True)


def en_marcha():
    """[(título, van, total)] de lo que se está haciendo ahora, en este proceso o en otro."""
    trabajos = []
    for ruta in sorted(SALIDA.glob(f"{_EN_MARCHA}*")):
        with contextlib.suppress(FileNotFoundError, ValueError), open(ruta, encoding="utf-8") as f:
            try:
                fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:  # quien lo escribe sigue trabajando
                trabajos.append(json.load(f))
            else:  # se quedó de un apagón
                ruta.unlink(missing_ok=True)
    return trabajos


def recorrer(elementos, titulo):
    """Devuelve los elementos uno a uno, contando cuántos van hechos."""
    elementos = list(elementos)
    if not elementos:
        return
    with marcha(titulo) as marcar:
        for van, elemento in enumerate(elementos):
            marcar(van, len(elementos))
            yield elemento
