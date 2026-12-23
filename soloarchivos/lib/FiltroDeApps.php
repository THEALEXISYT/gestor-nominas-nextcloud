<?php

declare(strict_types=1);

namespace OCA\SoloArchivos;

use OCP\App\IAppAccessFilter;
use OCP\IUser;

/**
 * Los trabajadores solo tienen Archivos, aunque mañana se instale otra app en la nube.
 * Las básicas de Nextcloud (archivos, inicio de sesión…) no pasan por aquí: no se pueden quitar.
 */
class FiltroDeApps implements IAppAccessFilter {
	/** Para abrir PDF, documentos de Word y textos (sin «text», la lista de archivos pide piezas que no encuentra). */
	private const PERMITIDAS = ['files_pdfviewer', 'richdocuments', 'richdocumentscode', 'text'];

	public function __construct(
		private readonly Trabajadores $trabajadores,
	) {
	}

	public function isAppAccessible(string $appId, IUser $user): bool {
		return in_array($appId, self::PERMITIDAS, true) || !$this->trabajadores->incluye($user);
	}
}
