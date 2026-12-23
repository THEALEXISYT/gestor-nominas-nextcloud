"""Arranca el panel: python -m nominas.panel [--host 0.0.0.0] [--puerto 5050]

NOMINAS_APPAPI_HOST es la dirección por la que Nextcloud llega a él (127.0.0.1 si no se pone)."""

import argparse
import os

from waitress import serve

from ..config import cargar_config, url_publica
from ..log import preparar_log
from ..reparto import Gestion
from . import crear_app
from .appapi import leer_secreto, registrar_en_segundo_plano


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=5050)
    args = ap.parse_args()
    preparar_log()

    g = Gestion(cargar_config())
    g.preparar()
    secreto, es_nuevo = leer_secreto()
    donde = os.environ.get("NOMINAS_APPAPI_HOST", "127.0.0.1")
    registrar_en_segundo_plano(g.nc.occ, secreto, es_nuevo, donde, args.puerto, url_publica(g.cfg))
    app = crear_app(g, secreto)
    serve(
        app,
        host=args.host,
        port=args.puerto,
        channel_timeout=900,
        max_request_body_size=app.config["MAX_CONTENT_LENGTH"],
    )


if __name__ == "__main__":
    main()
