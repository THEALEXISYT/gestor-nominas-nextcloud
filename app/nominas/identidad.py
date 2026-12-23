"""Documentos de identidad: DNI, NIE y pasaporte. Son lo único que decide de quién es cada archivo."""

import re
import unicodedata

LETRAS = "TRWAGMYFPDXBNJZSQVHLCKE"

# Dentro de un texto se admiten separadores (X-1234567-L, 12.345.678-Z, 12345678 Z), el rótulo pegado (NIF12345678Z)
# y que falte el cero de delante (1.234.567-L)
_INICIO = r"(?:(?<![A-Z0-9])|(?<=NIF)|(?<=NIE)|(?<=DNI)|(?<=\bES)|(?<=\bID))"
_UNA_FECHA = r"(?:[0-2]\d|3[01])(?:0\d|1[0-2])(?:19|20)\d\d"  # 31012026
_EN_TEXTO = [
    re.compile(_INICIO + numero + r"([A-Z])(?![A-Z0-9])")
    for numero in (
        r"([XYZ])[\s.\-]?(\d{7})[\s.\-]?",
        rf"(?!{_UNA_FECHA}\s+A\s+{_UNA_FECHA})(\d{{2}})\.?(\d{{3}})\.?(\d{{3}})[\s.\-]?",
        r"(?<![XYZ][\s.\-])(\d)\.?(\d{3})\.?(\d{3})-?",
    )
]

# Con forma de DNI o NIE, y no de fecha seguida de una «A»: «01012026A»
_CON_FORMA = re.compile(
    rf"{_INICIO}(?!{_UNA_FECHA})((?:[XYZ][\s.\-]?\d{{7}}|\d{{2}}\.?\d{{3}}\.?\d{{3}})-?[A-Z])(?![A-Z0-9])"
)

# Un pasaporte no tiene letra de control: si no está dado de alta, solo lo delata el rótulo que lleva delante
_NUMERO_DE = r"\W{0,4}(?:(?:N|NO|NUM|NUMERO)\b\W{0,3})?"
_ROTULADOS = (
    re.compile(rf"\bPASAPORTE{_NUMERO_DE}([A-Z]{{1,3}}[ -]?\d{{5,9}}|[A-Z0-9]{{6,15}})\b"),
    re.compile(rf"\bPASSPORT{_NUMERO_DE}([A-Z]{{1,3}}[ -]?\d{{5,9}}|[A-Z0-9]{{6,15}})\b"),
    re.compile(rf"\b(?:N\W?I\W?[FE]|D\W?N\W?I){_NUMERO_DE}([A-Z]{{2,3}}[ -]?\d{{5,8}}|[A-Z]\d{{6,8}})\b"),
)
# Entre dos números de la misma persona solo hay rótulos: «NIE Y1234567X, pasaporte AB1234567»
_SOLO_ROTULOS = r"(?:\W|\b(?:PASAPORTE|PASSPORT|N\W?I\W?[FE]|D\W?N\W?I|N|NO|NUM|NUMERO|Y|O|CON|SU)\b)*"

UNA_LISTA = 30  # con más documentos que estos es una lista de personal: no hace falta mirar quién es quién

_CIF = re.compile(r"([ABCDEFGHJNPQRSUVW])(\d{7})([0-9A-J])")


def sin_acentos(texto):
    """En mayúsculas y sin acentos, para buscar palabras."""
    plano = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in plano if not unicodedata.combining(c)).upper()


def normalizar_documento(texto):
    """'x-1234567-l ' → 'X1234567L'. A un DNI sin el cero de delante (Excel se lo come) se le devuelve."""
    doc = re.sub(r"[^A-Z0-9]", "", unicodedata.normalize("NFKC", texto or "").upper())
    con_cero = f"0{doc}"
    return con_cero if re.fullmatch(r"\d{7}[A-Z]", doc) and letra_esperada(con_cero) == doc[-1] else doc


def letra_control(numero):
    return LETRAS[int(numero) % 23]


def letra_esperada(doc):
    """La letra que le toca a un DNI o NIE escrito entero; None si no tiene esa forma."""
    if re.fullmatch(r"\d{8}[A-Z]", doc):
        return letra_control(doc[:8])
    if re.fullmatch(r"[XYZ]\d{7}[A-Z]", doc):
        return letra_control(f"{'XYZ'.index(doc[0])}{doc[1:8]}")
    return None


def tipo_documento(doc):
    """Devuelve 'DNI', 'NIE', 'PASAPORTE' o None si no es válido."""
    letra = letra_esperada(doc)
    if letra:
        if letra != doc[-1]:
            return None
        return "DNI" if doc[0].isdigit() else "NIE"
    if re.fullmatch(r"[XYZ]?\d{1,8}", doc):
        return None  # un DNI o NIE al que le falta la letra, o un código: no un pasaporte
    return "PASAPORTE" if re.fullmatch(r"(?=.*\d)[A-Z0-9]{6,15}", doc) else None


def es_cif(doc):
    """El número de una empresa: como en el DNI, el último carácter sale de los demás."""
    m = _CIF.fullmatch(doc)
    if not m:
        return False
    dobles = sum(sum(divmod(2 * int(c), 10)) for c in m[2][::2])
    control = -(dobles + sum(map(int, m[2][1::2]))) % 10
    return m[3] in (str(control), "JABCDEFGHI"[control])


def duda_de_pasaporte(doc):
    """Por qué un número con forma de pasaporte seguramente no lo es; "" si no hay dudas."""
    if es_cif(doc):
        return "parece el CIF de una empresa"
    if re.fullmatch(r"[679]\d{8}", doc):
        return "parece un teléfono"
    return ""


def buscar_documentos(texto, conocidos=()):
    """Los DNI/NIE válidos que aparecen en el texto y, de los números «conocidos» (pasaportes y números
    anteriores, que no tienen letra de control que los delate), los que aparezcan."""
    texto = unicodedata.normalize("NFKC", texto or "").upper()
    candidatos = {normalizar_documento("".join(m.groups())) for patron in _EN_TEXTO for m in patron.finditer(texto)}
    encontrados = {doc for doc in candidatos if letra_esperada(doc) == doc[-1]}
    if conocidos:
        palabras = set(re.findall(r"[A-Z0-9]+", texto))
        compacto = re.sub(r"[\s\-.]", "", texto)  # también con guiones o espacios dentro: «AB 123456»
        encontrados |= {
            c for c in conocidos if c in palabras or re.search(rf"(?<![A-Z0-9]){re.escape(c)}(?![A-Z0-9])", compacto)
        }
    return encontrados


def mal_escritos(texto):
    """Los que parecen un DNI o un NIE pero con una letra que no les toca: mal puestos o mal leídos en un escaneo."""
    candidatos = {normalizar_documento(m[1]) for m in _CON_FORMA.finditer(sin_acentos(texto))}
    return {doc for doc in candidatos if letra_esperada(doc) not in (None, doc[-1])}


def pasaportes_rotulados(texto, de_ocr=False):
    """Los pasaportes que el texto llama así («Pasaporte: AB1234567», «NIF: AB1234567»), aunque no sean de nadie
    conocido. No cuentan los de quien ya aparece con su DNI o NIE al lado: es la misma persona."""
    plano = sin_acentos(texto)
    numeros = {normalizar_documento(m[1]) for patron in _ROTULADOS for m in patron.finditer(plano)}
    rotulados = {n for n in numeros if tipo_documento(n) == "PASAPORTE" and not _es_empresa(n, de_ocr)}
    oficiales = buscar_documentos(plano) if rotulados else set()
    if len(rotulados | oficiales) > UNA_LISTA:
        return rotulados
    return {doc for doc in rotulados if not _con_otro_al_lado(plano, doc, oficiales)}


def _es_empresa(doc, de_ocr):
    """Al leer un escaneo puede bailar una cifra del CIF: ahí basta con que tenga su forma."""
    return bool(_CIF.fullmatch(doc)) if de_ocr else es_cif(doc)


def _con_otro_al_lado(plano, pasaporte, oficiales):
    oficiales, suyo = "|".join(map(patron_con_separadores, oficiales)), patron_con_separadores(pasaporte)
    return bool(oficiales) and bool(
        re.search(rf"(?:{oficiales}){_SOLO_ROTULOS}{suyo}|{suyo}{_SOLO_ROTULOS}(?:{oficiales})", plano)
    )


def pasaportes(trabajadores):
    return {doc for doc, ficha in trabajadores.items() if ficha["tipo"] == "PASAPORTE"}


def patron_con_separadores(doc):
    """Expresión que encuentra el documento aunque lleve puntos, guiones o espacios, o le falte el cero."""
    return r"[\s.\-]?".join("0?" if i == 0 and c == "0" else re.escape(c) for i, c in enumerate(doc))
