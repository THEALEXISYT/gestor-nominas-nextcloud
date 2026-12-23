<?php

declare(strict_types=1);

namespace OCA\SoloArchivos\Dav;

use OCA\SoloArchivos\Trabajadores;
use OCP\IUserSession;
use Sabre\DAV\Exception\Forbidden;
use Sabre\DAV\Server;
use Sabre\DAV\ServerPlugin;
use Sabre\HTTP\RequestInterface;

/** Por WebDAV, que es lo que usan la app del móvil y la propia web, un trabajador lee su carpeta y nada más. */
class SoloSuCarpeta extends ServerPlugin {
	private const LEER = ['GET', 'HEAD', 'OPTIONS', 'PROPFIND', 'REPORT', 'SEARCH'];

	/** De los informes, solo el de sus favoritos: hay otros que buscan personas en toda la nube. */
	private const FAVORITOS = '{http://owncloud.org/ns}filter-files';

	/** Nextcloud comprueba quién es en el turno 10 y empieza a trabajar en el 30. */
	private const TURNO = 15;

	private Server $servidor;

	public function __construct(
		private readonly IUserSession $sesion,
		private readonly Trabajadores $trabajadores,
	) {
	}

	public function initialize(Server $server): void {
		$this->servidor = $server;
		$server->on('beforeMethod:*', $this->comprobar(...), self::TURNO);
		$server->on('report', $this->comprobarInforme(...), self::TURNO);
	}

	private function comprobar(RequestInterface $peticion): void {
		$usuario = $this->sesion->getUser();
		if (!$this->trabajadores->incluye($usuario)) {
			return;
		}
		if (!in_array($peticion->getMethod(), self::LEER, true) || !$this->esSuya($peticion->getPath(), $usuario->getUID())) {
			throw new Forbidden('Sin acceso');
		}
	}

	private function comprobarInforme(string $informe): void {
		if ($informe !== self::FAVORITOS && $this->trabajadores->incluye($this->sesion->getUser())) {
			throw new Forbidden('Sin acceso');
		}
	}

	private function esSuya(string $ruta, string $yo): bool {
		if (!str_ends_with($this->servidor->getBaseUri(), '/dav/')) {
			return true;  // la dirección antigua, /webdav, solo enseña lo propio
		}
		return $ruta === '' || str_starts_with("$ruta/", "files/$yo/") || $ruta === "principals/users/$yo";
	}
}
