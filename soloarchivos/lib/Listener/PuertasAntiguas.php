<?php

declare(strict_types=1);

namespace OCA\SoloArchivos\Listener;

use OCA\SoloArchivos\Trabajadores;
use OCP\EventDispatcher\Event;
use OCP\EventDispatcher\IEventListener;
use OCP\IRequest;
use OCP\IUser;
use OCP\User\Events\UserLoggedInEvent;

/**
 * De remote.php, un trabajador solo usa las direcciones que vigila PuertaDav. Las demás son antiguas, no la avisan y
 * dicen cómo se llama cada DNI: en cuanto se sabe que es él quien llama, se corta.
 *
 * @template-implements IEventListener<UserLoggedInEvent>
 */
class PuertasAntiguas implements IEventListener {
	private const VIGILADAS = '#^/(dav|webdav)(/|$)#';

	public function __construct(
		private readonly IRequest $peticion,
		private readonly Trabajadores $trabajadores,
	) {
	}

	/** Cuando entra con usuario y contraseña. */
	public function handle(Event $event): void {
		if ($event instanceof UserLoggedInEvent) {
			$this->comprobar($event->getUser());
		}
	}

	/** Cuando ya tenía la sesión abierta en el navegador (lo llama Application::boot). */
	public function comprobar(?IUser $usuario): void {
		if ($this->esAntigua() && $this->trabajadores->incluye($usuario)) {
			http_response_code(403);
			exit;
		}
	}

	/** Lee la dirección igual que remote.php, ya descodificada: escribirla de otra forma no la esconde. */
	private function esAntigua(): bool {
		return str_ends_with($this->peticion->getScriptName(), '/remote.php')
			&& !preg_match(self::VIGILADAS, (string)$this->peticion->getPathInfo());
	}
}
