"""De quién es un documento. Lo decide SOLO el DNI, NIE o pasaporte: hay personas que se llaman exactamente igual.

Muchos papeles llevan también el DNI de quien firma por la empresa, que puede ser otro trabajador. Ante la duda no se
asigna: que alguien lo revise es mucho mejor que enseñarle a uno los papeles de otro."""

import re
from collections import defaultdict

from ..alias import leer_alias, resolver_alias
from ..identidad import (
    UNA_LISTA,
    buscar_documentos,
    mal_escritos,
    pasaportes,
    pasaportes_rotulados,
    patron_con_separadores,
    sin_acentos,
)
from .maqueta import rotulos_de

_EMPRESA, _QUIZA_EMPRESA, _PERSONA, _TRABAJADOR = "empresa", "quizá empresa", "persona", "trabajador"

# En la frase de un documento, lo que dice que es de quien firma por la empresa…
_REPRESENTA = re.compile(
    r"EN (?:SU )?(?:NOMBRE|REPRESENTACION)\b|REPRESENTANTE (?:LEGAL|DE LA)|APODERAD"
    r"|\(R$"  # la firma digital de una empresa: «12345678Z ANTONIO RUIZ (R: B12345674)»
)
_CERTIFICA = re.compile(r"[^.;:]{0,60}\b(?:CERTIFICA|HACE CONSTAR)\b")
_CARGO = re.compile(r"ADMINISTRADOR|GERENTE|PROPIETARI|EMPLEADOR|REPRESENTA|DIRECTOR")
_FIRMA = re.compile(r"\b(?:FIRMA|SELLO|POR LA EMPRESA|FDO)\b")
# …y lo que dice que es del trabajador
_DEL_TRABAJADOR = re.compile(r"\b(?:TRABAJADOR|EMPLEAD[OA]|RECIBI|PERCEPTOR|INTERESAD[OA])")
_ANTES_DEL_TRABAJADOR = re.compile(
    r"\b(?:TRABAJADOR(?:/?A)?|EMPLEAD[OA]|DE OTRA PARTE|CONTRATA A)\b(?:[^;.]|\.(?=\S)){0,60}$"
)
_COMO_TRABAJADOR = re.compile(r"[^;.]{0,60}\b(?:EN ADELANTE|EN CALIDAD DE|COMO)\W+(?:EL |LA )?TRABAJADOR")

_CERCA = 100  # letras que se miran a cada lado
_SE_NOMBRAN = 5  # documentos que se escriben en un motivo
_TRATAMIENTO = r"\bD(?:A|ON|ONA|NA)?\b"
_OTRO_DOCUMENTO = r"\b[XYZ]?\d{7,8}-?[A-Z]\b"
_FIN_DE_FRASE = rf"[;:]|\.\s|\n\s*\n|\bDE (?:OTRA|UNA) PARTE\b|{_OTRO_DOCUMENTO}|{_TRATAMIENTO}"
_ANTES = rf"{_FIN_DE_FRASE}|\bCERTIFICA\b|\bCONTRATA A\b|\bY\b"
_DESPUES = rf"{_FIN_DE_FRASE}|\bPOR LA EMPRESA\b"


def documentos_en(lecturas, trabajadores, de_ocr=False):
    """Los documentos de las personas de una nómina, sin el de quien firma por la empresa; los que se corrigieron, ya
    con el número actual. «lecturas»: su texto tal como viene y tal como se ve. En una de las dos puede salir
    desordenado y parecer que firma quien no es."""
    firma = defaultdict(set)  # documento → si en cada lectura parece el de quien firma
    for texto in filter(None, lecturas):
        plano, encontrados = _preparar(texto), _encontrados(texto, trabajadores, de_ocr)
        if len(encontrados) > UNA_LISTA:
            return encontrados
        for doc in encontrados:
            firma[doc].add(_por_la_empresa(*_frase(plano, doc)))
    seguros = {doc for doc, veces in firma.items() if veces == {False}}
    dudosos = {doc for doc, veces in firma.items() if veces == {True, False}}
    return resolver_alias(seguros or dudosos, trabajadores)


def duda_sobre(doc, texto, maqueta):
    """Por qué una nómina podría no ser suya aunque el suyo sea el único documento que se lee; "" si no hay dudas."""
    rotulos = [sin_acentos(r) for r in rotulos_de(maqueta, re.compile(patron_con_separadores(doc)))]
    if rotulos and all(_FIRMA.search(r) and not _DEL_TRABAJADOR.search(r) for r in rotulos):
        return f"solo aparece {doc} en la firma, y puede ser de quien firma por la empresa"
    return _otro_mal_escrito(doc, texto)


def de_quien(texto, trabajadores, de_ocr=False):
    """Devuelve (documento del trabajador o None, motivo si no se sabe, documentos de personas que aparecen)."""
    plano, encontrados = _preparar(texto), _encontrados(texto, trabajadores, de_ocr)
    if len(encontrados) > UNA_LISTA:
        return None, f"es una lista de personal: aparecen {enumerar(encontrados)}", encontrados
    papeles = {d: _papel(plano, d) for d in encontrados}
    personas = _personas(papeles)
    actuales = resolver_alias(personas, trabajadores)
    suyos, desconocidos = sorted(actuales & trabajadores.keys()), sorted(actuales - trabajadores.keys())
    if suyos and len(actuales) > 1:
        return None, f"no está claro de quién es: aparecen {enumerar(suyos + desconocidos)}", actuales
    if suyos and _QUIZA_EMPRESA in papeles.values() and not papeles.keys() - personas:
        return None, f"solo aparece {suyos[0]}, que podría ser quien firma por la empresa", actuales
    if suyos:
        duda = _otro_mal_escrito(suyos[0], texto)
        return (None if duda else suyos[0]), duda, actuales
    if desconocidos:
        return None, f"documento {enumerar(desconocidos)} NO está dado de alta", actuales
    if papeles:
        return None, "solo aparece el documento de quien firma por la empresa", actuales
    return None, "no aparece ningún DNI/NIE/pasaporte de un trabajador", actuales


def _personas(papeles):
    """Sin quien firma por la empresa. A quien solo «quizá» firme se le quita si está claro quién es el trabajador."""
    trabajador = {d for d, papel in papeles.items() if papel == _TRABAJADOR}
    if len(trabajador) == 1 and _PERSONA not in papeles.values():
        return trabajador
    return {d for d, papel in papeles.items() if papel != _EMPRESA}


def _encontrados(texto, trabajadores, de_ocr):
    conocidos = pasaportes(trabajadores) | leer_alias().keys()
    return buscar_documentos(texto, conocidos) | pasaportes_rotulados(texto, de_ocr)


def _otro_mal_escrito(doc, texto):
    """El otro puede ser el del trabajador, y este el de quien firma. Si son casi iguales, es el mismo mal leído."""
    otros = sorted(m for m in mal_escritos(texto) if sum(a != b for a, b in zip(m, doc, strict=False)) > 2)
    return f"además de {doc} aparece {enumerar(otros)}, con una letra que no le toca" if otros else ""


def enumerar(documentos):
    """«A, B, C, D, E y 295 más»"""
    otros = len(documentos) - _SE_NOMBRAN
    return ", ".join(sorted(documentos)[:_SE_NOMBRAN]) + (f" y {otros} más" if otros > 0 else "")


def _preparar(texto):
    """Sin acentos ni columnas y con las firmas («La empresa: D. Antonio Ruiz») dichas siempre igual."""
    plano = re.sub(r"\b(D|DNA|SR|SRA)\.\s*", r"\1 ", re.sub(r" {2,}", "  ", sin_acentos(texto)))
    firma = r"\b(?:POR LA EMPRESA\b|LA EMPRESA\s*:|REPRESENTADA POR\b)"
    return re.sub(rf"{firma}[\s:,]*(?:{_TRATAMIENTO}\s*)?", "POR LA EMPRESA ", plano)


def _papel(plano, doc):
    empieza, acaba = _donde(plano, doc)
    frase = _frase(plano, doc)
    if _por_la_empresa(*frase) or _CERTIFICA.match(plano, acaba):
        return _EMPRESA
    desde_el_anterior = re.split(_OTRO_DOCUMENTO, plano[max(0, empieza - _CERCA) : empieza])[-1]
    if _ANTES_DEL_TRABAJADOR.search(desde_el_anterior) or _COMO_TRABAJADOR.match(plano, acaba):
        return _TRABAJADOR
    return _QUIZA_EMPRESA if any(map(_CARGO.search, frase)) else _PERSONA


def _por_la_empresa(antes, despues):
    """«Por la empresa» va siempre delante del número; con el rótulo del trabajador también delante, no se sabe."""
    rotulo = "POR LA EMPRESA" in antes and not _DEL_TRABAJADOR.search(antes)
    return rotulo or bool(_REPRESENTA.search(antes) or _REPRESENTA.search(despues))


def _frase(plano, doc):
    """(lo de antes, lo de después) en la frase donde sale por primera vez, que es donde se presenta a la persona:
    «D. Antonio Ruiz, con DNI 12345678Z, en representación de…»."""
    empieza, acaba = _donde(plano, doc)
    antes = re.split(_ANTES, plano[max(0, empieza - _CERCA) : empieza])[-1]
    return antes, re.split(_DESPUES, plano[acaba : acaba + _CERCA])[0]


def _donde(plano, doc):
    m = re.search(patron_con_separadores(doc), plano)
    return m.span() if m else (0, 0)
