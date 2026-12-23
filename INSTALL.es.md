<p align="right"><a href="INSTALL.md">English</a> · <b>Español</b></p>

# Instalación paso a paso

## Qué hace falta

- **Nextcloud 35** funcionando en Docker, y acceso a su consola.
- **Docker con Compose** en la misma máquina (el contenedor `ordenes` ejecuta `occ` dentro del de Nextcloud).
- La app **AppAPI** (`app_api`) activada. Para usarlo de verdad, la nube con **https**.

En los ejemplos, el contenedor de Nextcloud se llama `nextcloud-app-1`; si el tuyo se llama de otra forma, cámbialo (`docker ps` lo dice).

## 1. Descargar

```sh
git clone https://github.com/THEALEXISYT/gestor-nominas-nextcloud.git
cd gestor-nominas-nextcloud
```

## 2. Preparar la nube (una vez)

Entra en la consola de Nextcloud:

```sh
docker exec -it -u www-data nextcloud-app-1 bash
```

Y dentro, estas órdenes. Solo añaden; no borran nada. Las que piden contraseña, apúntala: hará falta en el paso 4.

```sh
php occ group:add trabajadores
php occ group:add --display-name "Gestión de nóminas" gestion-nominas
php occ user:add --generate-password --display-name "Nóminas" gestion-nominas
php occ config:app:set core shareapi_exclude_groups --value=yes             # los trabajadores no pueden compartir
php occ config:app:set core shareapi_exclude_groups_list --value='["trabajadores"]'
php occ config:system:set ratelimit_overwrite files_sharing.shareapi.createshare user limit --value=2000 --type=integer
php occ config:system:set ratelimit_overwrite files_sharing.shareapi.createshare user period --value=600 --type=integer
php occ app:install external                                                # icono del panel en el menú
php occ user:add --display-name "Nóminas (admin)" --group admin nominas-admin  # → NEXTCLOUD_ADMIN_PASSWORD
php occ user:resetpassword gestion-nominas                                  # ponerle contraseña
php occ user:auth-tokens:add gestion-nominas                                # → SERVICIO_PASSWORD
```

`user:auth-tokens:add` pide la contraseña de `gestion-nominas` y devuelve un **token**: ese es `SERVICIO_PASSWORD`.

Los contenedores hablan con la nube por una dirección interna, que Nextcloud tiene que aceptar. Mira las que hay y añade la tuya en un número libre:

```sh
php occ config:system:get trusted_domains
php occ config:system:set trusted_domains NUMERO-LIBRE --value=IP-INTERNA
exit
```

## 3. Instalar la app `soloarchivos`

Es la que hace que cada trabajador solo vea lo suyo. **No te la saltes.** Desde la carpeta descargada:

```sh
docker cp soloarchivos nextcloud-app-1:/var/www/html/custom_apps/
docker exec -u www-data nextcloud-app-1 php occ app:enable soloarchivos
```

Para actualizarla, desactívala antes (si no, la nube entera se queda pidiendo actualizarse), espera un minuto y repite las dos órdenes de arriba:

```sh
docker exec -u www-data nextcloud-app-1 php occ app:disable soloarchivos
sleep 65
```

## 4. Configurar

```sh
cp .env.example .env
```

| Variable | Qué poner |
| --- | --- |
| `NEXTCLOUD_URL` | La dirección con la que se entra a la nube |
| `NEXTCLOUD_URL_INTERNA` | La dirección por la que un contenedor llega a la nube, con su puerto |
| `DIRECCION_VISIBLE` · `EMPRESA` | Lo que se imprime en las hojas de acceso |
| `NOMINAS_IP` | IP de la máquina por la que Nextcloud llega al panel |
| `NEXTCLOUD_ADMIN` · `NEXTCLOUD_ADMIN_PASSWORD` | `nominas-admin` y su contraseña normal |
| `SERVICIO_PASSWORD` | El token del paso 2 |
| `NEXTCLOUD_CONTENEDOR` | Solo si tu contenedor no se llama `nextcloud-app-1` |

El `.env` lleva contraseñas: no lo subas a Git. El puerto `5050` es solo para Nextcloud: no lo abras a Internet.

## 5. Arrancar

```sh
docker compose up -d --build
```

La primera vez tarda, porque construye la imagen. No hace falta descargarla de ningún registro.

## 6. Terminar en la nube

1. Añade a quien vaya a gestionar las nóminas al grupo **Gestión de nóminas**.
2. En *Administración › Sitios externos*, crea el enlace «Gestión de nóminas» a `https://tu-nube/index.php/apps/app_api/proxy/nominas/`, solo para ese grupo.

## 7. Comprobar

```sh
docker compose ps
docker exec -u www-data nextcloud-app-1 php occ app_api:app:list
```

Debe salir `nominas … [enabled]`. Entra en la nube con la persona que gestiona, abre **Gestión de nóminas** y prueba con datos inventados. Si algo no va, mira `docker compose logs panel` y [Operación](TECHNICAL.es.md#operación).

Cómo se usa: [USER_GUIDE.es.md](USER_GUIDE.es.md).

## Opcional: dejar la nube solo para archivos

Apaga lo demás sin borrar datos (se recupera con `php occ app:enable <app>`). **Afecta a todos los usuarios de la nube:** hazlo solo si es para esto. En la consola del paso 2:

```sh
php occ app:disable firstrunwizard nextcloud_announcements dashboard office photos circles recommendations \
  weather_status user_status contactsinteraction related_resources comments files_reminders survey_client \
  spreed mail calendar contacts notes
php occ config:system:set profile.enabled --type=boolean --value=false        # sin perfiles públicos
php occ config:system:set auth.webauthn.enabled --type=boolean --value=false  # entrada: solo usuario y contraseña
php occ config:system:set lost_password_link --value=disabled                 # las claves las da RRHH desde el panel
php occ config:app:set core shareapi_allow_share_dialog_user_enumeration --value=no  # nadie ve la lista de usuarios
php occ config:app:set dav system_addressbook_exposed --value=no             # sin libreta de contactos de la nube
```
