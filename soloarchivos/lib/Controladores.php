<?php

declare(strict_types=1);

namespace OCA\SoloArchivos;

use OCP\AppFramework\Controller;

/** Las partes de Nextcloud que un trabajador necesita y las que no puede tocar. Con el resto, solo puede leer. */
class Controladores {
	private const IMPRESCINDIBLES = [
		// Entrar y salir, desde el navegador o desde la app del móvil
		'OC\Core\Controller\AppPasswordController',
		'OC\Core\Controller\ClientFlowLoginController',
		'OC\Core\Controller\ClientFlowLoginV2Controller',
		'OC\Core\Controller\LoginController',
		'OC\Core\Controller\LostController',
		'OC\Core\Controller\TwoFactorChallengeController',
		'OC\Core\Controller\WebAuthnController',
		'OC\Core\Controller\WipeController',
		// Su contraseña y sus sesiones abiertas
		'OCA\Settings\Controller\AuthSettingsController',
		'OCA\Settings\Controller\ChangePasswordController',
		// El modo oscuro y cómo ve la lista de archivos
		'OCA\Files\Controller\ApiController',
		'OCA\Theming\Controller\UserThemeController',
		// Abrir documentos de Word
		'OCA\Files\Controller\DirectEditingController',
		'OCA\Richdocuments\\',
	];

	private const CERRADOS = [
		// Buscadores de personas: como el usuario es el DNI, enseñarían el DNI de toda la plantilla
		'OC\Core\Controller\AutoCompleteController',
		'OC\Core\Controller\ContactsMenuController',
		'OC\Core\Controller\HoverCardController',
		'OC\Core\Controller\TeamsApiController',
		'OCA\Files_Sharing\Controller\ShareesAPIController',
		'OCA\Provisioning_API\Controller\GroupsController',
		// El historial: dice quién de RRHH ha tocado cada documento
		'OCA\Activity\\',
		// El panel de RRHH: ni siquiera le llega la petición, así que no puede saturarlo
		'OCA\AppAPI\\',
	];

	public static function esImprescindible(Controller $controlador): bool {
		return self::esDe(self::IMPRESCINDIBLES, $controlador);
	}

	public static function estaCerrado(Controller $controlador): bool {
		return self::esDe(self::CERRADOS, $controlador);
	}

	private static function esDe(array $clases, Controller $controlador): bool {
		foreach ($clases as $clase) {
			if (str_starts_with($controlador::class, $clase)) {
				return true;
			}
		}
		return false;
	}
}
