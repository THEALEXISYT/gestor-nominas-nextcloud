"""La sesión que recuerda la nube: sin ella, cada petición le cuesta veinte veces más."""

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from nominas.config import cargar_config
from nominas.nube.conexion import Conexion


@pytest.fixture
def servidor():
    pedidas = []

    class Nube(BaseHTTPRequestHandler):
        def do_GET(self):
            pedidas.append(self.headers.get("Cookie"))
            self.send_response(503 if len(pedidas) == 1 else 200)
            self.send_header("Set-Cookie", "sesion=1; path=/; secure; HttpOnly")
            self.send_header("Content-Length", "0")
            self.end_headers()

        do_POST = do_GET

        def log_message(self, *_):
            pass

    with HTTPServer(("127.0.0.1", 0), Nube) as s:
        threading.Thread(target=s.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{s.server_port}/", pedidas
        s.shutdown()


def test_repite_y_recuerda_la_sesion_salvo_para_tocar_usuarios(servidor):
    url, pedidas = servidor
    conexion = Conexion(cargar_config())
    assert conexion._pedir(conexion.servicio, "GET", url).status_code == 200  # la primera ha dado un 503
    conexion._pedir(conexion.servicio, "GET", url)
    assert pedidas[-1] == "sesion=1"
    for _ in range(2):
        conexion._pedir(conexion.admin, "POST", url)
        assert pedidas[-1] is None
