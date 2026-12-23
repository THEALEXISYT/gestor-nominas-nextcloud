"""Dejar en «Revisar a mano» lo que no se puede asignar, con un Motivo.txt que dice qué ha pasado."""

from ..lectura.nombres import nombre_en_nomina
from ..nube.cliente import documento_de_carpeta, nombre_carpeta
from .carpetas import CON_ERROR, MOTIVO, OTROS_FORMATOS, REVISAR, SIN_ASIGNAR, SIN_IDENTIFICAR, SUBIR
from .informe import momento

# Cómo empieza el Motivo.txt de cada carpeta
_EXPLICACION = {
    CON_ERROR: f"""\
Archivos que no se pueden leer (PDF roto, a medio descargar o protegido con contraseña).
Ábrelos: si están bien, vuelve a soltarlos en «{SUBIR}»; si no, pide otra copia.
""",
    OTROS_FORMATOS: f"""\
Archivos que se soltaron en «{SUBIR}» pero no se pueden leer.
Se leen PDF, Word (.docx, .odt) y fotos (.jpg, .png, .tif, .heic, .webp). Pásalo a PDF y vuelve a soltarlo,
o bórralo si no hace falta.
""",
    SIN_IDENTIFICAR: f"""\
Páginas donde no está claro de quién es la nómina: no aparece su DNI/NIE/pasaporte, está mal escrito o hay
más de uno. Mira el PDF:
- Si es de alguien con PASAPORTE que no está dado de alta, dale de alta en el panel y se repartirá sola en
  un minuto.
- Si le falta el documento, crea en «{SUBIR}» una carpeta con su DNI/NIE/pasaporte
  (p. ej. 48392017V) y suelta el PDF dentro.
- Si no, súbela a mano a la carpeta del trabajador o consúltalo con la gestoría.
""",
    SIN_ASIGNAR: f"""\
Documentos (contratos, certificados…) en los que no está claro de quién son.
Para guardarlo en la carpeta de un trabajador: crea en «{SUBIR}» una carpeta con su DNI/NIE/pasaporte
(p. ej. 48392017V) y suelta el documento dentro. Se guardará solo en un minuto.
""",
}
_SIN_ALTA = """\
Esta persona no está dada de alta. Dala de alta en el panel con este documento y lo de esta carpeta se
repartirá solo en un minuto.
"""


def carpeta_de_persona(g, doc, nombre):
    """La que ya tenga en «Revisar a mano» o una nueva: «Nombre (DOC)», o «(DOC)» si no se sabe el nombre."""
    for e in g.nc.listar(g.ruta(REVISAR)):
        if e["carpeta"] and documento_de_carpeta(e["nombre"]) == doc:
            return e["nombre"]
    return nombre_carpeta(nombre, doc) if nombre else f"({doc})"


def apartar_paginas(g, dudosas, trabajadores, informe):
    """Las páginas de una misma nómina van juntas en un PDF."""
    grupos = {}
    for d in dudosas:
        carpeta = _carpeta(g, d, trabajadores)
        # En «Sin identificar» cada página va aparte, porque pueden ser de personas distintas; las que no tienen
        # nada escrito, juntas: suelen ser hojas en blanco
        suelta = d.donde if carpeta == SIN_IDENTIFICAR and d.texto.strip() else None
        clave = (carpeta, d.periodo, d.prefijo, suelta)
        if clave in grupos:
            grupos[clave].numeros += d.numeros
        else:
            grupos[clave] = d
    for (carpeta, *_), d in grupos.items():
        ruta = g.nc.guardar(g.ruta(REVISAR, carpeta), _nombre(d, carpeta), d.pdf())
        _anotar(g, ruta, f"(de «{d.archivo.nombre}», pág. {d.donde}): {d.motivo}", d.motivo)
        informe.apartar(f"{d.archivo.nombre} pág. {d.donde}", d.motivo, carpeta)


def _carpeta(g, dudosa, trabajadores):
    if len(dudosa.documentos) != 1:
        return SIN_IDENTIFICAR
    (doc,) = dudosa.documentos
    ficha = trabajadores.get(doc)
    return carpeta_de_persona(g, doc, ficha["nombre"] if ficha else nombre_en_nomina(dudosa.texto, doc, dudosa.maqueta))


def _nombre(d, carpeta):
    if d.periodo and carpeta != SIN_IDENTIFICAR:
        base = f"Nomina {d.periodo[0]}-{d.periodo[1]:02d}"
    else:
        base = f"{d.archivo.base[:150]} pag {d.donde}"
    return f"{d.prefijo}{base} {d.archivo.etiqueta}".rstrip() + ".pdf"


def apartar_archivo(g, archivo, carpeta, motivo, informe):
    """Un archivo entero, tal como llegó."""
    ruta = g.nc.guardar(g.ruta(REVISAR, carpeta), archivo.nombre, archivo.original.read_bytes())
    _anotar(g, ruta, f"(de «{archivo.nombre}»): {motivo}", motivo)
    informe.apartar(archivo.nombre, motivo, carpeta)


def mover_a_revisar(g, archivo, carpeta, motivo, informe):
    """Un archivo que ni siquiera se reparte: se quita de donde estaba."""
    ruta = g.nc.mover(archivo.ruta, g.ruta(REVISAR, carpeta, archivo.nombre))
    _anotar(g, ruta, f"(de «{archivo.nombre}»): {motivo}")
    informe.apartar(archivo.nombre, motivo, carpeta)


def _anotar(g, ruta, texto, motivo=""):
    donde, _, nombre = ruta.rpartition("/")
    previo = g.nc.bajar_texto(f"{donde}/{MOTIVO}")
    if not previo:
        carpeta = donde.rpartition("/")[2]
        previo = _EXPLICACION.get(carpeta) or (_SIN_ALTA if "NO está dado de alta" in motivo else "")
        previo += "\n" if previo else ""
    g.escribir(f"{donde}/{MOTIVO}", f"{previo}{momento()}  {nombre}  {texto}\n")
