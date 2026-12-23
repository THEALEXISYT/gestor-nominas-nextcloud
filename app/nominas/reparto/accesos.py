"""La hoja y el mensaje de cada trabajador, siempre con su contraseña vigente."""

import re

from ..claves import generar_password
from ..impresos.hoja_acceso import hojas_pdf
from ..impresos.mensaje import mensaje
from . import actividad
from .carpetas import ACCESOS
from .protegidas import es_protegida, exigir_solo_trabajador
from .turno import turno_de_cuentas

_NOMBRE = re.compile(r"(\S+) - .*\.(pdf|txt)$")


def guardar(g, ficha, password):
    """Deja una hoja y un mensaje; los de una contraseña anterior se borran antes."""
    borrar(g, ficha["documento"])
    nombre = re.sub(r'[\\/:*?"<>|]', "_", ficha["nombre"])
    base = g.ruta(ACCESOS, f"{ficha['documento']} - {nombre}")
    g.nc.subir(f"{base}.pdf", hojas_pdf([(ficha, password)], g.cfg))
    g.escribir(f"{base} (WhatsApp).txt", mensaje(ficha, password, g.cfg) + "\n")


def borrar(g, doc):
    for ruta in guardadas(g).get(doc, {}).values():
        g.nc.borrar(ruta)


def guardadas(g):
    """{documento: {"pdf": ruta, "txt": ruta}}"""
    hojas = {}
    for e in g.nc.listar(g.ruta(ACCESOS)):
        m = _NOMBRE.match(e["nombre"])
        if m:
            hojas.setdefault(m[1], {})[m[2]] = e["ruta"]
    return hojas


def visibles(g, fichas):
    """Las hojas que se pueden enseñar: nunca la de una cuenta protegida."""
    ocultas = {doc for doc, f in fichas.items() if es_protegida(g, f["uid"], f["grupos"])}
    return {doc: hoja for doc, hoja in guardadas(g).items() if doc not in ocultas}


def retirar_protegidas(g, fichas):
    """Quien pasa a administrar o gestionar deja de tener su contraseña a la vista de los demás."""
    for doc, f in fichas.items():
        if es_protegida(g, f["uid"], f["grupos"]):
            borrar(g, doc)


def nueva_password(g, ficha):
    """Le cambia la contraseña y echa a quien estuviera dentro con la anterior. Devuelve la nueva."""
    exigir_solo_trabajador(g, ficha["uid"])
    password = generar_password()
    with turno_de_cuentas():
        g.nc.cambiar_password(ficha["uid"], password)
        guardar(g, ficha, password)
    g.nc.cerrar_sesiones(ficha["uid"])
    g.nc.compartir_con_trabajador(ficha["uid"])
    actividad.anotar(actividad.PASSWORD, g.nc.carpeta_trabajador(ficha["uid"]), ficha)
    return password
