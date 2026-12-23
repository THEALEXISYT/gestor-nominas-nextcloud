<p align="right"><b>English</b> · <a href="README.es.md">Español</a></p>

<p align="center">
  <img src="assets/en/cabecera.svg" alt="Payslip manager for Nextcloud: everyone sees only their own" width="100%">
</p>

<p align="center">So nobody has to send payslips one by one.</p>

<p align="center">
  <img src="assets/en/insignia-version.svg" alt="version 0.1 beta">
  <a href="LICENSE"><img src="assets/en/insignia-licencia.svg" alt="Apache 2.0 license"></a>
  <img src="assets/en/insignia-pruebas.svg" alt="289 tests passing">
</p>

<p align="center"><b>Drop the PDFs and each payslip lands in its owner's folder.</b><br>
Everyone can view and download only their own documents, on mobile too.</p>

> **Beta.** This is a generic, conceptual version and still incomplete: it is published so people can try it and help improve it. Every name, identity document and figure in it is made up; none is real. The interface and the code are in Spanish. Ideas or bugs? [Open a suggestion](https://github.com/THEALEXISYT/gestor-nominas-nextcloud/issues/new).

## What it does

| Feature | In short |
|:-:|---|
| **Delivery by identity document** | Each page is assigned by DNI, NIE or passport number (Spanish ID documents), never by name. |
| **Scans too** | OCR for scanned or photographed documents. Anything unclear is set aside for a person to review. |
| **Accounts** | Workers are registered one by one, from a list, or from their first payslip, with a printable access sheet. |
| **Management panel** | Runs inside Nextcloud, only for the management group, with live progress, history and dark mode. |
| **Read only for workers** | A small Nextcloud app hides everything else: they see their folder and nothing more. |

## Getting started

It needs Nextcloud 35 and Docker. Set up the cloud once, as described in the [Spanish guide](README.es.md), then:

```sh
cp .env.example .env   # fill it in
docker compose up -d --build
```

## More

[User guide](GUIA_GESTION.md) · [Code](app/README.md) · [Tests](PRUEBAS.md) · [Changelog](CHANGELOG.md) (all in Spanish)

## Author and license

Created by [THEALEXISYT](https://github.com/THEALEXISYT). [Apache 2.0](LICENSE): you may use, change and share it, keeping the license and the [NOTICE](NOTICE) file, and stating what you changed. Original project: https://github.com/THEALEXISYT/gestor-nominas-nextcloud.

Personal, unofficial project, not affiliated with Nextcloud GmbH. Nextcloud is a trademark of Nextcloud GmbH.
