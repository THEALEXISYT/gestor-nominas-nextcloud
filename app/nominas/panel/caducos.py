"""Resultados que solo ve quien los pidió y que se olvidan al rato: llevan contraseñas y viven solo en memoria."""

import secrets
import threading
import time


class Caducos:
    def __init__(self, segundos):
        self._segundos = segundos
        self._cerrojo = threading.Lock()
        self._guardados = {}  # token → (caduca, usuario, valor)

    def guardar(self, usuario, valor):
        """Devuelve el token con el que se recupera."""
        ahora, token = time.monotonic(), secrets.token_urlsafe(16)
        with self._cerrojo:
            self._guardados = {t: g for t, g in self._guardados.items() if g[0] > ahora}
            self._guardados[token] = (ahora + self._segundos, usuario, valor)
        return token

    def buscar(self, token, usuario):
        caduca, dueno, valor = self._guardados.get(token, (0, None, None))
        return valor if dueno == usuario and caduca > time.monotonic() else None
