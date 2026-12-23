"""Qué es cada cosa: una nómina u otro documento (contrato, certificado, finiquito…)."""

import re

OTROS = "Otros documentos"

# En orden: gana el primero que encaje
_TIPOS = (
    ("Finiquitos", r"FINIQUITO"),
    ("Certificados de empresa", r"CERTIFICADO DE (LA )?EMPRESA"),
    ("Certificados de retenciones", r"CERTIFICADO DE RETENCIONES|RETENCIONES E INGRESOS A CUENTA|MODELO 190"),
    ("Vida laboral", r"VIDA LABORAL"),
    ("Contratos", r"\bCONTRATO\b"),
    ("Formación", r"CURSO|DIPLOMA|APROVECHAMIENTO|FORMACI[OÓ]N"),
)

# Una página es de nómina si tiene al menos dos de estas señas
_SENAS_DE_NOMINA = (
    r"RECIBO INDIVIDUAL", r"PAGO DE SALARIOS", r"\bDEVENGOS\b", r"\bDEDUCCIONES\b",
    r"L[IÍ]QUIDO (TOTAL )?A PERCIBIR", r"PERIODO DE LIQUIDACI[OÓ]N", r"\bN[OÓ]MINA\b",
    r"\bBASE I\.?R\.?P\.?F", r"GRUPO (DE )?COTIZACI",
)  # fmt: skip


def es_pagina_de_nomina(texto):
    texto = texto.upper()
    return "FINIQUITO" not in texto and sum(bool(re.search(s, texto)) for s in _SENAS_DE_NOMINA) >= 2


def tipo_de(texto):
    texto = texto.upper()
    return next((tipo for tipo, patron in _TIPOS if re.search(patron, texto)), OTROS)
