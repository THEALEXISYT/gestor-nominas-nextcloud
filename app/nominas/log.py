"""Mensajes que salen en el log del contenedor."""

import logging


def preparar_log():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
