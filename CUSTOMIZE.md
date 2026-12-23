<p align="right"><b>English</b> · <a href="PERSONALIZAR.es.md">Español</a></p>

# How to customize it

Texts and looks live in a single folder, `app/nominas/personalizar/` (*personalizar* means "customize"). You don't need to understand the rest of the code. The application and its texts are in Spanish.

## Which file to edit

| I want to change | File (inside `app/nominas/personalizar/`) |
| --- | --- |
| The colors of the panel and the PDFs | `colores.py` |
| The logo and the icon | `marca/logo-negativo.png` and `marca/icono.png` |
| The font | `letras.py` |
| The texts of the access sheet | `hoja.py` |
| The WhatsApp message | `mensaje.py` |
| The delivery report | `informe.py` |
| The panel menu | `menu.py` |
| The help texts of the cloud folders | `textos/` |

## How to apply a change

Save the file and, in the project folder:

```sh
docker compose up -d --build
```

Sheets, messages and reports already saved in the cloud do not change. New sheets and messages are made when someone gets an account or a new password.

Change only what is inside quotes, and keep the commas and the names inside `{braces}`.

## Examples

### Colors

```python
ACENTO = "#0f766e"
```

`PANEL_CLARO` and `PANEL_OSCURO` are the panel colors in light and dark mode.

### Logo and icon

Replace the two PNG files, keeping their names. The logo sits on a dark background: transparent, and 2.7 wide by 1 high. The icon is the one in the browser tab.

### Font

```python
PANEL = "Georgia, serif"
```

PDFs need a `.ttf` file: copy it into `personalizar/` and follow the instructions in `letras.py`.

### Access sheet

```python
TITULO = "Tu nómina, en el móvil"
```

Lines do not wrap on their own: after making a text longer, open a sheet and check that it fits. Up to 8 tips fit.

### WhatsApp message

```python
MENSAJE = """\
Hola {nombre}. Entra en {direccion} con el usuario {usuario} y la contraseña {password}."""
```

### Report

```python
TITULO = "Reparto del mes"
```

In `RESUMEN` (summary) and `APARTADOS` (sections) you can change the text and the order of the lines, but not the name on the left.

### Menu

To add an entry, one line inside `MENU`:

```python
    ("Ayuda", "https://example.org/ayuda", ""),
```

The menu only links: a new panel page has to be programmed in `app/nominas/panel/`.

### Folder texts

They are the `.md` files in `textos/`, which the cloud shows at the top of each folder. They update on their own when you deploy again. In `inicio.md`, `{panel}` is the link to the panel.

## What is not in that folder

| I want to change | Where |
| --- | --- |
| The company name and the address on the sheet | `EMPRESA` and `DIRECCION_VISIBLE` in `.env` |
| Who to ask when there are problems | `contacto` in `app/config.ejemplo.ini` |
| Position and size of things in the PDFs | `app/nominas/impresos/` |
| The other panel texts | `app/nominas/panel/` |
| The other delivery messages and notices | `app/nominas/reparto/` |
