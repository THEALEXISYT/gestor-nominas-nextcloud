<?php

declare(strict_types=1);

namespace OCA\SoloArchivos;

use OCP\AppFramework\Controller;
use OCP\AppFramework\Middleware;
use OCP\IRequest;
use OCP\IUserManager;
use OCP\IUserSession;

/**
 * El usuario de un trabajador es su DNI, y Nextcloud contesta distinto según exista o no (a veces, hasta con el nombre).
 * A quien no tiene por qué saberlo, alguien de fuera u otro trabajador, se le contesta como si no existiera:
 * antes de atenderle se le cambia el DNI por uno que no tiene nadie, y al responder se deshace el cambio.
 */
class DniReservado extends Middleware {
	private const NADIE = '-nadie';

	private bool $cambiado = false;

	public function __construct(
		private readonly IRequest $peticion,
		private readonly IUserManager $usuarios,
		private readonly IUserSession $sesion,
		private readonly Trabajadores $trabajadores,
	) {
	}

	public function beforeController(Controller $controller, string $methodName): void {
		$quien = $this->sesion->getUser();
		if (Controladores::esImprescindible($controller) || ($quien !== null && !$this->trabajadores->incluye($quien))) {
			return;
		}
		$parametros = $this->peticion->getParams();
		array_walk_recursive($parametros, function (mixed &$valor) use ($quien): void {
			if (is_string($valor) && $this->esDeOtro($valor, $quien?->getUID())) {
				$valor = preg_replace('/^[^@]+/', '$0' . self::NADIE, $valor);
				$this->cambiado = true;
			}
		});
		if ($this->cambiado) {
			$this->peticion->setUrlParameters($parametros);
		}
	}

	public function beforeOutput(Controller $controller, string $methodName, string $output): string {
		return $this->cambiado ? str_replace(self::NADIE, '', $output) : $output;
	}

	/** Vale «12345678Z» y también «12345678Z@otra.nube», como lo escriben otras nubes para compartir. */
	private function esDeOtro(string $valor, ?string $yo): bool {
		$usuario = $valor === '' ? null : $this->usuarios->get(explode('@', $valor)[0]);
		return $usuario?->getUID() !== $yo && $this->trabajadores->tieneNominas($usuario);
	}
}
