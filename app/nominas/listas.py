"""Listas de trabajadores en CSV o Excel, tal como salen de cada programa: las columnas se reconocen por su título, en
cualquier orden, y puede haber otras cosas encima o en otras hojas."""

import csv
import io
import re
import zipfile
from itertools import islice

from openpyxl import load_workbook

from .identidad import duda_de_pasaporte, letra_esperada, normalizar_documento, sin_acentos, tipo_documento
from .lectura.nombres import en_orden, limpiar, problema_de

EXTENSIONES = (".csv", ".xlsx", ".xlsm")
EJEMPLO = {"documento": "X1234567L", "nombre": "Nombre", "apellidos": "Apellidos"}  # fila de la plantilla

# Topes: un Excel trampa de pocos KB puede ocupar varios GB al abrirlo
_ABIERTO = 50 * 1024 * 1024
_FILAS, _COLUMNAS = 10_000, 60
_ANTES_DEL_TITULO = 20  # filas en las que puede haber otras cosas

_DOCUMENTO = re.compile(r"\b(?:documento|dni|nie|nif|pasaporte|identificacion)\b")
_DE_OTRA_COSA = re.compile(r"\b(?:empresa|tipo|fecha|caducidad|validez|expedicion|pais|centro)\b")
_NOMBRE = {
    "completo": r"(?:nombre|apellidos)(?: y)? (?:nombre|apellidos)|nombre completo"
    r"|(?:nombre (?:del? )?(?:la )?)?(?:trabajador|empleado)(?: ?a)?",
    "nombre": r"nombre(?: de pila)?",
    "apellidos": r"apellidos?|(?:primer|1o|1er|1) apellido|apellido (?:1|primero)",
    "segundo": r"(?:segundo|2o|2) apellido|apellido (?:2|segundo)",
}


class ErrorLista(Exception):
    """El archivo no se puede leer como lista."""


def leer_trabajadores(ruta):
    """Devuelve ({documento: ficha}, [errores]). Lanza ErrorLista si no es una lista."""
    for filas in _hojas_csv(ruta) if ruta.suffix.lower() == ".csv" else _hojas_excel(ruta):
        for n, fila in enumerate(filas[:_ANTES_DEL_TITULO]):
            columnas = _columnas(fila, filas[n + 1 :])
            if columnas and sum(map(any, filas)) >= _FILAS:
                raise ErrorLista(f"tiene más de {_FILAS} filas")
            if columnas:
                return _trabajadores(filas[n + 1 :], columnas, primera=n + 2)
    raise ErrorLista("no encuentro la fila con los títulos de las columnas: hacen falta «documento» y «nombre»")


def _hojas_excel(ruta):
    try:
        with zipfile.ZipFile(ruta) as z:
            if sum(i.file_size for i in z.infolist()) > _ABIERTO:
                raise ErrorLista("el Excel es demasiado grande para ser una lista de trabajadores")
        return [
            [list(map(_texto, fila)) for fila in hoja.iter_rows(max_row=_FILAS, max_col=_COLUMNAS, values_only=True)]
            for hoja in load_workbook(ruta, read_only=True, data_only=True).worksheets
        ]
    except ErrorLista:
        raise
    except Exception as e:  # openpyxl lanza de todo con un Excel mal hecho
        raise ErrorLista("el Excel está dañado o protegido con contraseña") from e


def _texto(celda):
    """Excel guarda algunos números enteros con decimales: 48392017.0"""
    if isinstance(celda, float) and celda.is_integer():
        celda = int(celda)
    return "" if celda is None else str(celda)


def _hojas_csv(ruta):
    crudo = ruta.read_bytes()
    if crudo.startswith((b"\xff\xfe", b"\xfe\xff")):  # «Texto Unicode» de Excel
        texto = crudo.decode("utf-16", "replace")
    else:
        try:
            texto = crudo.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = crudo.decode("cp1252", "replace")  # Excel en Windows
    principio = "\n".join(texto.splitlines()[:_ANTES_DEL_TITULO])
    separador = max(";,\t|", key=principio.count)
    try:
        return [list(islice(csv.reader(io.StringIO(texto), delimiter=separador), _FILAS))]
    except csv.Error as e:
        raise ErrorLista("el CSV está dañado") from e


def _columnas(titulos, filas):
    """Dónde está cada cosa: {"documento": 0, "nombre": 2…}; None si no es la fila de los títulos."""
    titulos = [" ".join(re.sub(r"[^a-z0-9]+", " ", sin_acentos(t).lower().replace(".", "")).split()) for t in titulos]
    documentos = [i for i, t in enumerate(titulos) if _DOCUMENTO.search(t) and not _DE_OTRA_COSA.search(t)]
    columnas = {
        que: next(i for i, t in enumerate(titulos) if re.fullmatch(patron, t))
        for que, patron in _NOMBRE.items()
        if any(re.fullmatch(patron, t) for t in titulos)
    }
    if not documentos or not columnas.keys() & {"nombre", "completo"}:
        return None
    # Puede haber varias que se llamen parecido («NIF», «DNI»): la buena es la que tiene más documentos distintos
    distintos = {i: len({f[i] for f in filas if i < len(f) and _vale(normalizar_documento(f[i]))}) for i in documentos}
    return {"documento": max(documentos, key=distintos.get), **columnas}


def _vale(doc):
    return bool(tipo_documento(doc)) and not duda_de_pasaporte(doc)


def _trabajadores(filas, columnas, primera):
    trabajadores, errores = {}, []
    for n, fila in enumerate(filas, start=primera):
        celda = {que: limpiar(fila[i]) if i < len(fila) else "" for que, i in columnas.items()}
        doc, nombre = normalizar_documento(celda["documento"]), _nombre(celda)
        if not (doc or nombre) or celda.items() >= EJEMPLO.items():
            continue
        problema = _problema(celda["documento"], doc, nombre)
        otro = trabajadores.get(doc)
        if not problema and otro and otro["nombre"].lower() != nombre.lower():
            problema = f"documento {doc} repetido ({nombre} / {otro['nombre']})"
        if problema:
            errores.append(f"Fila {n}: {problema}")
        else:
            trabajadores[doc] = {"documento": doc, "tipo": tipo_documento(doc), "nombre": nombre}
    return trabajadores, errores


def _nombre(celda):
    suelto = " ".join(filter(None, (celda.get(que, "") for que in ("nombre", "apellidos", "segundo"))))
    return en_orden(celda.get("completo") or suelto)


def _problema(escrito, doc, nombre):
    """Por qué no se puede dar de alta esa fila; "" si se puede."""
    if not tipo_documento(doc):
        letra = letra_esperada(doc) or letra_esperada(f"{doc}A")
        pista = f"con ese número la letra sería la {letra}" if letra else "¿letra mal puesta o número incompleto?"
        return f"documento '{escrito}' de {nombre or '?'} no es válido ({pista})"
    if duda := duda_de_pasaporte(doc):
        return f"documento '{escrito}' de {nombre or '?'} {duda}; si es su pasaporte, dale de alta en el panel"
    del_nombre = problema_de(nombre)
    return f"{doc}: {del_nombre}" if del_nombre else ""
