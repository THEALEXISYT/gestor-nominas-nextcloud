"""Contraseñas al azar, fáciles de leer y de teclear en un móvil."""

import secrets

_CONSONANTES = "bcdfghjkmnprstvz"  # sin l: se confunde con 1
_VOCALES = "aeiu"  # sin o: se confunde con 0
_CIFRAS = "23456789"


def generar_password():
    """Ejemplo: 'kamesu-tipado-47' (~42 bits al azar; Nextcloud frena a quien prueba muchas)."""

    def palabra():
        return "".join(secrets.choice(_CONSONANTES) + secrets.choice(_VOCALES) for _ in range(3))

    return f"{palabra()}-{palabra()}-{secrets.choice(_CIFRAS)}{secrets.choice(_CIFRAS)}"
