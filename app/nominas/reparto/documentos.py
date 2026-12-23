"""Contratos, certificados, finiquitos…: se guardan ENTEROS en la raíz de la carpeta del trabajador.

De quién son lo decide su documento de identidad. Si no está claro, a «Revisar a mano». Un documento nunca da
de alta a nadie: eso solo lo hacen las nóminas."""

import hashlib

from ..lectura.nombres import nombre_en_documento, nombre_en_nomina
from ..lectura.tipos import OTROS, tipo_de
from ..lectura.titular import de_quien
from . import actividad
from .apartar import apartar_archivo, carpeta_de_persona
from .carpetas import CON_ERROR, SIN_ASIGNAR
from .informe import HECHO, YA_ESTABA, linea


def guardar_documento(g, archivo, trabajadores, registro, informe):
    if archivo.ilegible:
        apartar_archivo(g, archivo, CON_ERROR, f"no se puede leer: {archivo.lectura}", informe)
        return
    lectura, doc = archivo.lectura, archivo.dueno_de_su_carpeta(trabajadores)
    if not doc:
        doc, motivo, personas = de_quien(lectura.texto, trabajadores, lectura.ocr)
    if doc:
        _guardar(g, archivo, trabajadores[doc], registro, informe)
        return
    carpeta = SIN_ASIGNAR
    if len(personas) == 1 and not personas & trabajadores.keys():
        (desconocido,) = personas
        nombre = nombre_en_documento(lectura.texto, desconocido) or nombre_en_nomina(lectura.texto, desconocido)
        carpeta = carpeta_de_persona(g, desconocido, nombre)
    escaneo = " (leído con OCR de un escaneo o foto)" if lectura.ocr else ""
    apartar_archivo(g, archivo, carpeta, f"{_tipo(archivo)}: {motivo}{escaneo}", informe)


def _tipo(archivo):
    tipo = tipo_de(archivo.lectura.texto)
    if tipo == OTROS:  # también vale lo que diga el nombre: «Contrato Ana.pdf»
        tipo = tipo_de(" ".join((*archivo.carpetas, archivo.base.replace("_", " "))))
    return tipo


def _guardar(g, archivo, ficha, registro, informe):
    doc, huella = ficha["documento"], hashlib.sha256(archivo.original.read_bytes()).hexdigest()
    ya = registro.documento(doc, huella)
    if ya and g.nc.existe(ya):
        informe.documentos.append(linea(YA_ESTABA, ficha, f"{archivo.nombre}: ya estaba guardado"))
        return
    # De una foto se guarda su PDF, con el texto reconocido
    copia = archivo.lectura.guardar
    ruta = g.nc.guardar_a_trabajador(ficha["uid"], archivo.base + copia.suffix, copia.read_bytes())
    registro.anotar_documento(doc, huella, ruta)
    carpeta, nombre = ruta.rsplit("/", 1)
    actividad.anotar(actividad.DOCUMENTO, carpeta, ficha, nombre)
    informe.documentos.append(linea(HECHO, ficha, f"→ {ruta.rsplit('/', 1)[-1]}  ({_tipo(archivo).lower()})"))
