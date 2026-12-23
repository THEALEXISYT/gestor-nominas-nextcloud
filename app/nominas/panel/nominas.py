"""Subir nóminas y documentos desde el panel, ver cómo se han repartido y el registro de lo hecho."""

import re
import shutil
import tempfile
import time
from collections import Counter
from datetime import date
from pathlib import Path

from flask import Blueprint, Response, abort, redirect, render_template, request, url_for

from ..avance import en_marcha
from ..nube import ErrorNextcloud
from ..periodo import periodo_de_nombre
from ..reparto import actividad
from ..reparto.carpetas import ENTRADA
from ..reparto.informe import Informe
from ..reparto.repartir import repartir
from ..reparto.turno import turno
from . import tareas
from .caducos import Caducos
from .comunes import enlace_carpeta, gestion, usuario
from .registro_csv import a_csv

bp = Blueprint("nominas", __name__)

_informes = Caducos(30 * 60)
_EN_PANTALLA = 500  # anotaciones del historial


@bp.get("/nominas")
def formulario(msg=None):
    return render_template("nominas.html", msg=msg, **_actividad())


@bp.get("/registro")
def pagina_registro():
    return render_template("registro.html", **_actividad())


@bp.get("/nominas/actividad")
def al_dia():
    """Lo que se está haciendo y el historial, para refrescarlos sin recargar la página."""
    return render_template("_actividad.html", **_actividad())


def _actividad():
    todas, hoy = actividad.ultimas(), date.today().isoformat()
    de_hoy = Counter(a["que"] for a in todas if a["fecha"].startswith(hoy))
    return {
        "marchas": en_marcha(),
        "usuarios_hoy": de_hoy[actividad.ALTA],
        "nominas_hoy": de_hoy[actividad.NOMINA],
        "documentos_hoy": de_hoy[actividad.DOCUMENTO],
        "historial": _filas(todas[:_EN_PANTALLA]),
    }


def _filas(anotaciones):
    return [
        {
            **a,
            "titulo": actividad.TITULOS.get(a["que"], a["que"]),
            "enlace": enlace_carpeta(a["carpeta"]) if a["carpeta"] else "",
        }
        for a in anotaciones
    ]


@bp.post("/nominas")
def subir():
    archivos = [a for _, a in request.files.items(multi=True) if a.filename]
    mes = request.form.get("mes", "").strip()
    if not archivos:
        return formulario(("mal", "No hay nada que repartir: elige PDF, Word o fotos."))
    periodo = periodo_de_nombre(mes)
    if mes and not periodo:
        return formulario(("mal", f"No se entiende el mes «{mes}». Escríbelo así: 2026-03. No se ha subido nada."))
    subida = Path(tempfile.mkdtemp(prefix="subida-"))  # al disco: entre todos pueden pesar 200 MB
    recibidos = []
    for i, archivo in enumerate(archivos):
        archivo.save(subida / str(i))
        recibidos.append((_nombre_seguro(archivo.filename), subida / str(i)))
    carpeta = _carpeta(periodo, "extra" in request.form)
    token = tareas.encargar(usuario(), "Repartiendo", _repartir, gestion(), usuario(), carpeta, recibidos, subida)
    return redirect(url_for(".trabajo", token=token), 303)


def _nombre_seguro(nombre):
    """Sin carpetas, sin caracteres que la nube no admite y sin puntos delante, que lo dejarían oculto."""
    limpio = re.sub(r'[\x00-\x1f\x7f:*?"<>|]', "_", re.split(r"[\\/]", nombre)[-1])
    return limpio.strip().lstrip(".") or "sin nombre"


def _carpeta(periodo, extra):
    """El nombre de la carpeta dice el mes, si lo han puesto, y si es una paga extra."""
    partes = [f"{periodo[0]}-{periodo[1]:02d}" if periodo else f"panel {time.strftime('%H%M%S')}"]
    return f"{ENTRADA}/{' '.join(partes + ['Paga extra'] * extra)}"


def _repartir(g, quien, carpeta, archivos, subida):
    """Si uno no se puede subir, los demás se reparten igual."""
    try:
        with turno():  # se coge antes de subir: si no, el proceso automático se los llevaría a medias
            no_subidos = _subir(g, carpeta, archivos)
            actividad.anotar(actividad.SUBIDA, detalle=f"{len(archivos) - len(no_subidos)} de {len(archivos)}")
            informe = repartir(g)
    finally:
        shutil.rmtree(subida)
    if no_subidos:
        informe = informe or Informe([nombre for nombre, _ in archivos])
        informe.fallidos += no_subidos
    return "nominas.resultado", _informes.guardar(quien, informe)


def _subir(g, carpeta, archivos):
    """Devuelve los que no se han podido, con su motivo."""
    no_subidos = []
    g.nc.crear_carpetas(carpeta)
    for nombre, local in archivos:
        try:
            with open(local, "rb") as contenido:
                g.nc.subir(f"{carpeta}/{g.nc.nombre_libre(carpeta, nombre)}", contenido)
        except ErrorNextcloud as e:
            no_subidos.append(f"{nombre}: no se ha podido subir, inténtalo otra vez ({e})")
    return no_subidos


@bp.get("/nominas/registro.csv")
def registro():
    """Todo lo anotado, no solo lo que cabe en pantalla."""
    cabeceras = {"Content-Disposition": 'attachment; filename="registro_nominas.csv"'}
    return Response(a_csv(actividad.ultimas()), mimetype="text/csv", headers=cabeceras)


@bp.get("/nominas/<token>")
def resultado(token):
    informe = _informes.buscar(token, usuario()) or abort(404)
    return render_template("nominas.html", informe=informe, **_actividad())


@bp.get("/trabajo/<token>")
def trabajo(token):
    """La espera de un trabajo en segundo plano; al acabar, a su resultado."""
    tarea = tareas.buscar(token, usuario()) or abort(404)
    if not tarea.terminada:
        registro = [a for a in actividad.ultimas(50) if a["fecha"] >= tarea.desde]
        return render_template("espera.html", titulo=tarea.titulo, avance=tarea.avance, historial=_filas(registro))
    if tarea.error:
        texto = f"No se ha podido terminar: {tarea.error}. Lo que ya estaba subido se reintenta solo."
        return render_template("error.html", texto=texto)
    pagina, resultado = tarea.resultado
    return redirect(url_for(pagina, token=resultado))
