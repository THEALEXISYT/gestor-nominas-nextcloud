"""El contenedor con acceso a Docker no hace nada que no esté en su lista."""

import json
import socketserver
import tempfile
import threading
from pathlib import Path

import pytest

from nominas import ordenes
from nominas.ordenes import permitida
from nominas.panel.appapi import _ficha

CERRAR = ["user:auth-tokens:delete", "48392017V", "--last-used-before=2999-01-01", "--no-interaction"]


@pytest.mark.parametrize(
    "orden",
    [
        CERRAR,
        ["app_api:app:list"],
        ["app_api:daemon:register", "nominas", "Nóminas", "manual-install", "http", "10.0.0.1", "https://tu-nube"],
        ["app_api:app:register", "nominas", "nominas", "--json-info", json.dumps(_ficha("s", 5050)), "--wait-finish"],
    ],
)
def test_lo_que_necesita_el_panel(orden):
    assert permitida(orden)


@pytest.mark.parametrize(
    "orden",
    [
        None,
        [],
        "app_api:app:list",
        ["app_api:app:list", "--output=json"],
        ["user:delete", "48392017V"],
        ["maintenance:mode", "--on"],
        [CERRAR[0], "admin", *CERRAR[2:]],  # solo cuentas de trabajadores
        [CERRAR[0], "48392017V\n--all", *CERRAR[2:]],
        [CERRAR[0], "$(id)1", *CERRAR[2:]],
        ["app_api:app:unregister", "otra", "--silent", "--force"],
        [*CERRAR, 1],
    ],
)
def test_todo_lo_demas_se_rechaza(orden):
    assert not permitida(orden)


@pytest.fixture
def servicio(monkeypatch):
    """El servicio de verdad en su socket, con «occ» sustituido."""
    ejecutadas = []
    monkeypatch.setattr(ordenes, "ejecutar", lambda occ, *orden: ejecutadas.append(orden) or (0, "hecho"))
    with tempfile.TemporaryDirectory() as carpeta:
        monkeypatch.setattr(ordenes, "_CANAL", Path(carpeta) / "o.sock")
        with socketserver.UnixStreamServer(str(ordenes._CANAL), ordenes._Peticion) as servidor:
            threading.Thread(target=servidor.serve_forever, args=(0.01,), daemon=True).start()
            yield ejecutadas
            servidor.shutdown()


def test_una_orden_permitida_se_ejecuta(servicio):
    assert ordenes.pedir(CERRAR) == (0, "hecho")
    assert servicio == [tuple(CERRAR)]


@pytest.mark.parametrize("orden", [["user:delete", "admin"], {"orden": CERRAR}, "x" * 70_000, "[" * 30_000])
def test_lo_demas_no_llega_a_occ(servicio, orden):
    assert ordenes.pedir(orden) == (126, "orden no permitida")
    assert servicio == []
