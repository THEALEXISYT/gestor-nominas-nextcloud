"""Cambios en un trabajador: baja, nombre, documento corregido y borrado."""

from ..alias import anotar_alias, quitar_alias
from ..nube import ErrorNextcloud
from ..nube.cliente import documento_de_carpeta, nombre_carpeta
from . import accesos, actividad, pendientes, registro
from .carpetas import REVISAR
from .protegidas import exigir_solo_trabajador
from .turno import turno


def cambiar_nombre(g, ficha, nombre):
    """En la cuenta y en la carpeta. Lanza Ocupado si hay un reparto en marcha."""
    exigir_solo_trabajador(g, ficha["uid"])
    with turno(esperar=False):
        antes = g.nc.carpeta_trabajador(ficha["uid"])
        g.nc.renombrar_trabajador(ficha["uid"], nombre)
        doc, despues = ficha["documento"], g.nc.carpeta_trabajador(ficha["uid"])
        actividad.corregir(doc, doc, nombre, antes, despues)
        nueva = {**ficha, "nombre": nombre}
        actividad.anotar(actividad.NOMBRE, despues, nueva, f"antes «{ficha['nombre']}»")


def dar_de_baja(g, ficha):
    """No puede entrar, pero no se borra nada. Se cierran sus sesiones: si no, al reactivarle valdrían."""
    exigir_solo_trabajador(g, ficha["uid"])
    g.nc.activar_usuario(ficha["uid"], False)
    g.nc.cerrar_sesiones(ficha["uid"])
    actividad.anotar(actividad.BAJA, g.nc.carpeta_trabajador(ficha["uid"]), ficha)


def reactivar(g, ficha):
    exigir_solo_trabajador(g, ficha["uid"])
    g.nc.activar_usuario(ficha["uid"], True)
    g.nc.compartir_con_trabajador(ficha["uid"])
    actividad.anotar(actividad.REACTIVADO, g.nc.carpeta_trabajador(ficha["uid"]), ficha)


def corregir_documento(g, ficha, nuevo, password, recordar):
    """Cambia el documento en todas partes: cuenta, carpeta, registros y lo pendiente de revisar. Devuelve True
    si ya había un trabajador con el nuevo y se han juntado. Lanza Ocupado si hay un reparto en marcha."""
    viejo = ficha["documento"]
    exigir_solo_trabajador(g, ficha["uid"])
    with turno(esperar=False):
        g.nc.olvidar_carpetas()  # quien gestiona puede haberlas renombrado a mano
        antes = g.nc.carpeta_trabajador(ficha["uid"])
        juntados = g.nc.cambiar_documento(ficha, nuevo, password)
        despues = g.nc.carpeta_trabajador(nuevo)
        registro.cambiar_documento(viejo, nuevo, antes, despues)
        actividad.corregir(viejo, nuevo, ficha["nombre"], antes, despues)
        anotar_alias(viejo, nuevo, recordar)
        for carpeta in _pendiente_de(g, viejo):  # con el documento bueno, en la siguiente vuelta se reparte sola
            g.nc.pasar_archivos(carpeta, g.ruta(REVISAR, nombre_carpeta(ficha["nombre"], nuevo)))
        accesos.borrar(g, viejo)
        pendientes.actualizar(g, g.nc.trabajadores())
        detalle = f"antes {viejo}" + ", juntado con el que ya había" * bool(juntados)
        actividad.anotar(actividad.CORREGIDO, despues, {**ficha, "documento": nuevo}, detalle)
    return juntados


def borrar_trabajador(g, ficha):
    """Para siempre: su cuenta, su carpeta, su hoja y lo que tenga en «Revisar a mano». Lanza Ocupado si hay un
    reparto en marcha."""
    uid, doc = ficha["uid"], ficha["documento"]
    exigir_solo_trabajador(g, uid)
    with turno(esperar=False):
        g.nc.olvidar_carpetas()
        carpetas = [g.nc.carpeta_trabajador(uid), *_pendiente_de(g, doc)]
        dar_de_baja(g, ficha)  # si algo falla a medias, al menos ya no entra
        for ruta in carpetas:
            g.nc.borrar(ruta)
            if g.nc.existe(ruta):
                raise ErrorNextcloud(
                    f"No se ha podido borrar «{ruta}» (¿la tiene alguien abierta?). "
                    "El trabajador queda de baja; vuelve a intentarlo."
                )
        accesos.borrar(g, doc)
        g.nc.borrar_usuario(uid)
        quitar_alias(doc)
        actividad.olvidar(doc)
        actividad.anotar(actividad.BORRADO, detalle="sus datos se han eliminado")  # sin decir de quién
        g.nc.olvidar_carpetas()
        pendientes.actualizar(g, g.nc.trabajadores())


def _pendiente_de(g, doc):
    """Sus carpetas en «Revisar a mano»."""
    revisar = g.nc.listar(g.ruta(REVISAR))
    return [e["ruta"] for e in revisar if e["carpeta"] and documento_de_carpeta(e["nombre"]) == doc]
