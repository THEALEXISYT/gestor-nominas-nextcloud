"""El resultado de un reparto: se guarda en «Informes de reparto» (texto y PDF) y lo enseña el panel."""

import logging
from dataclasses import dataclass, field
from datetime import datetime

from ..impresos.informe_pdf import informe_pdf
from ..personalizar import informe as textos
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
        """[(cuántos, de qué)], con los textos y en el orden de «personalizar/informe.py»."""
        cifras = {
            "nominas": _hechas(self.nominas),
            "documentos": _hechas(self.documentos) if self.documentos else None,
            "apartados": len(self.apartados),
            "altas": len(self.altas) or None,
            "fallidos": len(self.fallidos) or None,
        }
        return [(cifras[clave], texto) for clave, texto in textos.RESUMEN.items() if cifras[clave] is not None]

    @property
    def secciones(self):
        """[(título, líneas)], en el orden de «personalizar/informe.py»."""
        lineas = {
            "nominas": self.nominas,
            "documentos": self.documentos,
            "altas": self.altas,
            "apartados": self.apartados,
            "fallidos": [f"{AVISO}  {f}" for f in self.fallidos],
        }
        todas = []
        for clave, titulo in textos.APARTADOS.items():
            if clave == "sin_nomina":
                todas += self.sin_nomina
            else:
                todas.append((titulo.format(accesos=ACCESOS, revisar=REVISAR), lineas[clave]))
        return [(titulo, suyas) for titulo, suyas in todas if suyas]

    def texto(self):
        cifras = "   ·   ".join(f"{n} {que}" for n, que in self.resumen)
        partes = [f"{textos.TITULO.upper()} — {self.cuando}\n{textos.ARCHIVOS.format(nombres=self._nombres())}", cifras]
        partes += ["\n".join((titulo.upper(), *lineas)) for titulo, lineas in self.secciones]
        return "\n\n".join(partes) + "\n"

    def _nombres(self):
        otros = len(self.archivos) - _NOMBRES
        return ", ".join(self.archivos[:_NOMBRES]) + (textos.Y_MAS.format(cuantos=otros) if otros > 0 else "")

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
