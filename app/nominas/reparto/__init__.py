"""Repartir lo que se suelta en «Subir nominas aqui»: cada cosa, a la carpeta de su trabajador."""

from .gestion import Gestion
from .turno import Ocupado

__all__ = ["Gestion", "Ocupado"]
