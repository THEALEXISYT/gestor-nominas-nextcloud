<?php

declare(strict_types=1);

namespace OCA\SoloArchivos\Listener;

use OCA\SoloArchivos\AppInfo\Application;
use OCA\SoloArchivos\Trabajadores;
use OCP\AppFramework\Http\Events\BeforeTemplateRenderedEvent;
use OCP\EventDispatcher\Event;
use OCP\EventDispatcher\IEventListener;
use OCP\IUserSession;
use OCP\Util;

/**
 * Para todos, fuera el menú de contactos. Al trabajador, en pantalla, solo sus carpetas y su cuenta.
 * Es comodidad, no seguridad: de lo que pueden hacer se encargan los permisos y el resto de clases de esta app.
 *
 * @template-implements IEventListener<BeforeTemplateRenderedEvent>
 */
class PantallaSencilla implements IEventListener {
	public function __construct(
		private readonly IUserSession $sesion,
		private readonly Trabajadores $trabajadores,
	) {
	}

	public function handle(Event $event): void {
		Util::addStyle(Application::ID, 'sin-contactos');
		if ($this->trabajadores->incluye($this->sesion->getUser())) {
			Util::addStyle(Application::ID, 'trabajador');
		}
	}
}
