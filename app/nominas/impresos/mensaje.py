"""El mensaje para copiar y pegar en WhatsApp o en un SMS."""

from ..config import url_publica


def mensaje(ficha, password, cfg):
    hoja = cfg["hoja"]
    return f"""\
Hola {ficha["nombre"].split()[0]}. {hoja["empresa"]}:

Tus nóminas ya están en el móvil.
1) Entra en: {url_publica(cfg)}
2) Usuario: {ficha["documento"]}
3) Contraseña: {password}
4) Abre la carpeta con tu nombre, luego el año y el mes.
Tu contrato y tus certificados también están en tu carpeta.
No compartas esta contraseña con nadie.

Si tienes problemas, pregunta en {hoja["contacto"]}."""
