<?php

declare(strict_types=1);

namespace OCA\SoloArchivos\Dav;

use OCP\IUserSession;
use Sabre\DAV\Exception\Forbidden;
use Sabre\DAV\ICollection;
use Sabre\DAV\Server;
use Sabre\DAV\ServerPlugin;

/**
 * Las carpetas que usa el programa de nóminas no se borran, mueven ni renombran a mano. Un despiste al arrastrar
 * dejaría el reparto parado o las nóminas de un trabajador a la vista de otro. Con los documentos no se mete.
 */
class CarpetasFijas extends ServerPlugin {
	/** La cuenta del programa: la única que puede con ellas (es lo que hace el panel al corregir o borrar). */
	private const PROGRAMA = 'gestion-nominas';

	// La dirección antigua, /webdav, no lleva delante «files/usuario/»
	private const FIJAS = '#^(files/[^/]+/)?(Gestion de nominas|Trabajadores)(/[^/]+)?$#';
	private const DE_TRABAJADOR = '#^(?:files/[^/]+/)?Trabajadores/([^/]+)#';

	private Server $servidor;

	public function __construct(
		private readonly IUserSession $sesion,
	) {
	}

	public function initialize(Server $server): void {
		$this->servidor = $server;
		$server->on('beforeUnbind', $this->antesDeQuitar(...));
		$server->on('beforeMove', $this->antesDeLlevar(...));
		$server->on('beforeCopy', $this->antesDeLlevar(...));
	}

	private function antesDeQuitar(string $ruta): void {
		if (preg_match(self::FIJAS, $ruta) && $this->esCarpetaAjena($ruta)) {
			throw new Forbidden('Esta carpeta la usa el programa de nóminas y no se puede mover ni borrar a mano');
		}
	}

	private function antesDeLlevar(string $origen, string $destino): void {
		$de = $this->trabajador($origen);
		$a = $this->trabajador($destino);
		if ($de !== null && $a !== null && $de !== $a && $this->esCarpetaAjena($origen)) {
			throw new Forbidden('De un trabajador a otro solo se pueden pasar documentos sueltos, no carpetas');
		}
	}

	private function trabajador(string $ruta): ?string {
		return preg_match(self::DE_TRABAJADOR, $ruta, $partes) ? $partes[1] : null;
	}

	private function esCarpetaAjena(string $ruta): bool {
		return $this->sesion->getUser()?->getUID() !== self::PROGRAMA
			&& $this->servidor->tree->getNodeForPath($ruta) instanceof ICollection;
	}
}
