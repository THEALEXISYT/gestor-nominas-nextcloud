"""Lo apartado porque la persona no estaba dada de alta vuelve a repartirse en cuanto lo está."""

import logging
import re
import tempfile
import time
from pathlib import Path

from ..lectura import ErrorLectura
from ..lectura.archivo import EXTENSIONES
from ..lectura.nominas import REPETIDA, SIN_MES, dueno
from ..lectura.procesos import leer_varios
from ..nube import ErrorNextcloud
from ..nube.cliente import documento_de_carpeta
from .altas import nombre_para_alta
from .carpetas import ENTRADA, MOTIVO, REVISAR, SIN_IDENTIFICAR

_LINEA_DE_MOTIVO = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}\.\d{2}  (.+?\.[A-Za-z]{3,4})  \(")
_RECORDAR = 1000

_leidos = {}  # (ruta, versión) → Lectura: si no, en cada vuelta se bajarían y leerían los mismos

log = logging.getLogger(__name__)


def reintentar(g, trabajadores, con_altas=False):
    """Devuelve cuántos archivos vuelven al reparto. «con_altas»: también las nóminas de quien se podía dar de
    alta solo y no se pudo en su momento (la nube no respondía)."""
    devueltos = 0
    for carpeta in g.nc.listar(g.ruta(REVISAR)):
        try:
            if carpeta["carpeta"]:
                devueltos += _de_una_carpeta(g, carpeta, trabajadores, con_altas)
        except ErrorNextcloud as e:
            log.warning("reintento de «%s»: %s", carpeta["nombre"], e)
    return devueltos


def _de_una_carpeta(g, carpeta, trabajadores, con_altas):
    doc = documento_de_carpeta(carpeta["nombre"])
    if carpeta["nombre"] == SIN_IDENTIFICAR:
        archivos = [a for a, lectura in _leer(g.nc, _legibles(g.nc, carpeta)) if _ya_se_sabe(lectura, trabajadores)]
    elif doc in trabajadores:
        archivos = [a for a in _legibles(g.nc, carpeta) if not a["nombre"].startswith((SIN_MES, REPETIDA))]
    elif doc and con_altas and g.alta_automatica and not g.nc.existe_usuario(doc):
        archivos = [a for a, lectura in _leer(g.nc, _legibles(g.nc, carpeta)) if _dara_de_alta(lectura, doc)]
    else:
        return 0
    for a in archivos:
        g.nc.mover(a["ruta"], f"{ENTRADA}/reintento {doc or ''} {int(time.time())}/{a['nombre']}")
    if archivos:
        _poner_al_dia(g, carpeta)
    return len(archivos)


def _legibles(nc, carpeta):
    return [e for e in nc.listar(carpeta["ruta"]) if e["nombre"].lower().endswith(EXTENSIONES)]


def _ya_se_sabe(lectura, trabajadores):
    """Si alguna de sus páginas se repartiría ahora: por ejemplo, porque ya está dado de alta su pasaporte."""
    paginas = zip(lectura.paginas, lectura.maquetas, strict=True)
    return any(dueno(texto, maqueta, trabajadores, lectura)[0] for texto, maqueta in paginas)


def _dara_de_alta(lectura, doc):
    """Un contrato, por ejemplo, no da de alta a nadie: reintentarlo solo haría un informe más cada hora."""
    return bool(nombre_para_alta(lectura.texto, lectura.maqueta, doc, lectura.ocr))


def _leer(nc, archivos):
    """[(archivo, Lectura)] de los que se pueden leer."""
    clave = {a["ruta"]: (a["ruta"], a["version"]) for a in archivos}
    nuevos = [a for a in archivos if clave[a["ruta"]] not in _leidos]
    if len(_leidos) > _RECORDAR:
        _leidos.clear()
        nuevos = archivos
    if nuevos:
        with tempfile.TemporaryDirectory() as tmp:
            locales = {Path(tmp) / f"{i}{Path(a['nombre']).suffix}": a for i, a in enumerate(nuevos)}
            for local, a in locales.items():
                nc.bajar_a(a["ruta"], local)
            for local, lectura in leer_varios(list(locales), con_ocr=False):
                _leidos[clave[locales[local]["ruta"]]] = lectura
    leidos = [(a, _leidos[clave[a["ruta"]]]) for a in archivos]
    return [(a, lectura) for a, lectura in leidos if not isinstance(lectura, ErrorLectura)]


def _poner_al_dia(g, carpeta):
    """Si en la carpeta ya no queda nada, se borra; si queda, Motivo.txt solo habla de lo que sigue ahí."""
    quedan = {e["nombre"] for e in _legibles(g.nc, carpeta)}
    if not quedan:
        g.nc.borrar(carpeta["ruta"])
        return
    motivo = f"{carpeta['ruta']}/{MOTIVO}"
    lineas = g.nc.bajar_texto(motivo).splitlines(keepends=True)
    vigentes = [li for li in lineas if not (m := _LINEA_DE_MOTIVO.match(li)) or m[1] in quedan]
    if vigentes != lineas:
        g.escribir(motivo, "".join(vigentes))
