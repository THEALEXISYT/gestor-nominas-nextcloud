"""Los textos del informe de reparto (PDF, texto y panel). Lo que va entre {llaves} se rellena solo.

En RESUMEN y APARTADOS se puede cambiar el texto y el orden de las líneas, pero no el nombre de la izquierda.
Quitar una línea oculta esa cifra o ese apartado. Un apartado sin nada no sale."""

TITULO = "Reparto de nóminas"
PAGINA = "Página {numero}"
PIE = "{empresa} · Gestión de nóminas · informe automático"
ARCHIVOS = "Archivos: {nombres}"  # solo en el informe de texto
Y_MAS = " y {cuantos} más"

# Las cifras de arriba, en este orden
RESUMEN = {
    "nominas": "nóminas repartidas",
    "documentos": "documentos guardados",
    "apartados": "para revisar a mano",
    "altas": "dados de alta solos",
    "fallidos": "con fallos",
}

# Los apartados, en este orden
APARTADOS = {
    "nominas": "Nóminas repartidas",
    "documentos": "Otros documentos guardados (contratos, certificados…)",
    "altas": "Dados de alta automáticamente (sus hojas están en «{accesos}»)",
    "apartados": "No subidas: están en «{revisar}»",
    "fallidos": "Con estos ha habido un fallo",
    "sin_nomina": "Trabajadores sin nómina en {mes} {anio}",  # uno por cada mes
}
