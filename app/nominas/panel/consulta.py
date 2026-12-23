"""Qué parte de cada lista se pide: búsqueda, filtros y orden."""

import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta

from ..reparto import actividad

ORDENES = {
    "recientes": "Más recientes",
    "antiguas": "Más antiguas",
    "nombre": "Nombre (A-Z)",
    "nombre_z": "Nombre (Z-A)",
}
PERIODOS = {"hoy": "Hoy", "semana": "Últimos 7 días", "mes": "Este mes", "todo": "Cualquier fecha"}
ORDENES_TRABAJADORES = {
    "nombre": "Nombre (A-Z)",
    "nombre_z": "Nombre (Z-A)",
    "recientes": "Alta más reciente",
    "antiguas": "Alta más antigua",
    "documento": "Documento",
}
ESTADOS = {"activo": "Activos", "baja": "De baja"}
TIPOS = {"DNI": "DNI", "NIE": "NIE", "PASAPORTE": "Pasaporte"}
HOJAS = {"con": "Pendiente", "sin": "Sin hoja"}


@dataclass(frozen=True)
class Consulta:
    texto: str = ""
    que: str = ""
    autor: str = ""
    desde: str = ""
    hasta: str = ""
    orden: str = "recientes"

    @classmethod
    def de(cls, campos):
        """Lo que no se entienda se ignora. Un periodo rápido manda sobre las fechas escritas."""
        que, orden = campos.get("que", ""), campos.get("orden", "")
        desde, hasta = _fecha(campos.get("desde", "")), _fecha(campos.get("hasta", ""))
        if campos.get("periodo") in PERIODOS:
            desde, hasta = _fechas_de(campos["periodo"], date.today())
        return cls(
            texto=campos.get("texto", "").strip()[:100],
            que=que if que in actividad.TITULOS else "",
            autor=campos.get("autor", ""),
            desde=desde,
            hasta=hasta,
            orden=orden if orden in ORDENES else "recientes",
        )

    def aplicar(self, anotaciones):
        """Recibe las anotaciones de la más reciente a la más antigua."""
        palabras = _llano(self.texto).split()
        elegidas = [a for a in anotaciones if self._vale(a, palabras)]
        if self.orden == "antiguas":
            return elegidas[::-1]
        if self.orden in ("nombre", "nombre_z"):
            con_nombre = [a for a in elegidas if a["nombre"]]
            con_nombre.sort(key=lambda a: _llano(a["nombre"]), reverse=self.orden == "nombre_z")
            return con_nombre + [a for a in elegidas if not a["nombre"]]
        return elegidas

    def _vale(self, a, palabras):
        dia, autor = a["fecha"][:10], a.get("autor", "")
        if self.que not in ("", a["que"]) or self.autor not in ("", autor):
            return False
        if (self.desde and dia < self.desde) or (self.hasta and dia > self.hasta):
            return False
        titulo = actividad.TITULOS.get(a["que"], a["que"])
        donde = _llano(" ".join((a["nombre"], a["documento"], titulo, a["detalle"], a["carpeta"], autor)))
        return all(p in donde for p in palabras)


@dataclass(frozen=True)
class ConsultaTrabajadores:
    texto: str = ""
    estado: str = ""
    tipo: str = ""
    hoja: str = ""
    orden: str = "nombre"

    @classmethod
    def de(cls, campos):
        """Lo que no se entienda se ignora."""
        estado, tipo, hoja = campos.get("estado", ""), campos.get("tipo", ""), campos.get("hoja", "")
        orden = campos.get("orden", "")
        return cls(
            texto=campos.get("texto", "").strip()[:100],
            estado=estado if estado in ESTADOS else "",
            tipo=tipo if tipo in TIPOS else "",
            hoja=hoja if hoja in HOJAS else "",
            orden=orden if orden in ORDENES_TRABAJADORES else "nombre",
        )

    def aplicar(self, trabajadores, con_hoja, altas):
        """Cada uno sale con su alta; sin ella es de antes del registro y cuenta como el más antiguo."""
        palabras = _llano(self.texto).split()
        elegidos = [
            {**t, "alta": altas.get(t["documento"], "")} for t in trabajadores if self._vale(t, con_hoja, palabras)
        ]
        elegidos.sort(key=lambda t: _llano(t["nombre"]), reverse=self.orden == "nombre_z")
        if self.orden in ("recientes", "antiguas"):
            elegidos.sort(key=lambda t: t["alta"], reverse=self.orden == "recientes")
        elif self.orden == "documento":
            elegidos.sort(key=lambda t: t["documento"])
        return elegidos

    def _vale(self, t, con_hoja, palabras):
        estado = "activo" if t["activo"] else "baja"
        hoja = "con" if t["activo"] and t["documento"] in con_hoja else "sin"
        if self.estado not in ("", estado) or self.tipo not in ("", t["tipo"]) or self.hoja not in ("", hoja):
            return False
        donde = _llano(f"{t['nombre']} {t['documento']}")
        return all(p in donde for p in palabras)


def _llano(texto):
    """Sin tildes, mayúsculas, puntos ni guiones: «90.000.101-C» encuentra «90000101C»."""
    sueltas = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in sueltas if not unicodedata.combining(c) and c not in ".-")


def _fecha(texto):
    try:
        return date.fromisoformat(texto).isoformat()
    except ValueError:
        return ""


def _fechas_de(periodo, hoy):
    if periodo == "todo":
        return "", ""
    desde = {"hoy": hoy, "semana": hoy - timedelta(days=6), "mes": hoy.replace(day=1)}[periodo]
    return desde.isoformat(), hoy.isoformat()
