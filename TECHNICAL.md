<p align="right"><b>English</b> · <a href="TECHNICAL.es.md">Español</a></p>

# Technical details

[Back to the start](README.md)

## What it is

A Nextcloud extension that runs in its own Docker stack: it delivers the payslips and the other documents of each worker (contracts, company certificates, settlements…) to their folder in the cloud, and creates their accounts with a user name and password. The stack is defined in [`docker-compose.yml`](docker-compose.yml), the code lives in [`app/`](app/) and the changes, in [`CHANGELOG.md`](CHANGELOG.md).

This repository contains code and configuration. **Passwords, tokens, payslips and worker data must not be stored here.**

> The `soloarchivos` app and the stack are designed for Nextcloud 35.

## How it works

- **Workers.** Each one has an account in the cloud (user name = their DNI/NIE/passport) in the `trabajadores` (workers) group. They only see their folder, shared **read only**: they cannot delete, change or share anything.
- **Files only.** When they sign in they see their folder and their account, nothing else: no news, no dashboard, no other apps (see [The cloud, files only](#the-cloud-files-only)).
- **Management.** Whoever is in the **Gestión de nóminas** (Payroll management) group (`gestion-nominas`) sees all the folders and uses the panel. To give another person access, just add them to the group.
- **Delivering.** Everything is dropped into *Gestion de nominas › Subir nominas aqui* (Payroll management › Upload payslips here) or into the panel, in any order:
  - **payslips** → `Trabajadores/Nombre (DOC)/año/mes - Mes/` (Workers/Name (DOC)/year/month - Month). A single PDF with all of them is split by person. Anyone with a DNI/NIE who has no account yet gets one automatically.
  - **other documents** (contract, extension, company certificate, tax withholdings, settlement, employment history, courses…), as PDF, Word or photo → **whole**, at the root of `Trabajadores/Nombre (DOC)/`. A document never creates an account.
  - whatever is not clear → *Revisar a mano* (Check by hand), with a `Motivo.txt` (reason) and the list `PENDIENTES - sin usuario.txt` (pending, no account).
- **Scans.** They are read with OCR (ocrmypdf + tesseract in Spanish). What is read with OCR never creates an account.
- **Reports.** Each run leaves a report as text and PDF in *Gestion de nominas › Informes de reparto* (Delivery reports).
- **History of everything.** Uploads show a loading bar, and the waiting screen shows progress and what is being saved. Every action is recorded with **what** was done, **to whom**, **when** and **by whom**: accounts created, files and lists uploaded, payslips and documents saved, passwords changed, access sheets viewed or downloaded, names and documents corrected, deactivations, reactivations and deletions (what the automatic delivery does on its own shows as *Automático*). Every list (workers and history) is searched, filtered and sorted on the server, sent by POST with its token, and downloaded for a spreadsheet as filtered. It is stored in `historial.jsonl` (volume `datos`, 5 MB at most, without passwords); deleting a worker removes their lines and only leaves a note that someone was deleted, without saying who.
- **Leavers.** Deactivating a worker blocks the account and closes its sessions (with `occ`, see Security).

Guide for those who use it: [`USER_GUIDE.md`](USER_GUIDE.md). How the code is built: [`app/README.md`](app/README.md).

## Architecture

| Service | Role | Network |
| --- | --- | --- |
| `panel` | Management web page, as a Nextcloud app (AppAPI). Listens on `NOMINAS_IP:5050` for Nextcloud only | Internal to the VM |
| `reparto` | Watches the folder every 15 s; general check every hour | — |
| `ordenes` | The only one with access to Docker: a few `occ` commands | None |

All three use the `nominas:local` image, which is **built from [`app/`](app/) on deployment** (`pull_policy: build`).

```
Browser ──https──► your-cloud/index.php/apps/app_api/proxy/nominas/    (cloud session)
                          │ Nextcloud (AppAPI) ──http + secret──► NOMINAS_IP:5050  panel
panel, reparto ──WebDAV/OCS──► NEXTCLOUD_URL_INTERNA  Nextcloud («nextcloud» stack, unchanged)
```

- The panel **opens inside the cloud** (from outside too, through the same proxy as the cloud), with the Nextcloud
  session: it asks for no password of its own and nothing else needs to be published. Only those in the
  **Gestión de nóminas** group get in (checked again every minute).
- Port `5050` is for Nextcloud only: without the header signed with the AppAPI secret the panel answers 401.
  The secret is created automatically in the `datos` volume (`.appapi_secreto`) and the panel registers itself on startup
  (`occ app_api:daemon:register` / `app_api:app:register`, daemon and app `nominas`).
- The containers talk to the cloud **from the inside** (`NEXTCLOUD_URL_INTERNA`, which must be in `trusted_domains`). The sheets and the QR code show the public address.

## Persistence

| Volume | Contents |
| --- | --- |
| `datos` | Record of what has been delivered, so the same thing is not uploaded twice, and the AppAPI secret |

Payslips and documents are **not** here: they are in the cloud, in the `gestion-nominas` account. If `datos` is lost, nothing is deleted; at most, dropping an already delivered file again uploads a copy.

## Configuration

The variables go in a `.env` file next to `docker-compose.yml`, which is never pushed to Git. See [`.env.example`](.env.example).

| Variable | Use |
| --- | --- |
| `NEXTCLOUD_ADMIN` · `NEXTCLOUD_ADMIN_PASSWORD` | `nominas-admin` account (admin group) with its **normal** password: with an app password Nextcloud does not allow creating users (*Password confirmation is required*) |
| `SERVICIO_PASSWORD` | Token of the `gestion-nominas` service account |
| `NOMINAS_IP` · `NOMINAS_PUERTO` | Where the panel listens for Nextcloud (required · `5050`) |
| `NEXTCLOUD_URL_INTERNA` · `NEXTCLOUD_URL` | The cloud from the inside and the public one (required) |
| `DIRECCION_VISIBLE` · `EMPRESA` | What is printed on the sheets and shown in the panel |
| `NEXTCLOUD_CONTENEDOR` | Nextcloud container for `occ` (`nextcloud-app-1`) |

## Installation

Step-by-step guide: [**INSTALL.md**](INSTALL.md).

The AppAPI app (*app_api*) comes with Nextcloud; the panel creates its daemon and its app on startup. To remove it: `php occ app_api:app:unregister nominas` and `php occ app_api:daemon:unregister nominas`. The folders (*Gestion de nominas*, *Trabajadores*) are created by the delivery process itself the first time.

## The cloud, files only

The cloud can be left for files only by turning everything else off (no data is deleted; recover with `php occ app:enable <app>`):

```sh
php occ app:disable firstrunwizard nextcloud_announcements dashboard office photos circles recommendations \
  weather_status user_status contactsinteraction related_resources comments files_reminders survey_client \
  spreed mail calendar contacts notes
php occ config:system:set profile.enabled --type=boolean --value=false        # no public profiles
php occ config:system:set auth.webauthn.enabled --type=boolean --value=false  # sign-in: user name and password only
php occ config:system:set lost_password_link --value=disabled                 # HR hands out passwords from the panel
php occ config:app:set core shareapi_allow_share_dialog_user_enumeration --value=no  # nobody sees the user list
php occ config:app:set dav system_addressbook_exposed --value=no             # no cloud address book
```

Each worker's user name is their DNI: without those last two settings, any account that is not a worker-only one could see the names and DNI of the staff. No suggestions appear when sharing: you have to type the exact user name or full name.

`soloarchivos/` is a minimal Nextcloud app that only limits whoever is **solely** in the `trabajadores` group; with any other group it is a normal account (except sharing, disabled in [step 2 of the installation](INSTALL.md)) and its payslips remain read only because that is how the folder is shared. The DNI of any worker stays hidden from limited accounts and from anyone not signed in:

- `FiltroDeApps`: they have no other app, even if one is installed later.
- `SoloLectura` and `SoloSuCarpeta`: they read their folder and nothing else. They cannot upload, change, share or search for anyone.
- `DniReservado`: neither someone outside nor another worker can find out whether a DNI has an account, nor the name.
- `PuertasAntiguas`: closes the old calendar and contacts addresses, which gave away names.
- `AjustesSencillos`: from the settings, only the password and the appearance.
- `PantallaSencilla`: no app menu, search or side panel.
- `ConEspacio`: on receiving another group, the account goes from having no storage to the normal amount.

And two things for everyone: `CarpetasFijas` does not allow the folders the program uses to be deleted, moved or renamed by hand, and `PantallaSencilla` removes the contacts menu.

How it is installed and updated: [INSTALL.md](INSTALL.md#3-install-the-soloarchivos-app).

What has been tested, and what has not: [TESTING.md](TESTING.md).

## Updating

With the new code:

```sh
docker compose up -d --build
```

> Do not run `docker compose down -v`: it deletes the `datos` volume (not the payslips, but the record).

## Operations

- **Logs:** containers `nominas-panel-1`, `nominas-reparto-1` and `nominas-ordenes-1`.
- **«429 Reached maximum delay»:** after several wrong passwords, Nextcloud slows the container down. Fix the variable and then `php occ security:bruteforce:reset <container IP>`.
- **Automated tests:** see [`app/README.md`](app/README.md). They need neither Nextcloud nor real data.
- **The panel does not open inside the cloud:** `php occ app_api:app:list` must show `nominas … [enabled]`; if not, see the log of `nominas-panel-1` (the «AppAPI: …» line).
- **Removing everything:** delete the stack and remove the `nominas` app and daemon from AppAPI (see above). The payslips stay in the cloud (`gestion-nominas` account).

## Security

- **Docker socket.** Only the `ordenes` container mounts it; it opens no files, has no network or passwords and only accepts the `occ` commands on its list (`app/nominas/ordenes.py`): registering the panel in AppAPI and closing a worker's sessions. `panel` and `reparto`, which read PDFs from outside, have no access to Docker.
- **Data between workers.** None of them can see who the others are: not by searching for them, nor through the group, nor through the profile.
- **Accounts with more groups.** The panel does not change their name, password or document, does not deactivate or delete them, and does not show their access sheet (`app/nominas/reparto/protegidas.py`): with it, the manager would get into everything of theirs. They are changed from Nextcloud.
- **Credentials.** `nominas-admin` is an account just for this (it can be disabled without affecting anyone); the service account uses a token, which can be revoked.
- **Panel.** It is only used through Nextcloud (https, cloud session and group). Port `5050` must not be published outside the VM: even so, without the secret it does not answer.
- **Workers' passwords.** The access sheets (PDF and WhatsApp message) stay in *Gestion de nominas › Accesos de trabajadores* (Worker access) with the current password: they must be deleted once handed over.
