<p align="right"><a href="CHANGELOG.md">English</a> · <b>Español</b></p>

# Historial de cambios

Qué trae cada versión. Cada cambio nuevo entra por una pull request.

## 0.1 beta

primera versión pública y genérica: reparto de nóminas y documentos por DNI, NIE o pasaporte, alta de trabajadores, panel dentro de Nextcloud y una app para que cada uno solo vea lo suyo.

Añadida la guía de instalación paso a paso (`INSTALL.es.md`).

Los dos README quedan iguales, en español y en inglés, y los detalles técnicos pasan a `TECHNICAL.es.md`.

Toda la documentación está ya en inglés y en español.

Los textos y el aspecto (colores, logo, letra, hoja de acceso, mensaje, informe y menú) se cambian ahora en `app/nominas/personalizar/`, explicado en `PERSONALIZAR.es.md`. Lo que se ve no cambia.

Arreglado: detrás de un proxy que pasa las cabeceras a minúsculas (como HAProxy), al subir desde el panel salía que la página había caducado.

Ahora hay una barra de carga al subir archivos, y la pantalla de espera enseña el avance y lo que se va guardando (cuentas y archivos). El informe completo sale plegado.

El historial anota ya todo lo que se hace en la app y quién lo hizo: subidas de archivos y listas, contraseñas cambiadas, hojas de acceso consultadas, correcciones de nombre y documento, bajas, reactivaciones y borrados. El registro completo se descarga para una hoja de cálculo (hasta 5 MB). Un borrado queda anotado sin ningún dato de la persona.

El menú tiene un botón **Registro** que abre el historial completo. Sigue también abajo en *Repartir nóminas*.
