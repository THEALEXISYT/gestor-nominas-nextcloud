<?php

declare(strict_types=1);

namespace OCA\SoloArchivos\AppInfo;

use OCA\DAV\Events\SabrePluginAddEvent;
use OCA\SoloArchivos\AjustesSencillos;
use OCA\SoloArchivos\DniReservado;
use OCA\SoloArchivos\FiltroDeApps;
use OCA\SoloArchivos\Listener\ConEspacio;
use OCA\SoloArchivos\Listener\PantallaSencilla;
use OCA\SoloArchivos\Listener\PuertaDav;
use OCA\SoloArchivos\Listener\PuertasAntiguas;
use OCA\SoloArchivos\SoloLectura;
use OCP\AppFramework\App;
use OCP\AppFramework\Bootstrap\IBootContext;
use OCP\AppFramework\Bootstrap\IBootstrap;
use OCP\AppFramework\Bootstrap\IRegistrationContext;
use OCP\AppFramework\Http\Events\BeforeTemplateRenderedEvent;
use OCP\Group\Events\UserAddedEvent;
use OCP\IUserSession;
use OCP\User\Events\UserLoggedInEvent;

class Application extends App implements IBootstrap {
	public const ID = 'soloarchivos';

	public function __construct() {
		parent::__construct(self::ID);
	}

	public function register(IRegistrationContext $context): void {
		$context->registerAppAccessFilter(FiltroDeApps::class);
		$context->registerMiddleware(SoloLectura::class, true);
		$context->registerMiddleware(DniReservado::class, true);
		$context->registerMiddleware(AjustesSencillos::class, true);
		$context->registerEventListener(SabrePluginAddEvent::class, PuertaDav::class);
		$context->registerEventListener(UserLoggedInEvent::class, PuertasAntiguas::class);
		$context->registerEventListener(BeforeTemplateRenderedEvent::class, PantallaSencilla::class);
		$context->registerEventListener(UserAddedEvent::class, ConEspacio::class);
	}

	public function boot(IBootContext $context): void {
		$context->injectFn(static function (PuertasAntiguas $puertas, IUserSession $sesion): void {
			$puertas->comprobar($sesion->getUser());
		});
	}
}
