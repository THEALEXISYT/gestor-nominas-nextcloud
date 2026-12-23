"""Archivos raros, rotos o hechos a mala idea: se leen o se dice por qué no, pero nunca se queda colgado."""

import io
import zipfile

import pytest
from papeles import ANA, nomina, pdf
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, StreamObject
from reportlab.pdfgen import canvas

from nominas.lectura import ErrorLectura, limites
from nominas.lectura.archivo import leer
from nominas.lectura.procesos import leer_varios


def leer_bytes(tmp_path, nombre, contenido):
    ruta = tmp_path / nombre
    ruta.write_bytes(contenido)
    return leer(ruta, con_ocr=False)


def con_contrasena(clave, algoritmo):
    escritor, salida = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf(nomina(ANA))))), io.BytesIO()
    escritor.encrypt(clave, owner_password="otra", algorithm=algoritmo)
    escritor.write(salida)
    return salida.getvalue()


def documento_word(partes):
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, contenido in partes.items():
            z.writestr(nombre, contenido)
    return salida.getvalue()


def pdf_con_contenido(contenido):
    """Una página que dibuja eso: comprimido no ocupa nada."""
    escritor, dibujo, salida = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf(["x"])))), StreamObject(), io.BytesIO()
    dibujo.set_data(contenido)
    escritor.pages[0][NameObject("/Contents")] = escritor._add_object(dibujo.flate_encode())
    escritor.write(salida)
    return salida.getvalue()


@pytest.mark.parametrize("algoritmo", ["RC4-128", "AES-128", "AES-256"])
def test_un_pdf_protegido_solo_para_no_editarlo_se_lee(tmp_path, algoritmo):
    assert ANA[0] in leer_bytes(tmp_path, "a.pdf", con_contrasena("", algoritmo)).texto


@pytest.mark.parametrize("algoritmo", ["RC4-128", "AES-256"])
def test_un_pdf_con_contrasena_no_se_lee(tmp_path, algoritmo):
    with pytest.raises(ErrorLectura, match="contraseña"):
        leer_bytes(tmp_path, "a.pdf", con_contrasena("secreta", algoritmo))


def test_lo_escrito_en_un_formulario_se_lee(tmp_path):
    salida = io.BytesIO()
    c = canvas.Canvas(salida)
    c.drawString(50, 700, "CONTRATO DE TRABAJO")
    c.acroForm.textfield(name="NIF_trabajador", value=ANA[0], x=50, y=650, width=200, height=20)
    c.save()
    assert f"NIF trabajador: {ANA[0]}" in leer_bytes(tmp_path, "a.pdf", salida.getvalue()).texto


def test_un_pdf_que_se_llama_como_una_foto_se_lee(tmp_path):
    lectura = leer_bytes(tmp_path, "a.jpg", pdf(nomina(ANA)))
    assert ANA[0] in lectura.texto and lectura.guardar.suffix == ".pdf"


def test_el_dni_puede_estar_solo_en_el_encabezado_de_un_word(tmp_path):
    word = documento_word({"word/document.xml": "<w:p>Hola</w:p>", "word/header1.xml": f"<w:p>{ANA[0]}</w:p>"})
    assert ANA[0] in leer_bytes(tmp_path, "a.docx", word).texto


@pytest.mark.parametrize(
    "contenido",
    [b"", b"PK\x03\x04", documento_word({"otra/cosa.xml": "x"}), documento_word({"word/document.xml": b"0" * 10**8})],
)
def test_un_word_roto_o_que_ocupa_demasiado(tmp_path, contenido):
    with pytest.raises(ErrorLectura):
        leer_bytes(tmp_path, "a.docx", contenido)


def test_una_bomba_de_texto_no_cuelga_nada(tmp_path, monkeypatch):
    monkeypatch.setattr(limites, "_SEGUNDOS", 1)
    with pytest.raises(ErrorLectura, match="pesa demasiado"):
        leer_bytes(tmp_path, "a.pdf", pdf_con_contenido(b"BT /F1 9 Tf (hola) Tj ET\n" * 2_000_000))


def test_varios_a_la_vez_y_uno_roto(tmp_path):
    contenidos = [pdf(nomina(ANA)), b"roto", pdf(nomina(ANA))]
    rutas = [tmp_path / f"{i}.pdf" for i in range(3)]
    for ruta, contenido in zip(rutas, contenidos, strict=True):
        ruta.write_bytes(contenido)
    leidos = dict(leer_varios(rutas))
    assert list(leidos) == rutas
    assert [isinstance(leido, ErrorLectura) for leido in leidos.values()] == [False, True, False]
