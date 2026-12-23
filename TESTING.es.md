<p align="right"><a href="TESTING.md">English</a> · <b>Español</b></p>

# Pruebas

Hechas en una nube de laboratorio con datos inventados (Nextcloud 35.0.4).

## Seguridad

| Comprobación | Resultado |
|---|---|
| Datos de otros escondidos en la nómina de cada uno (16 trampas) | 14 fallaban; ahora 0 |
| Página separada idéntica a la original (146 páginas, punto a punto) | Bien |
| Trabajador que intenta ver la plantilla o a otro trabajador | 18 fugas; ahora 0 |
| Averiguar desde fuera, sin contraseña, de quién es un DNI | Se podía; cerrado para las cuentas de trabajadores |
| Trabajador que intenta subir, borrar, renombrar o compartir | Bloqueado, también desde la app del móvil |
| 78 intentos de subir, borrar, mover, copiar y compartir como trabajador, también con direcciones codificadas | Todos rechazados; ningún archivo cambiado |
| 258 direcciones de la nube (lectura), como trabajador y sin entrar | 0 fugas |
| Panel: quién entra, formularios falsos, rutas trucadas, HTML en nombres | 0 fallos |
| Contraseña nueva, baja, corrección del DNI y borrado: sesión, app y clave | 12 de 12: lo anterior deja de valer |
| Gestor cambiando la contraseña, el documento o la baja de una cuenta con más grupos (admin, gestión u otro) | Antes se podía; ahora rechazado |
| Gestor abriendo la hoja con contraseña de quien ha recibido otro grupo | Ya no se enseña y se borra |
| Trabajador con otro grupo (Nextcloud 35 real) | Sube lo suyo; no puede tocar sus nóminas ni compartir; no ve la lista de usuarios |
| Trabajador sin otro grupo (Nextcloud 35 real) | No sube, ni borra, ni busca a nadie; igual si se le quita el grupo de más |

## Funcionamiento

| Comprobación | Resultado |
|---|---|
| De quién es, mes y nombre (6.000 nóminas inventadas) | 100 % (antes: 98,8 %, 43,7 % y casi 0 %) |
| 54 archivos difíciles: rotos, girados, cifrados, fotos, enormes | Todos leídos o apartados con su motivo |
| 45 listas de trabajadores en CSV y Excel | Sin errores; lo dudoso se rechaza con aviso |
| PDF de 500 páginas | Leído en unos 2 s |
| Matar el reparto 9 veces con 160 nóminas a medias | 160 en su sitio, ninguna repetida |
| Nube que falla en 1 de cada 8 peticiones (75 nóminas) | 75 en su sitio, ninguna repetida; la última, al recuperarse la nube |
| Dar 4 veces a la vez a «alta» o a «nueva contraseña» | Una sola cuenta, y la hoja sirve |

## Tiempos

| | Antes | Ahora |
|---|---|---|
| Petición a la nube (laboratorio) | 470 ms | 13-20 ms |
| Vuelta sin nada nuevo | 17 peticiones | 1 petición |
| Leer una nómina | — | 5 ms |

Con 300 trabajadores (laboratorio):

| | Antes | Ahora |
|---|---|---|
| Alta de los 300 con una lista | Fallaba desde la persona 51 | 268 s (0,9 s cada uno) |
| Primer mes, un PDF con 300 nóminas | 88 s, 5.956 peticiones | 31 s, 1.589 peticiones |
| Nóminas en su sitio | 300 de 300 | 300 de 300 |

En el laboratorio (base de datos SQLite) algunos accesos simultáneos se quedaron en «base de datos ocupada» y entraron al repetir.

## Contador e historial

| Comprobación | Resultado |
|---|---|
| Dos meses de una plantilla inventada y sus contratos, mirando el contador | Avanza en vivo; todos los usuarios y nóminas en el historial |
| En el navegador, lista de 300 personas | El contador avanza solo, el buscador filtra, sin errores en la consola |
| Trabajador que pide el historial | Rechazado |
| Buscar «nunez» o un documento escrito con puntos | Encuentra a Núñez y al documento |
| Filtrar por acción, autor y fechas y descargar la hoja de cálculo | Salen solo las filas filtradas |
| Trabajadores: buscar, filtrar por estado, tipo y hoja, y ordenar por nombre, alta y documento | Sale solo lo que cumple, igual en la hoja de cálculo |
| Filtrar el historial mientras se refresca solo | Se mantiene lo elegido |
| Trabajador que pide la lista de trabajadores o su hoja de cálculo | Rechazado |
| Clave nueva, cambio de nombre, baja, reactivación, hoja vista y borrado desde el panel | Anotados con quién lo hizo; el borrado sin datos de la persona |

## Pendiente de vigilar

- Pillow 13.0.0 tiene un aviso sin versión corregida (CVE-2026-137940). Es de `ImageMath`, que aquí no se usa.

## Sin probar

- Una nómina real de la gestoría.
