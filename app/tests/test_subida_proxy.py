"""Las subidas tal como llegan cuando Nextcloud está detrás de HAProxy: la cabecera anuncia la frontera del
navegador y el cuerpo, rehecho por el proxy de AppAPI, lleva otra."""

import io
import re

import pytest
from navegador import NUBE

_CUERPO = "5f2b9c41e0d7a3"
_CABECERA = "----WebKitFormBoundaryAbC123"


def _enviar(navegador, ruta, campo, nombre, contenido, csrf=None, cabecera=_CABECERA):
    csrf = csrf or re.search(r'name="csrf" value="(\w+)"', navegador.ver("/").text)[1]
    cuerpo = (
        (
            f'--{_CUERPO}\r\nContent-Disposition: form-data; name="csrf"\r\n\r\n{csrf}\r\n'
            f'--{_CUERPO}\r\nContent-Disposition: form-data; name="{campo}"; filename="{nombre}"\r\n\r\n'
        ).encode()
        + contenido
        + f"\r\n--{_CUERPO}--\r\n".encode()
    )
    return navegador.cliente.post(
        ruta,
        input_stream=io.BytesIO(cuerpo),
        content_length=len(cuerpo),
        content_type=f"multipart/form-data; boundary={cabecera}",
        headers=navegador.cabeceras,
        base_url=NUBE,
    )


@pytest.mark.parametrize("cabecera", [_CABECERA, _CUERPO])
def test_la_lista_se_lee_aunque_la_frontera_no_coincida(gestora, cabecera):
    lista = b"documento;nombre\r\nmalo;Sin Documento\r\n"
    respuesta = gestora.seguir(_enviar(gestora, "/alta-masiva", "lista", "lista.csv", lista, cabecera=cabecera))
    assert respuesta.status_code == 200
    assert "lista.csv" in respuesta.text


def test_sigue_haciendo_falta_el_codigo_del_formulario(gestora):
    respuesta = _enviar(gestora, "/alta-masiva", "lista", "lista.csv", b"x", csrf="inventado")
    assert respuesta.status_code == 400
