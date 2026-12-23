"""Datos pequeños que se guardan en archivos JSON dentro de «salida»."""

import json
import logging

log = logging.getLogger(__name__)


def leer_json(ruta):
    """El contenido, o {} si todavía no existe. Si está dañado se aparta, por si se puede recuperar a mano."""
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if isinstance(datos, dict):
            return datos
    except FileNotFoundError:
        return {}
    except ValueError:
        pass
    log.error("«%s» está dañado: se aparta y se empieza de cero", ruta.name)
    ruta.replace(ruta.with_name(f"{ruta.name}.danado"))
    return {}


def guardar_json(ruta, datos):
    """Escribe aparte y cambia el archivo de golpe: un corte a medias no lo deja roto."""
    ruta.parent.mkdir(exist_ok=True)
    provisional = ruta.with_name(f"{ruta.name}.nuevo")
    provisional.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    provisional.replace(ruta)
