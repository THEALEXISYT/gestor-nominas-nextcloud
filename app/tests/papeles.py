"""PDF de prueba, con datos inventados."""

import io

from reportlab.lib.pagesizes import A4
from reportlab.lib.pdfencrypt import StandardEncryption
from reportlab.pdfgen import canvas

ANA = ("48392017V", "ANA RUIZ SOTO")
LUIS = ("12345678Z", "LUIS GIL MORA")


def protegido(*paginas):
    return pdf(*paginas, clave="secreta")


def pdf(*paginas, clave=None):
    """Cada página, una lista de líneas."""
    salida = io.BytesIO()
    c = canvas.Canvas(salida, pagesize=A4, encrypt=StandardEncryption(clave) if clave else None)
    for lineas in paginas:
        for i, linea in enumerate(lineas):
            c.drawString(50, 780 - i * 18, linea)
        c.showPage()
    c.save()
    return salida.getvalue()


def nomina(persona, periodo="01 ENE 2026 a 31 ENE 2026", neto="1.234,56"):
    doc, nombre = persona
    return [
        "RECIBO INDIVIDUAL JUSTIFICATIVO DEL PAGO DE SALARIOS",
        "Empresa: GRUPO DE PRUEBA SL   CIF: B12345674",
        f"Trabajador: {nombre}",
        f"NIF: {doc}",
        f"Periodo de liquidacion: {periodo}",
        "Salario base 1.500,00   Total devengado 1.500,00",
        f"Total deducciones 265,44   Liquido total a percibir {neto}",
    ]


def contrato(persona):
    doc, nombre = persona
    return ["CONTRATO DE TRABAJO INDEFINIDO", f"D./Dña. {nombre}, con DNI {doc}, en calidad de trabajador", "Clausulas"]
