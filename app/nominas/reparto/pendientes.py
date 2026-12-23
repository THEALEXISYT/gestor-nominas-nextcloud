"""Un documento con todo lo que espera en «Revisar a mano» y qué hacer con cada cosa. Se rehace solo."""

from ..nube.cliente import documento_de_carpeta
from .carpetas import CON_ERROR, MOTIVO, OTROS_FORMATOS, PENDIENTES, REVISAR, SIN_ASIGNAR, SIN_IDENTIFICAR, SUBIR

_QUE_HACER = {
    SIN_IDENTIFICAR: f"""\
No está claro de quién es: no aparece su documento, está mal escrito o hay más de uno.
   Qué hacer: abre el PDF. Si es de alguien con PASAPORTE, dale de alta en el panel y se repartirá solo.
   Si no, suéltalo en «{SUBIR}» dentro de una carpeta con el DNI/NIE del trabajador
   (si no aparece ninguno) o súbelo a mano a su carpeta.""",
    OTROS_FORMATOS: """\
Archivos que no se pueden leer (ni PDF, ni Word, ni foto).
   Qué hacer: pásalos a PDF y vuelve a soltarlos, o bórralos.""",
    SIN_ASIGNAR: f"""\
Documentos (contratos, certificados…) en los que no está claro de quién son.
   Qué hacer: mira su Motivo.txt y suéltalos en «{SUBIR}» dentro de una carpeta con el
   DNI/NIE del trabajador (p. ej. 48392017V).""",
    CON_ERROR: """\
No se pueden leer (PDF roto o protegido) o han fallado varias veces.
   Qué hacer: ábrelos y, si están bien, vuelve a soltarlos.""",
}
_CON_USUARIO = f"""\
Ya tiene usuario, pero hay que decidir a mano (no se encuentra el mes o parece repetida): mira su Motivo.txt.
   Si falta el mes, métela en una carpeta llamada como el mes (p. ej. 2025-03) dentro de «{SUBIR}»."""
_SIN_USUARIO = """\
Esta persona NO tiene usuario.
   Qué hacer: dale de alta en el panel con ese documento. Lo suyo se repartirá solo en menos de un minuto."""


def actualizar(g, trabajadores):
    bloques = []
    for e in g.nc.listar(g.ruta(REVISAR)):
        archivos = [a["nombre"] for a in g.nc.listar(e["ruta"]) if a["nombre"] != MOTIVO] if e["carpeta"] else []
        if archivos:
            tiene_usuario = documento_de_carpeta(e["nombre"]) in trabajadores
            que_hacer = _QUE_HACER.get(e["nombre"]) or (_CON_USUARIO if tiene_usuario else _SIN_USUARIO)
            cabecera = f"■ {e['nombre']}  ({len(archivos)} archivo{'s' if len(archivos) > 1 else ''})"
            bloques.append("\n".join((cabecera, f"   {que_hacer}", *(f"     - {a}" for a in archivos))))
    if bloques:
        texto = (
            "PENDIENTES DE REVISAR\n=====================\n"
            "Este documento se actualiza solo. Cuando arregles cada caso, desaparece de la lista.\n\n"
            + "\n\n".join(bloques)
            + "\n"
        )
    else:
        texto = "No hay nada pendiente: está todo repartido.\n"
    g.escribir_si_cambia(g.ruta(REVISAR, PENDIENTES), texto)
