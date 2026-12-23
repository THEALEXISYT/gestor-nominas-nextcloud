"""El mensaje para WhatsApp o SMS. Lo que va entre {llaves} se rellena solo: no cambies esos nombres.

{nombre} (de pila), {empresa}, {direccion} (de la nube), {usuario}, {password} y {contacto}."""

MENSAJE = """\
Hola {nombre}. {empresa}:

Tus nóminas ya están en el móvil.
1) Entra en: {direccion}
2) Usuario: {usuario}
3) Contraseña: {password}
4) Abre la carpeta con tu nombre, luego el año y el mes.
Tu contrato y tus certificados también están en tu carpeta.
No compartas esta contraseña con nadie.

Si tienes problemas, pregunta en {contacto}."""
