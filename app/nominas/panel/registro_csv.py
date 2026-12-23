"""El registro completo en una hoja de cálculo."""

import csv
import io

from ..reparto import actividad

_COLUMNAS = ("Fecha", "Qué", "Documento", "Nombre", "Detalle", "Hecho por", "Carpeta")


def a_csv(anotaciones):
    salida = io.StringIO()
    escribir = csv.writer(salida, delimiter=";")
    escribir.writerow(_COLUMNAS)
    for a in anotaciones:
        fila = (
            a["fecha"].replace("T", " "),
            actividad.TITULOS.get(a["que"], a["que"]),
            a["documento"],
            a["nombre"],
            a["detalle"],
            a.get("autor", ""),
            a["carpeta"],
        )
        escribir.writerow(map(_sin_formulas, fila))
    return "\ufeff" + salida.getvalue()  # con la marca, Excel lee bien las tildes


def _sin_formulas(texto):
    """Un nombre que empiece por «=» no puede ejecutarse al abrirlo en Excel."""
    return f"'{texto}" if texto.startswith(("=", "+", "-", "@", "\t", "\r")) else texto
