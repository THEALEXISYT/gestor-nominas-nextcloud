"""Carpetas de la cuenta de servicio compartidas con personas y grupos."""

from .archivos import Archivos

SOLO_LEER = 1
GESTIONAR = 15  # ver, modificar, crear y borrar, pero no volver a compartir
_API = "apps/files_sharing/api/v1/shares"
_CON_PERSONA, _CON_GRUPO = 0, 1


class Compartidos(Archivos):
    def solo_para_leer(self):
        """Lo que ya está compartido con personas en solo lectura: {(ruta, persona)}. Se pide de una vez: preguntar por
        cada carpeta serían cientos de peticiones."""
        _, todos = self._ocs("GET", _API, self.servicio)
        de_personas = [c for c in todos if int(c["share_type"]) == _CON_PERSONA and int(c["permissions"]) == SOLO_LEER]
        return {(c["path"].strip("/"), c["share_with"]) for c in de_personas}

    def _compartidos(self, ruta, con, tipo):
        _, todos = self._ocs("GET", _API, self.servicio, params={"path": f"/{ruta}"}, aceptar=(100, 404))
        return [c for c in todos or [] if c["share_with"] == con and int(c["share_type"]) == tipo]

    def compartir(self, ruta, con, permisos, grupo=False):
        """Comparte la carpeta (la crea si falta) y, si ya lo estaba, corrige los permisos.
        Devuelve True si no estaba compartida."""
        tipo = _CON_GRUPO if grupo else _CON_PERSONA
        self.crear_carpetas(ruta)
        actuales = self._compartidos(ruta, con, tipo)
        for c in actuales:
            if int(c["permissions"]) != permisos:
                self._ocs("PUT", f"{_API}/{c['id']}", self.servicio, {"permissions": permisos})
        if not actuales:
            datos = {"path": f"/{ruta}", "shareType": tipo, "shareWith": con, "permissions": permisos}
            self._ocs("POST", _API, self.servicio, datos)
        return not actuales

    def dejar_de_compartir(self, ruta, con):
        for c in self._compartidos(ruta, con, _CON_PERSONA):
            self._ocs("DELETE", f"{_API}/{c['id']}", self.servicio)
