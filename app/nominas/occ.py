"""Órdenes de administración de Nextcloud («occ»). En Docker las filtra el contenedor «ordenes»."""

import shlex
import subprocess


def ejecutar(occ, *orden, espera=900):
    """Lanza la orden y devuelve (código, salida). Si no se puede lanzar, el código no es 0."""
    if not occ:
        return 1, "falta «occ» en la configuración"
    try:
        r = subprocess.run([*shlex.split(occ), *orden], capture_output=True, text=True, timeout=espera)
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)
    return r.returncode, r.stdout + r.stderr
