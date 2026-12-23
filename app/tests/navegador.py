"""Un navegador que entra al panel a través de la nube, como la gente."""

import base64
import re
import time

SECRETO = "s" * 64
PANEL = "/index.php/apps/app_api/proxy/nominas"
NUBE = f"https://tu-nube{PANEL}"


def cabecera(uid, secreto=SECRETO):
    return {"AUTHORIZATION-APP-API": base64.b64encode(f"{uid}:{secreto}".encode()).decode()}


class Navegador:
    def __init__(self, app, uid):
        self.cliente = app.test_client()
        self.cabeceras = cabecera(uid)

    def ver(self, ruta):
        return self.cliente.get(ruta, headers=self.cabeceras, base_url=NUBE)

    def enviar(self, ruta, **datos):
        csrf = re.search(r'name="csrf" value="(\w+)"', self.ver("/").text)[1]
        datos = {"csrf": csrf, **datos}
        return self.cliente.post(ruta, data=datos, headers=self.cabeceras, base_url=NUBE)

    def seguir(self, respuesta):
        """Sigue las redirecciones y espera a los trabajos en segundo plano."""
        for _ in range(100):
            if respuesta.status_code in (302, 303):
                respuesta = self.ver(respuesta.location.removeprefix(PANEL))
            elif 'http-equiv="refresh"' in respuesta.text:
                time.sleep(0.1)
                respuesta = self.ver(respuesta.request.path)
            else:
                return respuesta
        raise AssertionError("no termina")
