"""Cliente de Nextcloud (API OCS y WebDAV)."""

from .cliente import Nextcloud
from .compartidos import GESTIONAR
from .conexion import ErrorNextcloud

__all__ = ["GESTIONAR", "ErrorNextcloud", "Nextcloud"]
