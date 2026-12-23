"""El registro de todo lo que se hace: qué, cuándo, a quién y quién lo ha hecho.

Solo lleva nombres, documentos y carpetas; nunca contraseñas. Si se borra o se corrige a alguien, aquí también."""

import json
import logging
from contextvars import ContextVar
from datetime import datetime

from ..config import SALIDA
from .turno import turno_del_historial

HISTORIAL = SALIDA / "historial.jsonl"  # una anotación por línea, la última al final
ALTA, NOMINA, DOCUMENTO, REVISAR = "alta", "nomina", "documento", "revisar"
SUBIDA, LISTA, PASSWORD, HOJA = "subida", "lista", "password", "hoja"
NOMBRE, CORREGIDO, BAJA, REACTIVADO, BORRADO = "nombre", "corregido", "baja", "reactivado", "borrado"
TITULOS = {
    ALTA: "Usuario creado",
    NOMINA: "Nómina guardada",
    DOCUMENTO: "Documento guardado",
    REVISAR: "Para revisar a mano",
    SUBIDA: "Archivos subidos desde el panel",
    LISTA: "Lista de altas subida",
    PASSWORD: "Contraseña cambiada",
    HOJA: "Hoja de acceso consultada",
    NOMBRE: "Nombre cambiado",
    CORREGIDO: "Documento de identidad corregido",
    BAJA: "Dado de baja",
    REACTIVADO: "Reactivado",
    BORRADO: "Trabajador borrado",
}
AUTOMATICO = "Automático"  # lo que hace el reparto solo, sin nadie en el panel
_MAXIMO = 5 * 1024 * 1024  # bytes: años de uso; al pasarse se quedan las más recientes
_AL_RECORTAR = 20000
_autor = ContextVar("autor", default=AUTOMATICO)

log = logging.getLogger(__name__)


def firmar(quien):
    """Lo que anote este hilo a partir de ahora lo ha hecho esta persona."""
    _autor.set(quien)


def anotar(que, carpeta="", ficha=None, detalle=""):
    """Si no se puede anotar, lo hecho hecho está: no se para por eso."""
    anotacion = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "que": que,
        "documento": ficha["documento"] if ficha else "",
        "nombre": ficha["nombre"] if ficha else "",
        "carpeta": carpeta,
        "detalle": detalle,
        "autor": _autor.get(),
    }
    try:
        with turno_del_historial():
            with open(HISTORIAL, "a", encoding="utf-8") as f:
                f.write(f"{json.dumps(anotacion, ensure_ascii=False)}\n")
            if HISTORIAL.stat().st_size > _MAXIMO:
                _escribir(_leer()[-_AL_RECORTAR:])
    except OSError:
        log.exception("no se pudo anotar en el historial")


def ultimas(cuantas=None):
    """De la más reciente a la más antigua."""
    return _leer()[::-1][:cuantas]


def olvidar(documento):
    with turno_del_historial():
        _escribir([a for a in _leer() if a["documento"] != documento])


def corregir(documento, nuevo, nombre, carpeta_vieja, carpeta_nueva):
    """Tras cambiar su nombre o su documento: lo anotado pasa a llevar los buenos."""
    with turno_del_historial():
        anotaciones = _leer()
        for a in anotaciones:
            if a["documento"] != documento:
                continue
            a["documento"], a["nombre"] = nuevo, nombre
            if a["carpeta"] == carpeta_vieja or a["carpeta"].startswith(f"{carpeta_vieja}/"):
                a["carpeta"] = carpeta_nueva + a["carpeta"].removeprefix(carpeta_vieja)
        _escribir(anotaciones)


def _leer():
    try:
        lineas = HISTORIAL.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    anotaciones = []
    for linea in lineas:
        try:
            anotaciones.append(json.loads(linea))
        except ValueError:  # a medias por un apagón
            continue
    return anotaciones


def _escribir(anotaciones):
    SALIDA.mkdir(exist_ok=True)
    provisional = HISTORIAL.with_suffix(".nuevo")
    lineas = (f"{json.dumps(a, ensure_ascii=False)}\n" for a in anotaciones)
    provisional.write_text("".join(lineas), encoding="utf-8")
    provisional.replace(HISTORIAL)
