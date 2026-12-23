"""El menú de arriba del panel, de izquierda a derecha. Una línea por entrada:

    (texto, ruta, sección)

- ruta: una página del panel ("/nominas") o una dirección completa ("https://…").
- sección: la entrada se marca como activa en las páginas de esa sección; "" si no es una página del panel."""

MENU = (
    ("Trabajadores", "/", "trabajadores"),
    ("Repartir nóminas", "/nominas", "nominas"),
    ("Registro", "/registro", "registro"),
)
