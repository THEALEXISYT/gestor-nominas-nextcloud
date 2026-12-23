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
Everyone views and downloads only their own documents, on mobile too.</p>

> **Beta.** This is a generic, conceptual version and still incomplete: it is published so people can try it and help improve it. All the data in it is made up. The application is in Spanish. Bugs or ideas? [Open a suggestion](https://github.com/THEALEXISYT/gestor-nominas-nextcloud/issues/new?template=suggestion.md).

## Install

You need Nextcloud 35 and Docker on the same machine.

```sh
git clone https://github.com/THEALEXISYT/gestor-nominas-nextcloud.git
cd gestor-nominas-nextcloud
```

Prepare the cloud and fill in `.env` following the [step-by-step guide](INSTALL.md). Then:

```sh
docker compose up -d --build
```

## What it does

| Feature | In short |
|:-:|---|
| <img src="assets/icono-documento.svg" width="40" alt=""><br>**Delivery by identity document** | Each page is assigned by DNI, NIE or passport number (Spanish IDs), never by name. |
| <img src="assets/icono-escaner.svg" width="40" alt=""><br>**Scans too** | Reads scanned or photographed documents with OCR. |
| <img src="assets/icono-altas.svg" width="40" alt=""><br>**Accounts and access sheets** | One by one, from a list or from the first payslip, with a sheet to hand over. |
| <img src="assets/icono-panel.svg" width="40" alt=""><br>**Panel inside the cloud** | Within Nextcloud, for managers only: progress, history, search and filters, and dark mode. |
| <img src="assets/icono-candado.svg" width="40" alt=""><br>**Read only** | Each person sees their folder and nothing else. No uploading, changing or deleting. |
| <img src="assets/icono-informe.svg" width="40" alt=""><br>**Reports** | Every run writes down what it did and what still needs checking. |

<p align="center">
  <img src="assets/en/reparto.svg" alt="Delivery: payslips and documents go to each person's folder and doubtful ones are set aside" width="100%">
</p>

## Step by step

1. **You upload the documents**, from the panel or by dropping them into a cloud folder: payslips as PDF (one file with all of them or separate ones), contracts or certificates as PDF, Word or photo, or a list of workers as Excel or CSV.
2. **It reads whose each one is** from their DNI, NIE or passport number.
3. **It saves it in the owner's folder.** Payslips are sorted by year and month.
4. **It creates the missing accounts.** If a payslip shows a DNI or NIE with no user, and the name can be read, it creates the account. With a passport or a scan, the account is created by hand or from the list.
5. **It prepares each person's access sheet:** their name, the cloud address with its QR code, their user, their password and three steps with drawings. Also the WhatsApp message.
6. **It leaves a delivery report** as PDF and as text: date, totals, the files received (text version only), and the identity number, name and destination of each saved item; new accounts, what was set aside and why, failures and who got no payslip that month. It contains no passwords.
7. **It sets doubtful items aside** in *Revisar a mano* (Check by hand), for a person to decide.

**It is easy to customize:** colors, logo, sheet, message, report and menu are changed in a single folder. See [how to customize it](CUSTOMIZE.md).

## Before and after

|  | By hand | With the manager |
|---|---|---|
| Delivering | One message per person | Drop the PDFs and they are delivered |
| Knowing whose it is | Checking page by page | It looks up the identity document |
| Creating accounts | One at a time | From a list or from the first payslip |
| Finding an old payslip | Asking for it again | Each person has it in their folder |
| A page that doesn't add up | May end up in the wrong place | Set aside, with the reason |

## Usage

1. Add whoever manages payslips to the **Gestión de nóminas** (Payroll management) group.
2. Drop the PDFs into *Gestion de nominas › Subir nominas aqui* (Payroll management › Upload payslips here) or into the panel.
3. Check the report and whatever is left in *Revisar a mano* (Check by hand).
4. Give each person their access sheet and delete it afterwards.

## Frequently asked

**What if two people have the same name?** It makes no difference: delivery goes by identity document.

**Is it only for payslips?** No. Contracts, certificates or settlements go whole into the person's folder.

**Does it send my data anywhere?** The program only talks to your Nextcloud, and OCR runs on your server.

**Does it change anything in my cloud?** It runs in its own containers and installs a small app, `soloarchivos`, that limits worker accounts. It also protects its own folders and removes the contacts menu for everyone.

## More

[User guide](USER_GUIDE.md) · [Customize](CUSTOMIZE.md) · [Technical details](TECHNICAL.md) · [Tests](TESTING.md) · [Changelog](CHANGELOG.md)

## What's new

It is in **beta** and improves little by little.

- **0.1 beta:** first public release.

## Author and license

Created by [THEALEXISYT](https://github.com/THEALEXISYT). [Apache 2.0](LICENSE) license: you may use, change and share it, but you must keep the license and the [NOTICE](NOTICE) file with the attribution, and state what you changed. The original project is https://github.com/THEALEXISYT/gestor-nominas-nextcloud.

Personal, unofficial project, not affiliated with Nextcloud GmbH. Nextcloud is a trademark of Nextcloud GmbH.
