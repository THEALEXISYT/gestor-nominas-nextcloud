"""Rutas del programa y configuración: config.ini o variables NOMINAS__<sección>__<clave>."""

import configparser
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MARCA = Path(__file__).parent / "personalizar" / "marca"  # logo e icono
SALIDA = Path(os.environ.get("NOMINAS_SALIDA", BASE / "salida"))  # registros propios; en Docker, el volumen «datos»
PANEL = "/index.php/apps/app_api/proxy/nominas"  # el panel, dentro de la nube (AppAPI)


def cargar_config():
    """Los valores de config.ejemplo.ini, encima los de config.ini (si lo hay) y encima las variables de
    entorno. En Docker solo se usan estas: NOMINAS__nextcloud__url=https://tu-nube"""
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.BOOLEAN_STATES = {**cfg.BOOLEAN_STATES, "si": True, "sí": True}
    cfg.read([BASE / "config.ejemplo.ini", BASE / "config.ini"], encoding="utf-8")
    for nombre, valor in os.environ.items():
        if nombre.startswith("NOMINAS__") and nombre.count("__") == 2:
            _, seccion, clave = nombre.split("__")
            cfg.set(seccion, clave, valor)
    return cfg


def url_publica(cfg):
    """La dirección que ven las personas (QR, enlaces). Es distinta de «url» cuando los contenedores
    hablan con la nube por dentro."""
    nube = cfg["nextcloud"]
    return (nube.get("url_publica") or nube["url"]).rstrip("/")


def url_panel(cfg):
    return f"{url_publica(cfg)}{PANEL}/"
