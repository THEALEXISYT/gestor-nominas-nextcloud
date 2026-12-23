"""Separar las nóminas que vienen juntas en un PDF y reconocer las que ya se habían leído."""

import hashlib
import re
from dataclasses import dataclass, field

from ..identidad import letra_esperada, mal_escritos
from ..periodo import detectar_periodo
from . import ocr
from .titular import documentos_en, duda_sobre, enumerar

# Lo que se deja en «Revisar a mano» con estos nombres lo decide una persona: no se reintenta solo
SIN_MES = "Sin mes - "
REPETIDA = "Posible repetida - "

_SE_EXPLICAN = 3  # documentos mal escritos
_IMPORTE = re.compile(r"\d{1,3}(?:\.\d{3})*,\d{2}|\d{1,2}/\d{1,2}/20\d{2}")  # cantidades y fechas


@dataclass
class Paginas:
    """Unas páginas de un archivo, con lo que se ha leído en ellas."""

    archivo: object
    numeros: list[int]
    textos: list[str]
    maqueta: str  # la de la primera
    periodo: tuple[int, int] | None

    @property
    def texto(self):
        return "\n".join(self.textos)

    @property
    def donde(self):
        """«3», «1-4», «2,4,6» o «2 y 30 más»."""
        primera, cuantas = self.numeros[0], len(self.numeros)
        if cuantas > 2 and self.numeros[-1] - primera == cuantas - 1:
            return f"{primera}-{self.numeros[-1]}"
        return ",".join(map(str, self.numeros)) if cuantas <= 6 else f"{primera} y {cuantas - 1} más"

    def pdf(self):
        return self.archivo.lectura.recortar(self.numeros)


@dataclass
class Nomina(Paginas):
    doc: str

    def huella(self, anio, mes):
        """Identifica la nómina para no guardarla dos veces. Está escrita en el registro: no cambiar la fórmula."""
        contenido = f"{anio}-{mes}|{self.archivo.etiqueta}|" + "\f".join(self.textos)
        return hashlib.sha256(contenido.encode()).hexdigest()[:20]

    def importes(self):
        """Cantidades y fechas: lo que mejor la identifica cuando el texto viene de un OCR."""
        return sorted(_IMPORTE.findall(" ".join(self.textos)))

    def dudosa(self, motivo, prefijo):
        return Dudosa(self.archivo, self.numeros, self.textos, self.maqueta, self.periodo, motivo, [self.doc], prefijo)


@dataclass
class Dudosa(Paginas):
    """Páginas que no se pueden repartir sin que alguien haga algo."""

    motivo: str
    documentos: list[str] = field(default_factory=list)
    prefijo: str = ""


def clasificar(archivo, trabajadores):
    """Separa las nóminas de un archivo. Devuelve ([Nomina], [Dudosa])."""
    nominas, dudosas, anterior = [], [], None
    lectura, de_su_carpeta = archivo.lectura, archivo.dueno_de_su_carpeta(trabajadores)
    for numero, (texto, maqueta) in enumerate(zip(lectura.paginas, lectura.maquetas, strict=True), start=1):
        doc, documentos, motivo = dueno(texto, maqueta, trabajadores, lectura)
        if not documentos and texto.strip():
            doc = de_su_carpeta
        periodo = detectar_periodo(texto, maqueta)
        # Es la segunda hoja de la misma nómina solo si no cambia el mes: el año entero de una persona en un PDF
        # son doce nóminas
        if doc and anterior and anterior.doc == doc and periodo in (None, anterior.periodo):
            anterior.numeros.append(numero)
            anterior.textos.append(texto)
        elif doc:
            anterior = Nomina(archivo, [numero], [texto], maqueta, periodo, doc)
            nominas.append(anterior)
        else:
            anterior = None
            dudosas.append(Dudosa(archivo, [numero], [texto], maqueta, periodo, motivo, sorted(documentos)))
    return nominas, dudosas


def dueno(texto, maqueta, trabajadores, lectura):
    """De quién es una página: (documento de un trabajador o None, documentos que aparecen, motivo si no se sabe)."""
    documentos = documentos_en((texto, maqueta), trabajadores, lectura.ocr)
    if len(documentos) == 1:
        (doc,) = documentos
        if duda := duda_sobre(doc, texto, maqueta):
            return None, set(), duda
        if doc in trabajadores:
            return doc, documentos, ""
    return None, documentos, _motivo(texto, documentos, trabajadores, lectura)


def _motivo(texto, documentos, trabajadores, lectura):
    if not texto.strip():
        if lectura.ocr_fallido:
            return "página sin texto (escaneada) y el OCR no ha podido leerla"
        if ocr.disponible():
            return "página sin texto: el OCR no ha encontrado nada legible (¿página en blanco o foto muy mala?)"
        return "página sin texto (¿PDF escaneado como imagen?)"
    if not documentos:
        mal = sorted(mal_escritos(texto))[:_SE_EXPLICAN]
        letras = (f"«{doc}» no es válido, con ese número la letra sería la {letra_esperada(doc)}" for doc in mal)
        return "; ".join(letras) or "no aparece ningún DNI/NIE/pasaporte"
    if len(documentos) > 1:
        return f"aparecen varios documentos: {enumerar(documentos)}"
    de_escaneo = " (leído con OCR de un escaneo: compruébalo y, si está bien, dale de alta en el panel)"
    return f"documento {', '.join(documentos)} NO está dado de alta" + (de_escaneo if lectura.ocr else "")


def buscar_igual(importes, de_ocr, guardadas):
    """Busca otra lectura de la misma nómina entre las guardadas de esa persona y mes.

    El OCR nunca lee dos veces lo mismo: se comparan las cantidades y fechas, no el texto. Entre dos PDF con
    texto propio no se mira: ahí un cambio es una corrección. Devuelve (la guardada o None, si es seguro)."""
    parecida = None
    for guardada in guardadas:
        if not (de_ocr or guardada["ocr"]):
            continue
        if len(importes) >= 5 and importes == guardada["importes"]:
            return guardada, True
        estas, esas = set(importes), set(guardada["importes"])
        if estas and esas and len(estas & esas) / len(estas | esas) >= 0.6:
            parecida = guardada
    return parecida, False
