"""Dar de alta a trabajadores: de uno en uno, con una lista o solos, al aparecer en una nómina."""

import contextlib
import logging
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from ..avance import recorrer
from ..claves import generar_password
from ..identidad import tipo_documento
from ..lectura.nombres import nombre_en_nomina
from ..lectura.tipos import es_pagina_de_nomina
from ..listas import ErrorLista, leer_trabajadores
from ..nube import ErrorNextcloud
from ..nube.cliente import nombre_carpeta
from . import accesos, actividad
from .carpetas import ACCESOS, INFORMES, ORIGINALES
from .informe import AVISO, NUEVO, YA_ESTABA, linea, momento
from .turno import turno_de_cuentas

log = logging.getLogger(__name__)


def dar_de_alta(g, doc, nombre):
    """Cuenta, carpeta y hoja de acceso. Devuelve (ficha, contraseña), o None si ya había una cuenta: no se toca."""
    ficha = {"documento": doc, "uid": doc, "tipo": tipo_documento(doc), "nombre": nombre, "activo": True}
    with turno_de_cuentas():
        if g.nc.existe_usuario(doc):
            return None
        password = generar_password()
        accesos.guardar(g, ficha, password)  # antes que la cuenta: que nadie se quede sin saber su contraseña
        try:
            g.nc.crear_usuario(doc, password, nombre)
        except ErrorNextcloud:
            with contextlib.suppress(ErrorNextcloud):
                if not g.nc.existe_usuario(doc):  # a veces la crea y responde con un error
                    accesos.borrar(g, doc)
            raise
    carpeta = f"{g.nc.raiz}/{nombre_carpeta(nombre, doc)}"
    try:
        g.nc.compartir_con_trabajador(doc)
        carpeta = g.nc.carpeta_trabajador(doc)
    except ErrorNextcloud as e:  # la cuenta ya está: su carpeta se comparte al guardar algo en ella o en el repaso
        log.warning("la carpeta de %s se compartirá más tarde: %s", doc, e)
    actividad.anotar(actividad.ALTA, carpeta, ficha)
    return ficha, password


@dataclass
class AltaDeLista:
    nuevos: list[tuple[dict, str]] = field(default_factory=list)  # (ficha, contraseña)
    existian: list[dict] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)


def alta_de_lista(g, fichas, errores):
    """Crea las cuentas que falten de una lista ya leída; a quien ya tiene usuario no se le cambia nada."""
    resultado, trabajadores = AltaDeLista(errores=list(errores)), g.nc.trabajadores()
    for doc, ficha in recorrer(fichas.items(), "Creando usuarios"):
        try:
            nuevo = None if doc in trabajadores else dar_de_alta(g, doc, ficha["nombre"])
        except ErrorNextcloud as e:
            resultado.errores.append(f"{doc} {ficha['nombre']}: no se pudo crear ({e})")
            continue
        if nuevo:
            resultado.nuevos.append(nuevo)
        else:
            resultado.existian.append(trabajadores.get(doc, ficha))
    return resultado


def alta_de_archivo(g, archivo):
    """Una lista soltada en la carpeta. Lanza ErrorLista si no lo es."""
    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp) / f"lista{archivo.extension}"
        g.nc.bajar_a(archivo.ruta, local)
        fichas, errores = leer_trabajadores(local)
    if not fichas:
        raise ErrorLista(errores[0] if errores else "no tiene a nadie")
    resultado = alta_de_lista(g, fichas, errores)
    g.nc.guardar(
        g.ruta(INFORMES), f"{momento()} Alta de lista.txt", _informe(archivo.nombre, resultado).encode()
    )  # sin contraseñas
    g.nc.mover(archivo.ruta, f"{ORIGINALES}/Listas/{archivo.nombre}")
    log.info("lista: %d altas, %d con problemas", len(resultado.nuevos), len(resultado.errores))


def _informe(nombre, r):
    lineas = [linea(NUEVO, ficha) for ficha, _ in r.nuevos]
    lineas += [linea(YA_ESTABA, ficha, "(ya estaba)") for ficha in r.existian]
    lineas += [f"{AVISO}  {error}" for error in r.errores]
    cifras = f"Dados de alta: {len(r.nuevos)}   ·   Ya estaban: {len(r.existian)}   ·   Con problemas: {len(r.errores)}"
    cuerpo = "\n".join(lineas)
    return f"LISTA DE TRABAJADORES — {nombre}\n\n{cifras}\n\n{cuerpo}\n\nSus hojas y mensajes están en «{ACCESOS}».\n"


def nombre_para_alta(texto, maqueta, doc, de_ocr):
    """El nombre con el que se puede dar de alta solo a quien aparece en una nómina; "" si no se puede. Lo leído
    con OCR no cuenta: un número mal leído crearía una cuenta falsa."""
    if de_ocr or tipo_documento(doc) not in ("DNI", "NIE") or not es_pagina_de_nomina(texto):
        return ""
    return nombre_en_nomina(texto, doc, maqueta)


def altas_automaticas(g, dudosas, trabajadores, informe):
    """Da de alta a quien aparece en las nóminas sin estarlo y lo añade a «trabajadores». Devuelve cuántos."""
    candidatos = {}
    for d in dudosas:
        if len(d.documentos) == 1 and not trabajadores.keys() & d.documentos:
            (doc,) = d.documentos
            nombre = nombre_para_alta(d.texto, d.maqueta, doc, d.archivo.lectura.ocr)
            if nombre:
                candidatos.setdefault(doc, nombre)
    nuevos = 0
    for doc, nombre in recorrer(candidatos.items(), "Creando usuarios"):
        try:
            nuevo = dar_de_alta(g, doc, nombre)  # None: una cuenta de la nube que no es de un trabajador
        except ErrorNextcloud as e:
            log.warning("no se pudo dar de alta a %s: %s", doc, e)
            continue
        if nuevo:
            trabajadores[doc] = nuevo[0]
            informe.altas.append(linea(NUEVO, nuevo[0]))
            nuevos += 1
    return nuevos
