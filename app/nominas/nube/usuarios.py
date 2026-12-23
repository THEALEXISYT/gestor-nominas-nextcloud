"""Cuentas y grupos de Nextcloud (cuenta de administración)."""

import time
from urllib.parse import quote

from ..identidad import normalizar_documento, tipo_documento
from ..occ import ejecutar
from .conexion import Conexion, ErrorNextcloud

_YA_EXISTE = 102
_NO_EXISTE = (404, 998)


class Usuarios(Conexion):
    def __init__(self, cfg):
        super().__init__(cfg)
        self.grupo = cfg["nextcloud"].get("grupo_trabajadores", "trabajadores")
        self.occ = cfg["nextcloud"].get("occ", "").strip()

    def _usuario(self, uid):
        codigo, datos = self._ocs("GET", f"cloud/users/{quote(uid)}", self.admin, aceptar=(100, *_NO_EXISTE))
        return datos if codigo == 100 else None

    def _editar(self, uid, campo, valor):
        self._ocs("PUT", f"cloud/users/{quote(uid)}", self.admin, {"key": campo, "value": valor})

    def existe_usuario(self, uid):
        return self._usuario(uid) is not None

    def nombre_visible(self, uid):
        return (self._usuario(uid) or {}).get("displayname") or uid

    def crear_usuario(self, uid, password, nombre):
        """Un trabajador: en su grupo y sin espacio propio (no puede subir nada). Todo en la misma petición: la nube
        solo admite 50 cambios de cuentas cada diez minutos, y el primer día se dan de alta cientos."""
        datos = {
            "userid": uid, "password": password, "displayName": nombre,
            "groups[]": self.grupo, "quota": "0 B", "language": "es",
        }  # fmt: skip
        try:
            self._ocs("POST", "cloud/users", self.admin, datos)
        except ErrorNextcloud:
            # A veces crea la cuenta pero responde con error (base de datos ocupada). Quien llama ya
            # comprobó que no existía: si ahora existe, es esta, a medias, y se completa.
            time.sleep(2)
            if self._ocs("POST", "cloud/users", self.admin, datos, aceptar=(100, 200, _YA_EXISTE))[0] == _YA_EXISTE:
                self.cambiar_password(uid, password)
                self.cambiar_nombre(uid, nombre)
                if self.grupo not in self.grupos_de(uid):
                    self._ocs("POST", f"cloud/users/{quote(uid)}/groups", self.admin, {"groupid": self.grupo})

    def cambiar_password(self, uid, password):
        self._editar(uid, "password", password)

    def cambiar_nombre(self, uid, nombre):
        self._editar(uid, "displayname", nombre)

    def activar_usuario(self, uid, activo):
        self._ocs("PUT", f"cloud/users/{quote(uid)}/{'enable' if activo else 'disable'}", self.admin)

    def borrar_usuario(self, uid):
        self._ocs("DELETE", f"cloud/users/{quote(uid)}", self.admin)

    def cerrar_sesiones(self, uid):
        """Cierra todas sus sesiones (navegador, móvil…). Nextcloud no lo hace al bloquear ni al cambiar la
        contraseña: al reactivarle, la sesión vieja volvería a valer. Devuelve True si se ha hecho."""
        orden = ("user:auth-tokens:delete", uid, "--last-used-before=2999-01-01", "--no-interaction")
        return ejecutar(self.occ, *orden, espera=120)[0] == 0

    def crear_grupo(self, gid, nombre):
        self._ocs("POST", "cloud/groups", self.admin, {"groupid": gid}, aceptar=(100, _YA_EXISTE))
        self._ocs("PUT", f"cloud/groups/{quote(gid)}", self.admin, {"key": "displayname", "value": nombre})

    def grupos_de(self, uid):
        codigo, datos = self._ocs("GET", f"cloud/users/{quote(uid)}/groups", self.admin, aceptar=(100, *_NO_EXISTE))
        return datos["groups"] if codigo == 100 else []

    def trabajadores(self):
        """Las personas del grupo de trabajadores: {documento: ficha}."""
        _, datos = self._ocs("GET", f"cloud/groups/{quote(self.grupo)}/users/details", self.admin)
        usuarios = datos.get("users") or {}  # PHP devuelve una lista vacía cuando no hay nadie
        fichas = {}
        for uid, u in usuarios.items():
            doc = normalizar_documento(uid)
            fichas[doc] = {
                "documento": doc,
                "uid": uid,
                "tipo": tipo_documento(doc) or "PASAPORTE",
                "nombre": u.get("displayname") or uid,
                "grupos": u.get("groups") or [],
                "activo": u.get("enabled", True) not in (False, "false", 0, "0", ""),
            }
        return fichas
