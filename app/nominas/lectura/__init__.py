"""Sacar de un archivo su texto y, del texto, de quién es, de qué mes y qué es."""


class ErrorLectura(Exception):
    """El archivo no se puede leer. El mensaje se enseña a quien lo subió."""
