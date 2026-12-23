<p align="right"><b>English</b> · <a href="INSTALL.es.md">Español</a></p>

# Step-by-step installation

## What you need

- **Nextcloud 35** running in Docker, and access to its console.
- **Docker with Compose** on the same machine (the `ordenes` container runs `occ` inside the Nextcloud one).
- The **AppAPI** app (`app_api`) enabled. For real use, the cloud with **https**.

In the examples, the Nextcloud container is called `nextcloud-app-1`; if yours has another name, change it (`docker ps` tells you).

## 1. Download

```sh
git clone https://github.com/THEALEXISYT/gestor-nominas-nextcloud.git
cd gestor-nominas-nextcloud
```

## 2. Prepare the cloud (once)

Open the Nextcloud console:

```sh
docker exec -it -u www-data nextcloud-app-1 bash
```

And inside it, these commands. They only add things; they delete nothing. Write down the passwords for the ones that ask: you will need them in step 4.

```sh
php occ group:add trabajadores
php occ group:add --display-name "Gestión de nóminas" gestion-nominas
php occ user:add --generate-password --display-name "Nóminas" gestion-nominas
php occ config:app:set core shareapi_exclude_groups --value=yes             # workers cannot share
php occ config:app:set core shareapi_exclude_groups_list --value='["trabajadores"]'
php occ config:system:set ratelimit_overwrite files_sharing.shareapi.createshare user limit --value=2000 --type=integer
php occ config:system:set ratelimit_overwrite files_sharing.shareapi.createshare user period --value=600 --type=integer
php occ app:install external                                                # panel icon in the menu
php occ user:add --display-name "Nóminas (admin)" --group admin nominas-admin  # → NEXTCLOUD_ADMIN_PASSWORD
php occ user:resetpassword gestion-nominas                                  # set its password
php occ user:auth-tokens:add gestion-nominas                                # → SERVICIO_PASSWORD
```

`user:auth-tokens:add` asks for the password of `gestion-nominas` and returns a **token**: that is `SERVICIO_PASSWORD`.

The containers talk to the cloud through an internal address, which Nextcloud has to accept. Look at the existing ones and add yours under a free number (`NUMERO-LIBRE` is that free number and `IP-INTERNA` the internal address):

```sh
php occ config:system:get trusted_domains
php occ config:system:set trusted_domains NUMERO-LIBRE --value=IP-INTERNA
exit
```

## 3. Install the `soloarchivos` app

It is what makes each worker see only their own things. **Do not skip it.** From the downloaded folder:

```sh
docker cp soloarchivos nextcloud-app-1:/var/www/html/custom_apps/
docker exec -u www-data nextcloud-app-1 php occ app:enable soloarchivos
```

To update it, disable it first (otherwise the whole cloud keeps asking to be updated), wait a minute and repeat the two commands above:

```sh
docker exec -u www-data nextcloud-app-1 php occ app:disable soloarchivos
sleep 65
```

## 4. Configure

```sh
cp .env.example .env
```

| Variable | What to put |
| --- | --- |
| `NEXTCLOUD_URL` | The address used to get into the cloud |
| `NEXTCLOUD_URL_INTERNA` | The address through which a container reaches the cloud, with its port |
| `DIRECCION_VISIBLE` · `EMPRESA` | What is printed on the access sheets |
| `NOMINAS_IP` | IP of the machine through which Nextcloud reaches the panel |
| `NEXTCLOUD_ADMIN` · `NEXTCLOUD_ADMIN_PASSWORD` | `nominas-admin` and its normal password |
| `SERVICIO_PASSWORD` | The token from step 2 |
| `NEXTCLOUD_CONTENEDOR` | Only if your container is not called `nextcloud-app-1` |

The `.env` file holds passwords: do not push it to Git. Port `5050` is for Nextcloud only: do not open it to the Internet.

## 5. Start

```sh
docker compose up -d --build
```

The first time takes a while, because it builds the image. There is no need to download it from any registry.

## 6. Finish in the cloud

1. Add whoever is going to manage payslips to the **Gestión de nóminas** (Payroll management) group.
2. In *Administration › External sites*, create the link «Gestión de nóminas» to `https://tu-nube/index.php/apps/app_api/proxy/nominas/` (`tu-nube` is your cloud), for that group only.

## 7. Check

```sh
docker compose ps
docker exec -u www-data nextcloud-app-1 php occ app_api:app:list
```

`nominas … [enabled]` should appear. Sign in to the cloud as the person who manages, open **Gestión de nóminas** and try it with made-up data. If something is wrong, look at `docker compose logs panel` and [Operations](TECHNICAL.md#operations).

How to use it: [USER_GUIDE.md](USER_GUIDE.md).

## Optional: leave the cloud for files only

It turns everything else off without deleting data (recover with `php occ app:enable <app>`). **It affects every user of the cloud:** only do it if the cloud is for this. In the console from step 2:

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
