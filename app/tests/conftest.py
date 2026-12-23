"""Cada prueba empieza con una nube vacía y su propia carpeta de datos."""

import os
import tempfile

os.environ.update(
    NOMINAS_SALIDA=tempfile.mkdtemp(prefix="nominas-pruebas-"),
    NOMINAS__nextcloud__url="http://tu-nube",
    NOMINAS__nextcloud__url_publica="https://tu-nube",
    NOMINAS__nextcloud__admin_password="de-prueba",
    NOMINAS__nextcloud__cuenta_servicio_password="de-prueba",
    NOMINAS__nextcloud__occ="",
)

import pytest
import requests
from navegador import SECRETO, Navegador
from nube_falsa import NubeFalsa
from papeles import ANA

from nominas.config import SALIDA, cargar_config
from nominas.panel import crear_app
from nominas.reparto import Gestion


@pytest.fixture
def nube(monkeypatch):
    for archivo in SALIDA.iterdir():
        archivo.unlink()
    falsa = NubeFalsa()
    monkeypatch.setattr(requests.Session, "request", lambda sesion, *a, **k: falsa.pedir(sesion, *a, **k))
    return falsa


@pytest.fixture
def gestion(nube):
    g = Gestion(cargar_config())
    g.preparar()
    return g


@pytest.fixture
def app(nube, gestion):
    nube.usuarios["gestora"] = {"displayname": "Gestora", "enabled": True, "groups": ["gestion-nominas"]}
    nube.anadir_trabajador(ANA[0], "Ana Ruiz Soto")
    return crear_app(gestion, SECRETO)


@pytest.fixture
def gestora(app):
    return Navegador(app, "gestora")
