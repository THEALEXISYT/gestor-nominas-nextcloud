<p align="right"><a href="CUSTOMIZE.md">English</a> · <b>Español</b></p>

# Cómo personalizarlo

Los textos y el aspecto están en una sola carpeta, `app/nominas/personalizar/`. No hace falta entender el resto del código. La aplicación y sus textos están en español.

## Qué archivo tocar

| Quiero cambiar | Archivo (dentro de `app/nominas/personalizar/`) |
| --- | --- |
| Los colores del panel y de los PDF | `colores.py` |
| El logo y el icono | `marca/logo-negativo.png` y `marca/icono.png` |
| La letra | `letras.py` |
| Los textos de la hoja de acceso | `hoja.py` |
| El mensaje de WhatsApp | `mensaje.py` |
| El informe de reparto | `informe.py` |
| El menú del panel | `menu.py` |
| Los textos de ayuda de las carpetas de la nube | `textos/` |

## Cómo aplicar un cambio

Guarda el archivo y, en la carpeta del proyecto:

```sh
docker compose up -d --build
```

Las hojas, los mensajes y los informes ya guardados en la nube no cambian. Las hojas y los mensajes nuevos salen al dar de alta a alguien o al darle una contraseña nueva.

Cambia solo lo que va entre comillas y respeta las comas y los nombres entre `{llaves}`.

## Ejemplos

### Colores

```python
ACENTO = "#0f766e"
```

`PANEL_CLARO` y `PANEL_OSCURO` son los colores del panel en cada modo.

### Logo e icono

Sustituye los dos PNG conservando sus nombres. El logo va sobre fondo oscuro: con transparencia y en proporción de 2,7 de ancho por 1 de alto. El icono es el de la pestaña del navegador.

### Letra

```python
PANEL = "Georgia, serif"
```

Para los PDF hace falta un archivo `.ttf`: cópialo en `personalizar/` y sigue las instrucciones de `letras.py`.

### Hoja de acceso

```python
TITULO = "Tu nómina, en el móvil"
```

Las líneas no se parten solas: después de alargar un texto, abre una hoja y mira que cabe. Caben hasta 8 consejos.

### Mensaje de WhatsApp

```python
MENSAJE = """\
Hola {nombre}. Entra en {direccion} con el usuario {usuario} y la contraseña {password}."""
```

### Informe

```python
TITULO = "Reparto del mes"
```

En `RESUMEN` y `APARTADOS` puedes cambiar el texto y el orden de las líneas, pero no el nombre de la izquierda.

### Menú

Para añadir una entrada, una línea dentro de `MENU`:

```python
    ("Ayuda", "https://example.org/ayuda", ""),
```

El menú solo enlaza: una página nueva del panel hay que programarla en `app/nominas/panel/`.

### Textos de las carpetas

Son los archivos `.md` de `textos/`, que la nube enseña encima de cada carpeta. Se actualizan solos al volver a desplegar. En `inicio.md`, `{panel}` es el enlace al panel.

## Lo que no está en esa carpeta

| Quiero cambiar | Dónde |
| --- | --- |
| El nombre de la empresa y la dirección de la hoja | `EMPRESA` y `DIRECCION_VISIBLE` en `.env` |
| A quién acudir si hay problemas | `contacto` en `app/config.ejemplo.ini` |
| La posición y el tamaño de las cosas en los PDF | `app/nominas/impresos/` |
| Los demás textos del panel | `app/nominas/panel/` |
| Los demás mensajes y avisos del reparto | `app/nominas/reparto/` |
