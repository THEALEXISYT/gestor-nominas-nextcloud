"""El mes de una nómina, leído de su texto o del nombre de su archivo o carpeta."""

import re
from datetime import date, timedelta
from itertools import pairwise

from .identidad import sin_acentos
from .lectura.maqueta import junto_a

MESES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]  # fmt: skip
_POR_ABREVIATURA = {mes[:3].upper(): numero for numero, mes in enumerate(MESES, start=1)} | {"SET": 9}
_ESCRITO = "|".join(f"{mes.upper()}|{mes[:3].upper()}" for mes in MESES) + "|SEPT|SETIEMBRE|SET"
_UN_MES = timedelta(days=35)
_JUNTAS = 100  # letras que puede haber entre las dos fechas de un intervalo

_FIN = r"(?=(?:[123]\d)?(?![\d,]))"  # del año; puede llevar pegado el «total días» de la casilla de al lado: 202530
_FECHA = re.compile(
    rf"(?<![\d/.,\-])(\d{{1,2}})([/.\-])(\d{{1,2}})\2(20\d{{2}}|(?<=[/\-])2\d){_FIN}"  # 31/03/2025, 31-03-25
    # 31 de marzo de 2025, 31-MAR-25
    rf"|(?<!\d)(\d{{1,2}})[ /.\-]+(?:DE +)?({_ESCRITO})\.?[ /.\-]+(?:DEL? +)?(20\d{{2}}|2\d){_FIN}"
)
_HASTA = re.compile(r"\s*(?:AL?|HASTA(?: EL)?|[-–/])?\s*(?:DIA )?")
_DESDE_EL_DIA = re.compile(rf"\b(\d{{1,2}})(?: +(?:DE +)?(?:{_ESCRITO}))? *(?:AL?|HASTA(?: EL)?|-) *$")  # del 1 al…
_MES_Y_ANIO = re.compile(
    rf"(?<!\d )(?<!\d DE )\b({_ESCRITO})\b\W{{0,10}}(?:DEL? +|ANO\W*)?(20\d{{2}})\b"  # MARZO DE 2025, sin día delante
    r"|(?<![\d/.,\-])(0?[1-9]|1[0-2]) ?[/.\-] ?(20\d{2})(?![\d/.\-])"  # 03/2025
)
_ANIO_Y_MES = re.compile(r"(?<!\d)(20\d{2})[-_ ./](1[0-2]|0?[1-9])(?!\d)(?!-\d{2} (?:AT|A LAS) )")  # 2025-03
_JUNTOS = re.compile(r"(?<!\d)(20\d{2})(0[1-9]|1[0-2])(?!\d)")  # 202503
_ANIO_CORTO = re.compile(
    rf"(?<![A-Z])({_ESCRITO})[ .'/\-]?(2\d)\b"  # MAR 25
    r"|(?<![\d/.,\-])(0?[1-9]|1[0-2])[/.\-](2\d)(?![\d/.,\-])"  # 03/25
    r"|(?<!\d)(0?[1-9]|1[0-2])\W+(?:ANO\W*)?(20\d{2})\b"  # 03 2025, 03 Año 2025
)

_ROTULO = re.compile(r"\b(?:PERIODO|PER\. ?LIQ|MENSUALIDAD|MES|LIQUIDACION|NOMINA)\b")
_OTRAS_FECHAS = re.compile(r"ANTIG|ALTA|NACIM|INGRESO|VENCIM|CADUC")  # las que no son del mes que se paga


def detectar_periodo(texto, maqueta=""):
    """Devuelve (año, mes) o None. Primero mira junto al rótulo «Periodo»; si no, en toda la página: un intervalo de
    fechas («del 1 al 31 de marzo»), un mes escrito o la fecha de cierre."""
    paginas = [_plano(p) for p in (maqueta, texto) if p]
    junto = [_OTRAS_FECHAS.split(c)[0] for c in junto_a((paginas or [""])[0], _ROTULO)]
    return _primero((_intervalo, _mes_y_anio, _fecha_suelta, _abreviado), junto) or _primero(
        (_intervalo, _mes_y_anio, _cierre), paginas
    )


def periodo_de_nombre(nombre):
    """'2025-03', '03_2025', '202503', 'Marzo 2025', 'MAR25' → (2025, 3)"""
    nombre = sin_acentos(nombre)
    return _primero((_anio_y_mes, _mes_y_anio, _fecha_suelta, _abreviado), [nombre.replace("_", " ")])


def carpeta_de_mes(anio, mes):
    return f"{anio}/{mes:02d} - {MESES[mes - 1]}"


def _plano(texto):
    """Sin acentos y con las fechas 2025-03-31 del derecho."""
    return re.sub(r"\b(20\d{2})-(\d{2})-(\d{2})\b", r"\3/\2/\1", sin_acentos(texto))


def _primero(formas, textos):
    return next((p for forma in formas for t in textos if (p := forma(t))), None)


def _mes(escrito):
    return int(escrito) if escrito.isdigit() else _POR_ABREVIATURA[escrito[:3]]


def _valido(anio, mes):
    """Un año de dos cifras se completa; una nómina no es de dentro de unos meses."""
    anio, mes = 2000 + int(anio) % 100, _mes(mes)
    limite = date.today() + _UN_MES
    return (anio, mes) if 1 <= mes <= 12 and (anio, mes) <= (limite.year, limite.month) else None


def _fechas(texto):
    """[(fecha, dónde empieza, dónde acaba)]"""
    encontradas = []
    for m in _FECHA.finditer(texto):
        dia, mes, anio = (m[1], m[3], m[4]) if m[1] else (m[5], m[6], m[7])
        if valido := _valido(anio, mes):
            try:
                encontradas.append((date(*valido, int(dia)), m.start(), m.end()))
            except ValueError:  # 31 de febrero
                continue
    return encontradas


def _intervalo(texto):
    """El mes en que acaba «del 01/03/2025 al 31/03/2025»; si hay varios, el primero que sea de un mes entero."""
    fechas = _fechas(texto)
    intervalos = [
        (hasta - desde, hasta)
        for (desde, _, acaba), (hasta, empieza, _) in pairwise(fechas)
        if desde <= hasta <= desde + _UN_MES and empieza - acaba < _JUNTAS and _HASTA.fullmatch(texto, acaba, empieza)
    ]
    for hasta, empieza, _ in fechas:
        m = _DESDE_EL_DIA.search(texto[max(0, empieza - _JUNTAS) : empieza])
        if m and int(m[1]) <= hasta.day:
            intervalos.append((timedelta(days=hasta.day - int(m[1])), hasta))
    if not intervalos:
        return None
    hasta = max(intervalos, key=lambda i: i[0].days >= 26)[1]
    return hasta.year, hasta.month


def _fecha_suelta(texto):
    return next(((f.year, f.month) for f, *_ in _fechas(texto)), None)


def _cierre(texto):
    """El mes de los que se cierran en su último día, si solo hay uno: el día de pago puede ser ya del mes siguiente."""
    meses = {(f.year, f.month) for f, *_ in _fechas(texto) if (f + timedelta(days=1)).day == 1}
    return meses.pop() if len(meses) == 1 else None


def _mes_y_anio(texto):
    return _en_orden(_MES_Y_ANIO, texto)


def _abreviado(texto):
    return _en_orden(_ANIO_CORTO, texto) or _anio_y_mes(texto)


def _anio_y_mes(texto):
    for patron in (_ANIO_Y_MES, _JUNTOS):
        for m in patron.finditer(texto):
            if valido := _valido(m[1], m[2]):
                return valido
    return None


def _en_orden(patron, texto):
    """El primer mes de los que encuentra un patrón con parejas (mes, año)."""
    for m in patron.finditer(texto):
        mes, anio = filter(None, m.groups())
        if valido := _valido(anio, mes):
            return valido
    return None
