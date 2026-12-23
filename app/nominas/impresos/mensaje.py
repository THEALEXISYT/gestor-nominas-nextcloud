"""El mensaje para copiar y pegar en WhatsApp o en un SMS. El texto está en «personalizar/mensaje.py»."""

from ..config import url_publica
from ..personalizar.mensaje import MENSAJE


def mensaje(ficha, password, cfg):
    hoja = cfg["hoja"]
    return MENSAJE.format(
        nombre=ficha["nombre"].split()[0],
        empresa=hoja["empresa"],
        direccion=url_publica(cfg),
        usuario=ficha["documento"],
        password=password,
        contacto=hoja["contacto"],
    )
