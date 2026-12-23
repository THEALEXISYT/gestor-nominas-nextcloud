<?php

declare(strict_types=1);

namespace OCA\SoloArchivos\Listener;

use OCA\SoloArchivos\Trabajadores;
use OCP\EventDispatcher\Event;
use OCP\EventDispatcher\IEventListener;
use OCP\Group\Events\UserAddedEvent;

/**
 * Las cuentas de trabajador se crean sin espacio. Quien pasa a tener además otro grupo usa la nube: se le da el normal.
 *
 * @template-implements IEventListener<UserAddedEvent>
 */
class ConEspacio implements IEventListener {
	private const SIN_ESPACIO = '0 B';

	public function __construct(
		private readonly Trabajadores $trabajadores,
	) {
	}

	public function handle(Event $event): void {
		if (!$event instanceof UserAddedEvent) {
			return;
		}
		$usuario = $event->getUser();
		$conMasGrupos = $this->trabajadores->tieneNominas($usuario) && !$this->trabajadores->incluye($usuario);
		if ($conMasGrupos && $usuario->getQuota() === self::SIN_ESPACIO) {
			$usuario->setQuota('default');
		}
	}
}
