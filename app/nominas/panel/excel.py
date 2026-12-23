"""Lo que se ve en una lista, en una hoja de cálculo."""

import csv
import io

from flask import Response


def descarga(nombre, columnas, filas):
    salida = io.StringIO()
    escribir = csv.writer(salida, delimiter=";")
    escribir.writerow(columnas)
    for fila in filas:
        escribir.writerow(map(_sin_formulas, fila))
    texto = "\ufeff" + salida.getvalue()  # con la marca, Excel lee bien las tildes
    cabeceras = {"Content-Disposition": f'attachment; filename="{nombre}"'}
    return Response(texto, mimetype="text/csv", headers=cabeceras)


def _sin_formulas(texto):
    """Un nombre que empiece por «=» no puede ejecutarse al abrirlo en Excel."""
    return f"'{texto}" if texto.startswith(("=", "+", "-", "@", "\t", "\r")) else texto
