<p align="right"><a href="README.md">English</a> · <b>Español</b></p>

<p align="center">
  <img src="assets/cabecera.svg" alt="Gestor de nóminas para Nextcloud: cada cual ve solo lo suyo" width="100%">
</p>

<p align="center">Para no tener que mandar las nóminas una a una.</p>

<p align="center">
  <img src="assets/insignia-version.svg" alt="versión 0.1 beta">
  <a href="LICENSE"><img src="assets/insignia-licencia.svg" alt="licencia Apache 2.0"></a>
  <img src="assets/insignia-pruebas.svg" alt="289 pruebas superadas">
</p>

<p align="center"><b>Sueltas los PDF y cada nómina acaba en la carpeta de su dueño.</b><br>
Cada persona ve y descarga solo lo suyo, también desde el móvil.</p>

> **Beta.** Es una versión genérica y conceptual, todavía incompleta: se publica para que se pueda probar y mejorar. Todos los nombres, documentos y cifras que aparecen son inventados; ninguno es real. Si algo no te cuadra o se te ocurre una mejora, [déjame una sugerencia](https://github.com/THEALEXISYT/gestor-nominas-nextcloud/issues/new).

## Qué es

Extensión de Nextcloud que va en su propio stack de Docker: reparte las nóminas y los demás documentos de cada trabajador (contratos, certificados de empresa, finiquitos…) en su carpeta de la nube, y les da de alta con usuario y contraseña. La definición del stack vive en [`docker-compose.yml`](docker-compose.yml), el código en [`app/`](app/) y los cambios, en el [`CHANGELOG.md`](CHANGELOG.md).

Este repositorio contiene código y configuración. **No se deben guardar aquí contraseñas, tokens, nóminas ni datos de trabajadores.**

> La app `soloarchivos` y el stack están pensados para Nextcloud 35.

## Cómo funciona

- **Trabajadores.** Cada uno tiene una cuenta en la nube (usuario = su DNI/NIE/pasaporte) en el grupo `trabajadores`. Solo ve su carpeta, compartida en **solo lectura**: no puede borrar, cambiar ni compartir nada.
- **Solo archivos.** Al entrar ven su carpeta y su cuenta, nada más: ni novedades, ni panel de control, ni otras apps (ver [La nube, solo para archivos](#la-nube-solo-para-archivos)).
- **Gestión.** Quien esté en el grupo **Gestión de nóminas** (`gestion-nominas`) ve todas las carpetas y usa el panel. Para dar acceso a otra persona basta con añadirla al grupo.
- **Repartir.** Se suelta todo en *Gestion de nominas › Subir nominas aqui* (o en el panel), en cualquier orden:
  - **nóminas** → `Trabajadores/Nombre (DOC)/año/mes - Mes/`. Un PDF con todas se parte por persona. A quien tenga DNI/NIE y no esté dado de alta se le da de alta solo.
  - **otros documentos** (contrato, prórroga, certificado de empresa, retenciones, finiquito, vida laboral, cursos…), en PDF, Word o foto → **enteros**, en la raíz de `Trabajadores/Nombre (DOC)/`. Un documento nunca da de alta a nadie.
  - lo que no está claro → *Revisar a mano*, con un `Motivo.txt` y la lista `PENDIENTES - sin usuario.txt`.
- **Escaneados.** Se leen con OCR (ocrmypdf + tesseract en español). Lo leído con OCR nunca da de alta a nadie.
- **Informes.** Cada reparto deja un informe en texto y en PDF en *Gestion de nominas › Informes de reparto*.
- **Historial.** El panel enseña lo que se está haciendo y lo ya hecho, con la carpeta de cada cosa. Se guarda en `historial.jsonl` (volumen `datos`, máximo 2 MB, sin contraseñas); borrar a un trabajador borra también sus líneas.
- **Bajas.** Dar de baja bloquea la cuenta y cierra sus sesiones (con `occ`, ver Seguridad).

Guía para quien lo usa: [`GUIA_GESTION.md`](GUIA_GESTION.md). Cómo está hecho el código: [`app/README.md`](app/README.md).

## Arquitectura

| Servicio | Función | Red |
| --- | --- | --- |
| `panel` | Web de gestión, como app de Nextcloud (AppAPI). Escucha en `NOMINAS_IP:5050` solo para Nextcloud | Interna de la VM |
| `reparto` | Vigila la carpeta cada 15 s; repaso general cada hora | — |
| `ordenes` | El único con acceso a Docker: unas pocas órdenes de `occ` | Ninguna |

Los tres usan la imagen `nominas:local`, que **se construye desde [`app/`](app/) al desplegar** (`pull_policy: build`).

```
Navegador ──https──► tu-nube/index.php/apps/app_api/proxy/nominas/   (sesión de la nube)
                          │ Nextcloud (AppAPI) ──http + secreto──► NOMINAS_IP:5050  panel
panel, reparto ──WebDAV/OCS──► NEXTCLOUD_URL_INTERNA  Nextcloud (stack «nextcloud», sin cambios)
```

- El panel **se abre dentro de la nube** (también desde fuera, por el mismo proxy que la nube), con la sesión de
  Nextcloud: no pide contraseña propia ni hay que publicar nada más. Solo entra quien está en el grupo
  **Gestión de nóminas** (se vuelve a mirar cada minuto).
- El puerto `5050` es solo para Nextcloud: sin la cabecera firmada con el secreto de AppAPI el panel responde 401.
  El secreto se crea solo en el volumen `datos` (`.appapi_secreto`) y el panel se registra al arrancar
  (`occ app_api:daemon:register` / `app_api:app:register`, daemon y app `nominas`).
- Los contenedores hablan con la nube **por dentro** (`NEXTCLOUD_URL_INTERNA`, que debe estar en `trusted_domains`). En las hojas y el QR sale la dirección pública.

## Persistencia

| Volumen | Contenido |
| --- | --- |
| `datos` | Registro de lo repartido, para no subir dos veces lo mismo, y el secreto de AppAPI |

Las nóminas y documentos **no** están aquí: están en la nube, en la cuenta `gestion-nominas`. Si se pierde `datos`, nada se borra; como mucho, al volver a soltar un archivo ya repartido se sube una copia.

## Configuración

Las variables van en un archivo `.env` junto a `docker-compose.yml`, que no se sube nunca a Git. Ver [`.env.example`](.env.example).

| Variable | Uso |
| --- | --- |
| `NEXTCLOUD_ADMIN` · `NEXTCLOUD_ADMIN_PASSWORD` | Cuenta `nominas-admin` (grupo admin) con su contraseña **normal**: con una contraseña de aplicación Nextcloud no deja crear usuarios (*Password confirmation is required*) |
| `SERVICIO_PASSWORD` | Token de la cuenta de servicio `gestion-nominas` |
| `NOMINAS_IP` · `NOMINAS_PUERTO` | Dónde escucha el panel para Nextcloud (obligatoria · `5050`) |
| `NEXTCLOUD_URL_INTERNA` · `NEXTCLOUD_URL` | La nube por dentro y la pública (obligatorias) |
| `DIRECCION_VISIBLE` · `EMPRESA` | Lo que se imprime en las hojas y se ve en el panel |
| `NEXTCLOUD_CONTENEDOR` | Contenedor de Nextcloud para `occ` (`nextcloud-app-1`) |

## Preparación de la nube (una vez)

Solo **añade**; no borra ni cambia nada de lo que ya hay. Desde la consola de `nextcloud-app-1` (usuario `www-data`):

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

Luego, en la nube: añadir a quien vaya a gestionar al grupo **Gestión de nóminas**, y en *Administración › Sitios externos* un enlace «Gestión de nóminas» a `https://tu-nube/index.php/apps/app_api/proxy/nominas/` solo para ese grupo (se abre dentro de la nube).

La app AppAPI (*app_api*) viene con Nextcloud; el panel crea solo su daemon y su app al arrancar. Para quitarla: `php occ app_api:app:unregister nominas` y `php occ app_api:daemon:unregister nominas`.

Las carpetas (*Gestion de nominas*, *Trabajadores*) las crea el propio reparto la primera vez.

## La nube, solo para archivos

La nube se puede dejar solo para archivos apagando lo demás (no borra datos; se recupera con `php occ app:enable <app>`):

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

El usuario de cada trabajador es su DNI: sin esos dos últimos ajustes, cualquier cuenta que no sea solo de trabajador podría ver nombres y DNI de la plantilla. Al compartir no salen sugerencias: hay que escribir el nombre de usuario o el nombre completo exacto.

`soloarchivos/` es una app mínima de Nextcloud que solo limita a quien está **únicamente** en el grupo `trabajadores`; con cualquier grupo más es una cuenta normal (salvo compartir, desactivado por el ajuste de arriba) y sus nóminas siguen en solo lectura porque así se comparte la carpeta. El DNI de cualquier trabajador sigue oculto a los limitados y a quien no ha entrado:

- `FiltroDeApps`: no tienen ninguna otra app, aunque se instale más adelante.
- `SoloLectura` y `SoloSuCarpeta`: leen su carpeta y nada más. Ni suben, ni cambian, ni comparten, ni buscan a nadie.
- `DniReservado`: ni desde fuera ni otro trabajador puede averiguar si un DNI tiene cuenta, ni su nombre.
- `PuertasAntiguas`: cierra las direcciones viejas de calendarios y contactos, que daban nombres.
- `AjustesSencillos`: de los ajustes, solo la contraseña y el aspecto.
- `PantallaSencilla`: sin menú de apps, buscador ni panel lateral.
- `ConEspacio`: al recibir otro grupo, la cuenta pasa de no tener espacio al normal.

Y dos cosas para todos: `CarpetasFijas` no deja borrar, mover ni renombrar a mano las carpetas que usa el programa, y `PantallaSencilla` quita el menú de contactos.

Se instala o actualiza copiando la carpeta. Se desactiva antes: si no, la nube entera se queda pidiendo actualizarse.

```sh
docker exec -u www-data nextcloud-app-1 php occ app:disable soloarchivos  # solo al actualizar
sleep 65  # PHP tarda hasta un minuto en olvidar la versión anterior
docker cp soloarchivos nextcloud-app-1:/var/www/html/custom_apps/
docker exec -u www-data nextcloud-app-1 php occ app:enable soloarchivos
```

Lo que se ha probado, y lo que no: [PRUEBAS.md](PRUEBAS.md).

## Despliegue

```sh
cp .env.example .env   # y rellenarlo
docker compose up -d --build
```

Para actualizar, el mismo `docker compose up -d --build` con el código nuevo.

> No ejecutar `docker compose down -v`: borra el volumen `datos` (no las nóminas, pero sí el registro).

## Operación

- **Logs:** contenedores `nominas-panel-1`, `nominas-reparto-1` y `nominas-ordenes-1`.
- **«429 Reached maximum delay»:** tras varias contraseñas mal, Nextcloud frena al contenedor. Corregir la variable y luego `php occ security:bruteforce:reset <IP del contenedor>`.
- **Pruebas automáticas:** ver [`app/README.md`](app/README.md). No necesitan Nextcloud ni datos reales.
- **El panel no abre dentro de la nube:** `php occ app_api:app:list` debe mostrar `nominas … [enabled]`; si no, ver el log de `nominas-panel-1` (línea «AppAPI: …»).
- **Quitarlo todo:** borrar el stack y quitar la app y el daemon `nominas` de AppAPI (ver arriba). Las nóminas siguen en la nube (cuenta `gestion-nominas`).

## Seguridad

- **Socket de Docker.** Solo lo monta el contenedor `ordenes`, que no abre archivos, no tiene red ni contraseñas y solo acepta las órdenes de `occ` de su lista (`app/nominas/ordenes.py`): registrar el panel en AppAPI y cerrar las sesiones de un trabajador. `panel` y `reparto`, que leen PDF de fuera, no tienen acceso a Docker.
- **Datos entre trabajadores.** Ninguno puede ver quiénes son los demás: ni buscándolos, ni por el grupo, ni por el perfil.
- **Cuentas con más grupos.** El panel no les cambia nombre, contraseña ni documento, no las da de baja ni las borra, y no enseña su hoja de acceso (`app/nominas/reparto/protegidas.py`): con ello quien gestiona entraría en todo lo suyo. Se cambian desde Nextcloud.
- **Credenciales.** `nominas-admin` es una cuenta solo para esto (se desactiva sin afectar a nadie); la cuenta de servicio usa un token, que se puede revocar.
- **Panel.** Solo se usa a través de Nextcloud (https, sesión y grupo de la nube). El puerto `5050` no debe publicarse fuera de la VM: aun así, sin el secreto no responde.
- **Contraseñas de los trabajadores.** Las hojas de acceso (PDF y mensaje de WhatsApp) quedan en *Gestion de nominas › Accesos de trabajadores* con la contraseña vigente: hay que borrarlas tras entregarlas.

## Autor y licencia

Creado por [THEALEXISYT](https://github.com/THEALEXISYT). Licencia [Apache 2.0](LICENSE): puedes usarlo, modificarlo y compartirlo, pero debes conservar la licencia y el archivo [NOTICE](NOTICE) con la autoría, e indicar qué has cambiado. El proyecto original es https://github.com/THEALEXISYT/gestor-nominas-nextcloud.

Proyecto personal, no oficial y sin relación con Nextcloud GmbH. Nextcloud es una marca de Nextcloud GmbH.
