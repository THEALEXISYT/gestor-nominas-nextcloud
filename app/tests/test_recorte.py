"""En la nómina que se lleva cada uno no puede ir nada de los demás, ni siquiera escondido dentro del archivo."""

import io

import pytest
from papeles import ANA, LUIS, nomina, pdf
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
    RectangleObject,
    StreamObject,
    TextStringObject,
)

from nominas.lectura.archivo import leer

SECRETO = "9.999,99"


def nombres(**pares):
    return DictionaryObject({NameObject(f"/{clave}"): valor for clave, valor in pares.items()})


def dibujo(contenido, **claves):
    creado = DecodedStreamObject()
    creado.set_data(contenido.encode())
    creado.update(nombres(Type=NameObject("/XObject"), Subtype=NameObject("/Form"), **claves))
    creado[NameObject("/BBox")] = RectangleObject((0, 0, 595, 842))
    return creado


def anotar(pagina, **claves):
    nota = nombres(Rect=RectangleObject((0, 0, 9, 9)), **claves)
    pagina[NameObject("/Annots")] = ArrayObject([nota])


def enlace(w, ana, luis):
    anotar(ana, Subtype=NameObject("/Link"), Dest=ArrayObject([luis.indirect_reference, NameObject("/Fit")]))


def nota_de_otra_pagina(w, ana, luis):
    anotar(ana, Subtype=NameObject("/Text"), P=luis.indirect_reference)


def formulario(w, ana, luis):
    campo = nombres(T=TextStringObject("importe"), Kids=ArrayObject())
    for pagina, valor in ((ana, "1"), (luis, SECRETO)):
        anotar(pagina, Subtype=NameObject("/Widget"), V=TextStringObject(valor), Parent=w._add_object(campo))
        campo["/Kids"].append(w._add_object(pagina["/Annots"][0]))


def almacen_comun(w, ana, luis):
    """Los dibujos de todas las páginas en el mismo sitio, y uno dentro de otro."""
    todos = nombres(De0=w._add_object(dibujo("BT ET")), De1=w._add_object(dibujo(f"BT ({SECRETO}) Tj ET")))
    comun = w._add_object(nombres(XObject=todos, Font=ana["/Resources"]["/Font"]))
    todos[NameObject("/Fuera")] = w._add_object(dibujo("/De0 Do", Resources=comun))
    ana[NameObject("/Contents")] = w._add_object(dibujo(ana.get_contents().get_data().decode() + "\n/Fuera Do"))
    ana[NameObject("/Resources")] = luis[NameObject("/Resources")] = comun


def javascript(w, ana, luis):
    ana[NameObject("/AA")] = nombres(O=nombres(S=NameObject("/JavaScript"), JS=TextStringObject(SECRETO)))


def todo_lo_que_hay(contenido):
    lector = PdfReader(io.BytesIO(contenido))
    objetos = [lector.get_object(n) for n in range(1, lector.trailer["/Size"])]
    return "\n".join(f"{o}{o.get_data() if isinstance(o, StreamObject) else ''}" for o in objetos)


@pytest.mark.parametrize("trampa", [enlace, nota_de_otra_pagina, formulario, almacen_comun, javascript])
def test_nada_de_los_demas(tmp_path, trampa):
    escritor = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf(nomina(ANA), nomina(LUIS, neto=SECRETO)))))
    trampa(escritor, *escritor.pages)
    escritor.write(tmp_path / "todas.pdf")
    assert SECRETO in todo_lo_que_hay((tmp_path / "todas.pdf").read_bytes())
    suya = leer(tmp_path / "todas.pdf", con_ocr=False).recortar([1])
    dentro = todo_lo_que_hay(suya)
    assert SECRETO not in dentro and LUIS[0] not in dentro
    assert ANA[0] in PdfReader(io.BytesIO(suya)).pages[0].extract_text()


def test_lo_escrito_en_un_formulario_no_se_pierde(tmp_path):
    escritor = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf(["CONTRATO"]))))
    campo = escritor._add_object(nombres(T=TextStringObject("NIF"), V=TextStringObject(ANA[0])))
    anotar(escritor.pages[0], Subtype=NameObject("/Widget"), Parent=campo)
    escritor.write(tmp_path / "a.pdf")
    (tmp_path / "b.pdf").write_bytes(leer(tmp_path / "a.pdf", con_ocr=False).recortar([1]))
    assert f"NIF: {ANA[0]}" in leer(tmp_path / "b.pdf", con_ocr=False).texto
