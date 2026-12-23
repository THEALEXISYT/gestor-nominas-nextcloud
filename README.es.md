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

> **Beta.** Es una versión genérica y conceptual, todavía incompleta: se publica para que se pueda probar y mejorar. Todos los datos que aparecen son inventados. La aplicación está en español. ¿Fallos o ideas? [Déjame una sugerencia](https://github.com/THEALEXISYT/gestor-nominas-nextcloud/issues/new?template=sugerencia.md).

## Instalación

Necesitas Nextcloud 35 y Docker en la misma máquina.

```sh
git clone https://github.com/THEALEXISYT/gestor-nominas-nextcloud.git
cd gestor-nominas-nextcloud
```

Prepara la nube y rellena el `.env` siguiendo la [guía paso a paso](INSTALL.es.md). Después:

```sh
docker compose up -d --build
```

## Qué hace

| Función | En pocas palabras |
|:-:|---|
| <img src="assets/icono-documento.svg" width="40" alt=""><br>**Reparto por documento** | Cada página se asigna por DNI, NIE o pasaporte, nunca por el nombre. |
| <img src="assets/icono-escaner.svg" width="40" alt=""><br>**También escaneados** | Lee con OCR lo escaneado o fotografiado. |
| <img src="assets/icono-altas.svg" width="40" alt=""><br>**Altas y hojas de acceso** | De una en una, desde una lista o con la primera nómina, con su hoja para entregar. |
| <img src="assets/icono-panel.svg" width="40" alt=""><br>**Panel en la nube** | Dentro de Nextcloud, solo para quien gestiona: progreso, historial, búsqueda y filtros, y modo oscuro. |
| <img src="assets/icono-candado.svg" width="40" alt=""><br>**Solo lectura** | Cada persona ve su carpeta y nada más. No puede subir, cambiar ni borrar. |
| <img src="assets/icono-informe.svg" width="40" alt=""><br>**Informes** | Cada reparto deja escrito qué ha hecho y qué falta por revisar. |

<p align="center">
  <img src="assets/reparto.svg" alt="Reparto: las nóminas y los documentos van a la carpeta de cada persona y lo dudoso se aparta" width="100%">
</p>

## Paso a paso

1. **Subes los documentos**, desde el panel o soltándolos en una carpeta de la nube: nóminas en PDF (una con todas o sueltas), contratos o certificados en PDF, Word o foto, o una lista de trabajadores en Excel o CSV.
2. **Lee de quién es cada uno** por su DNI, NIE o pasaporte.
3. **Lo guarda en la carpeta de su dueño.** Las nóminas, ordenadas por año y mes.
4. **Da de alta a quien falta.** Si en una nómina aparece un DNI o NIE sin usuario, y el nombre se lee bien, crea la cuenta. Con pasaporte o en un escaneado, el alta se hace a mano o con la lista.
5. **Prepara la hoja de acceso de cada persona:** su nombre, la dirección de la nube con su código QR, su usuario, su contraseña y tres pasos con dibujos. También el mensaje para WhatsApp.
6. **Deja un informe del reparto** en PDF y en texto: fecha, cifras, los archivos recibidos (solo en el de texto), y el documento, nombre y destino de cada cosa guardada; las altas, lo apartado con su motivo, los fallos y quién se ha quedado sin nómina ese mes. No lleva contraseñas.
7. **Aparta lo dudoso** en *Revisar a mano*, para que lo decida una persona.

**Se personaliza fácilmente:** colores, logo, hoja, mensaje, informe y menú se cambian en una sola carpeta. Mira [cómo personalizarlo](PERSONALIZAR.es.md).

## Antes y después

|  | A mano | Con el gestor |
|---|---|---|
| Repartir | Un envío por persona | Sueltas los PDF y se reparten |
| Saber de quién es | Mirar página por página | Lo busca por el documento de identidad |
| Dar de alta | Cuenta por cuenta | Desde una lista o con la primera nómina |
| Consultar una nómina antigua | Pedirla otra vez | Cada persona la tiene en su carpeta |
| Una página que no cuadra | Puede acabar donde no debe | Se aparta, con el motivo |

## Uso

1. Añade a quien gestione al grupo **Gestión de nóminas**.
2. Suelta los PDF en *Gestion de nominas › Subir nominas aqui* o en el panel.
3. Mira el informe y lo que haya quedado en *Revisar a mano*.
4. Entrega a cada persona su hoja de acceso y bórrala después.

## Preguntas frecuentes

**¿Y si dos personas se llaman igual?** Da lo mismo: se reparte por el documento de identidad.

**¿Solo sirve para nóminas?** No. Contratos, certificados o finiquitos van enteros a la carpeta de la persona.

**¿Envía mis datos a algún sitio?** El programa habla solo con tu Nextcloud, y el OCR se hace en tu servidor.

**¿Cambia algo de mi nube?** Va en sus propios contenedores e instala una app pequeña, `soloarchivos`, que limita a las cuentas de trabajador. Además, protege sus carpetas y quita el menú de contactos para todos.

## Más

[Guía de uso](USER_GUIDE.es.md) · [Personalizar](PERSONALIZAR.es.md) · [Detalles técnicos](TECHNICAL.es.md) · [Pruebas](TESTING.es.md) · [Historial](CHANGELOG.es.md)

## Novedades

Está en **beta** y se mejora poco a poco.

- **0.1 beta:** primera versión pública.

## Autor y licencia

Creado por [THEALEXISYT](https://github.com/THEALEXISYT). Licencia [Apache 2.0](LICENSE): puedes usarlo, modificarlo y compartirlo, pero debes conservar la licencia y el archivo [NOTICE](NOTICE) con la autoría, e indicar qué has cambiado. El proyecto original es https://github.com/THEALEXISYT/gestor-nominas-nextcloud.

Proyecto personal, no oficial y sin relación con Nextcloud GmbH. Nextcloud es una marca de Nextcloud GmbH.
