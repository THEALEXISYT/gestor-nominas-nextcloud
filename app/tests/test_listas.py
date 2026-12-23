"""Listas de trabajadores: cada programa las saca a su manera."""

import pytest
from openpyxl import Workbook

from nominas.listas import ErrorLista, leer_trabajadores

ANA, LUIS = "48392017V", "12345678Z"


def leer_csv(tmp_path, texto, codificacion="utf-8"):
    ruta = tmp_path / "lista.csv"
    ruta.write_bytes(texto.encode(codificacion))
    return leer_trabajadores(ruta)


def nombres(trabajadores):
    return {doc: ficha["nombre"] for doc, ficha in trabajadores.items()}


@pytest.mark.parametrize(
    "texto",
    [
        f"documento;nombre;apellidos\n{ANA};Ana;Ruiz Soto\n",
        f"D.N.I.,Nombre,Primer apellido,Segundo apellido\n{ANA},Ana,Ruiz,Soto\n",
        f"Código\tNIF\tApellidos y nombre\n1\t{ANA}\tRUIZ SOTO, ANA\n",
        "LISTADO DE PERSONAL\n\nNº documento;Trabajador\n48.392.017-v;ANA RUIZ SOTO\n",
        f"NIF;Empresa;DNI;Nombre y apellidos\nB12345674;GRUPO SL;{ANA};Ana Ruiz Soto\n",
        f"Tipo documento;Documento;Nombre;Apellidos\nDNI;{ANA};Ana;Ruiz Soto\n",
    ],
)
@pytest.mark.parametrize("codificacion", ["utf-8", "utf-8-sig", "utf-16", "cp1252"])
def test_todas_las_formas(tmp_path, texto, codificacion):
    trabajadores, errores = leer_csv(tmp_path, texto, codificacion)
    assert nombres(trabajadores) == {ANA: "Ana Ruiz Soto"} and not errores


@pytest.mark.parametrize(
    ("fila", "error"),
    [
        ("48392017A;Ana", "la letra sería la V"),
        ("48392017;Ana", "la letra sería la V"),
        ("B12345674;Ana", "CIF de una empresa"),
        ("612345678;Ana", "teléfono"),
        ("28001;Ana", "no es válido"),
        (f"{ANA};", "falta el nombre"),
        (f"{ANA};{'a' * 65}", "demasiado largo"),
        (f"{LUIS};Otro", "repetido"),
    ],
)
def test_lo_que_no_cuadra_se_dice_y_no_se_da_de_alta(tmp_path, fila, error):
    trabajadores, errores = leer_csv(tmp_path, f"dni;nombre\n{LUIS};Luis\n{fila}\n")
    assert nombres(trabajadores) == {LUIS: "Luis"}
    assert len(errores) == 1 and errores[0].startswith("Fila 3: ") and error in errores[0]


@pytest.mark.parametrize("texto", ["", "hola", "dni\n48392017V\n", "nombre\nAna\n", "dni;nombre\n" + "x;y\n" * 10_000])
def test_lo_que_no_es_una_lista(tmp_path, texto):
    with pytest.raises(ErrorLista):
        leer_csv(tmp_path, texto)


def test_un_excel_con_la_lista_en_otra_hoja(tmp_path):
    libro = Workbook()
    libro.active.append(["Resumen"])
    hoja = libro.create_sheet("Personal")
    for fila in (["LISTADO"], [], ["DNI", "Nombre"], [ANA, "Ana"], [123456789.0, "John"], [12345678.0, "Sin letra"]):
        hoja.append(fila)
    hoja.cell(1_048_576, 3, " ")  # una celda perdida en la última fila
    libro.save(tmp_path / "lista.xlsx")
    trabajadores, errores = leer_trabajadores(tmp_path / "lista.xlsx")
    assert nombres(trabajadores) == {ANA: "Ana", "123456789": "John"}
    assert errores == ["Fila 6: documento '12345678' de Sin letra no es válido (con ese número la letra sería la Z)"]
