<p align="right"><a href="README.md">English</a> · <b>Español</b></p>

# El código

Un paquete de Python, `nominas`, con dos programas y un guardián:

| Orden | Qué hace |
| --- | --- |
| `python -m nominas.panel` | La web de gestión, como app de Nextcloud (AppAPI) |
| `python -m nominas.reparto --vigilar 15` | El reparto automático |
| `python -m nominas.ordenes servir` | Ejecuta las pocas órdenes de `occ` permitidas; el único con acceso a Docker |

## Dónde está cada cosa

| Carpeta | Contenido |
| --- | --- |
| `nominas/` | Lo común: configuración, documentos de identidad, meses, listas de trabajadores |
| `nominas/nube/` | Hablar con Nextcloud: archivos (WebDAV), permisos, cuentas y carpetas de los trabajadores |
| `nominas/lectura/` | Leer PDF, Word y fotos (con OCR) y decidir qué es cada cosa y de quién |
| `nominas/reparto/` | De «Subir nominas aqui» a la carpeta de cada uno: altas, guardado, apartados, informe y reintentos |
| `nominas/impresos/` | La hoja de acceso, el mensaje de WhatsApp y el informe en PDF |
| `nominas/panel/` | Las páginas (`templates/`), su aspecto (`static/`) y quién puede entrar (`seguridad.py`) |
| `nominas/personalizar/` | Textos, colores, logo, letra y menú: [cómo personalizarlo](../PERSONALIZAR.es.md) |
| `tests/` | Pruebas automáticas, contra una nube de mentira en memoria |

`reparto/repartir.py` es el mejor sitio para empezar a leer: es una vuelta completa, paso a paso.

## Reglas que no se pueden romper

- **Un archivo se asigna por el documento de identidad, nunca por el nombre.** Hay personas que se llaman igual. Si
  aparece más de un documento, o ninguno, lo decide una persona (*Revisar a mano*).
- **El OCR no da de alta a nadie**: una cifra mal leída crearía una cuenta falsa. Los pasaportes tampoco, porque no
  tienen letra de control.
- **El panel no toca cuentas con más grupos que `trabajadores`** (`reparto/protegidas.py`): toda función nueva que cambie
  una cuenta empieza llamando a `exigir_solo_trabajador`.
- **Nada se pierde**: el original se archiva en *Nominas originales* y lo que no se puede guardar va a *Revisar a mano*
  y se reintenta. A los tres fallos seguidos, el archivo se aparta en *Con error* para no bloquear a los demás.
- **Lo que viene en un archivo o en una lista no es de fiar**: las plantillas lo escapan y nunca va dentro de JavaScript.
- **Una página nueva del panel nace protegida**: el usuario, el grupo y el código de los formularios se comprueban antes
  de llegar a ella.

## Lo que se guarda en `salida/` (volumen `datos`)

| Archivo | Para qué |
| --- | --- |
| `registro_repartos.csv`, `.nominas_leidas.json`, `.documentos.json` | No subir dos veces lo mismo |
| `.alias.json` | Números anteriores de una persona (un NIE que pasó a DNI) |
| `.fallos.json` | Cuántas veces seguidas ha fallado cada archivo |
| `.appapi_secreto` | El secreto que comparten Nextcloud y el panel |
| `.nominas.lock` | Turno: el panel y el reparto no reparten a la vez |

## Trabajar en local

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest ruff
.venv/bin/pytest                                   # las pruebas: no necesitan Nextcloud
.venv/bin/ruff check . && .venv/bin/ruff format .  # estilo
```

Para usarlo contra un Nextcloud de pruebas, copiar `config.ejemplo.ini` como `config.ini` y rellenarlo (Git lo ignora).
Fuera de Docker, el OCR necesita `ocrmypdf` y `tesseract` con el español; sin ellos, lo escaneado va a *Revisar a mano*.
