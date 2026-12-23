<?php

declare(strict_types=1);

namespace OCA\SoloArchivos;

use OCP\AppFramework\Controller;
use OCP\AppFramework\Http;
use OCP\AppFramework\Http\JSONResponse;
use OCP\AppFramework\Http\Response;
use OCP\AppFramework\Middleware;
use OCP\AppFramework\OCS\OCSForbiddenException;
use OCP\AppFramework\OCSController;
use OCP\IRequest;
use OCP\IUserSession;

/**
 * La cuenta de un trabajador es de solo lectura: ni cambia nada ni busca a nadie.
 * Se cierra todo lo que escriba, también lo que traigan otras apps u otras versiones, salvo lo imprescindible.
 */
class SoloLectura extends Middleware {
	private const LEER = ['GET', 'HEAD', 'OPTIONS'];

	public function __construct(
		private readonly IRequest $peticion,
		private readonly IUserSession $sesion,
		private readonly Trabajadores $trabajadores,
	) {
	}

	public function beforeController(Controller $controller, string $methodName): void {
		if (!$this->trabajadores->incluye($this->sesion->getUser()) || Controladores::esImprescindible($controller)) {
			return;
		}
		$escribe = !in_array($this->peticion->getMethod(), self::LEER, true);
		if ($escribe || Controladores::estaCerrado($controller)) {
			throw new OCSForbiddenException('Sin acceso');
		}
	}

	public function afterException(Controller $controller, string $methodName, \Exception $exception): Response {
		if ($exception instanceof OCSForbiddenException && !$controller instanceof OCSController) {
			return new JSONResponse(['message' => $exception->getMessage()], Http::STATUS_FORBIDDEN);
		}
		throw $exception;
	}
}
