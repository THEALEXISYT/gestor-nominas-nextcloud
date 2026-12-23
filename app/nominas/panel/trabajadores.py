"""La lista de trabajadores y la ficha de cada uno."""

import logging

from flask import Blueprint, redirect, render_template, request, url_for

from ..claves import generar_password
from ..identidad import duda_de_pasaporte, letra_esperada, normalizar_documento, tipo_documento
from ..lectura.nombres import limpiar, problema_de
from ..nube import ErrorNextcloud
from ..reparto import Ocupado, accesos, actividad, altas, cambios
from ..reparto.protegidas import es_protegida
from .accesos import mostrar_acceso
from .comunes import enlace_nominas, gestion, trabajador_o_404, usuario
from .consulta import ESTADOS, HOJAS, ORDENES_TRABAJADORES, TIPOS, ConsultaTrabajadores
from .excel import descarga

bp = Blueprint("trabajadores", __name__)
bp.app_template_global()(enlace_nominas)

log = logging.getLogger(__name__)

_COLUMNAS = ("Nombre", "Documento", "Tipo", "Estado", "Alta")
_OCUPADO = ("aviso", "Ahora mismo se están repartiendo archivos. Prueba de nuevo en unos minutos.")


@bp.get("/")
def lista(msg=None, formulario=None):
    g = gestion()
    trabajadores = g.nc.trabajadores()
    con_hoja = accesos.visibles(g, trabajadores)
    consulta = ConsultaTrabajadores.de(request.form)
    return render_template(
        "trabajadores.html",
        trabajadores=consulta.aplicar(trabajadores.values(), con_hoja, _altas()),
        total=len(trabajadores),
        consulta=consulta,
        estados=ESTADOS,
        tipos=TIPOS,
        hojas=HOJAS,
        ordenes=ORDENES_TRABAJADORES,
        con_hoja=con_hoja,
        alta_automatica=g.alta_automatica,
        msg=msg,
        formulario=formulario or {},
    )


@bp.post("/trabajadores")
def buscar():
    """La lista filtrada. Por POST: lo que se busca no queda en la dirección."""
    return lista()


@bp.route("/trabajadores.csv", methods=["GET", "POST"])
def excel():
    g = gestion()
    trabajadores = g.nc.trabajadores()
    consulta = ConsultaTrabajadores.de(request.form)
    elegidos = consulta.aplicar(trabajadores.values(), accesos.visibles(g, trabajadores), _altas())
    filas = (
        (
            t["nombre"],
            t["documento"],
            TIPOS[t["tipo"]],
            "Activo" if t["activo"] else "De baja",
            t["alta"].replace("T", " "),
        )
        for t in elegidos
    )
    return descarga("trabajadores.csv", _COLUMNAS, filas)


def _altas():
    """Cuándo se dio de alta cada documento, según el registro."""
    return {a["documento"]: a["fecha"] for a in actividad.ultimas() if a["que"] == actividad.ALTA}


def _problema(doc):
    """Por qué no se puede dar de alta ese documento: un mensaje, o None si está bien. Lo que quizá no sea un pasaporte
    se admite si se confirma."""
    if not tipo_documento(doc):
        letra = letra_esperada(doc)
        pista = f" Con ese número la letra sería «{letra}»." if letra else " Revisa el número y la letra."
        return "mal", f"El documento «{doc}» no es válido.{pista}"
    duda = duda_de_pasaporte(doc)
    if duda and "confirmado" not in request.form:
        return "confirmar", f"El documento «{doc}» {duda}. Si de verdad es su pasaporte, marca la casilla y repite."
    return None


def _problema_del_nombre(nombre):
    problema = problema_de(nombre)
    return ("mal", f"{problema.capitalize()}.") if problema else None


@bp.post("/alta")
def alta():
    g, formulario = gestion(), request.form
    doc = normalizar_documento(formulario.get("documento"))
    nombre = limpiar(f"{formulario.get('nombre', '')} {formulario.get('apellidos', '')}")
    problema = _problema(doc) or _problema_del_nombre(nombre)
    if problema:
        return lista(problema, formulario)
    trabajadores = g.nc.trabajadores()
    try:
        nuevo = None if doc in trabajadores else altas.dar_de_alta(g, doc, nombre)
    except ErrorNextcloud as e:
        return lista(("mal", f"No se pudo crear: {e}"), formulario)
    if not nuevo:
        return render_template("ya_existe.html", doc=doc, t=g.nc.trabajadores().get(doc))
    ficha, password = nuevo
    tocayos = [t["documento"] for t in trabajadores.values() if t["nombre"].lower() == nombre.lower()]
    aviso = (
        f"Ojo: ya había otra persona llamada «{nombre}» ({', '.join(tocayos)}). Como el documento es distinto, son "
        "usuarios distintos y cada uno ve solo sus nóminas."
        if tocayos
        else None
    )
    return mostrar_acceso(ficha, password, "Trabajador dado de alta", aviso)


@bp.get("/trabajador/<doc>")
def ficha(doc, msg=None):
    g, t = gestion(), trabajador_o_404(doc)
    otros = sorted(set(t["grupos"]) - {g.nc.grupo})
    protegida = es_protegida(g, t["uid"], t["grupos"])
    return render_template("ficha.html", t=t, otros_grupos=otros, protegida=protegida, msg=msg)


@bp.post("/trabajador/<doc>")
def cambiar_nombre(doc):
    t, nombre = trabajador_o_404(doc), limpiar(request.form.get("nombre", ""))
    problema = _problema_del_nombre(nombre)
    if problema:
        return ficha(doc, problema)
    if nombre != t["nombre"]:
        try:
            cambios.cambiar_nombre(gestion(), t, nombre)
        except Ocupado:
            return ficha(doc, _OCUPADO)
        except ErrorNextcloud as e:
            return ficha(doc, ("mal", f"No se pudo cambiar: {e}"))
    return ficha(doc, ("ok", "Cambios guardados."))


@bp.post("/trabajador/<doc>/documento")
def corregir_documento(doc):
    g, t = gestion(), trabajador_o_404(doc)
    nuevo, password = normalizar_documento(request.form.get("documento")), generar_password()
    problema = _problema(nuevo)
    if problema:
        return ficha(doc, problema)
    if nuevo == t["documento"]:
        return ficha(doc, ("mal", "Es el mismo documento que ya tiene."))
    try:
        juntados = cambios.corregir_documento(g, t, nuevo, password, recordar="recordar" in request.form)
    except Ocupado:
        return ficha(doc, _OCUPADO)
    except ErrorNextcloud as e:
        return ficha(doc, ("mal", f"No se pudo cambiar: {e}"))
    if juntados:
        texto = (
            f"Ya había un trabajador con el documento {nuevo}. Se han juntado las nóminas de los dos en él y se ha "
            f"borrado el usuario {t['documento']}. Su contraseña no cambia: su hoja sigue en la lista."
        )
        return ficha(nuevo, ("ok", texto))
    corregida = {**t, "documento": nuevo, "uid": nuevo, "tipo": tipo_documento(nuevo)}
    accesos.guardar(g, corregida, password)
    aviso = (
        f"Documento corregido: antes {t['documento']}, ahora {nuevo}. Su usuario es el documento nuevo; la hoja y la "
        "contraseña anteriores ya no valen. Sus nóminas se han pasado a su carpeta nueva."
    )
    return mostrar_acceso(corregida, password, "Contraseña nueva creada", aviso)


@bp.post("/trabajador/<doc>/estado")
def estado(doc):
    t = trabajador_o_404(doc)
    activar = request.form.get("activo") == "1"
    try:
        (cambios.reactivar if activar else cambios.dar_de_baja)(gestion(), t)
    except ErrorNextcloud as e:
        return ficha(doc, ("mal", str(e)))
    if activar:
        return ficha(doc, ("ok", "Reactivado: ya puede volver a entrar con su hoja."))
    return ficha(doc, ("ok", "Dado de baja: ya no puede entrar. Sus nóminas se conservan."))


@bp.get("/trabajador/<doc>/borrar")
def confirmar_borrado(doc, msg=None):
    """Se explica qué se pierde y hay que teclear el documento."""
    nc, t = gestion().nc, trabajador_o_404(doc)
    archivos = len(nc.archivos_bajo(nc.carpeta_trabajador(t["uid"])))
    return render_template("borrar.html", t=t, archivos=archivos, msg=msg)


@bp.post("/trabajador/<doc>/borrar")
def borrar(doc):
    t = trabajador_o_404(doc)
    if normalizar_documento(request.form.get("confirmacion")) != t["documento"]:
        return confirmar_borrado(doc, ("mal", "Lo escrito no coincide con su documento. No se ha borrado nada."))
    try:
        cambios.borrar_trabajador(gestion(), t)
    except Ocupado:
        return confirmar_borrado(doc, _OCUPADO)
    except ErrorNextcloud as e:
        return confirmar_borrado(doc, ("mal", str(e)))
    log.info("%s ha borrado al trabajador %s", usuario(), t["documento"])
    return render_template("borrado.html", nombre=t["nombre"])


@bp.post("/trabajador/<doc>/password")
def nueva_password(doc):
    t = trabajador_o_404(doc)
    if not t["activo"]:
        return redirect(url_for(".ficha", doc=t["documento"]), 303)
    try:
        password = accesos.nueva_password(gestion(), t)
    except ErrorNextcloud as e:
        return ficha(doc, ("mal", str(e)))
    return mostrar_acceso(t, password, "Contraseña nueva creada")
