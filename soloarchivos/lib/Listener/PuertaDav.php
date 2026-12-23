<?php

declare(strict_types=1);

namespace OCA\SoloArchivos\Listener;

use OCA\DAV\Events\SabrePluginAddEvent;
use OCA\SoloArchivos\Dav\CarpetasFijas;
use OCA\SoloArchivos\Dav\SoloSuCarpeta;
use OCP\EventDispatcher\Event;
use OCP\EventDispatcher\IEventListener;

/** @template-implements IEventListener<SabrePluginAddEvent> */
class PuertaDav implements IEventListener {
	public function __construct(
		private readonly CarpetasFijas $carpetasFijas,
		private readonly SoloSuCarpeta $soloSuCarpeta,
	) {
	}

	public function handle(Event $event): void {
		if ($event instanceof SabrePluginAddEvent) {
			$event->getServer()->addPlugin($this->soloSuCarpeta);
			$event->getServer()->addPlugin($this->carpetasFijas);
		}
	}
}
