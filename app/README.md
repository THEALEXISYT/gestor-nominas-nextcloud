<p align="right"><b>English</b> · <a href="README.es.md">Español</a></p>

# The code

A Python package, `nominas`, with two programs and a gatekeeper:

| Command | What it does |
| --- | --- |
| `python -m nominas.panel` | The management web page, as a Nextcloud app (AppAPI) |
| `python -m nominas.reparto --vigilar 15` | The automatic delivery |
| `python -m nominas.ordenes servir` | Runs the few `occ` commands allowed; the only one with access to Docker |

## Where everything is

| Folder | Contents |
| --- | --- |
| `nominas/` | The shared part: configuration, identity documents, months, worker lists |
| `nominas/nube/` | Talking to Nextcloud: files (WebDAV), permissions, workers' accounts and folders |
| `nominas/lectura/` | Reading PDF, Word and photos (with OCR) and deciding what each thing is and whose |
| `nominas/reparto/` | From «Subir nominas aqui» (Upload payslips here) to each person's folder: accounts, saving, set-aside items, report and retries |
| `nominas/impresos/` | The access sheet, the WhatsApp message and the PDF report |
| `nominas/panel/` | The pages (`templates/`), their look (`static/`) and who can get in (`seguridad.py`) |
| `nominas/personalizar/` | Texts, colors, logo, font and menu: [how to customize it](../CUSTOMIZE.md) |
| `tests/` | Automated tests, against a fake in-memory cloud |

`reparto/repartir.py` is the best place to start reading: it is a complete pass, step by step.

## Rules that must not be broken

- **A file is assigned by the identity document, never by name.** There are people with the same name. If more than one
  document appears, or none, a person decides (*Revisar a mano*, Check by hand).
- **OCR creates no accounts**: a misread digit would create a fake account. Passports do not either, because they have no
  check letter.
- **The panel does not touch accounts with more groups than `trabajadores`** (workers; `reparto/protegidas.py`): every new
  function that changes an account starts by calling `exigir_solo_trabajador`.
- **Nothing gets lost**: the original is archived in *Nominas originales* (Original payslips) and whatever cannot be saved goes to *Revisar a mano*
  and is retried. After three failures in a row, the file is set aside in *Con error* (With errors) so it does not block the others.
- **What comes in a file or a list is not to be trusted**: the templates escape it and it never goes inside JavaScript.
- **A new panel page is born protected**: the user, the group and the form code are checked before
  reaching it.

## What is stored in `salida/` (volume `datos`)

| File | What for |
| --- | --- |
| `registro_repartos.csv`, `.nominas_leidas.json`, `.documentos.json` | Not uploading the same thing twice |
| `.alias.json` | A person's previous numbers (a NIE that became a DNI) |
| `.fallos.json` | How many times in a row each file has failed |
| `.appapi_secreto` | The secret shared by Nextcloud and the panel |
| `.nominas.lock` | Turn: the panel and the delivery process do not deliver at the same time |

## Working locally

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest ruff
.venv/bin/pytest                                   # the tests: they do not need Nextcloud
.venv/bin/ruff check . && .venv/bin/ruff format .  # style
```

To use it against a test Nextcloud, copy `config.ejemplo.ini` to `config.ini` and fill it in (Git ignores it).
Outside Docker, OCR needs `ocrmypdf` and `tesseract` with Spanish; without them, scans go to *Revisar a mano*.
