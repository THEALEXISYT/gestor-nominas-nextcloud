<?php

declare(strict_types=1);

namespace OCA\SoloArchivos;

use OCA\Settings\Controller\PersonalSettingsController;
use OCP\AppFramework\Controller;
use OCP\AppFramework\Http\RedirectResponse;
use OCP\AppFramework\Http\Response;
use OCP\AppFramework\Middleware;
use OCP\IRequest;
use OCP\IURLGenerator;
use OCP\IUserSession;

/** De los ajustes, a un trabajador le sirven dos páginas: la contraseña y el aspecto. Las demás llevan a la primera. */
class AjustesSencillos extends Middleware {
	private const PAGINAS = ['security', 'theming'];

	public function __construct(
		private readonly IRequest $peticion,
		private readonly IURLGenerator $enlaces,
		private readonly IUserSession $sesion,
		private readonly Trabajadores $trabajadores,
	) {
	}

	public function afterController(Controller $controller, string $methodName, Response $response): Response {
		$sobra = $controller instanceof PersonalSettingsController
			&& !in_array($this->peticion->getParam('section'), self::PAGINAS, true)
			&& $this->trabajadores->incluye($this->sesion->getUser());
		return $sobra ? new RedirectResponse($this->enlaces->linkToRoute('settings.PersonalSettings.index', ['section' => self::PAGINAS[0]])) : $response;
	}
}
