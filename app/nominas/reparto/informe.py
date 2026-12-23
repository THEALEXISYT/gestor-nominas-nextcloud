"""El resultado de un reparto: se guarda en «Informes de reparto» (texto y PDF) y lo enseña el panel."""

import logging
from dataclasses import dataclass, field
from datetime import datetime

from ..impresos.informe_pdf import informe_pdf
from .carpetas import ACCESOS, INFORMES, REVISAR

HECHO, YA_ESTABA, NUEVO, AVISO = "✓=+⚠"
_NOMBRES = 15  # archivos que se nombran; con más, solo se dice cuántos

log = logging.getLogger(__name__)


def momento():
    return datetime.now().strftime("%Y-%m-%d %H.%M")


def linea(marca, ficha, detalle=""):
    return f"{marca}  {ficha['documento']:12} {ficha['nombre']:28} {detalle}".rstrip()


@dataclass
class Informe:
    archivos: list[str]
    cuando: str = field(default_factory=momento)
    nominas: list[str] = field(default_factory=list)
    documentos: list[str] = field(default_factory=list)
    altas: list[str] = field(default_factory=list)
    apartados: list[str] = field(default_factory=list)
    fallidos: list[str] = field(default_factory=list)
    sin_nomina: list[tuple[str, list[str]]] = field(default_factory=list)

    def apartar(self, que, motivo, carpeta):
        self.apartados.append(f"{AVISO}  {que}: {motivo}\n     → «{REVISAR}/{carpeta}»")

    @property
    def resumen(self):
        """[(cuántos, de qué)]"""
        cifras = [(_hechas(self.nominas), "nóminas repartidas")]
        if self.documentos:
            cifras.append((_hechas(self.documentos), "documentos guardados"))
        cifras.append((len(self.apartados), "para revisar a mano"))
        if self.altas:
            cifras.append((len(self.altas), "dados de alta solos"))
        if self.fallidos:
            cifras.append((len(self.fallidos), "con fallos"))
        return cifras

    @property
    def secciones(self):
        """[(título, líneas)]"""
        todas = [
            ("Nóminas repartidas", self.nominas),
            ("Otros documentos guardados (contratos, certificados…)", self.documentos),
            (f"Dados de alta automáticamente (sus hojas están en «{ACCESOS}»)", self.altas),
            (f"No subidas: están en «{REVISAR}»", self.apartados),
            ("Con estos ha habido un fallo", [f"{AVISO}  {f}" for f in self.fallidos]),
            *self.sin_nomina,
        ]
        return [(titulo, lineas) for titulo, lineas in todas if lineas]

    def texto(self):
        cifras = "   ·   ".join(f"{n} {que}" for n, que in self.resumen)
        partes = [f"REPARTO DE NÓMINAS — {self.cuando}\nArchivos: {self._nombres()}", cifras]
        partes += ["\n".join((titulo.upper(), *lineas)) for titulo, lineas in self.secciones]
        return "\n\n".join(partes) + "\n"

    def _nombres(self):
        otros = len(self.archivos) - _NOMBRES
        return ", ".join(self.archivos[:_NOMBRES]) + (f" y {otros} más" if otros > 0 else "")

    def guardar(self, g):
        """Si no se puede, el reparto ya está hecho: no se para por eso."""
        if not (self.nominas or self.documentos or self.altas or self.apartados):
            return
        nombre = f"{self.cuando} Reparto de nominas"
        try:
            ruta = g.nc.guardar(g.ruta(INFORMES), f"{nombre}.txt", self.texto().encode())
            g.nc.subir(
                f"{ruta.removesuffix('.txt')}.pdf",
                informe_pdf(g.cfg["hoja"]["empresa"], self.cuando, self.resumen, self.secciones),
            )
        except Exception:
            log.exception("no se pudo guardar el informe")


def _hechas(lineas):
    return sum(linea.startswith(HECHO) for linea in lineas)
