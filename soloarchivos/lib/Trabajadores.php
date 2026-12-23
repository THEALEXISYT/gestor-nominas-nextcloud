<?php

declare(strict_types=1);

namespace OCA\SoloArchivos;

use OCP\IGroupManager;
use OCP\IUser;

/** Quién es trabajador y nada más: todo lo que limita esta app se les aplica solo a ellos. */
class Trabajadores {
	private const GRUPO = 'trabajadores';

	public function __construct(
		private readonly IGroupManager $grupos,
	) {
	}

	/** No tiene ningún otro grupo: solo lee sus documentos. Con cualquier otro es una cuenta normal de la nube. */
	public function incluye(?IUser $usuario): bool {
		return $usuario !== null && array_values($this->grupos->getUserGroupIds($usuario)) === [self::GRUPO];
	}

	/** Su usuario es su DNI, tenga además los grupos que tenga. */
	public function tieneNominas(?IUser $usuario): bool {
		return $usuario !== null && $this->grupos->isInGroup($usuario->getUID(), self::GRUPO);
	}
}
