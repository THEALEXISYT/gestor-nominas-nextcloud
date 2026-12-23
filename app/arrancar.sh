#!/bin/sh
# panel   → la web de gestión (puerto 5050, solo para Nextcloud)
# reparto → mira «Subir nominas aqui» cada 15 s y reparte lo que haya
# ordenes → el único con acceso a Docker: unas pocas órdenes de «occ»
set -e
rm -rf /tmp/*   # lo que se quedara a medias si se fue la luz: son nóminas
case "$1" in
  panel)   exec python -m nominas.panel --host 0.0.0.0 ;;
  reparto) exec python -m nominas.reparto --vigilar 15 ;;
  ordenes) exec python -m nominas.ordenes servir ;;
  *)       exec "$@" ;;
esac
