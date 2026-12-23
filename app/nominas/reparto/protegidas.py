"""Cuentas que el panel no toca: las que, además de en «trabajadores», están en algún otro grupo. Usan la nube para más
que ver sus nóminas: si quien gestiona pudiera ponerles contraseña, ver su hoja o pasar su cuenta a otro documento,
entraría en todo lo suyo."""

from ..nube import ErrorNextcloud


def es_protegida(g, uid, grupos):
    """Con más grupos que el de trabajadores, o del sistema."""
    return uid in (g.nc.admin[0], g.nc.servicio[0]) or bool(set(grupos) - {g.nc.grupo})


def exigir_solo_trabajador(g, uid):
    """Lanza ErrorNextcloud si la cuenta está protegida. Pregunta sus grupos en el momento."""
    if es_protegida(g, uid, g.nc.grupos_de(uid)):
        motivo = "Esa cuenta tiene además otros grupos: la cambia un administrador desde Nextcloud."
        raise ErrorNextcloud(motivo)
